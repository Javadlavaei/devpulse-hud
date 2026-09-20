from __future__ import annotations

import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from devpulse.git_watch import scan_repos
from devpulse.metrics import get_system_snapshot

DASHBOARD_HTML = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DevPulse HUD</title>
<style>
  :root { color-scheme: dark; font-family: ui-sans-serif, system-ui, -apple-system, sans-serif; }
  * { box-sizing: border-box; }
  body { margin: 0; background: #090d16; color: #e2e8f0; padding: 20px; }
  .grid { max-width: 880px; margin: 0 auto; display: grid; gap: 14px; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); }
  .card { background: #111827; border: 1px solid #1f2937; border-radius: 12px; padding: 16px; }
  h1 { max-width: 880px; margin: 0 auto 14px; font-size: 18px; display: flex; justify-content: space-between; align-items: center; }
  h2 { margin: 0 0 10px; font-size: 12px; text-transform: uppercase; letter-spacing: 0.06em; color: #94a3b8; }
  .bar { height: 8px; background: #1f2937; border-radius: 999px; overflow: hidden; margin: 6px 0 12px; }
  .fill { height: 100%; background: linear-gradient(90deg, #38bdf8, #10b981); transition: width 0.3s; }
  .ports { display: flex; flex-wrap: wrap; gap: 6px; }
  .pill { font-family: ui-monospace, monospace; font-size: 12px; padding: 3px 8px; border-radius: 6px; background: #1e293b; color: #38bdf8; }
  .repo { display: flex; justify-content: space-between; font-size: 13px; padding: 5px 0; border-bottom: 1px solid #1f2937; }
  .repo:last-child { border-bottom: none; }
  .dirty { color: #fbbf24; }
  .clean { color: #34d399; }
  .timer { font-family: ui-monospace, monospace; font-size: 32px; font-weight: 700; margin: 6px 0 12px; }
  button { padding: 6px 12px; border-radius: 6px; border: 1px solid #334155; background: #1e293b; color: #f8fafc; cursor: pointer; margin-right: 6px; }
  button.primary { background: #10b981; border-color: #10b981; color: #052e16; font-weight: 600; }
  .badge { font-size: 11px; padding: 3px 8px; border-radius: 999px; background: #1f2937; color: #34d399; }
</style>
</head>
<body>
  <h1>DevPulse HUD <span id="live" class="badge">connecting</span></h1>
  <div class="grid">
    <section class="card">
      <h2>System</h2>
      <div id="loadTxt">Load: -</div>
      <div class="bar"><div id="loadBar" class="fill" style="width:0%"></div></div>
      <div id="ramTxt">RAM: -</div>
      <div class="bar"><div id="ramBar" class="fill" style="width:0%"></div></div>
      <div id="diskTxt">Disk: -</div>
      <div class="bar"><div id="diskBar" class="fill" style="width:0%"></div></div>
    </section>
    <section class="card">
      <h2>Focus Timer</h2>
      <div id="timer" class="timer">25:00</div>
      <button id="toggleTimer" class="primary">Start</button>
      <button id="resetTimer">Reset</button>
    </section>
    <section class="card">
      <h2>Listening Ports</h2>
      <div id="ports" class="ports"></div>
    </section>
    <section class="card">
      <h2>Git Repositories</h2>
      <div id="repos"></div>
    </section>
  </div>
<script>
function update(data) {
  const s = data.system;
  const loadPct = Math.min(100, (s.load_1m / Math.max(1, s.cpu_count)) * 100);
  document.getElementById("loadTxt").textContent = `Load: ${s.load_1m.toFixed(2)} / ${s.cpu_count} cores`;
  document.getElementById("loadBar").style.width = `${loadPct}%`;
  document.getElementById("ramTxt").textContent = `RAM: ${s.memory_pct.toFixed(1)}% (${s.memory_used_mb.toFixed(0)}/${s.memory_total_mb.toFixed(0)} MB)`;
  document.getElementById("ramBar").style.width = `${s.memory_pct}%`;
  document.getElementById("diskTxt").textContent = `Disk: ${s.disk_pct.toFixed(1)}% (${s.disk_used_gb.toFixed(1)}/${s.disk_total_gb.toFixed(1)} GB)`;
  document.getElementById("diskBar").style.width = `${s.disk_pct}%`;

  const portsEl = document.getElementById("ports");
  portsEl.innerHTML = "";
  for (const p of s.listening_ports) {
    const span = document.createElement("span");
    span.className = "pill";
    span.textContent = `:${p}`;
    portsEl.append(span);
  }

  const reposEl = document.getElementById("repos");
  reposEl.innerHTML = "";
  for (const r of data.repos) {
    const div = document.createElement("div");
    div.className = "repo";
    const status = r.dirty_count ? `${r.dirty_count} dirty` : "clean";
    div.innerHTML = `<span>${r.name} <small style="color:#64748b">${r.branch}</small></span><span class="${r.dirty_count ? "dirty" : "clean"}">${status}</span>`;
    reposEl.append(div);
  }
}

const es = new EventSource("/api/stream");
es.addEventListener("snapshot", (e) => {
  document.getElementById("live").textContent = "live";
  update(JSON.parse(e.data));
});
es.onerror = () => { document.getElementById("live").textContent = "reconnecting"; };

let secs = 25 * 60;
let handle = null;
const timerEl = document.getElementById("timer");
const toggleBtn = document.getElementById("toggleTimer");
function drawTimer() {
  const m = String(Math.floor(secs / 60)).padStart(2, "0");
  const s = String(secs % 60).padStart(2, "0");
  timerEl.textContent = `${m}:${s}`;
}
toggleBtn.addEventListener("click", () => {
  if (handle) { clearInterval(handle); handle = null; toggleBtn.textContent = "Start"; return; }
  toggleBtn.textContent = "Pause";
  handle = setInterval(() => { if (secs > 0) { secs -= 1; drawTimer(); } else { clearInterval(handle); handle = null; toggleBtn.textContent = "Done"; } }, 1000);
});
document.getElementById("resetTimer").addEventListener("click", () => {
  if (handle) { clearInterval(handle); handle = null; }
  secs = 25 * 60; toggleBtn.textContent = "Start"; drawTimer();
});
</script>
</body>
</html>
'''


def build_payload(repos_dir: Path | None) -> dict[str, object]:
    snap = get_system_snapshot()
    repos = scan_repos(repos_dir) if repos_dir else []
    return {
        "system": snap.to_dict(),
        "repos": [r.to_dict() for r in repos],
    }


def make_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    *,
    repos_dir: Path | None = None,
    interval: float = 2.0,
) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:
            return

        def do_GET(self) -> None:
            if self.path == "/":
                body = DASHBOARD_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/api/snapshot":
                body = json.dumps(build_payload(repos_dir)).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/api/stream":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                try:
                    while True:
                        payload = json.dumps(build_payload(repos_dir))
                        self.wfile.write(f"event: snapshot\ndata: {payload}\n\n".encode())
                        self.wfile.flush()
                        time.sleep(interval)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    return
            self.send_response(404)
            self.end_headers()

    return ThreadingHTTPServer((host, port), Handler)
