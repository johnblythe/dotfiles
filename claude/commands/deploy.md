---
description: Commit, PR, code review, fix P0/P1, merge, compound, reset workspace for next batch
---

# Deploy

Ship sequence: commit → PR → review → fix P0/P1 → merge → compound → reset workspace.

Run it start-to-finish without check-ins unless a step says STOP.

## Step 1: Pre-flight

```bash
git branch --show-current
git status --porcelain
git fetch origin main --quiet && git log HEAD..origin/main --oneline
```

- On `main`/`master` → STOP. Must be on a feature branch.
- Behind main → rebase: `git rebase origin/main`. Resolve conflicts, continue.
- Uncommitted changes → that's expected, Step 2 handles them.

## Step 2: Commit + push + PR

1. **CHANGELOG first** (blocking, per project CLAUDE.md). Add entries under `## [Unreleased]` in Added/Changed/Fixed with issue numbers.
2. Commit everything: group logically, value-communicating messages.
3. Push branch.
4. Create PR if none exists — write the body with the Write tool to `tmp/gh-body.md`, then `gh pr create --body-file tmp/gh-body.md`. Extract issue numbers from the branch name (`feature/foo-123` → `#123`) and reference them.

## Step 3: Code review

Run `/code-review` on the PR.

## Step 4: Fix P0 / P1 only

- **P0 (bugs, breakage, security, data loss)** and **P1 (real correctness/quality issues)** → fix now.
- **P2 and below** (nits, style opinions, speculative refactors) → do NOT fix. If any are worth doing later, file a GitHub issue quietly and move on.
- False positives → note why in one line, skip.

Commit the fixes, push. If fixes were substantial, re-run `/code-review` once — not more.

## Step 5: Monitor build

```bash
gh pr checks --watch
```

Run with `run_in_background: true`, then use the Monitor tool on the returned task ID. Do NOT use `sleep` loops.

- Any check fails → STOP. Show the error summary, say "Build failed. Fix and run `/deploy` again." Do not merge.
- All pass → merge.

## Step 6: Merge

Detect worktree: `git rev-parse --git-dir` vs `git rev-parse --git-common-dir` — differ means worktree.

**In a worktree** (`gh pr merge` fails there — it tries to check out main locally):

```bash
gh api repos/{owner}/{repo}/pulls/{pr_number}/merge -f merge_method=squash
gh api repos/{owner}/{repo}/git/refs/heads/{branch_name} -X DELETE
```

**Not in a worktree:**

```bash
gh pr merge --squash --delete-branch
```

Squash is the default.

## Step 7: Compound (after merge, if applicable)

Run `/compound-engineering:ce-compound` **only if this work produced a durable learning** — a non-obvious bug root cause, a workflow gotcha, a pattern worth reusing. Routine feature work with no surprises → skip it and say so in the summary.

If it produces docs: commit them on latest main and push. If the push is rejected by branch protection, open a tiny `docs/compound-<topic>` PR and auto-merge it (`gh pr merge --squash --auto --delete-branch`).

## Step 8: Close issues

Extract issue number(s) from the branch name:

```bash
gh issue close <number> --comment "Shipped via PR #<pr-number>"
```

No issue number → skip silently.

## Step 9: Reset workspace for next batch

**The only goal is: be on latest main, ready for the next branch. Nothing more.**

Never delete anything. No `git clean`, no `rm`, no discarding untracked or uncommitted work. Leftover files stay exactly where they are.

1. **In a worktree** → use the `ExitWorktree` tool. Do not `cd` out and `git worktree remove` manually.
2. `git checkout main && git pull origin main`
3. Prune merged branches: `git fetch --prune && git branch --merged main | grep -vE '^\*|main|master' | xargs -r git branch -d`
4. If untracked/uncommitted files exist but don't block the checkout/pull → leave them alone, just list them in the summary.
5. If something genuinely blocks the checkout or pull → `git stash push -u -m "deploy-<branch>"`, then report the stash name so the user can pop it. Stash, never discard.

## Step 10: Marketing check (silent, non-blocking)

Run the `marketing-check` agent via the Agent tool in the background.

- If it finds gaps → file GitHub issues for them. Do not present a report, do not ask the user anything, do not change any shipped work.
- One line in the summary: `Marketing: 2 issues filed` or `Marketing: no gaps`.
- Failure or timeout here never blocks or fails the deploy.

## Step 11: Summary

**Last thing. Nothing after this.**

```
Ship complete ✓
  PR: #<number> merged (squash)
  Review: 3 P0/P1 fixed, 2 P2 filed as issues
  Build: passed
  Issue: #123 closed
  Compound: docs/solutions/<path> (or "skipped — no durable learning")
  Workspace: on main @ <sha>, clean
  Marketing: no gaps
```

Omit lines that don't apply.

Then prompt once:

> "Deploy complete, workspace is clean and on latest main. Good point to `/clear` before the next batch."
