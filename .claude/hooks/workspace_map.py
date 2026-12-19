#!/usr/bin/env python3
"""SessionStart hook: print a compact workspace map so Claude can orient
without re-exploring. Stdout is added to Claude's context."""
import json
import os
import re
import subprocess
from pathlib import Path

root = Path(os.environ.get("CLAUDE_PROJECT_DIR", Path(__file__).resolve().parents[2]))


def git(repo: Path, *args: str) -> str:
    try:
        r = subprocess.run(["git", "-C", str(repo), *args],
                           capture_output=True, text=True, timeout=3)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


lines = ["## Workspace map", ""]

projects = sorted(p for p in (root / "projects").glob("*") if p.is_dir())
if projects:
    lines.append("Projects:")
    for p in projects:
        if (p / ".git").exists():
            branch = git(p, "rev-parse", "--abbrev-ref", "HEAD") or "?"
            dirty = len(git(p, "status", "--porcelain").splitlines())
            state = f"{dirty} uncommitted" if dirty else "clean"
            info = f"git:{branch}, {state}"
        else:
            info = "no git"
        has_md = "" if (p / "CLAUDE.md").exists() else ", no CLAUDE.md"
        lines.append(f"- {p.name} ({info}{has_md})")
else:
    lines.append("Projects: none yet (use /new-project <name>).")

wt_root = root / "worktrees"
worktrees = sorted(w for w in wt_root.glob("*/*") if w.is_dir()) if wt_root.exists() else []
if worktrees:
    lines += ["", "Open worktrees (remove after merge):"]
    for w in worktrees:
        branch = git(w, "rev-parse", "--abbrev-ref", "HEAD") or "?"
        lines.append(f"- {w.relative_to(root)} ({branch})")

ws_branch = git(root, "rev-parse", "--abbrev-ref", "HEAD")
if ws_branch:
    lines += ["", f"Workspace repo branch: {ws_branch}"]

def open_items(owner: str) -> list[str]:
    """Open issues and PRs across the owner's repos (two search calls, in parallel)."""
    from concurrent.futures import ThreadPoolExecutor

    def search(kind: str) -> list[dict]:
        try:
            r = subprocess.run(
                ["gh", "api", "-X", "GET", "search/issues", "-f", f"q=user:{owner} state:open is:{kind}",
                 "-f", "per_page=30", "-q", ".items"],
                capture_output=True, text=True, timeout=5)
            return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else []
        except Exception:
            return []

    with ThreadPoolExecutor(2) as ex:
        issues, prs = ex.map(search, ["issue", "pr"])
    out = []
    for label, items in (("PR", prs), ("issue", issues)):
        for it in items:
            repo = it.get("repository_url", "").rsplit("/", 1)[-1]
            labels = ",".join(l["name"] for l in it.get("labels", []))
            out.append(f"- {label} {repo}#{it['number']} {it['title']}" + (f" [{labels}]" if labels else ""))
    return out


remote = git(root, "remote", "get-url", "origin")
m = re.search(r"github\.com[:/]([^/]+)/", remote)
if m:
    items = open_items(m.group(1))
    lines += ["", "Open on GitHub:" if items else "Open on GitHub: nothing (or offline)."]
    lines += items

decisions = sorted((root / "notes" / "decisions").glob("*.md"))
if decisions:
    lines += ["", f"Decision records: {len(decisions)} (latest: {decisions[-1].name})"]

print("\n".join(lines))
