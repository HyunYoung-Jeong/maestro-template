"""The environment an analysis ran in, as flat metrics (names are identifiers; values numbers or strings)."""
import hashlib
import platform
import sys
from pathlib import Path

LOCK_FILES = ("uv.lock", "poetry.lock", "pdm.lock", "requirements.txt", "environment.yml", "Pipfile.lock")


def environment(root: Path = Path(".")) -> dict:
    env = {"env_python": platform.python_version(), "env_platform": platform.platform()[:200],
           "env_implementation": sys.implementation.name}
    for name in LOCK_FILES:
        p = root / name
        if p.is_file():
            env["env_lock_file"] = name
            env["env_lock_sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
            break
    return env
