# AGENTS.md: instructions for coding agents in this project

This project is orchestrated by [Maestro](https://github.com/HyunYoung-Jeong/maestro). Read this file first.
`CLAUDE.md` imports it for Claude Code; Codex reads it directly.

## How to run Maestro here
- Use only `./dev/flow <command>` (and `./dev/start`). It runs the runtime installed in `.maestro/`,
  never code from this working tree. Do not edit `.maestro/`, `dev/` or the `[runtime]` pin in
  `orchestration/config.toml` unless the human asks for a runtime upgrade.
- `./dev/flow doctor` shows the runtime origin (pin, or `dev override: <path> @ <SHA>[, dirty]`) and any
  wrong pin, version or schema. Results made under a dev override are not release results.
- `./dev/flow <command> --help` lists a command's real arguments. Use nothing that `--help` does not show.

## Initializing a new project (do this once, in order)
Steps marked **[ask]** need the human's answer first; do everything else on your own.

1. **Install and check.** `./dev/bootstrap`, then `./dev/flow doctor`, then `./dev/flow demo --fake`.
   Fix what doctor reports (a missing CLI or sign-in is the human's to fix: tell them the exact command).
2. **Product layout.** Create the product skeleton the human described (`src/`, `tests/`,
   `pyproject.toml` or the language's equivalent) and make the tests run. Commit it.
3. **Checks.** Add the project's test command under `[checks.<name>]` in `orchestration/config.toml`,
   for example:
   ```toml
   [checks.unit]
   command = ["python3", "-m", "unittest", "discover", "-s", "tests"]
   ```
   Plans may only name checks defined here (`integration.checks`).
4. **Review policy.** Adjust `orchestration/review-policy.yaml` if the project has paths that need
   more or fewer reviews (for example, stricter review for data migrations).
5. **Project instructions and skills.** Add what agents working on *this product* need to know:
   - Product rules (build/test commands, style, domain terms, directories not to touch) go in the
     `## Project` section at the end of this file, so every agent sees them.
   - A repeatable procedure that an agent should load on demand (a release checklist, a data
     pipeline, a domain-specific review) becomes a Claude Code skill:
     `.claude/skills/<name>/SKILL.md` with YAML front matter `name:` and `description:` (the
     description says when to use it), then the steps. One procedure per skill; add one only when
     the project actually needs it. Codex does not load these: if a Codex lead needs the same
     procedure, point to the skill file from the `## Project` section.
   - Commit these files: Maestro's lead and reviewer calls work in git worktrees, so only committed
     files reach them. (Whether headless calls load skills is **unverified**; rules in this file are
     the dependable channel.)
6. **Models [ask].** Real runs cost money. Propose, and wait for approval of: a `model_id` (and
   `effort`) for each role the plans will use in `orchestration/models.yaml`;
   `[adapters] mode = "real"`; and limits under `[review]` (`max_real_calls`, `max_usd`,
   `timeout_seconds`). Each role's effort needs an `effort_map` entry, or its real calls are blocked
   (README.md "Models" has a setup that has run for real). Never switch to `"real"` without that
   approval.
7. **Slack approvals [ask, optional].** If the human wants to answer questions from their phone and
   `./dev/flow slack serve --help` works on this pin: add `extras = ["slack"]` to `[runtime]` and
   rerun `./dev/bootstrap` (this installs `slack_sdk`; it is the one `[runtime]` edit you may make
   without an upgrade request), then add
   ```toml
   [slack]
   approver_config = "~/.config/maestro/slack-approver.json"
   ```
   and run `./dev/flow slack serve` beside `drive`. The approver file and the Keychain tokens are the
   human's to create; never read, print or copy a token. If `slack serve` is missing, the pinned
   runtime predates Slack: say so, and do not change the pin.
8. **Commit** the configuration. Pushing or creating a remote needs explicit approval **[ask]**.

## Running a piece of work
1. Write the request as plain text (see `orchestration/examples/request.md`), then
   `./dev/flow new --topic <short-name>` (prints `run_id`) and
   `./dev/flow attach-request <run_id> --file <request.md>`. Keep the request, brief and plan out of
   git (for example in `.maestro/drafts/`, which is ignored): `submit` freezes its own copies.
2. Write `brief.json` and `plan.json` from `orchestration/examples/` (replace `REPLACE_WITH_RUN_ID`).
   - The brief: goal, acceptance criteria (`given`/`when`/`then`), constraints, the decisions the
     human delegates, and open questions. Anything you are unsure about goes in `open_questions`;
     do not guess the human's intent. The reviewer judges only against these criteria: give every
     behaviour that matters (edge cases, errors, invalid input) its own criterion, or name it under
     `delegated_decisions` if the lead may choose.
   - The plan: `mode` is `claude_lead`, `codex_lead` or `parallel`; each task has an `owner`, a
     `reviewer` from the other provider, and `owned_paths`; `integration.checks` names checks from
     `[checks]`; the budget caps review rounds and calls.
   - For anything non-trivial, show both to the human before submitting **[ask]**.
3. `./dev/flow submit <run_id> --brief brief.json --plan plan.json` validates and freezes them. Fix
   what it rejects; do not work around a validation error.
4. `./dev/flow drive <run_id>` runs implement → independent review → fixes until done or a stop.
   `./dev/flow status <run_id>` shows the state and open questions. To let the human watch, suggest
   `./dev/start --run <run_id>` (tmux panes following Claude's and Codex's calls live, one window per
   run; it never starts a run). A
   question is the human's: it is answered with `./dev/flow decide <run_id> --question Q-n --file
   answer.json` or from Slack.
5. `./dev/flow metrics <run_id>` writes `metrics.json`. Report the result with its label.
6. A run never changes the human's branch: the reviewed result is on `maestro/<run_id>/<task>`
   (`maestro/<run_id>/integration` in `parallel` mode). Show the diff and merge it only with the
   human's approval **[ask]**.

## Conductor (the studio)
`./dev/start --studio` opens a `studio` tmux window: the **conductor** pane runs Antigravity (agy),
the **claude** and **codex** panes show those apps when a task runs in them, and the **console** pane
runs `drive`. If you are agy in the conductor pane, you are the conductor:
1. Talk with the human to work out the request, then the brief and plan, exactly as in "Running a
   piece of work" (drafts in `.maestro/drafts/`). Show both to the human before submitting **[ask]**.
2. To have a task's lead and its reviews run in the real Claude Code / Codex apps (so the human can
   watch them), set that task's `"controller": "interactive"` in the plan; `"headless"` runs them as
   background calls. Interactive calls report no cost: they are limited by
   `[review] interactive_timeout_seconds` and the run's call and round caps.
3. After `submit`, start the run with `./dev/start --studio --drive <run_id>` (it types `drive` into
   the console pane). Do not run `drive` in your own pane.
4. Follow the run with `./dev/flow status <run_id>`. A question in it is the human's to answer:
   relay it, never answer it yourself. Opening the studio starts Claude Code and Codex idle, so a new
   repository's trust prompt shows in their panes right away: tell the human to answer it there before
   the run. If an app shows a menu, Maestro waits for the human's answer; never answer it yourself.

## Rules
1. Stay inside the files your task owns. Product code and tests live in this repository's own
   layout (for example `src/`, `tests/`, `pyproject.toml`); Maestro never rewrites them on upgrade.
2. Never put secrets, tokens or credentials in config, URLs, prompts or logs.
3. No paid model calls, external data transfer or permission changes beyond what the human approved.
   `orchestration/config.toml` ships with `[adapters] mode = "fake"`.
4. Do not run `git push` or change remotes without the human's explicit approval.
5. Label results real / fake / unverified, and never report unfinished work as done.

## Project
<!-- Product-specific rules: build and test commands, style, domain terms, paths not to touch. -->
