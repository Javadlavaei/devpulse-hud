from devpulse.metrics import get_system_snapshot, parse_meminfo, parse_proc_net_tcp


def test_parse_meminfo():
    sample = "MemTotal:       16384000 kB\nMemFree:         2048000 kB\nMemAvailable:    8192000 kB\n"
    used, total, pct = parse_meminfo(sample)
    assert total == 16000.0
    assert used == 8000.0
    assert pct == 50.0


def test_parse_proc_net_tcp_listening_only():
    sample = (
        "  sl  local_address rem_address   st\n"
        "   0: 0100007F:1F40 00000000:0000 0A\n"
        "   1: 0100007F:0CEA 00000000:0000 0A\n"
        "   2: 0100007F:9999 0100007F:1F40 01\n"
    )
    assert parse_proc_net_tcp(sample) == [3306, 8000]


def test_get_system_snapshot_returns_valid_fields():
    snap = get_system_snapshot("/")
    assert snap.cpu_count >= 1
    assert snap.disk_total_gb > 0
    assert 0.0 <= snap.disk_pct <= 100.0
