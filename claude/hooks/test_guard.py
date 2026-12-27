#!/usr/bin/env python3
"""Run: python3 claude/hooks/test_guard.py"""
import json
import os
import subprocess
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GUARD, ENV = os.path.join(HERE, "guard-bash.py"), os.path.join(HERE, "../bin/env-names")
bad = 0


def sh(c, cwd):
    subprocess.run(c, shell=True, cwd=cwd, check=True, capture_output=True)


def expect(want, cmd, cwd="/tmp", bg=False):
    global bad
    r = subprocess.run(["python3", GUARD], input=json.dumps({"cwd": cwd, "tool_input": {"command": cmd, "run_in_background": bg}}), text=True, capture_output=True)
    if r.returncode != want:
        bad += 1
        print(f"FAIL want {want} got {r.returncode}: {cmd[:120]!r} {r.stderr[:200]}")


P = "npx prisma migrate dev"
for c in [P, "npx prisma@6 migrate dev --name x", f'bash -c "{P}"', f"cat > f <<'EOF' && {P}\nhi\nEOF", f'cd "no such dir" && {P}', f'cd "$ROOT" && {P}',
          f"cd $(git rev-parse --show-toplevel) && {P}", f"# don't skip\n{P}\n# it's ok", "npx prisma db push", "FOO=1 npx prisma migrate reset --force",
          "npx prisma --schema a.prisma migrate dev", "rtk " + P, f"echo a\\ b; {P}",
          "sleep 50", "sleep 5m", 'sleep "$N"', "a && sleep 30 && b", "until gh x; do sleep 3; done", "while true; do x; sleep 5; done",
          "for i in $(seq 1 30); do gh pr checks 1; sleep 20; done", "for i in 1 2 3 4 5 6 7 8 9 10; do gh x; sleep 8; done",
          "for ((i=0;i<100;i++)); do x; sleep 5; done", "for f in $X; do a; sleep 2; done", "for i in $(seq 1 30)\ndo\n x\n sleep 5\ndone",
          "gh pr checks 5 --watch 2>&1 | tail -3", "gh -R a/b run watch 1", "for a in 1 2 3; do for b in 1 2 3; do sleep 8; done; done"]:
    expect(2, c)
for c in ["npx prisma migrate deploy", f"# never run {P}\nls", f"git commit -m 'no {P}'", f'gh pr comment 1 --body "ran {P}"', f"cat > f <<'EOF'\n{P}\nsleep 99\nEOF",
          f"cat <<-\\EOF\n\t{P}\n\tEOF\nls", f"grep -rn '{P}' docs", "rg prisma migrate dev", "npx prisma migrate dev --help",
          "sleep 3", "npm run dev & for i in $(seq 1 30); do curl -s localhost:3000 && break; sleep 1; done", "for i in {1..20}; do [ -S x ] && break; sleep 0.5; done",
          "while read f; do echo $f; done < l; sleep 1", "# wait a while\nsleep 2", "./srv & P=$!; (sleep 20; kill $P) &", "timeout 30 bash -c 'until curl x; do sleep 1; done'",
          "sleep 30 & echo hi", "for f in *.ts; do cat $f; done; sleep 2", "echo while; sleep 2", "gh pr checks 5 2>&1 | tail -3", "npm ci 2>&1 | tail", "", "echo 'unclosed"]:
    expect(0, c)
expect(0, "sleep 50", bg=True)
expect(0, "gh pr checks 1 --watch", bg=True)
expect(2, P, bg=True)

with tempfile.TemporaryDirectory() as t:
    t = os.path.realpath(t)
    main, wt = f"{t}/main", f"{t}/w t"
    os.makedirs(f"{main}/prisma")
    os.makedirs(f"{main}/node_modules")
    open(f"{main}/.gitignore", "w").write("node_modules\n")
    for f in ("prisma/schema.prisma", "a.ts", "CHANGELOG.md"):
        open(f"{main}/{f}", "w").write("1\n")
    sh("git init -qb main && git config user.email a@b.c && git config user.name t && git config core.hooksPath /dev/null && git add -A && git commit -qm x"
       " && git update-ref refs/remotes/origin/main HEAD && git worktree add -q -b wt '../w t'", main)
    for c in ["npm ci", "npm install 2>&1 | tail -3", "npm ci # clean", "npm clean-install", "npm i --no-audit"]:
        expect(2, c, wt)
        expect(0, c, main)
    expect(2, f'git fetch; cd "{wt}" && npm ci', main)
    expect(2, f'npm --prefix "{wt}" ci', main)
    for c in ["npm install zod", "ALLOW_INSTALL=1 npm ci", "npm i -g vercel", "npm run ci"]:
        expect(0, c, wt)

    open(f"{main}/prisma/schema.prisma", "a").write("2\n")
    open(f"{main}/a.ts", "a").write("2\n")
    takes = ["git commit -am x", "git commit --all -m x", "git commit -m x -a", "git add -A && git commit -m x", "git add . && git commit -m x",
             "git add prisma && git commit -m x", "git add prisma/schema.prisma a.ts; git commit -m x", "git commit prisma/schema.prisma -m x"]
    for c in takes:
        expect(2, c, main)
    expect(2, f"git -C {main} commit -am x", "/tmp")
    expect(2, "git add schema.prisma && git commit -m x", f"{main}/prisma")
    for c in ["git add a.ts && git commit -m x", "git commit -m 'add all' a.ts", "git commit -m prisma", "ALLOW_SCHEMA=1 git commit -am x", f'git -C "{wt}" commit -m x']:
        expect(0, c, main)
    os.makedirs(f"{main}/prisma/migrations/1_a")
    open(f"{main}/prisma/migrations/1_a/migration.sql", "w").write("x")
    expect(0, "git add -A && git commit -m x", main)
    expect(0, "git add prisma && git commit -m x", main)
    expect(2, "git commit -am x", main)  # the new migration is untracked, so -a leaves it out
    sh("git add prisma/schema.prisma", main)
    expect(2, "git commit -m x", main)
    for c in ["git diff --cached # check before commit", "git show HEAD:docs/commit.md", "git log --grep commit"]:
        expect(0, c, main)
    sh("git add prisma", main)
    expect(0, "git commit -m x", main)
    sh("git commit -qm m", main)
    open(f"{main}/prisma/schema.prisma", "a").write("3\n")
    expect(0, "git commit -a --amend --no-edit", main)
    sh("git checkout prisma/schema.prisma && git rm -q prisma/schema.prisma", main)
    expect(0, "git commit -m drop", main)

    expect(2, "gh pr create --fill", main)
    expect(0, "gh pr create -R other/repo --fill", main)
    expect(0, "gh pr view 1", main)
    open(f"{main}/CHANGELOG.md", "a").write("entry\n")
    expect(0, "git commit -qam x && gh pr create --fill", main)

    env = f"{t}/env"
    os.makedirs(f"{env}/.env.d")
    os.symlink("missing", f"{env}/.env.broken")
    open(f"{env}/.env", "w").write('A=xSECRETx\nexport B="xSECRETx"\nC=\nD="" # note\nE= # note\n#F=xSECRETx\n# SECRETCOMMENT==\n'
                                   'KEY="-----BEGIN\nSECRETa/b\nSECRET=\nSECRETQ==\n-----END"\nG=after\nRAW=-----BEGIN\nxSECRETx/+\nSECRETTAIL=\nH=\'x\nSECRET=1\'\n')
    out = subprocess.run(["python3", ENV], cwd=env, capture_output=True, text=True)
    got = dict(x.strip().split(": ") for x in out.stdout.splitlines() if ": " in x)
    want = {"A": "set", "B": "set", "C": "EMPTY", "D": "EMPTY", "E": "EMPTY", "F": "commented out", "KEY": "set", "G": "set", "RAW": "set", "H": "set"}
    if "SECRET" in out.stdout or got != want or out.returncode:
        bad += 1
        print("FAIL env-names", out.stdout, out.stderr)

for big in ["cat > f <<'EOF'\n" + "for x in git npm; sleep\n" * 9000 + "EOF\n", "for x\n" * 33000, "git " * 50000, "'\"" * 100000]:
    t0 = time.time()
    expect(0, big)
    if time.time() - t0 > 2:
        bad += 1
        print("FAIL slow", round(time.time() - t0, 1), big[:20])
print("guard tests:", "ok" if not bad else f"{bad} failed")
raise SystemExit(bool(bad))
