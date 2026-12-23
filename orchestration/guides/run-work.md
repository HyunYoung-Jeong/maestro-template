# Running a piece of work

If the work continues or changes something a run already did, read "Continue or follow up" below first.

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
   - A stop because a budget ran out: see "When a budget runs out" below.
5. `./dev/flow metrics <run_id>` writes `metrics.json`. Report the result with its label.
6. A run never changes the human's branch: the reviewed result is on `maestro/<run_id>/<task>`
   (`maestro/<run_id>/integration` in `parallel` mode). Show the diff and merge it only with the
   human's approval **[ask]**. `done` means that this commit passed the registered checks and the required
   reviews with no finding left that needs a fix, or that a person dismissed what was left. It does not mean
   merged: report the two separately.

## Continue or follow up
`new` always creates another run, also for the same topic. Look for an existing one first: `ls .maestro/runs/`,
then `./dev/flow status <run_id>` (topic, state, `base_sha`, next command).
- **Any other state than `done` or `cancelled`:** go on with that run, not a second one for the same work: `drive`
  it, or use its `next_command` if it waits for a decision or was interrupted. A changed brief or plan is submitted
  to the same run as its next version (refused in `needs_decision` and `interrupted`: settle that first).
- **`done` or `cancelled`:** the run is closed for good, so a change needs a new run. First run
  `./dev/flow metrics <run_id>` and read the final candidate SHA in `.maestro/runs/<run_id>/result.md`.
  `git merge-base --is-ancestor <candidate_sha> HEAD` exits 0 if your branch already contains it (a squash
  merge does not show).

The base of a new run is the commit at `HEAD` of the checkout where you call `new`. There is no option for
another base, and uncommitted changes are not in it. To build on a candidate that is not merged, do not merge
it into `main` first; start a branch at it:
```bash
git status --short                        # not empty: see "Keep what is there"
git switch -c <new-branch> <candidate_sha>
./dev/flow new --topic <short-name>       # the printed base_sha must be <candidate_sha>
```
- Never switch to or commit on `maestro/<run_id>/<task>` itself: it holds the candidate as it was reviewed.
- Settings in `orchestration/` are read from the checkout, so do not switch branches while a run is driving.
  Tell the human which branch the checkout is on, and switch back when the follow-up has ended.
- The new run repeats the checks, but its reviewers see only the diff since its base and the files it changes.
  Its `done` does not cover findings or missing reviews of the old candidate: name them in the new brief.
- Its result contains the old candidate's commits, so merging it merges both. Show the whole diff
  (`git diff main...maestro/<new_run_id>/<task>`) when you ask.

**Keep what is there.** Uncommitted changes, in the checkout or in a run's worktree
(`git -C .maestro/worktrees/<run_id>/<task> status --short`), are not yours: ask before you commit, stash or
discard them **[ask]**. `.maestro/` is ignored by git and holds the only copy of a run's logs, metrics and
reviews. Do not delete it (`git clean -x` would), a run's worktree or a `maestro/` branch without approval
**[ask]**.

## When a budget runs out
The run stops in `needs_decision` with a question. Two separate limits can cause it:

| limit | set in | counts | reason in the stop | option in the question |
|---|---|---|---|---|
| review budget | the plan's `budget` | review rounds and planned review calls, per plan version | `review_budget_exhausted`, `checks_fix_budget_exhausted` | one more review round |
| real model calls | `[review] max_real_calls` (default 6 per run) | every real call: leads, reviewers, specialists, retries | `real_call_cap` | 3 more real calls |

One more review round does not raise the cap on real calls: it needs a lead call for the fix and a call per
review slot, so the run may stop again at `real_call_cap`. Say so when you ask.

What the human can choose:
- **One more round** (or more calls): for this run only. After `drive`, the lead fixes the open findings and the
  new candidate is checked and reviewed. It may still end with findings.
- **Hold:** nothing runs and nothing is lost. The run stays in `needs_decision`, `drive` does not move it, and the
  same question can be answered later. Hold is neither an end nor an acceptance.
- **Cancel** (`./dev/flow cancel <run_id>`, not an option in the question): ends the run for good. Its questions
  close and it cannot be resumed; only a new run can go on. Its branch, worktree and records stay.

None of these accepts the candidate with its open findings. If the human merges it anyway, report an unfinished
run whose candidate was merged by their decision, not a `done` run.

Ask **[ask]**: show the open findings, the rounds used (`./dev/flow report <run_id>`), what each choice costs or
closes, and the one you recommend. Take the option ids from `./dev/flow questions <run_id>` and answer with
`{"choice": "<id>"}` or `{"hold": true}` through `decide --question`. Without a clear answer, leave the question
open; never hold, cancel or add budget (a new plan version counts its rounds from zero) on your own.
