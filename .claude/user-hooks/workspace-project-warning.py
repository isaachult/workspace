#!/usr/bin/env python3
"""User-level SessionStart hook: warn when Claude is started inside a
workspace project instead of the workspace root, because the workspace's
settings, hooks and guardrails only load from the root."""
import json
import os
import sys
from pathlib import Path

# The workspace root is two levels above this file (.claude/user-hooks/).
WORKSPACE = Path(__file__).resolve().parents[2]

try:
    cwd = Path(json.load(sys.stdin).get("cwd") or os.getcwd()).resolve()
except Exception:
    cwd = Path(os.getcwd()).resolve()

for sub in ("projects", "worktrees"):
    base = WORKSPACE / sub
    if cwd != base and base in cwd.parents:
        print(
            "WARNING: this session was started inside "
            f"{cwd.relative_to(WORKSPACE)}, not the workspace root. "
            "Workspace settings, permissions and guardrail hooks are NOT loaded. "
            f"Tell the user this first, and suggest restarting Claude from the workspace root ({WORKSPACE})."
        )
        break
