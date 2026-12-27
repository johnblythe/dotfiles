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

## Git & GitHub

- Use GitHub CLI for all GH interactions
- When asked to commit, auto-accept (no confirmation needed)
- When updating CHANGELOG.md, include issue numbers if applicable (e.g., "#45")
- **Before creating PR**: Update CHANGELOG.md with Added/Changed/Fixed entries

## Builds & Servers

- Never run `npm run build` or `npm run dev` without explicit request
- `npm install` locally before pushing fixes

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

## Waiting

Foreground waiting was the largest single cost in Sep–Dec 2026 history: about 34 hours of `sleep`, `until` and `--watch` calls, 15 of them on GitHub checks.

- Never `sleep`, poll or `--watch` in a foreground command. Start the slow thing with `run_in_background` and do other work; you are re-invoked when it finishes.
- PR checks, reviews and merges: use `watch_pull_request` where it exists, otherwise one `gh pr checks --watch` in the background. Never a loop.
- Before waiting on a check, confirm one will run. Preview builds are opt-in on baisics and voyaiger, so a PR there may have nothing to wait for.
- A wait that has to be a loop needs a deadline and must also stop on failure, not only on success.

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
