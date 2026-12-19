---
name: new-project
description: Scaffold a new project under projects/<name> with git init and a starter CLAUDE.md. Use when the user asks to start, create, or set up a new project in this workspace.
---

# New project

1. Take the project name from the arguments (kebab-case it). If none was given, ask.
2. Refuse if `projects/<name>/` already exists; tell the user.
3. Create `projects/<name>/`, run `git init` inside it.
4. Write `projects/<name>/CLAUDE.md` from the template below, filling in what the
   user told you. Leave unknown sections as `TBD` rather than inventing.
5. Ask what language/stack it uses if not stated, and add a matching `.gitignore`.
6. Add a line to today's `notes/journal/YYYY-MM-DD.md`: "Created project <name>: <purpose>".

## Template

```markdown
# <name>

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
