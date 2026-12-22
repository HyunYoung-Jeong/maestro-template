# Running a piece of work

1. Write the request as plain text (see `orchestration/examples/request.md`), then
   `./dev/flow new --topic <short-name>` (prints `run_id`) and
   `./dev/flow attach-request <run_id> --file <request.md>`. Keep the request, brief and plan out of
   git (for example in `.maestro/drafts/`, which is ignored): `submit` freezes its own copies.
2. Write `brief.json` and `plan.json` from `orchestration/examples/` (replace `REPLACE_WITH_RUN_ID`).
   - The brief: goal, acceptance criteria (`given`/`when`/`then`), constraints, the decisions the
     human delegates, and open questions. The reviewer judges only against these criteria: give every
     behaviour that matters (edge cases, errors, invalid input) its own criterion, or name it under
     `delegated_decisions` if the lead may choose.
   - Unsure about something? Settle it yourself first ("Uncertainty" in `AGENTS.md`) and write the
     result into the brief as a criterion, a constraint or a `delegated_decisions` entry.
     `open_questions` is for what is left:
     - `{"id": "OQ-1", "text": "...", "required": true, "options": [{"label": "..."}]}` stops its tasks until
       it is resolved. Maestro may resolve it from the project's documents when they settle it; otherwise it
       goes to the human. Give options when you can; `task_ids` limits it to the tasks it really blocks.
       A decision that only the human may make (spending, scope, anything irreversible) is asked and
       answered before `submit`, not left to the run.
     - The same with `"required": false` only records the question; the work goes on. Put the assumption you made
       in `text`.
     - A plain string counts as required.
   - The plan: `mode` is `claude_lead`, `codex_lead` or `parallel`; each task has an `owner`, a
     `reviewer` from the other provider, and `owned_paths`; `integration.checks` names checks from
     `[checks]`; the budget caps review rounds and calls.
   - For anything non-trivial, show both to the human before submitting **[ask]**.
3. `./dev/flow submit <run_id> --brief brief.json --plan plan.json` validates and freezes them. Fix
   what it rejects; do not work around a validation error.
4. `./dev/flow drive <run_id>` runs implement → independent review → fixes until done or a stop.
   `./dev/flow status <run_id>` shows the state and open questions. To let the human watch, suggest
   `./dev/start --run <run_id>` (tmux panes following Claude's and Codex's calls live, one window per
   run; it never starts a run). A question a run asks is the human's: it is answered with
   `./dev/flow decide <run_id> --question Q-n --file answer.json` or from Slack.
   - For a live view without tmux, the human can run `./dev/flow status <run_id> --watch`: a short, read-only
     summary in Korean that ends with the run. For yourself use plain `status` (JSON).
   - A stop with `evidence_incomplete` is no defect in the code: the execution evidence is missing or damaged,
     or a reviewer reported missing material. Do not change code for it. Show the human the question, which
     lists what is wrong. Its recovery option (retry, or one more review round) checks and reviews the same
     commit again without a lead call. If the question says a worktree holds another commit or uncommitted
     changes, those must be put aside and the named commit restored first: ask before you discard anything
     **[ask]**. Then answer the question and `drive` again.
5. `./dev/flow metrics <run_id>` writes `metrics.json`. Report the result with its label.
6. A run never changes the human's branch: the reviewed result is on `maestro/<run_id>/<task>`
   (`maestro/<run_id>/integration` in `parallel` mode). Show the diff and merge it only with the
   human's approval **[ask]**.
