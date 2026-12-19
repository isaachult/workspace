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
- The session-start workspace map lists open issues and PRs across the owner's repos instead of
  the journal tail (GitHub search API, 5 s timeout, silently skipped when offline).

## Consequences
- Continuity depends on writing open threads down as issues, not leaving them in conversation.
- Session start makes two GitHub API calls.
