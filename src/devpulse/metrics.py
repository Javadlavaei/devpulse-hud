from __future__ import annotations

import os
import shutil
import time
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class SystemSnapshot:
    timestamp: float
    load_1m: float
    cpu_count: int
    memory_used_mb: float
    memory_total_mb: float
    memory_pct: float
    disk_used_gb: float
    disk_total_gb: float
    disk_pct: float
    listening_ports: tuple[int, ...]

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["listening_ports"] = list(self.listening_ports)
        return data


def parse_meminfo(text: str) -> tuple[float, float, float]:
    values: dict[str, int] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        parts = rest.strip().split()
        if parts and parts[0].isdigit():
            values[key.strip()] = int(parts[0])
    total_kb = values.get("MemTotal", 0)
    avail_kb = values.get("MemAvailable", values.get("MemFree", 0))
    if total_kb <= 0:
        return 0.0, 0.0, 0.0
    used_kb = max(0, total_kb - avail_kb)
    pct = (used_kb / total_kb) * 100.0
    return round(used_kb / 1024.0, 1), round(total_kb / 1024.0, 1), round(pct, 1)


def parse_proc_net_tcp(text: str) -> list[int]:
    ports: set[int] = set()
    for line in text.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 4:
            continue
        state = parts[3]
        if state != "0A":
            continue
        local_addr = parts[1]
        if ":" not in local_addr:
            continue
        port_hex = local_addr.split(":", 1)[1]
        try:
            ports.add(int(port_hex, 16))
        except ValueError:
            continue
    return sorted(ports)


def read_listening_ports() -> tuple[int, ...]:
    found: set[int] = set()
    for proc_file in ("/proc/net/tcp", "/proc/net/tcp6"):
        p = Path(proc_file)
        if p.is_file():
            try:
                found.update(parse_proc_net_tcp(p.read_text(encoding="utf-8", errors="ignore")))
            except OSError:
                continue
    return tuple(sorted(found))


def get_system_snapshot(disk_path: str = "/") -> SystemSnapshot:
    cpu_count = os.cpu_count() or 1
    try:
        load_1m = round(os.getloadavg()[0], 2)
    except (OSError, AttributeError):
        load_1m = 0.0

    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        mem_used, mem_total, mem_pct = parse_meminfo(meminfo.read_text(encoding="utf-8"))
    else:
        mem_used, mem_total, mem_pct = 0.0, 0.0, 0.0

    du = shutil.disk_usage(disk_path)
    disk_total = round(du.total / (1024**3), 1)
    disk_used = round(du.used / (1024**3), 1)
    disk_pct = round((du.used / du.total) * 100.0, 1) if du.total else 0.0

    return SystemSnapshot(
        timestamp=time.time(),
        load_1m=load_1m,
        cpu_count=cpu_count,
        memory_used_mb=mem_used,
        memory_total_mb=mem_total,
        memory_pct=mem_pct,
        disk_used_gb=disk_used,
        disk_total_gb=disk_total,
        disk_pct=disk_pct,
        listening_ports=read_listening_ports(),
    )
