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

### 2. Fork and clone

Fork the repo on GitHub, then clone your fork to **`~/workspace`**:

```bash
git clone git@github.com:<you>/workspace.git ~/workspace
```

The hooks find the workspace from their own location, so another path works too. But `CLAUDE.md` and
the `/new-project` skill refer to `~/workspace`; edit those if you clone elsewhere.

### 3. Git identity and SSH

```bash
git config --global user.name  "<your name>"
git config --global user.email "<id>+<you>@users.noreply.github.com"   # GitHub → Settings → Emails
```

Pushing uses SSH. If you don't have a key on GitHub yet:

```bash
ssh-keygen -t ed25519 -C "<your email>"
cat ~/.ssh/id_ed25519.pub    # paste into GitHub → Settings → SSH and GPG keys
ssh -T git@github.com        # run in a normal terminal; answer "yes" to the host key prompt
```

### 4. Turn on the credential scan

Git hooks aren't cloned with a repo, so each clone has to point git at them:

```bash
cd ~/workspace
git config core.hooksPath "$PWD/.githooks"
```

Use the absolute path. `/new-project` sets the same thing in every project it creates.

### 5. Configure your fork on GitHub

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

### 6. Everyday token for Claude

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

### 7. Clear the original's project list

`projects.toml` lists the projects of whoever owns the fork. Delete the original owner's
`[projects.*]` entries and keep the header comment.

### 8. Check it works

```bash
python3 .claude/hooks/test_guard.py      # guard rules: expect "failures: 0"
python3 .githooks/test_pre_push.py       # credential scan: expect "failures: 0"
gh auth status                           # with GH_TOKEN set: logged in as you
```

Then start Claude **from the workspace root** (`cd ~/workspace && claude`). The settings and guard
hooks load only when Claude is started there.

---

## Creating projects

Ask Claude for `/new-project <name>`. It creates `projects/<name>/` with a first commit, a starter
`CLAUDE.md` and the credential scan turned on, and adds the project to `projects.toml`.

The GitHub side needs admin rights, and Claude never handles admin tokens. You run the setup script
yourself, in your own terminal:

1. Create a **short-lived** fine-grained token (expiry about one day) with **All repositories**
   access and *Read and write* for **Administration**, **Contents**, **Issues** and **Pull requests**.
2. Run:
   ```bash
   ~/workspace/.claude/bin/setup-github-project <name> <token>        # add --public for a public repo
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
          { "type": "command", "command": "python3 ~/workspace/.claude/user-hooks/workspace-project-warning.py", "timeout": 5 }
        ]
      }
    ]
  }
}
```

If you already have `SessionStart` hooks, add this entry alongside them. Every project's `CLAUDE.md`
also carries a written reminder as a fallback.

### Delete branches automatically after merge

Settings → General → Pull Requests → *Automatically delete head branches*. Otherwise Claude cleans up
merged branches by hand.

### Use a recent `gh`

Some distributions ship old versions of `gh`; 2.46, for example, has bugs in `gh pr edit` and
`gh search`. GitHub's own apt repository has current versions:
[installation instructions](https://github.com/cli/cli/blob/trunk/docs/install_linux.md).
