# Workspace

This directory is a multi-project workspace. The root holds shared conventions,
Claude config and notes; real work lives in `projects/`. Always start Claude from
this directory (the workspace root): settings and guardrail hooks only load from here.

## Layout

| Path | What it is | How Claude treats it |
|---|---|---|
| `projects/<name>/` | One project per folder, each its own git repo with its own `CLAUDE.md`. Gitignored here. | Normal work. The project's `CLAUDE.md` wins over this one on conflicts. |
| `projects.toml` | Local list of projects and their remotes. Gitignored; `projects.toml.example` shows the format. | Add an entry for every new project (no PR needed). |
| `worktrees/<project>/<branch>/` | Git worktrees for parallel work. Gitignored. | One per issue; remove after merge. |
| `scratch/` | Throwaway experiments. Gitignored. | Act freely. Never the source of truth. |
| `notes/decisions/` | Decision records (`NNNN-short-title.md`) | Write one when a choice is non-obvious or hard to reverse. Read before re-arguing a past choice. |
| `.githooks/` | Git hooks shared by the workspace and every project (`pre-push` credential scan) | Enabled with `core.hooksPath`; never bypass. |
| `.claude/` | Shared settings, hooks, skills, owner scripts | Change only through an issue and PR. Personal overrides: `.claude/settings.local.json` (gitignored). |

## Workflow: issues → branches → PRs

All work is tracked by issues. The same flow applies to the workspace repo and to every project repo.

At session start, the workspace map (SessionStart hook) lists projects, open worktrees and the
workspace branch. It is local only. When resuming work, or before creating an issue, check
`gh issue list` / `gh pr list` in the relevant repo for what's already open, so you pick up
where we left off and don't file duplicates.

1. **Issue first.** Every change belongs to at least one GitHub issue. If none exists, create one.
2. **Branch** `claude/<issue#>-<short-topic>` from an up-to-date `main`. Never commit on `main`.
3. **Commit** in small logical steps. Run the project's tests and linters before calling it done.
   **No `Co-Authored-By` trailers** (or other Claude attribution) in commit messages.
4. **Push the branch and open a PR.** No need to ask first. The PR body must contain:
   - `Closes #N` (or `Refs #N` for partial work) for each issue it handles;
   - a **Linked issues** list giving each issue's current status label, e.g. `#12 accepted`, `#15 proposed`;
   - what changed, why, how it was checked, and open questions.
   - the signature (see below).
5. **The owner reviews and squash-merges.** Claude never merges, approves or closes PRs.
6. **After merge:** update `main`, delete the local branch, remove the worktree if there was one.

### Writing on GitHub

- End everything Claude writes on GitHub (issue bodies, PR descriptions, comments, reviews)
  with the line `— Written by Claude Code`. The guard blocks `gh` commands that post text without it.
- Don't add notes like "at the owner's request"; the signature is the attribution.
- Commits carry no signature or trailer.

### Labels

| Label | Meaning | Who applies it |
|---|---|---|
| `proposed` | Raised by Claude, not yet accepted by the owner | Claude, on **every** issue it creates |
| `accepted` | The owner has accepted the work | **Only the owner.** Claude never adds or removes it. |

- Claude may work on **any** issue at **any** time, `proposed` or `accepted`. The labels inform
  the owner's review; they don't hold work back.
- The owner rejects an issue by closing it as "not planned".
- Everything Claude creates on GitHub shows the owner as author (it uses the owner's token),
  so labels and the PR's "Linked issues" list are the only record of status.

### Parallel work

- One issue = one branch = one worktree = one Claude session.
- Project worktrees live at `worktrees/<project>/<issue#>-<topic>`:
  `git -C projects/<p> worktree add ../../worktrees/<p>/<issue#>-<topic> -b claude/<issue#>-<topic>`.
- Start every session from the workspace root and `cd` into the worktree. A session started
  inside a worktree or project doesn't load the workspace guardrails.
- The workspace repo itself doesn't use worktrees (a nested copy would load two `CLAUDE.md`s); use branches.

## Autonomy

- `scratch/`: act freely.
- Projects and worktrees: edit, build, test, commit on `claude/*` branches, push them, and open
  issues and PRs without asking.
- Ask before: history rewrites (`rebase`, `reset --hard`), `git clean`, deleting branches other
  than your own merged ones, and anything touching another project in the same task.
- Never: push to or commit on `main`, force push, merge or approve PRs, touch the `accepted`
  label, or change repo settings. `.claude/hooks/guard.py` enforces this, and the GitHub ruleset
  enforces it on the server.

## Credential scan before every push

- `.githooks/pre-push` scans every commit being pushed for credentials: known token formats,
  private keys, credentials in URLs, high-entropy `password`/`api_key` assignments, and sensitive
  files (`.env`, `*.pem`, `id_rsa`, ...). If it finds any, the push is refused.
- Enabled per repo: `git config core.hooksPath <workspace root>/.githooks` (absolute path).
  The workspace repo and every project created by `/new-project` have it.
- False positive: add `secret-scan:allow` to that line. A real secret: remove it from history
  and tell the owner so it can be rotated. Never work around the scan; the guard blocks
  `--no-verify` and `core.hooksPath` changes.
- Tests: `python3 .githooks/test_pre_push.py`.

## Tokens

- **Everyday token:** a fine-grained PAT in `.claude/settings.local.json` as `GH_TOKEN`, scoped to
  selected repos with Contents, Issues and Pull requests set to read/write. No Administration.
- **Admin token:** Claude **never** asks for, handles or uses one. New GitHub repos are created
  only when the owner runs `.claude/bin/setup-github-project <name> <short-lived-token>` in their
  own terminal. The script creates and configures the repo, then revokes the token on exit.
- Never put a token in a command, file or message. The guard blocks commands containing token patterns.

## New projects

Use the `new-project` skill (`/new-project <name>`). It creates `projects/<name>/` with a first
commit and a starter `CLAUDE.md`, and adds the project to `projects.toml`. Then it tells the owner
to run `setup-github-project` to create the GitHub side.

For a repo that already exists: clone it into `projects/<name>`, set `core.hooksPath`, add it to
`projects.toml`, and ask the owner to run `setup-github-project <name> <token> --existing`, which
configures the repo without creating or pushing anything.

## Where knowledge goes

- Facts about code → the project's `CLAUDE.md` or docs (in that repo).
- Why a choice was made → `notes/decisions/`.
- What changed → PRs and commits. Open threads → issues (nothing stays only in a conversation).
- How the owner likes to work → Claude's auto-memory.

## Environment

- WSL2 (Linux). Available: `git`, `python3`, `gh`. Not installed: `jq`, `node`; use Python for JSON.
- Guard tests: `python3 .claude/hooks/test_guard.py`. Run them after changing `guard.py`.
- Scan tests: `python3 .githooks/test_pre_push.py`. Run them after changing `pre-push`.
