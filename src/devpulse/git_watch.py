from __future__ import annotations

import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class RepoStatus:
    name: str
    path: str
    branch: str
    dirty_count: int
    ahead: int
    behind: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def inspect_repo(repo_path: str | Path) -> RepoStatus | None:
    path = Path(repo_path)
    if not (path / ".git").exists():
        return None
    try:
        out = subprocess.check_output(
            ["git", "-C", str(path), "status", "--porcelain=v2", "--branch"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=3,
        )
    except (OSError, subprocess.SubprocessError):
        return None

    branch = "detached"
    ahead = 0
    behind = 0
    dirty = 0
    for line in out.splitlines():
        if line.startswith("# branch.head "):
            branch = line.split(" ", 2)[2].strip()
        elif line.startswith("# branch.ab "):
            parts = line.split()
            for token in parts[2:]:
                if token.startswith("+"):
                    ahead = int(token[1:])
                elif token.startswith("-"):
                    behind = int(token[1:])
        elif not line.startswith("#"):
            dirty += 1

    return RepoStatus(
        name=path.name,
        path=str(path),
        branch=branch,
        dirty_count=dirty,
        ahead=ahead,
        behind=behind,
    )


def scan_repos(base_dir: str | Path, *, limit: int = 20) -> list[RepoStatus]:
    root = Path(base_dir).expanduser()
    if not root.is_dir():
        return []
    found: list[RepoStatus] = []
    direct = inspect_repo(root)
    if direct:
        found.append(direct)
    for child in sorted(root.iterdir()):
        if not child.is_dir() or child.name.startswith("."):
            continue
        status = inspect_repo(child)
        if status:
            found.append(status)
        if len(found) >= limit:
            break
    return found
