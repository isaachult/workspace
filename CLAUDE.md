# Workspace

This directory is a multi-project workspace. The root holds shared conventions,
Claude config, and notes; real work lives in `projects/`.

## Layout

| Path | What it is | How Claude should treat it |
|---|---|---|
| `projects/<name>/` | One project per folder, each its own git repo with its own `CLAUDE.md` | Normal work. Follow that project's `CLAUDE.md` over this one when they conflict. |
| `scratch/` | Throwaway experiments, spikes, one-off scripts | Free zone: create, run, delete without asking. Never treat as source of truth. Gitignored. |
| `notes/decisions/` | Decision records (`NNNN-short-title.md`) | Write one when a choice is non-obvious or hard to reverse. Read before re-litigating a past choice. |
| `notes/journal/` | Dated session logs (`YYYY-MM-DD.md`) | Append a short entry at the end of substantial sessions: what changed, what's open. |
| `.claude/` | Shared settings, hooks, skills | Change only when asked. Personal overrides go in `.claude/settings.local.json`. |

## How we work together

1. **Orient first.** The SessionStart hook prints a workspace map (projects, branches,
   dirty state, latest journal entry). Use it instead of re-exploring. When a task
   names a project, `cd` into it and read its `CLAUDE.md` before acting.
2. **Scope to one project per task.** Don't edit across projects in one change unless
   asked. If a change in one project needs a change in another, say so and stop.
3. **Autonomy by zone.**
   - `scratch/`: act freely.
   - `projects/`: edit, build, and test freely; commit only when asked; never push,
     force-push, rewrite history, or delete branches without explicit approval.
   - Root config (`CLAUDE.md`, `.claude/`): propose the diff, wait for a yes.
4. **Where knowledge goes.**
   - Facts about the code → the project's `CLAUDE.md` or its docs (in the repo).
   - Why a choice was made → `notes/decisions/`.
   - What happened this session / open threads → `notes/journal/`.
   - Preferences about how I like to work → Claude's auto-memory, not these files.
5. **Verify, then report.** Run the project's tests/linters before calling something
   done. If something was skipped or failed, say so plainly.

## New projects

Use the `new-project` skill (`/new-project <name>`). It creates `projects/<name>/`,
runs `git init`, and writes a starter `CLAUDE.md` from the template in the skill.

## Environment

- WSL2 (Linux). Available: `git`, `python3`. Not installed: `gh`, `jq`, `node`.
  Prefer Python over `jq` for JSON in scripts and hooks.
