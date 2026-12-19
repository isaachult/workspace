# 0002: GitHub workflow and Claude guardrails

Date: 2026-12-19
Status: accepted (issue #1, PR #2)

## Context
The workspace and its projects are on GitHub, and Claude works through `gh` with the owner's
token. We want Claude to move fast without asking, while the owner keeps control of what lands
on `main` and can see which work they have accepted.

## Decisions

**Flow.** Issue → `claude/<issue#>-<topic>` branch → PR → owner squash-merges. Claude never
merges, approves or closes PRs. No approval needed to push `claude/*` branches or open issues/PRs.
Squash-only merges on every repo.

**Issues and labels.** All work is tracked by issues. Every PR references at least one
(`Closes #N` / `Refs #N`) and lists each linked issue's status. Two labels: `proposed` (Claude
puts it on every issue it creates) and `accepted` (owner only). Claude may work on any issue
at any time; labels inform review, not gating. Rejection = close as "not planned". An origin
label (e.g. `claude-found`) was considered and dropped: the owner cares about acceptance
status, not who raised it.

**Commits.** No `Co-Authored-By` trailers or other Claude attribution (`includeCoAuthoredBy: false`).

**Writing on GitHub.** Everything Claude writes on GitHub ends with `— Written by Claude Code`,
because it all shows the owner as author. No "at the owner's request" notes. The guard checks
`gh issue|pr create/comment/edit/close/review` bodies; raw `gh api` writes are not checked.

**Credential scan.** `.githooks/pre-push`, enabled with `core.hooksPath` (absolute path to the
workspace `.githooks`) in the workspace repo and every project. It scans every pushed commit,
not only the net diff, so a secret added and later removed is still caught. It looks for known
token formats, private keys, credentials in URLs, high-entropy secret assignments and sensitive
filenames. The `secret-scan:allow` marker handles false positives on a line. It is a git hook
rather than a Claude hook so it covers the owner's pushes and the setup script's first push
too. The guard blocks `--no-verify` and `core.hooksPath` changes. Tests: `test_pre_push.py`.
gitleaks was considered; a stdlib script avoids a dependency and is enough for now.

**Enforcement, strongest first.**
1. GitHub ruleset on `main`: PR required (0 approvals, since an author can't approve their own
   PR and Claude's PRs show the owner as author), no force push, no deletion.
2. Everyday token: fine-grained, selected repos, Contents/Issues/PRs read/write, no Administration.
3. `.claude/hooks/guard.py` (PreToolUse on Bash): parses the command rather than matching
   prefixes. Blocks commit/push on or to `main`, force pushes, merges/approvals, `gh repo` admin
   actions, touching `accepted`, issues without `proposed`, PRs without an issue reference, token
   patterns in commands, and running the admin script. Tested by `test_guard.py`.
4. `settings.json` permissions: convenience (fewer prompts). Note that `ask` rules override
   `allow`, so there is deliberately no blanket `git push*` ask rule.

**Projects.** Each project is its own repo under `projects/`, gitignored by the workspace and
listed in `projects.toml`. No submodules. (Since PR #7, `projects.toml` is gitignored and local
to each clone, with `projects.toml.example` tracked as the format. The workspace is meant to be
forked, so a tracked list would carry the original owner's projects into every fork.)

**Parallel work.** Worktrees at `worktrees/<project>/<issue#>-<topic>`: one issue, one branch,
one worktree, one session. Sessions start from the workspace root so guardrails load. The
workspace repo itself uses plain branches.

**Admin token.** Claude never asks for, handles or uses one. `.claude/bin/setup-github-project
<name> <token>` is run by the owner with a short-lived fine-grained token. It creates the repo,
sets squash-only, adds the labels, pushes `main` and adds the ruleset, then revokes the token on
exit through `POST /credentials/revoke` (unauthenticated, accepts `github_pat_`, asynchronous)
and polls until the token returns 401. If that isn't confirmed, it prints the manual revoke link.
Passing the token as an argument puts it in the transcript, which is acceptable because it is
revoked right after use.

**Started in the wrong directory.** A user-level SessionStart hook
(`~/.claude/hooks/workspace-project-warning.py`) warns when Claude starts under `projects/` or
`worktrees/`. The project `CLAUDE.md` template repeats the warning as a fallback.

## Consequences
- Every change, even a one-line config fix, goes through an issue and a PR.
- The guard is best-effort (it can't see inside `$(...)` or scripts); GitHub is the backstop.
- New repos need one manual step: adding them to the everyday token's repository list.
