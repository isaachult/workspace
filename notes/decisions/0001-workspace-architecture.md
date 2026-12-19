# 0001: Workspace architecture

Date: 2026-12-19
Status: accepted (refined by 0002)

## Context
One root directory for many projects, with Claude Code as a primary collaborator.

## Decision
- Root = conventions + config + notes; `projects/<name>/` are independent git repos.
- Layered CLAUDE.md: root holds workspace rules; each project's CLAUDE.md holds code facts and wins on conflict.
- Autonomy by zone: `scratch/` free, `projects/` edit freely but ask before push/history rewrite, root config needs approval. Enforced in `.claude/settings.json` permissions.
- Knowledge split: code facts in project repos, rationale in `notes/decisions/`, session continuity in `notes/journal/` (dropped in 0003), personal preferences in Claude auto-memory.
- SessionStart hook prints a workspace map to cut re-exploration.

## Consequences
- Root can be its own git repo tracking only config and notes.
- Cross-project changes are deliberately awkward; they need explicit sign-off.
