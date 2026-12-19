# Workspace

A multi-project workspace set up for working with [Claude Code](https://claude.com/claude-code).
The repo holds the conventions and tooling. Projects live in their own repos under `projects/`.

- **`CLAUDE.md`**: how Claude works here. Everything is tracked by issues, Claude works on
  `claude/<issue#>-<topic>` branches and opens PRs, and you review and squash-merge.
- **`.claude/`**: shared settings, a guard hook that enforces the rules, the `/new-project` skill,
  and the owner-only `setup-github-project` script.
- **`.githooks/pre-push`**: refuses pushes that contain credentials.
- **`notes/decisions/`**: why things are the way they are.

**This repo is meant to be forked, not shared.** Each person has their own fork, their own projects
and their own tokens. Projects are gitignored, so a fork contains none of the original owner's
projects. Several pieces live outside the repo (git config, tokens, GitHub settings) and don't come
with a fork. The steps below set them up.

---

## Required setup

### 1. Prerequisites

- `git`
- Python **3.10 or newer** (the hooks use only the standard library)
- [`gh`](https://cli.github.com/), the GitHub CLI
- Claude Code
- A way to push to GitHub (an SSH key or HTTPS credentials)

### 2. Fork and clone

Fork the repo and clone it wherever you like. Below, `<workspace>` means the root of your clone.

### 3. Turn on the credential scan

Git hooks aren't cloned with a repo, so each clone has to point git at them. From `<workspace>`:

```bash
git config core.hooksPath "$PWD/.githooks"
```

Use the absolute path. `/new-project` sets the same thing in every project it creates.

### 4. Configure your fork on GitHub

GitHub doesn't copy these settings to a fork.

- **Turn on Issues.** Forks have Issues off by default, and the workflow needs them:
  Settings → General → Features → Issues.
- **Squash-only merges:** Settings → General → Pull Requests. Allow only *squash merging*.
- **Labels:**
  ```bash
  gh label create proposed -c FBCA04 -d "Raised by Claude; not yet accepted by the owner"
  gh label create accepted -c 0E8A16 -d "Accepted by the owner (only the owner applies this)"
  ```
- **Protect `main`:** Settings → Rules → Rulesets → New branch ruleset:
  - Target: default branch. Enforcement: Active.
  - Turn on *Restrict deletions*, *Block force pushes* and *Require a pull request before merging*.
  - Set **required approvals to 0**. Claude's PRs are opened with your token, so they show you as the
    author, and GitHub doesn't let authors approve their own PRs.
  - Leave the bypass list empty.

### 5. Everyday token for Claude

Create a **fine-grained personal access token**: GitHub → Settings → Developer settings →
Personal access tokens → Fine-grained tokens.

- Repository access: **Only select repositories**. Pick your fork, and add each project repo later.
- Permissions: **Contents**, **Issues** and **Pull requests** set to *Read and write*. Metadata (read)
  is added automatically. Leave **Administration** off.
- Set an expiry.

Put it in `.claude/settings.local.json`. That file is gitignored. Type the token into the file
yourself rather than pasting it into a chat with Claude:

```json
{ "env": { "GH_TOKEN": "github_pat_..." } }
```

```bash
chmod 600 .claude/settings.local.json
```

### 6. Check it works

```bash
python3 .claude/hooks/test_guard.py      # guard rules: expect "failures: 0"
python3 .githooks/test_pre_push.py       # credential scan: expect "failures: 0"
gh auth status                           # with GH_TOKEN set: logged in as you
```

Then start Claude **from `<workspace>`**. The settings and guard
hooks load only when Claude is started there.

---

## Creating projects

Ask Claude for `/new-project <name>`. It creates `projects/<name>/` with a first commit, a starter
`CLAUDE.md` and the credential scan turned on, and adds the project to your local `projects.toml`
(gitignored; created from `projects.toml.example` if missing).

The GitHub side needs admin rights, and Claude never handles admin tokens. You run the setup script
yourself, in your own terminal:

1. Create a **short-lived** fine-grained token (expiry about one day) with **All repositories**
   access and *Read and write* for **Administration**, **Contents**, **Issues** and **Pull requests**.
2. Run:
   ```bash
   <workspace>/.claude/bin/setup-github-project <name> <token>        # add --public for a public repo
   ```
   It does the following:
   - creates the repo
   - sets squash-only merges and branch deletion on merge
   - adds the labels
   - pushes `main`
   - protects `main` with a ruleset
   - **revokes the token** when it exits, whether it succeeded or failed, and confirms the revocation
3. Add the new repo to your **everyday** token's repository list. GitHub only allows that in the web
   settings.

### Bringing in a repo you already have

1. Clone it into `projects/<name>`, turn on the credential scan
   (`git -C projects/<name> config core.hooksPath <workspace>/.githooks`), and add it to `projects.toml`.
   Claude can do this step.
2. Configure the GitHub side with the same kind of short-lived token:
   ```bash
   <workspace>/.claude/bin/setup-github-project <name> <token> --existing
   ```
   This does the same configuration as for a new repo, without creating or pushing anything. It's
   safe to re-run: an existing `protect-main` ruleset is left as it is.
3. Add the repo to your everyday token's repository list.

---

## Optional

### Warning when Claude is started inside a project

If Claude is started inside `projects/` or `worktrees/`, the workspace settings and guard don't load.
This user-level hook makes Claude warn you about it. Add it to `SessionStart` in your **global**
`~/.claude/settings.json`:

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "^(startup|resume|clear|compact)$",
        "hooks": [
          { "type": "command", "command": "python3 <workspace>/.claude/user-hooks/workspace-project-warning.py", "timeout": 5 }
        ]
      }
    ]
  }
}
```

Replace `<workspace>` with the absolute path of your clone. If you already have `SessionStart`
hooks, add this entry alongside them. Every project's `CLAUDE.md`
also carries a written reminder as a fallback.

### Delete branches automatically after merge

Settings → General → Pull Requests → *Automatically delete head branches*. Otherwise Claude cleans up
merged branches by hand.

### Use a recent `gh`

Some distributions ship old versions of `gh`; 2.46, for example, has bugs in `gh pr edit` and
`gh search`. GitHub's own apt repository has current versions:
[installation instructions](https://github.com/cli/cli/blob/trunk/docs/install_linux.md).
