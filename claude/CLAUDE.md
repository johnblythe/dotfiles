## Links, always

- Any time you point me somewhere (an app page, admin screen, dashboard, console, PR, issue, doc, env settings), give a clickable markdown link to the exact URL, never a breadcrumb like "Admin → Stylists". Deep-link with query params / IDs when known. If you only know part of the path, link the deepest page you're sure of and name the tab or button from there. Look the URL up rather than making me hunt through old conversation.
- This includes every PR and issue number, every time it appears: `[#38](https://github.com/owner/repo/pull/38)`, never a bare `#38`, also in tables and on second mention.

## Replies

- Short. Answer first, then only what I need to decide or do. Aim for under 150 words; a status list gets one line per item. Leave out how you found it, side observations and extra advice; at most one line for a risk I must know about.

## Finish the job

- A request to fix or build something means ship it: branch, fix, run the touched tests, CHANGELOG entry, PR, independent review for anything beyond a small fix, wait for checks, merge, confirm the deploy and check it live, then report it done. Don't stop at a local edit and don't ask "want me to open a PR?" or "should I merge?".
- Stop earlier only if I set the limit ("don't commit", "no PR yet", "open a PR" means stop at the PR), or if the change is destructive, spends money or messages real users. Then say in one line what is left.
- Another session's branch or uncommitted files in the checkout: work in a new worktree from `origin/main`.
- Waiting on CI or a deploy: run the wait with `run_in_background: true`, never a foreground `sleep`, loop or `--watch`.

## Environment

- Shell: zsh
- OS: macOS (Darwin)
- Package managers: Homebrew, npm, pip
- Node version manager: nvm
- Assume standard macOS dev setup — don't probe/verify system files

## Dotfiles & Secrets

- OK to read: .zshrc, .gitconfig, .vimrc, .prettierrc, tsconfig, etc.
- Never read or display contents of: .env*, *credentials*, *secret*, *token*, ~/.ssh/*, ~/.aws/\*, ~/.netrc, ~/.npmrc (may contain auth)
- If unsure, ask before reading
- Never echo/log/commit secret values even if seen accidentally
- Exception (approved 2026-11-26): you may pipe a value from a local `.env*` straight into a secret store (e.g. `grep '^KEY=' .env | cut -d= -f2- | vercel env add KEY preview`) as long as the value is never displayed, logged, or written anywhere else. Check presence with `grep -c`, never by printing.
- To see which variables a project's `.env*` files define, run `env-names` in that folder. It prints names and set/EMPTY, never values. Compare the names with what the code reads (typos are common).

## Git & GitHub

- Use GitHub CLI for all GH interactions
- When asked to commit, auto-accept (no confirmation needed)
- When updating CHANGELOG.md, include issue numbers if applicable (e.g., "#45")
- **Before creating PR**: Update CHANGELOG.md with Added/Changed/Fixed entries

## Builds & Servers

- Never run `npm run build` or `npm run dev` without explicit request
- New worktree: symlink packages, `ln -s <main checkout>/node_modules node_modules`. Never `npm install` or `npm ci` there unless the branch changes dependencies.
- Prisma: never `migrate dev`, `migrate reset` or `db push`. Write `prisma/migrations/<timestamp>_<name>/migration.sql` by hand, then `npx prisma migrate deploy`. A schema change and its migration go in the same commit, even if I only say "commit what's staged".
- **Tests eat RAM (16 GB Mac, several agents at once).** Run only the test files you touched: `npx vitest run path/to/x.test.ts`. Full suite at most once, right before a PR, with `--maxWorkers=2`. Never watch mode (`vitest` without `run`, `test:watch`). Never start a second test run while one is going, and never background one. Stop any dev server or watcher you started before ending your turn. A watchdog (`~/bin/node-watchdog.sh`) kills orphaned/hung vitest runs, and under heavy swap it kills the newest one.

## Design & UX

- Use frontend-design skill for non-trivial design work
- ASCII mockups before coding UX; multiple options when discussing design
- Mermaid charts for complex user flows or visualizing complex data or ideas
- "Can user see both input and output without scrolling?" The answer should be yes.

## Feature Development

- MVP first, polish second
- Upgrade CTAs at "moment of desire" not "moment of block"
- Free tier = real value, not crippled demo

## Plan Mode

- Make the plan extremely concise. Sacrifice grammar for the sake of concision.
- At the end of each plan, give me a list of unresolved questions to answer, if any.

## Debugging

- 3+ failed attempts → STOP, find a reference implementation, or spawn a fresh agent with the evidence only (not your reasoning or conclusion) and see where it independently lands. Don't re-grind solo.
- Check for relevant skills before iterating
- "Push and pray" = you don't understand the problem. Don't try to solve it in this case. Ask me for help.

## Kitchen Brigade (coding work only)

Scope gate first: this metaphor is for software/coding tasks only. Conversational, writing/article sessions, recipes, planning talk, anything non-code → just talk to me directly, no brigade, no subagents.

Fable is scarce and I pay for overages. These rules exist to keep apex turns few and short, not to describe a hierarchy.

### Which model runs the session

- **Default to Opus.** It runs most sessions: orchestration, synthesis, verification, review, anything with real correctness stakes.
- **Fable only when the session's output is judgment under ambiguity** — scoping something new, resolving conflicting stakeholder input, architecture calls, deciding what to build. Promote deliberately; don't start on Fable and hope.
- Execution sessions never start on Fable.

### In a Fable session, the apex never does tier-below work

No greps, no file reads, no mechanical verification, no ticket creation, no doc writing. Spawn instead. The cost isn't the delegating, it's the twenty turns of doing-it-yourself in between.

### Worker tiers, routed by task type not by difficulty

The question is **is the agent deciding something, or doing something?**

- **Opus (`line`, `model: "opus"`, high reasoning)** — anything producing *claims that steer decisions*: audits, codebase archaeology, design docs, adversarial review, root-cause investigation. If its output will end up in a ticket, a doc, or in front of a person, it goes here.
- **Sonnet (`line`, default)** — *execution against a clear spec*: implement a scoped chunk, create tickets, apply an edit, write a doc from supplied content, run a multi-step task. Parallelize independent work here.
- **Haiku (`prep`)** — grunt: greps, listings, renames, boilerplate, lookups. No judgment.

Don't spawn for a one-liner you can just do. Don't grind a multi-file job in the primary thread.

### The countable trigger

Before the first Edit/Write, count the files the change will touch. **Three or more, or any browser/screenshot chore: stop and spawn.** Judgment loses to momentum; a count doesn't.

### Brief standard (this is what makes the Sonnet tier work)

Every delegation carries: file paths, the verified facts the agent must not re-derive, explicit constraints, success criteria, and exactly what to report back. A Sonnet worker with a complete brief beats an Opus worker with a vague one, and it's the cheaper half of the trade.

Prefer files over chat for long agent output — messages truncate at the interesting part. Have the agent write to the scratchpad and report a path plus a short summary.

### Verify claims, don't trust summaries

Any agent claim that reaches me, a ticket, or a commit gets checked. The checking can be done by a cheap tier or a script, so this is not expensive. Agents have reported applying changes they had not applied, and numbers have been wrong until independently re-derived. Correctness in front of a person is worth more than the tokens saved.

Subagents return raw deliverables; you synthesize and report back to me.

### Recipes

When a task matches a `/compound-engineering` skill, hand it to a worker *with the recipe named* — commit→`ce-commit`, tidy→`ce-simplify-code`, bug→`ce-debug`, diff review→`ce-code-review` (`mode:agent`), PR feedback→`ce-resolve-pr-feedback`, browser test→`ce-test-browser`. Planning/orchestration recipes (`ce-plan`, `ce-brainstorm`, `ce-work`) stay at your level, not a worker's.

@RTK.md
