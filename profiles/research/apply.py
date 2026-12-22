#!/usr/bin/env python3
"""Apply the research profile once: copy files/ into the project, append config.append.toml to
orchestration/config.toml and AGENTS.append.md to AGENTS.md. Checks everything before writing anything."""
import shutil
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPLACES = {"orchestration/review-policy.yaml"}  # the template's default policy: the profile's replaces it
MARK = "# --- research profile ---"


def main() -> int:
    config, agents = ROOT / "orchestration" / "config.toml", ROOT / "AGENTS.md"
    if MARK in config.read_text("utf-8"):
        sys.exit("research profile: already applied (orchestration/config.toml has its section)")
    files = [p for p in sorted((HERE / "files").rglob("*")) if p.is_file() and "__pycache__" not in p.parts]
    for src in files:
        rel = src.relative_to(HERE / "files").as_posix()
        dst = ROOT / rel
        if (dst.exists() or dst.is_symlink()) and (rel not in REPLACES or not dst.is_file()):
            sys.exit(f"research profile: {rel} already exists; move it aside or merge it by hand")
        if bad := next((q for q in dst.parents if q != ROOT and ROOT in q.parents and
                        (q.is_symlink() or (q.exists() and not q.is_dir()))), None):
            sys.exit(f"research profile: {bad.relative_to(ROOT)} is not a directory")
    if not agents.is_file():
        sys.exit("research profile: AGENTS.md is missing")
    new_agents = agents.read_text("utf-8") + (HERE / "AGENTS.append.md").read_text("utf-8")
    new_config = config.read_text("utf-8") + (HERE / "config.append.toml").read_text("utf-8")
    try:
        tomllib.loads(new_config)
    except tomllib.TOMLDecodeError as e:
        sys.exit(f"research profile: orchestration/config.toml would not be valid TOML ({e}); "
                 "a [checks.analysis] or [context] table there already? Merge config.append.toml by hand")
    for src in files:
        dst = ROOT / src.relative_to(HERE / "files")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    config.write_text(new_config, "utf-8")
    agents.write_text(new_agents, "utf-8")
    print(f"research profile applied: {len(files)} files, config.toml and AGENTS.md extended; commit them")
    return 0


if __name__ == "__main__":
    sys.exit(main())
