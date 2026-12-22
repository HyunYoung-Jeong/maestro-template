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

## Which guide to read
Read a guide when its situation comes up, not before. A step marked **[ask]** in a guide needs the human's
answer first.

| situation | guide |
|---|---|
| The project is not set up yet, or its setup stopped part way (no `[checks.<name>]` in `orchestration/config.toml` is a sign) | `orchestration/guides/initialize.md`: resume at the first step not done |
| Running work through Maestro: request, brief, plan, `submit`, `drive`, merging the result | `orchestration/guides/run-work.md` |
| You are agy in the conductor pane, or the human wants the studio (`./dev/start --studio`) | `orchestration/guides/studio.md`, with `run-work.md` |
| Answering questions from Slack, or setting it up | `orchestration/guides/slack.md` |
| Models, the pin, upgrades, watching a run | the matching section of `README.md` |

If you were called by a run (a lead, reviewer or worker with its own task prompt), you need none of them:
follow that prompt, the rules below and the `## Project` section.

## Uncertainty
Settle what you can yourself; ask only when the answer is the human's to give.
- **Settle it:** look in the repository, its docs, tests and history, run the code, read `--help`. If
  several answers are fine and the choice is easy to undo, take the conventional one and say in one line
  what you assumed.
- **Ask:** the goal or an observable behaviour can be read in ways that lead to different products and nothing
  in the repository decides it; the step spends money, sends data out, needs a permission or credential, pushes
  or merges, or cannot be undone; or requirements contradict each other. A step marked **[ask]** is always one
  of these.
- **How:** one question per decision, with what you found, the options and the one you recommend. Collect
  questions instead of sending them one by one, and go on with work that does not depend on the answer.
  Never present a guess as the human's decision.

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
