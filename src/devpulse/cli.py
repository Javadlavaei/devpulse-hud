from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from devpulse import __version__
from devpulse.git_watch import scan_repos
from devpulse.metrics import get_system_snapshot
from devpulse.tui import render_hud
from devpulse.web import make_server


def _cmd_once(args: argparse.Namespace) -> int:
    snap = get_system_snapshot()
    repos = scan_repos(args.repos) if args.repos else []
    if args.json:
        print(json.dumps({"system": snap.to_dict(), "repos": [r.to_dict() for r in repos]}, indent=2))
    else:
        print(render_hud(snap, repos))
    return 0


def _cmd_tui(args: argparse.Namespace) -> int:
    try:
        while True:
            snap = get_system_snapshot()
            repos = scan_repos(args.repos) if args.repos else []
            print("\033[2J\033[H" + render_hud(snap, repos), flush=True)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        return 0


def _cmd_web(args: argparse.Namespace) -> int:
    repos_dir = Path(args.repos).expanduser() if args.repos else None
    server = make_server(args.host, args.port, repos_dir=repos_dir, interval=args.interval)
    print(f"DevPulse HUD listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="devpulse", description="Live developer HUD widget.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    once = sub.add_parser("once", help="print a single HUD snapshot")
    once.add_argument("--repos", help="directory of git repositories to scan")
    once.add_argument("--json", action="store_true")
    once.set_defaults(func=_cmd_once)

    tui = sub.add_parser("tui", help="run live terminal HUD")
    tui.add_argument("--repos", help="directory of git repositories to scan")
    tui.add_argument("--interval", type=float, default=2.0)
    tui.set_defaults(func=_cmd_tui)

    web = sub.add_parser("web", help="serve live SSE web HUD widget")
    web.add_argument("--host", default="127.0.0.1")
    web.add_argument("--port", type=int, default=8765)
    web.add_argument("--repos", help="directory of git repositories to scan")
    web.add_argument("--interval", type=float, default=2.0)
    web.set_defaults(func=_cmd_web)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
