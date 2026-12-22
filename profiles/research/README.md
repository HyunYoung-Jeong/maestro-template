# Research profile

An overlay for projects that run data analyses and numerical experiments through Maestro. It adds
conventions only; the runtime is the same.

**Runtime.** The profile uses runtime features added after maestro 0.5.0 (check `outputs`, `data`, `reproduce` and `detached`, review
`focus`, `[context] extra_dirs`; ADR-0022 to ADR-0026 of the maestro repository). Until a released
runtime with them is pinned in `orchestration/config.toml`, use `./dev/bootstrap --dev <maestro checkout>`.
With the 0.5.0 pin, `submit` refuses the profile's review policy (`focus` is an unknown key there).

**Apply it once**, right after creating the project from the template, then commit:
```bash
python3 profiles/research/apply.py
git add -A && git commit -m "Apply the research profile"
```
It copies `files/` into the project (it replaces only `orchestration/review-policy.yaml` and stops
before writing anything if another file already exists), appends `config.append.toml` to
`orchestration/config.toml` and `AGENTS.append.md` to `AGENTS.md`. Running it twice is refused.

What it adds:
| file | purpose |
|---|---|
| `orchestration/guides/research.md` | how to plan and run an experiment: brief conventions, scripts only, exploratory vs confirmatory |
| `orchestration/review-policy.yaml` | an `analysis` class for `experiments/` and `src/analysis/`: an extra blind review and methodological focus lines |
| `experiments/run.py`, `experiments/maestro_env.py` | the entry point of the `analysis` check: runs every experiment module and writes `metrics.json` with the environment |
| `docs/experiments/README.md` | the experiment ledger: one `.md` per experiment |
| `[checks.analysis]`, `[context] extra_dirs` | the check with outputs; the ledger reaches the leads' context |
