# Maestro project template

A starting point for a project orchestrated by [Maestro](https://github.com/HyunYoung-Jeong/maestro),
a multi-LLM orchestration runtime. Create your repository from this template, then add your product
code (`src/`, `tests/`, `pyproject.toml`, ...) as usual. Maestro keeps its state in `.maestro/`
(git-ignored) and its project settings in `orchestration/`.

## Requirements
Python 3.11+ as `python3`, git, and read access to the runtime repository named in
`orchestration/config.toml`. The runtime repository is public, so no token is needed. If you pin a
private fork, bootstrap uses only your existing git credentials (SSH key, credential helper,
`gh auth login`); whoever uses your template needs read access to that fork.

## First run
```bash
./dev/bootstrap          # install the pinned runtime into .maestro/toolenv/
./dev/flow doctor        # runtime origin, pin/version/schema check, CLIs, models
./dev/flow demo --fake   # the whole review loop on a throwaway example, no model calls
./dev/start --run <run_id>  # tmux: Claude's and Codex's calls live, events, status (optional)
```
If the runtime is not installed, `./dev/flow doctor` prints the install command.

**With a coding agent:** open Claude Code or Codex in the new repository and ask it to initialize the
project. `AGENTS.md` holds the standing rules and points to a guide per situation in
`orchestration/guides/`: `initialize.md` (install, checks, project rules and skills, models), `run-work.md`,
`studio.md` and `slack.md`. The guides mark the steps that need your answer: models and spending, Slack,
and pushing.

## Profiles
`profiles/research/` turns a new project into one for data analyses and numerical experiments: an `analysis`
check whose metrics and output files are recorded, methodological review focus, an experiment ledger and a
guide. Apply it once with `python3 profiles/research/apply.py` (see its README). It needs maestro 0.6.0 or
newer (the pin here).

## Running a piece of work
Work in a normal folder: Claude Code refuses to edit anything under `~/.claude/`.
```bash
./dev/flow new --topic <short-name>                       # prints the run_id, e.g. r-1a2b3c4d5e6f
./dev/flow attach-request <run_id> --file request.md      # the request in plain words
./dev/flow submit <run_id> --brief brief.json --plan plan.json
./dev/start --run <run_id>                                # optional: watch it (see below)
./dev/flow drive <run_id>                                 # implement -> review -> fix until done or a stop
./dev/flow status <run_id>                                # state, open questions, next command
./dev/flow metrics <run_id>                               # writes metrics.json
git merge maestro/<run_id>/T-1                            # take the result into your branch
```
- **Brief and plan**: start from `orchestration/examples/` and replace `REPLACE_WITH_RUN_ID`. `mode` is
  `claude_lead`, `codex_lead` or `parallel`; the task's `reviewer` is the other provider; `owned_paths`
  must cover every file the work touches. Keep `request.md`, `brief.json` and `plan.json` out of git
  (for example in `.maestro/drafts/`, which is ignored): `submit` freezes its own copies.
- **The reviewer judges against the brief's acceptance criteria.** A behaviour you care about that no
  criterion names (for example, what happens to extra cells in a CSV row) is not checked: add a
  `given`/`when`/`then` criterion for it, or list it under `delegated_decisions` if the lead may choose.
- **The result stays on its branch.** A run never changes your branch: when it is `done`, the reviewed
  commit is on `maestro/<run_id>/<task>` (`maestro/<run_id>/integration` in `parallel` mode). Look at it
  (`git log -p main..maestro/<run_id>/T-1`) and merge it yourself.
- **If it stops in `needs_decision`** (review rounds or the call cap ran out, or a question), `status`
  prints the next command.
- **If it stops with `evidence_incomplete`**, nothing is left to fix in the code, but the check records that
  prove the result are missing or damaged, or a reviewer reported missing material. The question lists what.
  Choosing the retry (or one more review round) checks and reviews the same commit again, without a lead call;
  if it says that a worktree holds another commit, restore the named commit first.

### Watching the agents
`./dev/start --run <run_id>` opens a tmux session with four panes: Claude's calls and Codex's calls,
streamed live (file reads and edits, shell commands, messages, cost), the run's events, and its status: a
short summary in Korean that refreshes itself, with open questions and the next command. For the same summary
in any terminal, run `./dev/flow status <run_id> --watch` (`--once` prints it once); it only reads.
Opening it never starts anything: run the `drive` command it prints in the bottom-right pane (`$RUN`
style shell variables are not set inside tmux). Keys: `Ctrl-b` then an arrow moves between panes,
`Ctrl-b z` zooms one, `Ctrl-b [` scrolls (`q` ends), `Ctrl-b d` detaches. There is one session per
repository and one window per run, named by its run id: `start --run` for a new run adds its window
(earlier windows, and a `drive` running in them, keep going), and for a run you already opened it just
switches back. `Ctrl-b w` picks a window from a list; `Ctrl-b n` / `Ctrl-b p` go to the next / previous.
`tmux kill-session` closes all of them.

**The studio** (`./dev/start --studio`) shows the real apps instead of streamed lines: Antigravity
(agy) as the conductor you talk to, Claude Code and Codex in their own panes, and a console where
`drive` runs (`./dev/start --studio --drive <run_id>` starts it there). A plan task with
`"controller": "interactive"` runs its lead and its reviews in those apps, with the same checks as
background calls. The apps use your own CLI setup: the studio starts Claude Code and Codex idle when it opens, so a
new repository's trust prompt appears right away in each pane; answer it there (no model call is made). Interactive reviews run in their own folders under `maestro-studio/` in the system temp dir: trust that folder once (`cd <temp>/maestro-studio && claude`, then answer) so each review does not ask again.
If an app shows a menu later (Codex's rate-limit or update menu), Maestro waits for your answer; if an app hits
its plan's usage limit, the call stops at once with the app's message instead of waiting for the timeout. Interactive calls
report no cost; `[review] interactive_timeout_seconds` (default 1800) and the run's call and round
caps limit them. agy asks you before every shell command it runs as conductor.

## The runtime pin
`[runtime]` in `orchestration/config.toml` pins the runtime:

| key | meaning |
|---|---|
| `git` | repository URL (no credentials) |
| `rev` | full 40-hex commit SHA, never a branch or tag |
| `version` | exact `maestro-runtime` version at that commit |
| `schemas` | spec schema versions this project's runs use (`brief`, `plan`) |
| `extras` | optional: runtime extras to install, e.g. `["slack"]` for `slack serve` (adds `slack_sdk`) |

`./dev/bootstrap` (a `python3 -I` trampoline into `dev/bootstrap.py`) installs `maestro-runtime`,
`maestro-memory-interface` and `maestro-semantic-memory` from that one commit into a versioned venv
under `.maestro/toolenv.d/`, verifies it (versions, source commit and URL, schemas, every installed
file, every runtime module), and only then switches the `.maestro/toolenv` symlink to it.

- **Upgrade**: change `rev` and `version` together, then `./dev/bootstrap`, `./dev/flow doctor`,
  `./dev/flow demo --fake`. If doctor reports an unsupported schema, migrate or stay on the old pin.
  If a command answers `schema_outdated`, the new runtime cannot read the old run state (0.4.5 to 0.5.0 is such a
  step): finish runs in progress on the old pin, then move `.maestro/state.sqlite3*`, `.maestro/runs/` and
  `.maestro/memory/` aside.
- **Roll back**: restore the previous `rev`/`version` and run `./dev/bootstrap`. A failed or interrupted
  install keeps the previous one; concurrent bootstraps wait for each other.
- **Errors** are reported as a *permission* error (repository missing or unreadable; check with
  `git ls-remote <url>`), a *network* error, a *pin* error (unknown SHA, wrong version, a schema the
  runtime cannot read), or *other* with the redacted message. Credentials and query strings in a URL
  are never printed.

## Developing the runtime alongside a project
```bash
./dev/bootstrap --dev ../maestro   # editable install into .maestro/toolenv-dev/; the pin is unchanged
./dev/bootstrap --release          # back to the pin install
```
`MAESTRO_RUNTIME_DEV=<path> ./dev/bootstrap` does the same as `--dev <path>`. While the override is on,
`doctor` and the run records show `dev override: <path> @ <SHA>[, dirty]`. Runtime edits take effect
without reinstalling. Results made this way are not release results; CI always uses the pin.

## Models
`[adapters] mode = "fake"` makes no model calls. To use real models, set a `model_id` and an
`effort_map` entry for its effort for each role your plans use in `orchestration/models.yaml`, then set
`mode = "real"` and the limits under `[review]` (`max_real_calls` per run, `max_usd` per Claude call,
`timeout_seconds`). A role whose effort has no `effort_map` entry is blocked for real calls. A low-cost
setup that has run for real:
```yaml
registry:
  sonnet: {adapter: claude, model_id: sonnet, effort_map: {low: {flags: ["--effort", "low"]}}}
  astra:  {adapter: codex, model_id: gpt-6.3-astra, effort_map: {low: {flags: ["-c", "model_reasoning_effort=low"]}}}
roles:
  claude_lead:     {model_ref: sonnet, effort: low, fallback: []}
  claude_reviewer: {model_ref: sonnet, effort: low, fallback: []}
  codex_lead:      {model_ref: astra, effort: low, fallback: []}
  codex_reviewer:  {model_ref: astra, effort: low, fallback: []}
```
`orchestration/review-policy.yaml` sets which reviews each task needs.

## Status
| item | status |
|---|---|
| bootstrap pin install, `--dev`, `--release`, error classes; doctor pin checks | fake: tested offline against local `file://` runtime repos |
| bootstrap from the public GitHub runtime | real: a fresh copy installs the v0.6.2 pin from GitHub, also with the research profile applied; doctor ok; the fake demo is done in all three modes; a run parked on damaged evidence (`evidence_incomplete`), answered with `flow decide --question`, is done without a new commit (fake models). Before that, the v0.6.1 pin: a run parked on a missing tool, resolved with `flow decide --file`, done; the v0.6.0 pin with the research profile: an analysis run (fake models) done. Earlier: the v0.5.0 pin, rolled back to v0.4.5 and forward again |
| a new project set up by Claude Code from `AGENTS.md`, then real `claude_lead` and `codex_lead` runs watched with `./dev/start` | real: both runs `done` in one round (2 calls each) |
| `.github/workflows/ci.yml` | unverified until this repository is pushed |
