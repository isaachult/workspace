#!/usr/bin/env python3
"""Tests for the pre-push credential scan. Run: python3 .githooks/test_pre_push.py
Fake secrets are assembled at runtime so this file itself passes the scan."""
import subprocess
import sys
import tempfile
from pathlib import Path

HOOKS = Path(__file__).resolve().parent
base = Path(tempfile.mkdtemp(prefix="prepushtest-"))
remote, repo = base / "remote.git", base / "repo"


def g(*a, cwd=repo, check=True):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=check)


g("init", "-q", "--bare", "-b", "main", str(remote), cwd=base)
g("init", "-q", "-b", "main", str(repo), cwd=base)
g("config", "core.hooksPath", str(HOOKS))
g("remote", "add", "origin", str(remote))
(repo / "README.md").write_text("hello\n")
g("add", "-A"); g("commit", "-qm", "init"); g("push", "-q", "-u", "origin", "main")

GH = "gh" + "p_" + "a1B2" * 9
ANT = "sk-" + "ant-" + "api03-" + "Zx9" * 10
AWS = "AK" + "IA" + "ABCDEFGHIJ234567"
PK = "-----BEGIN " + "OPENSSH PRIVATE KEY-----"

# (name, expect_blocked, {file: content}, extra_steps)
cases = [
    ("clean change", False, {"a.txt": "just text\n"}, None),
    ("github token", True, {"cfg.py": f'TOKEN = "{GH}"\n'}, None),
    ("anthropic key", True, {"x.sh": f"export KEY={ANT}\n"}, None),
    ("aws key id", True, {"aws.ini": f"id = {AWS}\n"}, None),
    ("private key", True, {"k.txt": PK + "\nabc\n"}, None),
    ("url credentials", True, {"db.txt": "postgres://admin:S3cr3tPassw0rd@db.local/app\n"}, None),  # secret-scan:allow
    ("url placeholder", False, {"db.txt": "postgres://user:<password>@db.local/app\n"}, None),
    ("generic secret", True, {"app.yml": 'api_key: "9fK2mQ8vL1xR7tZ4pW6n"\n'}, None),  # secret-scan:allow
    ("generic low entropy", False, {"app.yml": 'password: "aaaaaaaaaaaaaaaaaaaa"\n'}, None),
    ("allow marker", False, {"t.py": f'FAKE = "{GH}"  # secret-scan:allow\n'}, None),
    (".env file", True, {".env": "DEBUG=1\n"}, None),
    (".env.example", False, {".env.example": "API_KEY=\n"}, None),
    ("pem file", True, {"cert.pem": "data\n"}, None),
    ("added then removed", True, {"s.py": f'T = "{GH}"\n'}, "remove"),
]

fail = 0
for i, (name, expect, files, extra) in enumerate(cases):
    g("switch", "-q", "main")
    g("switch", "-q", "-c", f"t{i}")
    for f, content in files.items():
        (repo / f).write_text(content)
    g("add", "-A"); g("commit", "-qm", name)
    if extra == "remove":
        for f in files:
            (repo / f).unlink()
        g("add", "-A"); g("commit", "-qm", "remove it")
    r = g("push", "-u", "origin", f"t{i}", check=False)
    blocked = r.returncode != 0
    ok = blocked == expect
    fail += not ok
    detail = next((l.strip() for l in r.stderr.splitlines() if l.startswith("  ")), "")
    print(("ok  " if ok else "FAIL"), ("BLOCK" if blocked else "push "), name, ("| " + detail) if blocked else "")

# Pushing more commits onto an already-pushed branch scans only the new ones.
g("switch", "-q", "t0")
(repo / "b.txt").write_text("more\n")
g("add", "-A"); g("commit", "-qm", "more")
r = g("push", "origin", "t0", check=False)
ok = r.returncode == 0
fail += not ok
print(("ok  " if ok else "FAIL"), "incremental clean push")

print("failures:", fail)
sys.exit(1 if fail else 0)
