#!/usr/bin/env python3
"""Tests for guard.py. Run: python3 .claude/hooks/test_guard.py"""
import json, subprocess, sys, tempfile
from pathlib import Path
G=str(Path(__file__).with_name("guard.py"))
HOOKS=str(Path(__file__).resolve().parents[2]/".githooks")
B=tempfile.mkdtemp(prefix="guardtest-")
def sh(*a): subprocess.run(a, cwd=B, check=True, capture_output=True)
sh("git","init","-q","-b","main","onmain"); sh("git","-C","onmain","commit","-q","--allow-empty","-m","init")
sh("git","init","-q","-b","main","onbranch"); sh("git","-C","onbranch","commit","-q","--allow-empty","-m","init")
sh("git","-C","onbranch","switch","-q","-c","claude/1-x")
sh("git","init","-q","-b","main","fresh")
TOK="github"+"_pat_"+"A"*30
cases=[
 # (expect_block, cwd, command)
 (True,"onmain","git commit -m x"),
 (False,"onbranch","git commit -m x"),
 (False,"fresh","git commit -m 'initial'"),
 (True,"onbranch","cd ../onmain && git commit -am x"),
 (True,"onbranch","git -C ../onmain commit -m x"),
 (True,"onmain","git push"),
 (True,"onmain","git push origin"),
 (False,"onbranch","git push -u origin claude/1-x"),
 (True,"onbranch","git push origin main"),
 (True,"onbranch","git push origin HEAD:main"),
 (True,"onbranch","git push origin +claude/1-x"),
 (True,"onbranch","git push --force-with-lease"),
 (True,"onbranch","git push -f origin claude/1-x"),
 (True,"onbranch","git push origin --delete main"),
 (False,"onbranch","git push origin --delete claude/old"),
 (True,"onbranch","gh pr merge 3 --squash"),
 (True,"onbranch","gh pr review 3 --approve"),
 (False,"onbranch","gh pr review 3 --comment -b 'hi\n\n— Written by Claude Code'"),
 (True,"onbranch","gh pr review 3 --comment -b hi"),
 (True,"onbranch","gh repo delete x --yes"),
 (True,"onbranch","gh issue edit 4 --add-label accepted"),
 (True,"onbranch","gh issue edit 4 --remove-label Accepted"),
 (False,"onbranch","gh issue edit 4 --add-label bug"),
 (True,"onbranch","gh issue create -t x -b y"),
 (True,"onbranch","gh issue create -t x -b y -l proposed,accepted"),
 (False,"onbranch","gh issue create -t x -b 'y\n\n— Written by Claude Code' -l proposed"),
 (True,"onbranch","gh issue create -t x -b y -l proposed"),
 (True,"onbranch","gh issue comment 1 -b 'unsigned'"),
 (False,"onbranch","gh issue comment 1 -b 'ok\n\n— Written by Claude Code'"),
 (True,"onbranch","gh issue close 3 -r 'not planned' -c 'dup'"),
 (False,"onbranch","gh issue close 3 -r 'not planned'"),
 (False,"onbranch","gh issue edit 3 --add-label bug"),
 (False,"onbranch","gh issue create -t x --label=bug,proposed -b 'y\n\n— Written by Claude Code'"),
 (True,"onbranch","gh label delete accepted"),
 (True,"onbranch","gh pr create -t x -b 'did stuff'"),
 (False,"onbranch","gh pr create -t x -b 'Closes #1\n\n— Written by Claude Code'"),
 (True,"onbranch","gh pr create -t x -b 'Closes #1'"),
 (False,"onbranch","gh pr create -t x -F - <<'EOF2'\nSummary\n\nCloses #12\n\n— Written by Claude Code\nEOF2"),
 (True,"onbranch","gh pr create --fill"),
 (True,"onbranch","gh api -X DELETE repos/a/b/git/refs/heads/x"),
 (True,"onbranch","gh api repos/a/b/pulls/3/merge -X PUT"),
 (True,"onbranch","gh api repos/a/b/rulesets -X POST --input r.json"),
 (False,"onbranch","gh api repos/a/b/rulesets"),
 (True,"onbranch","echo "+TOK),
 (True,"onbranch","GH_TOKEN="+TOK+" gh repo view"),
 (True,"onbranch","bash -c 'git push origin main'"),
 (True,"onbranch","/home/ishu/workspace/.claude/bin/setup-github-project foo"),
 (True,"onbranch","bash .claude/bin/setup-github-project foo"),
 (False,"onbranch","chmod +x .claude/bin/setup-github-project && git add .claude/bin/setup-github-project"),
 (False,"onbranch","git commit -F - <<'EOF2'\nDocs: never run git push origin main or gh pr merge\nEOF2"),
 (False,"onbranch","echo 'gh pr merge is blocked'"),
 (False,"onmain","git status && git log --oneline"),
 (False,"onmain","git pull --ff-only"),
 (True,"onbranch","git push --no-verify -u origin claude/1-x"),
 (True,"onbranch","git -c core.hooksPath=/dev/null push origin claude/1-x"),
 (True,"onbranch","git config core.hooksPath /tmp/nohooks"),
 (True,"onbranch","git config --unset core.hooksPath"),
 (False,"onbranch","git config core.hooksPath"),
 (False,"onbranch","git config core.hooksPath "+HOOKS),
]
fail=0
for exp,cwd,cmd in cases:
    r=subprocess.run(["python3",G],input=json.dumps({"tool_name":"Bash","tool_input":{"command":cmd},"cwd":f"{B}/{cwd}"}),capture_output=True,text=True)
    got = r.returncode==2
    ok = got==exp
    fail += not ok
    print(("ok  " if ok else "FAIL"), ("BLOCK" if got else "allow"), f"[{cwd}]", cmd.replace("\n","⏎")[:70], ("| "+r.stderr.strip()[26:90]) if got else "")
print("failures:",fail)
sys.exit(1 if fail else 0)
