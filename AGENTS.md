# AGENTS.md: instructions for coding agents in this project

This project is orchestrated by [Maestro](https://github.com/HyunYoung-Jeong/maestro). Read this file first.

## How to run Maestro here
- Use only `./dev/flow <command>` (and `./dev/start`). It runs the runtime installed in `.maestro/`,
  never code from this working tree. Do not edit `.maestro/`, `dev/` or the `[runtime]` pin in
  `orchestration/config.toml` unless the human asks for a runtime upgrade.
- `./dev/flow doctor` shows the runtime origin (pin, or `dev override: <path> @ <SHA>[, dirty]`) and any
  wrong pin, version or schema. Results made under a dev override are not release results.

## Rules
1. Stay inside the files your task owns. Product code and tests live in this repository's own
   layout (for example `src/`, `tests/`, `pyproject.toml`); Maestro never rewrites them on upgrade.
2. Never put secrets, tokens or credentials in config, URLs, prompts or logs.
3. No paid model calls, external data transfer or permission changes beyond what the human approved.
   `orchestration/config.toml` ships with `[adapters] mode = "fake"`.
4. Do not run `git push` or change remotes without the human's explicit approval.
5. Label results real / fake / unverified, and never report unfinished work as done.
