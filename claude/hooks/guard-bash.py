#!/usr/bin/env python3
"""PreToolUse guard for Bash. Reads the hook JSON on stdin; exit 2 blocks the call and shows Claude the reason.

Splits the command into words the way a shell does, so quoted text, comments and heredoc bodies are
never mistaken for commands. Tests: claude/hooks/test_guard.py
"""
import fnmatch
import json
import os
import re
import subprocess
import sys

UNKNOWN = 9999


def git(*a, cwd):
    r = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, timeout=5)
    return r.stdout.rstrip("\n") if r.returncode == 0 else ""


def block(why):
    print(why, file=sys.stderr)
    sys.exit(2)


def scan(s):
    """Yields [words, runs_in_background] for each simple command."""
    segs, words, word, groups, heredocs = [], [], None, [], []
    i, n = 0, len(s)

    def end_word():
        nonlocal word
        if word is not None:
            words.append("".join(word))
            word = None

    def end_seg(bg=False):
        nonlocal words
        end_word()
        if words:
            segs.append([words, bg])
        words = []

    while i < n:
        c = s[i]
        if c == "\\":
            if s[i + 1:i + 2] != "\n":
                word = word if word is not None else []
                word.append(s[i + 1:i + 2])
            i += 2
            continue
        if c in "'\"":
            j = i + 1
            while j < n and s[j] != c:
                j += 2 if c == '"' and s[j] == "\\" else 1
            word = word if word is not None else []
            word.append(s[i + 1:j])
            i = j + 1
            continue
        if c == "#" and word is None:
            j = s.find("\n", i)
            i = n if j < 0 else j
            continue
        if c in " \t":
            end_word()
        elif c == "\n":
            end_seg()
            i += 1
            for tag, dash in heredocs:
                while i < n:
                    j = s.find("\n", i)
                    j = n if j < 0 else j
                    line = s[i:j]
                    i = j + 1
                    if (line.lstrip("\t") if dash else line) == tag:
                        break
            heredocs = []
            continue
        elif c in "<>" or (c == "&" and s[i + 1:i + 2] == ">"):
            if word is not None and not "".join(word).isdigit():
                end_word()
            word = None  # a file descriptor number, as in 2>
            m = re.compile(r"<<(-?)[ \t]*\\?(['\"]?)([\w.-]+)\2").match(s, i)
            if m and s[i:i + 3] != "<<<":
                heredocs.append((m.group(3), m.group(1)))
                i = m.end()
                continue
            m = re.compile(r"&?[<>]+[&|]?[ \t]*(\"[^\"]*\"|'[^']*'|[^\s;&|()<>]*)").match(s, i)
            i = m.end()
            continue
        elif c in ";|&()":
            bg = c == "&" and s[i + 1:i + 2] != "&" and s[i - 1:i] not in ("&", "|")
            end_seg(bg)
            if c == "(":
                groups.append(len(segs))
            elif c == ")" and groups:
                start = groups.pop()
                if re.match(r"\s*&(?![&>])", s[i + 1:i + 20]):
                    for g in segs[start:]:
                        g[1] = True
        else:
            word = word if word is not None else []
            word.append(c)
        i += 1
    end_seg()
    return segs


def seconds(arg):
    m = re.fullmatch(r"(\d*\.?\d+)([smhd]?)", arg)
    return float(m.group(1)) * {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)] if m else UNKNOWN


def without(words, *flags):
    """Drops flags that take a value, together with the value."""
    out, skip = [], False
    for w in words:
        if skip:
            skip = False
        elif w in flags:
            skip = True
        elif not any(w.startswith(f + "=") for f in flags if f.startswith("--")):
            out.append(w)
    return out


def value(words, *flags):
    for a, b in zip(words, words[1:] + [""]):
        for f in flags:
            if a == f:
                return b
            if a.startswith(f + "="):
                return a[len(f) + 1:]


def resolve(cwd, path):
    path = os.path.expandvars(os.path.expanduser(path))
    if cwd is None and not os.path.isabs(path):
        return None
    path = os.path.join(cwd or "/", path)
    return path if os.path.isdir(path) else None


PRISMA = ("Blocked: `prisma migrate dev`, `migrate reset` and `db push` can wipe the database. Write "
          "prisma/migrations/<timestamp>_<name>/migration.sql by hand, then run `npx prisma migrate deploy`.")
WAIT = ("Blocked: do not wait in the foreground. Run the wait on its own (not tests with it) with run_in_background: true; "
        "you are woken when it finishes. Do other work or end the turn meanwhile.")
SCHEMA = ("Blocked: prisma/schema.prisma is being committed without a migration, which breaks production. Write "
          "prisma/migrations/<timestamp>_<name>/migration.sql by hand and commit both together, even if you were only "
          "asked to commit what is staged. Only if the change needs no SQL (a comment, formatting): prefix with ALLOW_SCHEMA=1.")
CHANGELOG = "Blocked: this branch has no CHANGELOG.md entry. Add one under [Unreleased], commit it, then open the PR."


def picked(cwd, specs, status):
    """Changed files that `git add <specs>` or `git commit <specs>` would take."""
    root = os.path.realpath(git("rev-parse", "--show-toplevel", cwd=cwd))
    for code, path in status:
        for spec in specs:
            full = os.path.relpath(os.path.realpath(os.path.join(cwd, spec)), root)
            if full == "." or path == full or path.startswith(full + "/") or fnmatch.fnmatch(path, full):
                yield code, path
                break


def check_commit(cwd, args, added):
    if "--dry-run" in args:
        return
    status = [(line[:2], line[3:].strip('"')) for line in git("status", "--porcelain", "-uall", "--no-renames", cwd=cwd).splitlines()]
    files = [(code, path) for code, path in status if code[0] not in " ?"]
    for add_args in added:
        if any(a in ("-A", "--all") for a in add_args):
            files += status
        elif any(a in ("-u", "--update") for a in add_args):
            files += [f for f in status if f[0] != "??"]
        files += picked(cwd, [a for a in add_args if not a.startswith("-")], status)
    if any(a == "--all" or re.match(r"-[^-mFCct]*a", a) for a in args):
        files += [f for f in status if f[0] != "??"]
    flat = without(args, "-m", "--message", "-F", "--file", "-C", "-c", "--author", "--date", "-t", "--trailer", "--fixup", "--squash")
    flat = [a for i, a in enumerate(flat) if not (i and re.fullmatch(r"-[a-zA-Z]+[mF]", flat[i - 1]))]
    files += picked(cwd, [a for a in flat if not a.startswith("-")], status)
    names = [path for code, path in files]
    if "--amend" in args:
        names += git("show", "--name-only", "--format=", "HEAD", cwd=cwd).splitlines()
    if (any(path.endswith("prisma/schema.prisma") and "D" not in code for code, path in files)
            and not any(re.search(r"prisma/migrations/.+/migration\.sql$", f) for f in names)):
        block(SCHEMA)


def check(cmd, cwd, waits_ok, depth=0):
    loops, added = [], []

    def slept(secs):
        if loops:
            loops[-1][1] += secs

    segs = scan(cmd)
    for k, (words, bg) in enumerate(segs):
        w = list(words)
        env, limit = {}, None
        while w:
            m = re.fullmatch(r"([A-Za-z_]\w*)=(.*)", w[0], re.S)
            if m:
                env[m.group(1)] = m.group(2)
            elif w[0] in ("for", "while", "until"):
                count = UNKNOWN
                if w[0] == "for" and len(w) > 3 and w[2] == "in":
                    items = w[3:]
                    following = segs[k + 1][0] if k + 1 < len(segs) else []
                    span = re.fullmatch(r"\{(\d+)\.\.(\d+)\}", items[0])
                    if items == ["$"] and following[:1] == ["seq"] and all(x.isdigit() for x in following[1:]):
                        nums = [int(x) for x in following[1:]]
                        count = nums[-1] - (nums[0] if len(nums) > 1 else 1) + 1
                    elif span:
                        count = int(span.group(2)) - int(span.group(1)) + 1
                    elif not any(ch in x for x in items for ch in "$*`"):
                        count = len(items)
                loops.append([count, 0])
                if w[0] == "for":
                    w = []
                    break
            elif w[0] == "timeout":
                w = without(w, "-s", "-k", "--signal", "--kill-after")
                while len(w) > 1 and w[1].startswith("-"):
                    w.pop(1)
                limit = seconds(w[1]) if len(w) > 1 else None
                w = w[1:]
            elif w[0] not in ("do", "then", "else", "elif", "if", "!", "time", "{", "env", "command", "sudo", "exec", "nohup", "rtk"):
                break
            w = w[1:]
        if not w:
            continue
        name, args = os.path.basename(w[0]), w[1:]
        plain = [a for a in args if not a.startswith("-")]
        quiet = waits_ok or bg or (limit is not None and limit <= 60)

        if name == "cd":
            cwd = resolve(cwd, plain[0]) if plain else os.path.expanduser("~")
        elif name == "done" and loops:
            count, secs = loops.pop()
            total = count * secs
            if total > 60 and not quiet:
                block(WAIT)
            slept(total)
        elif name == "sleep":
            secs = sum(seconds(a) for a in args)
            if not quiet and secs >= 10:
                block(WAIT)
            if not bg:
                slept(secs)
        elif name in ("bash", "sh", "zsh") and depth < 3:
            for a, b in zip(args, args[1:]):
                if re.fullmatch(r"-[a-z]*c", a):
                    check(b, cwd, quiet, depth + 1)
                    break
        elif name == "gh":
            rest = [a for a in without(args, "-R", "--repo") if not a.startswith("-")]
            if not quiet and ((rest[:2] == ["pr", "checks"] and "--watch" in args) or rest[:2] == ["run", "watch"]):
                block(WAIT)
            if rest[:2] == ["pr", "create"] and cwd and value(args, "-R", "--repo") is None and "--help" not in args:
                top = git("rev-parse", "--show-toplevel", cwd=cwd)
                if top and os.path.isfile(os.path.join(top, "CHANGELOG.md")):
                    target = value(args, "-B", "--base")
                    base = ""
                    for ref in ([f"origin/{target}"] if target else []) + ["origin/HEAD", "origin/main"]:
                        base = base or git("merge-base", ref, "HEAD", cwd=cwd)
                    if base and "CHANGELOG.md" not in git("diff", "--name-only", base, cwd=top).splitlines():
                        block(CHANGELOG)
        elif name == "git":
            where = cwd
            while args and args[0].startswith("-"):
                if args[0] == "-C":
                    where = resolve(where, args[1]) if len(args) > 1 else None
                args = args[2 if args[0] in ("-C", "-c", "--git-dir", "--work-tree") else 1:]
            if args and args[0] == "add":
                added.append(args[1:])
            elif args and args[0] == "commit" and where and env.get("ALLOW_SCHEMA") != "1":
                check_commit(where, args[1:], added)
        if re.fullmatch(r"(npx|bunx|pnpx|pnpm|yarn|npm|bun|dotenv|prisma)(@.*)?", name):
            pairs = list(zip(plain, plain[1:]))
            if (name.startswith("prisma") or any(re.search(r"(^|/)prisma(@.*)?$", a) for a in plain)) and "--help" not in args \
                    and any(p in (("migrate", "dev"), ("migrate", "reset"), ("db", "push")) for p in pairs):
                block(PRISMA)
        if name == "npm" and env.get("ALLOW_INSTALL") != "1" and not {"-g", "--global"} & set(args):
            prefix = value(args, "--prefix", "-C")
            where = resolve(cwd, prefix) if prefix else cwd
            rest = [a for a in without(args, "--prefix", "-C", "-w", "--workspace", "--loglevel", "--registry", "--cache") if not a.startswith("-")]
            # Naming a package (`npm install zod`) is a real dependency change, so only plain installs are stopped.
            if where and rest in (["ci"], ["clean-install"], ["install"], ["i"]):
                common = git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=where)
                own = git("rev-parse", "--absolute-git-dir", cwd=where)
                shared = os.path.join(os.path.dirname(common), "node_modules")
                if common and own != common and os.path.isdir(shared):
                    block(f"Blocked: worktrees share the main checkout's packages (an install is ~1.2 GB). Run `ln -s {shared} node_modules` "
                          "instead. Only if this branch changes dependencies: prefix the command with ALLOW_INSTALL=1.")


def main():
    e = json.load(sys.stdin)
    args = e.get("tool_input") or {}
    cwd = e.get("cwd") or os.getcwd()
    check(args.get("command") or "", cwd if os.path.isdir(cwd) else None, bool(args.get("run_in_background")))


if __name__ == "__main__":
    try:
        main()
    except Exception as err:  # a broken guard must not stop work
        print(f"guard-bash.py failed, command allowed: {err!r}", file=sys.stderr)
        sys.exit(1)
