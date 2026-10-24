import json
import subprocess
import threading
import urllib.request
from pathlib import Path

from devpulse.cli import main
from devpulse.git_watch import scan_repos
from devpulse.metrics import SystemSnapshot
from devpulse.tui import render_hud
from devpulse.web import make_server


def test_scan_repos_detects_branch_and_dirty_files(tmp_path: Path):
    repo = tmp_path / "demo"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=repo, check=True)
    (repo / "a.txt").write_text("hi", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
    (repo / "b.txt").write_text("dirty", encoding="utf-8")

    results = scan_repos(tmp_path)
    assert len(results) == 1
    assert results[0].name == "demo"
    assert results[0].branch == "main"
    assert results[0].dirty_count == 1

    snap = SystemSnapshot(
        timestamp=0.0, load_1m=1.0, cpu_count=4,
        memory_used_mb=1024, memory_total_mb=4096, memory_pct=25.0,
        disk_used_gb=10, disk_total_gb=100, disk_pct=10.0,
        listening_ports=(8000, 5432),
    )
    rendered = render_hud(snap, results)
    assert "DevPulse HUD" in rendered
    assert "8000" in rendered
    assert "1 dirty" in rendered


def test_web_hud_serves_html_and_snapshot(tmp_path: Path):
    server = make_server("127.0.0.1", 0, repos_dir=tmp_path)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as resp:
            assert resp.status == 200
            assert "DevPulse HUD" in resp.read().decode("utf-8")
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/snapshot") as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "system" in data and "repos" in data
    finally:
        server.shutdown()
        server.server_close()


def test_cli_once_json(capsys):
    assert main(["once", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert "system" in payload
