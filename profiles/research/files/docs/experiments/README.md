# Experiment ledger

One file per experiment, `E-NNN-<slug>.md`, written by the lead in the same task as the experiment's
code (`experiments/e_<id>.py`). These files reach later tasks' context (`[context] extra_dirs`), so the
project remembers what was tried, including what did not work.

Each entry has:
- **Hypothesis** and the **procedure fixed in advance** (data, split, metric, test, tolerance), copied
  from the brief.
- **Setup**: the check that ran it (`analysis`), seed(s), data id and hash if the data is registered.
- **Results**: each number with its metric name in the check's `metrics.json`
  (`e_<id>__<name>`, cited as `validation.results.<i>.metrics.e_<id>__<name>`), never a number typed by hand.
- **Verdict**: supported, not supported, or inconclusive, and any deviation from the procedure. A
  negative result is a finished experiment.
