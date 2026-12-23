# Research runs

For data analyses and numerical experiments. Read `run-work.md` first; this guide adds what differs.

## Exploratory vs confirmatory
- **Explore** outside runs: in a notebook, the studio or an interactive session. Nothing explored is a result.
- **Confirm** through a run: once the question, data, procedure and metric are fixed, the run implements
  the analysis as a script, the `analysis` check executes it, and reviewers check the method. Only what a
  run confirmed goes in the ledger as a result.

## The brief
- State the acceptance criteria as **procedure, not outcome**: "the pre-registered analysis in
  `experiments/e_<id>.py` runs on the fixed split and reports `<metric>` in `metrics.json`", not "accuracy
  is above 0.9". A run that finds no effect is `done`.
- Put the procedure fixed in advance (data, split, metric, test, correction, seeds, tolerance) in the
  brief's constraints, so the reviewers check the analysis against it.
- List what the lead may choose (`delegated_decisions`), for example plot style or code layout.

## The plan
- One task owns `experiments/e_<id>.py`, its ledger entry `docs/experiments/E-<id>-<slug>.md` and any
  helper under `src/analysis/`. `integration.checks` includes `analysis`.
- The lead writes the ledger entry before the checks and reviews of its commit, so it cannot know their outcome.
  Put in the brief's constraints that the entry says `Adoption: pending`.
- Paths under `experiments/` or `src/analysis/` make the task an `analysis` task
  (`orchestration/review-policy.yaml`): the plan needs **two** required review slots from the counterpart,
  one `independent` (level L1) and one `blind` (level L0), each with `phases: ["initial"]`, and
  `budget.max_review_calls` must allow two calls per round.
- The two slots have different jobs. The blind reviewer gets no check results, metrics or claims of the lead, on
  purpose: it judges the method, logic, tests and whether the verification could catch a wrong result. The
  independent reviewer compares the metrics and logs with every criterion. Missing results in the blind review
  are not a defect and need no fix.
- The lead must change files: a task that only runs existing code is still code (the experiment module
  and its ledger entry); a lead call that changes nothing stops the run.

## The code
- Scripts only (`.py`; a notebook only as a jupytext `.py` file). No hidden state, no manual steps.
- An experiment module `experiments/e_<id>.py` has `run(out_dir) -> dict` and returns its metrics:
  identifier names (no dots), numbers or short strings. Write figures and tables into `out_dir`. Fix every
  seed and return it as a metric.
- `experiments/run.py` (the `analysis` check) runs every module and writes `metrics.json` with the
  environment (`experiments/maestro_env.py`: Python, platform, lock file hash). The runtime hashes every
  output file and shows the independent reviewer the metrics and the file list, never the files themselves.
- Data is read from an absolute path outside the repository. Checks run in a separate checkout of the
  candidate commit, so a git-ignored `data/` folder of your own checkout is not there. Never commit raw
  data, and never put private or personal data in a prompt, the brief, a ledger entry or a metric.

## Data
- Register each input once in `orchestration/data.toml` (`[data.<id>]` with `path`, `sha256` from
  `./dev/flow data --hash PATH`, `sensitivity = "public"` or `"private"`), and list it on the check
  (`data = ["<id>"]`). The check reads it from `$MAESTRO_DATA_<ID>`; an experiment module reads that
  variable, never a hard-coded path.
- `submit` freezes the registered hashes. A check whose data changed does not run, and one that changes its
  data fails: re-register (new hash) only with the human's approval **[ask]**, and record why in the ledger.
- A check that reads `private` data never shows its log to a model; only its metrics leave. Choose metrics
  that reveal no individual record.

## Reproduction
- A result that must reproduce gets `reproduce = {runs = 3, tolerance = {e_001__mean = 1e-9}}` on its
  check: the runtime runs it 3 times with `$MAESTRO_REPLICATE` = 1, 2, 3 and fails it when a metric's spread
  exceeds its tolerance. A module that should vary across replicates derives its seed from that variable
  and returns it; one that must not ignores it.
- The check record has `replicates` (each run's status, log, output files) and `reproduction` (per metric: the
  values, their spread, the tolerance and `ok`). The independent reviewer gets both. `result.md` shows only the
  first replicate's metrics; the others are in the `metrics.json` files under
  `.maestro/runs/<run_id>/validations/<candidate_id>/`.
- Only a metric with a tolerance is tested; without one, `ok` is null and the spread is only recorded. Give
  every metric that the verdict rests on a tolerance, fixed in the brief.
- With fixed seeds this shows that the analysis is deterministic; with seeds from `$MAESTRO_REPLICATE`, that the
  result holds across those seeds. All replicates use one machine and one checkout, so neither is an independent
  replication. Without `reproduce`, write "reproduction: not tested".

## Long runs
- A check that takes hours gets `detached = true` and a `timeout_seconds` that covers it: it runs in its own
  process group and checkout, a stopped `drive` reattaches when it starts again, and `flow cancel` kills it.
- `[compute] budget_seconds` in `config.toml` caps what runs without asking: a check whose
  `timeout_seconds` times its `reproduce.runs` is longer parks the run, and the person approves it for the
  run through the question box (`approve_compute`).

## What each status means
Five separate facts; report each one by its own name. `done` includes passed checks and finished reviews of the final
candidate. Otherwise none implies another.

| fact | where to read it | what it does not say |
|---|---|---|
| run state | `./dev/flow status <run_id>` | `done`: whether the hypothesis holds, or that anything is merged |
| check passed | validation history in `result.md` | that the method is right: checks run before the reviews |
| review result | review history and findings in `result.md` | that the result is true: reviewers judge against the brief |
| code merged | `git merge-base --is-ancestor <candidate_sha> <branch>` | that the result is adopted |
| result adopted | the ledger entry, from the human's decision | that the result is true, or that its code is merged |

## After the run
- The reviewed result is on `maestro/<run_id>/<task>` (`maestro/<run_id>/integration` in `parallel` mode);
  `result.md` lists the final check's metrics.
- Merge it with the human's approval **[ask]**, like any run. Whether the result is adopted is a second question
  **[ask]**: a merge does not answer it.
- Then complete the ledger entry on the human's branch, never on a `maestro/` branch. At least:
  - **Run:** id, state, and whether its model calls were real or fake.
  - **Candidate:** full commit SHA, and the merge commit or "not merged".
  - **Check:** name, validation number, passed or failed; each data id with its hash.
  - **Reproduction:** runs, tolerances and seeds, or "not tested".
  - **Reviews:** the slots that finished, and findings still open or dismissed by a person.
  - **Adoption:** `pending`, `adopted`, `rejected` or `superseded by E-<id>`, with date and reason. Only the
    human's decision changes it from `pending`.
- Adoption is not the verdict: a "not supported" result can be adopted, and a "supported" one rejected.

## Evidence from a cancelled run
`cancel` keeps the records, and a check that passed did pass. Its numbers may be cited, as **unconfirmed**, if:
- after `./dev/flow metrics <run_id>`, `result.md` shows a passed validation of exactly the commit you cite, and no
  damaged record;
- registered data is the same: the hashes frozen in `.maestro/runs/<run_id>/data-v<plan_version>.json` match the
  `current` ones of `./dev/flow data`.

Cite the run id, `cancelled`, the commit SHA, the reviews that are missing and the findings still open. Such
numbers show what the script computed, not that the method was accepted, so they are never `adopted`. A new run
does not take over old validations. To confirm the result, follow up from the candidate ("Continue or follow up" in
`run-work.md`); if the reviews of its method never finished, have the new run change the experiment module or start
from the old base, because reviewers do not see files that the new run leaves unchanged.
