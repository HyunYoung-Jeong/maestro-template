"""Entry point of the `analysis` check (orchestration/config.toml). Runs every experiments/e_<id>.py in name
order; each module has `run(out_dir: pathlib.Path) -> dict` returning its metrics (finite numbers or short
strings) and may write figures or tables into out_dir/e_<id>/. Writes $MAESTRO_OUTPUT_DIR/metrics.json with
every metric as `e_<id>__<name>` plus the environment (experiments/maestro_env.py). Fails on a failing
experiment, a NaN or infinite metric, or two metrics that flatten to the same name.
Run it by hand with MAESTRO_OUTPUT_DIR set to any empty directory."""
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
# this checkout's code first: the check must test the proposed src/, never an installed copy
sys.path[:0] = [str(ROOT / "src"), str(HERE)]
from maestro_env import environment  # noqa: E402


def main() -> int:
    out = Path(os.environ["MAESTRO_OUTPUT_DIR"])
    metrics = environment(ROOT)
    for path in sorted(HERE.glob("e_*.py")):
        eid = path.stem  # e_<id>: a metric name must start with a letter
        spec = importlib.util.spec_from_file_location(eid, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[eid] = mod  # dataclasses and pickling look the module up by name
        spec.loader.exec_module(mod)
        (out / eid).mkdir(parents=True, exist_ok=True)
        for name, value in mod.run(out / eid).items():
            key = f"{eid}__{name}"
            if key in metrics:
                sys.exit(f"run.py: metric {key} is reported twice (rename the experiment or the metric)")
            metrics[key] = value
    text = json.dumps(metrics, indent=2, sort_keys=True, allow_nan=False)  # NaN/inf: fail, not invalid JSON
    (out / "metrics.json").write_text(text + "\n", "utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
