from __future__ import annotations

from devpulse.git_watch import RepoStatus
from devpulse.metrics import SystemSnapshot


def _bar(pct: float, width: int = 20) -> str:
    clamped = max(0.0, min(100.0, pct))
    filled = round((clamped / 100.0) * width)
    return "█" * filled + "░" * (width - filled)


def render_hud(snapshot: SystemSnapshot, repos: list[RepoStatus]) -> str:
    load_pct = min(100.0, (snapshot.load_1m / max(1, snapshot.cpu_count)) * 100.0)
    ports = ", ".join(str(p) for p in snapshot.listening_ports[:16]) or "none"
    lines = [
        "DevPulse HUD",
        "=" * 56,
        f"LOAD  [{_bar(load_pct)}] {snapshot.load_1m:.2f} / {snapshot.cpu_count} cores",
        f"RAM   [{_bar(snapshot.memory_pct)}] {snapshot.memory_pct:.1f}% ({snapshot.memory_used_mb:.0f}/{snapshot.memory_total_mb:.0f} MB)",
        f"DISK  [{_bar(snapshot.disk_pct)}] {snapshot.disk_pct:.1f}% ({snapshot.disk_used_gb:.1f}/{snapshot.disk_total_gb:.1f} GB)",
        f"PORTS {ports}",
    ]
    if repos:
        lines.append("-" * 56)
        lines.append("REPOS")
        for r in repos:
            state = f"{r.dirty_count} dirty" if r.dirty_count else "clean"
            sync = f" +{r.ahead}/-{r.behind}" if (r.ahead or r.behind) else ""
            lines.append(f"  {r.name:<22s} {r.branch:<12s} {state}{sync}")
    return "\n".join(lines)
