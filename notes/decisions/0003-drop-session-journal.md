# 0003: Drop the session journal

Date: 2026-12-19
Status: proposed (issue #4)

## Context
0001 introduced `notes/journal/` for session continuity. Since 0002, every change is tracked by
an issue and a PR, so the journal repeats what PRs/commits (what changed), issues (open threads)
and decision records (why) already hold. It also adds a file to every PR and causes conflicts
between parallel branches.

## Decision
- Remove `notes/journal/`. GitHub is the record: anything still open becomes an issue.
- The session-start workspace map drops the journal tail and stays local only (fast, offline).
  Claude checks open issues/PRs with `gh` on demand: when resuming work and before creating an
  issue. Showing open GitHub items in the map was tried and dropped: it added network calls and
  context at every session start, clear and compaction for little gain.

## Consequences
- Continuity depends on writing open threads down as issues, not leaving them in conversation.
- Claude has to remember to check GitHub when resuming; `CLAUDE.md` says when.
