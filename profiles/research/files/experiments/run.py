"""Entry point of the `analysis` check (orchestration/config.toml). Runs every experiments/e_<id>.py in name
order; each module has `run(out_dir: pathlib.Path) -> dict` returning its metrics (numbers or short strings)
and may write figures or tables into out_dir/<id>/. Writes $MAESTRO_OUTPUT_DIR/metrics.json with every
metric as `e_<id>__<name>` plus the environment (experiments/maestro_env.py). Exits non-zero if an experiment fails.
Run it by hand with MAESTRO_OUTPUT_DIR set to any empty directory."""
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from maestro_env import environment  # noqa: E402


def main() -> int:
    out = Path(os.environ["MAESTRO_OUTPUT_DIR"])
    metrics = environment(HERE.parent)
    for path in sorted(HERE.glob("e_*.py")):
        eid = path.stem  # e_<id>: a metric name must start with a letter
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        (out / eid).mkdir(parents=True, exist_ok=True)
        for name, value in mod.run(out / eid).items():
            metrics[f"{eid}__{name}"] = value
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2, sort_keys=True) + "\n", "utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
