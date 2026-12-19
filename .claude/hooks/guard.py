#!/usr/bin/env python3
"""PreToolUse guard for Bash commands in the workspace.

Enforces the workflow rules in CLAUDE.md / notes/decisions/0002. This is a
best-effort local layer; the GitHub ruleset is the authoritative one.
Exit code 2 blocks the tool call and shows stderr to Claude.

Blocks:
  - GitHub token patterns anywhere in a command
  - running the admin setup script (owner-only)
  - git commit on main/master (except a repo's first commit)
  - git push to main/master, force pushes, --all/--mirror, deleting main
  - skipping the pre-push credential scan (--no-verify, core.hooksPath changes)
  - gh pr merge, gh pr review --approve, gh repo delete, gh api DELETE/merge
  - adding/removing/editing the `accepted` label
  - gh issue create without the `proposed` label
  - gh pr create without an issue reference (Closes/Fixes/Resolves/Refs #N)
  - issue/PR text and comments without the "Written by Claude Code" signature
"""
import json
import os
import re
import shlex
import subprocess
import sys

PROTECTED = {"main", "master"}
WORKSPACE = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or os.path.join(os.path.dirname(__file__), "..", ".."))
HOOKS_DIR = os.path.join(WORKSPACE, ".githooks")
TOKEN_RE = re.compile(r"\b(github_pat_|gh[pousr]_)[A-Za-z0-9_]{16,}")
ISSUE_REF_RE = re.compile(
    r"\b(close[sd]?|fix(e[sd])?|resolve[sd]?|refs?)\s*:?\s+"
    r"(([\w.-]+/[\w.-]+)?#\d+|https://github\.com/\S+/issues/\d+)",
    re.IGNORECASE,
)
SIGNATURE = "— Written by Claude Code"
SIGNATURE_RE = re.compile(r"written by claude code", re.IGNORECASE)
HEREDOC_RE = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n(.*?)\n\s*\2\s*(?=\n|$)", re.S)
SEPARATORS = {";", "&&", "||", "|", "&", "|&", "(", ")"}


def block(msg: str) -> None:
    print(f"Blocked by workspace guard: {msg}", file=sys.stderr)
    sys.exit(2)


def git_out(cwd: str, *args: str) -> tuple[int, str]:
    try:
        r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=3)
        return r.returncode, r.stdout.strip()
    except Exception:
        return 1, ""


def current_branch(cwd: str) -> tuple[str, bool]:
    """Return (branch, has_commits)."""
    _, branch = git_out(cwd, "symbolic-ref", "--short", "-q", "HEAD")
    rc, _ = git_out(cwd, "rev-parse", "--verify", "-q", "HEAD")
    return branch, rc == 0


def split_commands(text: str) -> list[list[str]]:
    """Tokenize a shell string into simple commands (best effort)."""
    text = HEREDOC_RE.sub("<<HEREDOC\n", text)  # heredoc bodies are data, not commands
    text = text.replace("\\\n", " ").replace("\n", " ; ")
    lex = shlex.shlex(text, posix=True, punctuation_chars=";&|()")
    lex.whitespace_split = True
    lex.commenters = ""
    cmds, cur = [], []
    for tok in lex:
        if tok in SEPARATORS:
            if cur:
                cmds.append(cur)
            cur = []
        else:
            cur.append(tok)
    if cur:
        cmds.append(cur)
    return cmds


def strip_prefix(argv: list[str]) -> list[str]:
    while argv and (re.match(r"^\w+=", argv[0]) or argv[0] in {"sudo", "command", "env", "exec", "time", "nohup"}):
        argv = argv[1:]
    return argv


def opt_values(args: list[str], *names: str) -> list[str]:
    """Values for options like --label x, --label=x, -l x."""
    vals = []
    for i, a in enumerate(args):
        for n in names:
            if a == n and i + 1 < len(args):
                vals.append(args[i + 1])
            elif a.startswith(n + "=") and n.startswith("--"):
                vals.append(a.split("=", 1)[1])
    return vals


def labels_in(values: list[str]) -> set[str]:
    return {l.strip().lower() for v in values for l in v.split(",")}


def check_git(args: list[str], cwd: str) -> None:
    i = 0
    while i < len(args) and args[i].startswith("-"):
        if args[i] == "-C" and i + 1 < len(args):
            cwd = os.path.join(cwd, os.path.expanduser(args[i + 1]))
            i += 2
        elif args[i] == "-c" and i + 1 < len(args):
            if args[i + 1].lower().startswith("core.hookspath"):
                block("overriding core.hooksPath would skip the pre-push credential scan.")
            i += 2
        elif args[i] in {"--git-dir", "--work-tree", "--namespace"} and i + 1 < len(args):
            i += 2
        else:
            i += 1
    if i >= len(args):
        return
    sub, rest = args[i], args[i + 1:]

    if sub == "commit":
        branch, has_commits = current_branch(cwd)
        if branch in PROTECTED and has_commits:
            block(f"committing on '{branch}'. Create a claude/<issue#>-<topic> branch first.")

    elif sub == "config":
        keys = [a for a in rest if not a.startswith("-")]
        if keys and keys[0].lower() == "core.hookspath":
            value = keys[1] if len(keys) > 1 else None
            if value is None and "--unset" not in rest and "--unset-all" not in rest:
                return  # reading the value is fine
            if value is None or os.path.realpath(os.path.join(cwd, os.path.expanduser(value))) != HOOKS_DIR:
                block(f"core.hooksPath may only be set to {HOOKS_DIR} (the credential scan).")

    elif sub == "push":
        if "--no-verify" in rest:
            block("--no-verify would skip the pre-push credential scan.")
        if any(a in {"-f", "--force", "--mirror", "--all"} or a.startswith("--force") for a in rest):
            block("force/all/mirror pushes are not allowed.")
        if any(a in {"-d", "--delete"} for a in rest):
            pos = [a for a in rest if not a.startswith("-")]
            if any(p.split("/")[-1] in PROTECTED for p in pos[1:]):
                block("deleting a protected branch.")
        positional = [a for a in rest if not a.startswith("-")]
        refspecs = positional[1:]
        if refspecs:
            for spec in refspecs:
                if spec.startswith("+"):
                    block("force refspecs (+) are not allowed.")
                dst = spec.split(":")[-1].removeprefix("refs/heads/")
                if dst in PROTECTED or (dst == "HEAD" and current_branch(cwd)[0] in PROTECTED):
                    block(f"pushing to '{dst}'. Push a claude/* branch and open a PR.")
        else:
            branch, _ = current_branch(cwd)
            if branch in PROTECTED:
                block(f"pushing while on '{branch}'. Push a claude/* branch and open a PR.")


def get_body(rest: list[str], full_text: str) -> str | None:
    """Text of --body/-b, --comment/-c, or --body-file/-F (None if no body given)."""
    parts = opt_values(rest, "--body", "-b", "--comment", "-c")
    for f in opt_values(rest, "--body-file", "-F"):
        if f == "-":
            parts.append(full_text)  # body comes from a heredoc/pipe in the command
        else:
            try:
                parts.append(open(os.path.expanduser(f)).read())
            except OSError:
                parts.append("")
    return " ".join(parts) if parts else None


def check_gh(args: list[str], full_text: str) -> None:
    if len(args) < 2:
        if args and args[0] == "api":
            pass
        else:
            return
    grp = args[0]
    sub = args[1] if len(args) > 1 else ""
    rest = args[2:]

    if grp == "pr" and sub == "merge":
        block("only the owner merges PRs.")
    if grp == "pr" and sub == "review" and any(a in {"--approve", "-a"} for a in rest):
        block("Claude does not approve PRs.")
    if grp == "repo" and sub in {"delete", "archive", "rename", "edit"}:
        block(f"'gh repo {sub}' is an admin action; the owner does this.")
    if grp == "label" and sub in {"delete", "edit"} and any(a.lower() == "accepted" for a in rest):
        block("the 'accepted' label is owner-only.")

    if grp in {"issue", "pr"} and sub in {"create", "edit"}:
        added = labels_in(opt_values(rest, "--label", "-l", "--add-label"))
        removed = labels_in(opt_values(rest, "--remove-label"))
        if "accepted" in added | removed:
            block("only the owner adds or removes the 'accepted' label.")
        if grp == "issue" and sub == "create" and "proposed" not in added:
            block("issues Claude creates must carry the 'proposed' label (--label proposed).")

    body = get_body(rest, full_text)
    writes_text = (
        (grp in {"issue", "pr"} and sub in {"create", "comment"})
        or (grp in {"issue", "pr"} and sub == "edit" and body is not None)
        or (grp in {"issue", "pr"} and sub == "close" and body is not None)
        or (grp == "pr" and sub == "review" and body is not None)
    )
    if writes_text and not SIGNATURE_RE.search(body or ""):
        block(f"text Claude writes on GitHub must end with the signature '{SIGNATURE}'.")

    if grp == "pr" and sub == "create":
        if not ISSUE_REF_RE.search(body or ""):
            block("every PR must reference an issue (e.g. 'Closes #12' or 'Refs #12') in its body.")

    if grp == "api":
        a = " ".join(args).lower()
        if re.search(r"(-x|--method)[ =]?(delete)", a):
            block("DELETE calls through gh api are not allowed.")
        if "/merge" in a or "/merges" in a:
            block("merging through gh api is not allowed.")
        if "accepted" in a and "label" in a:
            block("the 'accepted' label is owner-only.")
        if re.search(r"/(rulesets|branches/[^/ ]+/protection|collaborators|hooks|keys)\b", a) and re.search(r"(-x|--method)[ =]?(post|put|patch)|(-f|-F|--field|--raw-field|--input)\b", a):
            block("changing repo admin settings through gh api is the owner's job.")


def check(text: str, cwd: str, depth: int = 0) -> None:
    if TOKEN_RE.search(text):
        block("the command contains what looks like a GitHub token. Never put tokens in commands.")
    try:
        cmds = split_commands(text)
    except ValueError:
        # Unparseable (e.g. unbalanced quotes): fall back to coarse checks.
        if re.search(r"\bgh\s+pr\s+merge\b|\bgit\s+push\b.*\b(main|master)\b|--force\b", text):
            block("couldn't parse this command and it looks risky; simplify it.")
        return
    for argv in cmds:
        argv = strip_prefix(argv)
        if not argv:
            continue
        prog = os.path.basename(argv[0])
        runs_setup = prog == "setup-github-project" or (
            prog in {"bash", "sh", "zsh", "python3"} and len(argv) > 1
            and os.path.basename(argv[1]) == "setup-github-project")
        if runs_setup:
            block("setup-github-project is run only by the owner, in their own terminal.")
        if prog == "cd" and len(argv) > 1:
            cwd = os.path.join(cwd, os.path.expanduser(argv[1]))
        elif prog == "git":
            check_git(argv[1:], cwd)
        elif prog == "gh":
            check_gh(argv[1:], text)
        elif prog in {"bash", "sh", "zsh"} and "-c" in argv and depth < 3:
            idx = argv.index("-c")
            if idx + 1 < len(argv):
                check(argv[idx + 1], cwd, depth + 1)


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    if data.get("tool_name") != "Bash":
        return
    command = (data.get("tool_input") or {}).get("command") or ""
    cwd = data.get("cwd") or os.getcwd()
    check(command, cwd)


if __name__ == "__main__":
    main()
