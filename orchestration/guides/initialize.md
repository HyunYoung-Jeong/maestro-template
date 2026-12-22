# Initializing a new project

Do this once, in order. Steps marked **[ask]** need the human's answer first; do everything else on your own.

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
     `## Project` section at the end of `AGENTS.md`, so every agent sees them.
   - A repeatable procedure that an agent should load on demand (a release checklist, a data
     pipeline, a domain-specific review) becomes a Claude Code skill:
     `.claude/skills/<name>/SKILL.md` with YAML front matter `name:` and `description:` (the
     description says when to use it), then the steps. One procedure per skill; add one only when
     the project actually needs it. Codex does not load these: if a Codex lead needs the same
     procedure, point to the skill file from the `## Project` section.
   - A decision in `docs/decisions/` reaches a lead's context only when it fits the task; a `topic: global`
     line near its top makes it always eligible, still within the packet budget. What a task must follow
     goes in the brief: `decision_refs`, a constraint, or an acceptance criterion.
   - Commit these files: Maestro's lead calls work in git worktrees, so only committed files reach
     them. Reviewers never see this file or the skills: they get a packet with the brief, the change and
     the checks, so a rule a reviewer must check belongs in the brief's constraints or criteria.
     (Whether headless calls load skills is **unverified**; rules in `AGENTS.md` are the dependable
     channel for leads.)
6. **Models [ask].** Real runs cost money. Propose, and wait for approval of: a `model_id` (and
   `effort`) for each role the plans will use in `orchestration/models.yaml`;
   `[adapters] mode = "real"`; and limits under `[review]` (`max_real_calls`, `max_usd`,
   `timeout_seconds`). Each role's effort needs an `effort_map` entry, or its real calls are blocked
   (README.md "Models" has a setup that has run for real). Never switch to `"real"` without that
   approval.
7. **Slack approvals [ask, optional].** If the human wants to answer questions from their phone, follow
   [slack.md](slack.md).
8. **Commit** the configuration. Pushing or creating a remote needs explicit approval **[ask]**.
