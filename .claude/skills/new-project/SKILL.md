---
name: new-project
description: Scaffold a new project under projects/<name> with git, a starter CLAUDE.md and a projects.toml entry, then hand off GitHub setup to the owner. Use when the user asks to start, create, or set up a new project in this workspace.
---

# New project

1. Take the project name from the arguments (lowercase, kebab-case). If none was given, ask.
   Ask for a one-line purpose and the language/stack if they weren't given.
2. Refuse if `projects/<name>/` already exists or `projects.toml` already lists it.
3. Create the repo and enable the credential scan:
   `git init -b main projects/<name> && git -C projects/<name> config core.hooksPath <absolute path to ~/workspace>/.githooks`.
4. Write `projects/<name>/CLAUDE.md` from the template below, filling in what the user told you.
   Leave unknown sections as `TBD` rather than inventing. Add a `.gitignore` for the stack that
   always includes the environment-file rules:
   ```gitignore
   .env
   .env.*
   !.env.example
   !.env.sample
   !.env.template
   ```
5. Make the first commit on `main` (the guard allows a repo's first commit):
   `git -C projects/<name> add -A && git -C projects/<name> commit -m "Initial scaffold"`.
6. Add an entry to `projects.toml`:
   ```toml
   [projects.<name>]
   remote = "git@github.com:<owner>/<name>.git"
   description = "<one-line purpose>"
   ```
   This changes the workspace repo, so it goes through the usual issue → branch → PR flow,
   together with a line in today's `notes/journal/YYYY-MM-DD.md`.
7. Tell the owner to create the GitHub side by running this **in their own terminal** (never run it yourself):
   ```
   ~/workspace/.claude/bin/setup-github-project <name> <short-lived-admin-token>
   ```
   and then to add `<name>` to the everyday token's repository list.
8. Once the remote exists, follow the normal workflow: issues with `proposed`, `claude/*` branches, PRs.

## Template

```markdown
# <name>

> **Claude:** if this session's working directory is this project (or anything under
> `~/workspace/projects/` or `~/workspace/worktrees/`) rather than `~/workspace`, tell the
> user first: workspace settings and guardrail hooks are NOT loaded. Suggest restarting
> Claude from `~/workspace`.

<One sentence: what this is and who it's for.>

## Commands
- Install: TBD
- Run: TBD
- Test: TBD
- Lint/format: TBD

## Structure
TBD: key directories and what lives where.

## Conventions
TBD: style, patterns, things to avoid.

## Done means
Tests pass and lint is clean. TBD: anything project-specific.
```
