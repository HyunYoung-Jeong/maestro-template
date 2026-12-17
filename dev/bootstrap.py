"""Install the Maestro runtime this project is pinned to. Python 3.11+ standard library only.
Run it through the ./dev/bootstrap trampoline (`python3 -I`), never directly.

  ./dev/bootstrap               install the [runtime] pin of orchestration/config.toml (.maestro/toolenv)
  ./dev/bootstrap --dev PATH    editable install of a local maestro checkout (.maestro/toolenv-dev, the dev
                                override; the pin is not changed). MAESTRO_RUNTIME_DEV=PATH does the same
                                when no option is given.
  ./dev/bootstrap --release     make sure the pin install works, then turn the dev override off

Layout: `.maestro/toolenv` is a symlink to a versioned venv `.maestro/toolenv.d/<rev>-<n>` (and
`toolenv-dev` to `toolenv-dev.d/dev-<n>`). A new venv is built as `<...>-<n>.new` and verified there:
each installed version and source commit (PEP 610 direct_url.json), the pinned repository URL and
schema versions, every installed file in RECORD, and an import of every runtime module plus a CLI run.
Only then is it renamed and the symlink switched with one os.replace, so ./dev/flow (which resolves
the link once) always sees a complete install. Older targets are deleted only after the switched-in
venv runs. An exclusive lock on .maestro/bootstrap.lock serialises bootstraps; the next run repairs an
interrupted one. pip, git and venv run isolated from this working tree: `python -I`, a scratch cwd,
and no PYTHON* or PIP_* variables except index, proxy and certificate settings (relative paths in
those are resolved against the directory bootstrap was started from).

Failures are reported as a permission, network or pin error, or as "other". Only your existing git
credentials are used; credentials, query strings and fragments of URLs are never printed.
"""

import argparse
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import venv
from pathlib import Path
from urllib.parse import urlsplit

if sys.version_info < (3, 11):
    sys.exit("bootstrap: Python 3.11 or newer is required (found %s)" % sys.version.split()[0])

import tomllib  # noqa: E402  (3.11+)

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / ".maestro"
CONFIG = ROOT / "orchestration" / "config.toml"
PACKAGES = (("maestro-runtime", ""), ("maestro-memory-interface", "packages/memory-interface"),
            ("maestro-semantic-memory", "packages/semantic-memory"))
SCHEMA_KINDS = ("brief", "plan")
# pip settings a user may need (an offline mirror, a proxy, a CA bundle); every other PIP_* is dropped
PIP_KEEP = ("PIP_INDEX_URL", "PIP_EXTRA_INDEX_URL", "PIP_FIND_LINKS", "PIP_NO_INDEX", "PIP_TRUSTED_HOST",
            "PIP_CERT", "PIP_CLIENT_CERT", "PIP_PROXY", "PIP_RETRIES", "PIP_TIMEOUT")
PIP_PATHS = ("PIP_INDEX_URL", "PIP_EXTRA_INDEX_URL", "PIP_FIND_LINKS", "PIP_CERT", "PIP_CLIENT_CERT")
EXIT = {"other": 1, "permission": 3, "network": 4, "pin": 5}
# checked in this order: a connection failure wins over git's generic "Could not read from remote"
NETWORK = ("could not resolve host", "failed to connect", "timed out", "connection refused",
           "connection reset", "connection closed", "network is unreachable", "no route to host",
           "temporary failure in name resolution")
# recognised "repository missing or not readable" messages: git over https and ssh, and git's own
# "Could not read from remote repository" (also printed for an unreadable local repository)
PERMISSION = ("authentication failed", "could not read username", "repository not found",
              "permission denied (publickey)", "returned error: 401", "returned error: 403",
              "http 401", "http 403", "could not read from remote repository")
PIN = ("not our ref", "did not match any", "not a tree", "unable to read tree", "bad object",
       "couldn't find remote ref", "no such commit")
HELP = {"permission": "The repository does not exist or you cannot read it. Check access with "
                      "`git ls-remote <url>`; for SSH load your key, for HTTPS run `gh auth login`. "
                      "Bootstrap uses only your existing git credentials.",
        "network": "Check your network connection, then run ./dev/bootstrap again.",
        "pin": "Fix [runtime] in orchestration/config.toml (git, rev = full 40-hex commit SHA, "
               "version = that commit's maestro-runtime version, schemas = {brief = N, plan = N} that "
               "runtime reads), then run ./dev/bootstrap again.",
        "other": "See the output above."}
# run by the venv's python -I: every runtime module imports, and every file in RECORD exists
# (RECORD is read directly: Distribution.files silently skips missing files on Python 3.12+)
CHECK = r"""import csv, importlib, json, pkgutil, sys
from importlib import metadata
import maestro, memory_interface, semantic_memory, yaml, fastjsonschema
for pkg in (maestro, memory_interface, semantic_memory):
    for m in pkgutil.walk_packages(pkg.__path__, pkg.__name__ + "."):
        importlib.import_module(m.name)
missing = []
for name in json.loads(sys.argv[1]):
    d = metadata.distribution(name)
    for row in csv.reader((d.read_text("RECORD") or "").splitlines()):
        if row and not d.locate_file(row[0]).exists():
            missing.append(row[0])
if missing:
    sys.exit("installed files are missing: " + ", ".join(missing[:5]))
"""
VERIFY = r"""import json, re, sys
from importlib import metadata, resources
out = {}
for name in json.loads(sys.argv[1]):
    try:
        d = metadata.distribution(name)
    except metadata.PackageNotFoundError:
        out[name] = None
        continue
    raw = d.read_text("direct_url.json")
    out[name] = {"version": d.version, "direct_url": json.loads(raw) if raw else None}
schemas = {}
for f in resources.files("maestro").joinpath("schemas").iterdir():
    m = re.fullmatch(r"(brief|plan)-v(\d+)\.schema\.json", f.name)
    if m:
        schemas.setdefault(m[1], []).append(int(m[2]))
out["_schemas"] = schemas
print(json.dumps(out))
"""
NAMES = json.dumps([n for n, _ in PACKAGES])
SECRET_PARTS = []  # userinfo / query / fragment of the pinned URL: scrubbed from every message


# --- shared with maestro src/maestro/install.py: keep these two functions identical -------------
def redact(text):
    """Hide the userinfo, query and fragment of every URL-like token (`scheme://` up to whitespace).
    Each token is parsed with urlsplit, so quotes or extra @ inside the userinfo cannot end it early."""
    def one(m):
        token = m[0]
        try:
            u = urlsplit(token)
        except ValueError:
            return token.split("://", 1)[0] + "://***"
        netloc = "***@" + u.netloc.rpartition("@")[2] if "@" in u.netloc else u.netloc
        return (f"{u.scheme}://{netloc}{u.path}" + ("?***" if "?" in token[len(u.scheme) + 3:] else "")
                + ("#***" if "#" in token else ""))
    return re.sub(r"[A-Za-z][A-Za-z0-9+.-]*://\S+", one, text)


def normalize_url(url):
    """A comparable repository URL. Always drop a `git+` prefix, the query, the fragment and one
    trailing slash. Only for http(s), where userinfo is a credential, drop the userinfo; and only for
    http(s) on github.com, gitlab.com or bitbucket.org, which serve `x` and `x.git` alike, drop a
    trailing `.git`. Everything else is compared exactly (ssh and scp-style users, file paths, .git)."""
    url = url.strip()
    url = re.split(r"[?#]", url[4:] if url.startswith("git+") else url, maxsplit=1)[0]
    url = url[:-1] if url.endswith("/") else url
    m = re.match(r"(https?)://(?:[^/]*@)?([^/]*)(.*)", url, re.I)
    if not m:
        return url
    host, path = m[2], m[3]
    if host.lower().split(":")[0] in ("github.com", "gitlab.com", "bitbucket.org") and path.endswith(".git"):
        path = path[:-4]
    return f"{m[1].lower()}://{host}{path}"
# --- end of shared functions ---------------------------------------------------------------------


class Fail(Exception):
    def __init__(self, kind, message, output=""):
        super().__init__(message)
        self.kind, self.output = kind, output


def say(msg):
    msg = redact(msg)
    for part in SECRET_PARTS:  # e.g. git printing a rewritten local path that kept the query string
        msg = msg.replace(part, "***")
    print(msg, file=sys.stderr, flush=True)


def clean_env(cwd):
    """No PYTHON*/PIP_* leaks (relative pip paths resolved against cwd); never prompt for
    credentials; English git messages for classification."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("PYTHON") and (not k.startswith("PIP_") or k in PIP_KEEP)}
    for k in PIP_PATHS:
        if env.get(k):
            env[k] = " ".join(v if "://" in v or os.path.isabs(v) else os.path.join(cwd, v) for v in env[k].split())
    return {**env, "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C", "LANGUAGE": ""}


def run(argv):
    try:
        p = subprocess.run([str(a) for a in argv], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    except OSError as e:  # e.g. an interpreter that is not executable
        return 126, f"{argv[0]}: {e}"
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def classify(output):
    low = output.lower()
    for kind, needles in (("network", NETWORK), ("permission", PERMISSION), ("pin", PIN)):
        if any(s in low for s in needles):
            return kind
    return "other"


def read_pin():
    try:
        pin = tomllib.loads(CONFIG.read_text("utf-8")).get("runtime")
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise Fail("pin", f"cannot read {CONFIG.name}: {e}") from None
    if not isinstance(pin, dict):
        raise Fail("pin", "orchestration/config.toml has no [runtime] table")
    git, rev, version, schemas = pin.get("git"), pin.get("rev"), pin.get("version"), pin.get("schemas")
    if not isinstance(git, str) or not git or git.startswith("-"):
        raise Fail("pin", f"[runtime] git must be a repository URL, not {git!r}")
    m = re.match(r"[A-Za-z][A-Za-z0-9+.-]*://([^/?#]*)@", git)
    SECRET_PARTS.extend(p for p in (m and m[1], *re.findall(r"[?#]([^?#]+)", git)) if p)
    if not isinstance(rev, str) or not re.fullmatch(r"[0-9a-f]{40}", rev) or rev == "0" * 40:
        raise Fail("pin", f"[runtime] rev must be a full 40-hex commit SHA, not {rev!r} (the template ships "
                          "a placeholder until a maestro commit is pinned)")
    if not isinstance(version, str) or not version:
        raise Fail("pin", "[runtime] version must be the exact maestro-runtime version")
    if (not isinstance(schemas, dict) or sorted(schemas) != sorted(SCHEMA_KINDS)
            or any(type(v) is not int for v in schemas.values())):
        raise Fail("pin", f"[runtime] schemas must be exactly {{brief = N, plan = N}} with integer versions, "
                          f"not {schemas!r}")
    extras = pin.get("extras", [])
    if not isinstance(extras, list) or not all(isinstance(x, str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]*", x)
                                               for x in extras):
        raise Fail("pin", f"[runtime] extras must be a list of extra names such as [\"slack\"], not {extras!r}")
    return {"git": git, "rev": rev, "version": version, "schemas": schemas, "extras": sorted(set(extras))}


def config_extras():
    """The pin's extras for a dev install; [] when the config or the pin is unreadable."""
    try:
        extras = tomllib.loads(CONFIG.read_text("utf-8")).get("runtime", {}).get("extras", [])
    except (OSError, tomllib.TOMLDecodeError, AttributeError):
        return []
    return sorted({x for x in extras if isinstance(x, str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]*", x)}) \
        if isinstance(extras, list) else []


EXTRAS_CHECK = r"""
import importlib.metadata as md, json, re, sys
want, dist = json.loads(sys.argv[1]), md.distribution("maestro-runtime")
known = set(dist.metadata.get_all("Provides-Extra") or [])
for x in want:
    if x not in known:
        print(f"runtime has no extra {x!r} (it has {sorted(known)})"); sys.exit(0)
    for req in dist.requires or []:
        if re.search(r"extra\s*==\s*['\"]" + re.escape(x) + r"['\"]", req):
            name = re.match(r"[A-Za-z0-9._-]+", req).group(0)
            try:
                md.distribution(name)
            except md.PackageNotFoundError:
                print(f"{name} (extra {x!r}) is not installed"); sys.exit(0)
"""


def extras_problem(env, extras):
    if not extras:
        return None
    code, out = run([python(env), "-I", "-c", EXTRAS_CHECK, json.dumps(extras)])
    return out.strip() or None if code == 0 else "cannot check the runtime extras"


def python(env):
    return env / "bin" / "python"


def usable(env):
    """Every runtime module imports, every installed file exists, and the CLI module runs."""
    return (python(env).exists() and run([python(env), "-I", "-c", CHECK, NAMES])[0] == 0
            and run([python(env), "-I", "-m", "maestro.cli", "--help"])[0] == 0)


def installed(env):
    code, out = run([python(env), "-I", "-c", VERIFY, NAMES])
    return json.loads(out) if code == 0 else None


def pin_problem(env, pin):
    """None when env is usable and holds every package from git+pin.git@pin.rev, the pinned runtime
    version, and a runtime that reads the pinned schema versions."""
    if not usable(env):
        return "the runtime does not import or run"
    found = installed(env)
    if found is None:
        return "cannot read the installed packages"
    for name, _ in PACKAGES:
        d = found.get(name)
        if d is None:
            return f"{name} is not installed"
        du = d["direct_url"] or {}
        vcs = du.get("vcs_info") or {}
        if vcs.get("vcs") != "git" or vcs.get("commit_id") != pin["rev"]:
            return f"{name} came from commit {vcs.get('commit_id')}, not the pinned rev {pin['rev']}"
        if normalize_url(du.get("url", "")) != normalize_url(pin["git"]):
            return f"{name} came from {du.get('url')}, not {pin['git']}"
    version = found["maestro-runtime"]["version"]
    if version != pin["version"]:
        return f"commit {pin['rev']} has maestro-runtime {version}, but the pin says version {pin['version']}"
    for kind in SCHEMA_KINDS:
        have = found["_schemas"].get(kind, [])
        if pin["schemas"][kind] not in have:
            return (f"runtime {version} does not read {kind} schema v{pin['schemas'][kind]} (it reads {have}): "
                    "migrate the project or pin another runtime")
    return extras_problem(env, pin.get("extras", []))


def remove(path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def slots(name):
    return STATE / f"{name}.d"


def serial(path):
    m = re.search(r"-(\d+)(?:\.new)?$", path.name)
    return int(m[1]) if m else -1


def current(name):
    link = STATE / name
    return Path(os.path.realpath(link)) if link.is_symlink() and link.exists() else None


def point(name, target):
    """Switch .maestro/<name> to target in one step: a new symlink os.replace'd over the old one."""
    link, tmp = STATE / name, STATE / f".{name}.link"
    remove(tmp)
    os.symlink(os.path.relpath(target, STATE), tmp)
    if link.exists() and not link.is_symlink():  # a venv from before the <name>.d layout
        link.rename(slots(name) / f"legacy-{1 + max(map(serial, slots(name).iterdir()), default=0)}")
    os.replace(tmp, link)


def prune(name, keep):
    for p in slots(name).iterdir():
        if p != keep:
            remove(p)


def recover(name):
    """Repair what an interrupted run left: delete half-built *.new venvs; finish an interrupted
    prune when the active venv is usable; otherwise switch to the newest other usable venv."""
    d = slots(name)
    remove(STATE / f".{name}.link")
    if not d.is_dir():
        return
    for p in d.glob("*.new"):
        remove(p)
    cur = current(name)
    if cur is not None and usable(STATE / name):
        prune(name, cur)
        return
    for cand in sorted((p for p in d.iterdir() if p != cur), key=serial, reverse=True):
        if usable(cand):
            point(name, cand)
            prune(name, cand)
            say(f"restored .maestro/{name} -> {name}.d/{cand.name} (the active install did not run)")
            return


def build(name, tag, populate, verify, kind):
    """Build <name>.d/<tag>-<n>.new, verify it there, rename it to <tag>-<n>, switch the symlink, and
    delete the older venvs once the switched-in one runs."""
    d = slots(name)
    d.mkdir(exist_ok=True)
    final = d / f"{tag}-{1 + max(map(serial, d.iterdir()), default=0)}"
    new = final.with_name(final.name + ".new")
    try:
        venv.EnvBuilder(with_pip=True, clear=True).create(new)
        populate(new)
        problem = verify(new)
        if problem:
            raise Fail(kind, problem)
        for script in (new / "bin").iterdir():  # console scripts: point their shebang at the final path
            if script.is_file() and not script.is_symlink():
                data = script.read_bytes()
                if data.startswith(f"#!{new}/".encode()):
                    script.write_bytes(data.replace(str(new).encode(), str(final).encode(), 1))
        new.rename(final)
    except BaseException:
        remove(new)
        raise
    prev = current(name)
    point(name, final)
    if not usable(STATE / name):
        if prev is not None and prev.exists():
            point(name, prev)
        else:
            remove(STATE / name)
        remove(final)
        raise Fail("other", f"the new .maestro/{name} did not run after the switch; the previous one was kept")
    prune(name, final)


def pip_install(env, args, context):
    code, out = run([python(env), "-I", "-m", "pip", "--disable-pip-version-check", "--no-input",
                     "install", "-q", *args])
    if code != 0:
        raise Fail(classify(out), f"pip install failed ({context})", out)


def check_access(url):
    code, out = run(["git", "ls-remote", url, "HEAD"])
    if code != 0:
        raise Fail(classify(out), f"cannot read the runtime repository {url}", out)


def install_pin(pin):
    env = STATE / "toolenv"
    if pin_problem(env, pin) is None:
        say(f"runtime {pin['version']} @ {pin['rev']} is already installed in .maestro/toolenv")
        return
    check_access(pin["git"])
    say(f"installing maestro-runtime {pin['version']} from {pin['git']} @ {pin['rev']}")
    extra = f"[{','.join(pin['extras'])}]" if pin.get("extras") else ""
    reqs = [f"{n}{'' if sub else extra} @ git+{pin['git']}@{pin['rev']}" + (f"#subdirectory={sub}" if sub else "")
            for n, sub in PACKAGES]
    try:
        build("toolenv", pin["rev"][:12], lambda new: pip_install(new, reqs, f"git+{pin['git']}@{pin['rev']}"),
              lambda new: pin_problem(new, pin), "pin")
    except Fail:
        if usable(env):
            say("the previous install was kept")
        raise
    say(f"installed: maestro-runtime {pin['version']} @ {pin['rev']} (pin). Next: ./dev/flow doctor")


def install_dev(src):
    if not (src / "pyproject.toml").is_file():
        raise Fail("other", f"{src} is not a maestro checkout (no pyproject.toml)")
    say(f"installing the dev override from {src} (editable; the pin is not changed)")

    def verify(new):
        if not usable(new):
            return f"the editable runtime from {src} does not import or run"
        du = ((installed(new) or {}).get("maestro-runtime") or {}).get("direct_url") or {}
        if not (du.get("dir_info") or {}).get("editable") or du.get("url") != src.as_uri():
            return f"maestro-runtime is not an editable install of {src}"
        return extras_problem(new, extras)

    extras = config_extras()
    extra = f"[{','.join(extras)}]" if extras else ""
    args = [x for _, sub in PACKAGES for x in ("-e", str(src / sub) if sub else f"{src}{extra}")]
    try:
        build("toolenv-dev", "dev", lambda new: pip_install(new, args, f"editable {src}"), verify, "other")
    except Fail:
        if usable(STATE / "toolenv-dev"):
            say("the previous dev override was kept")
        raise
    say(f"dev override on: {src}. ./dev/flow now runs it; ./dev/bootstrap --release returns to the pin")


def release():
    install_pin(read_pin())  # the pin install must work before the override goes away
    link = STATE / "toolenv-dev"
    try:
        remove(link)
        remove(slots("toolenv-dev"))
    except OSError as e:
        raise Fail("other", f"could not remove the dev override .maestro/toolenv-dev: {e}") from None
    if link.exists() or link.is_symlink():
        raise Fail("other", "could not remove the dev override .maestro/toolenv-dev")
    say("dev override off: ./dev/flow runs the pin install")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="dev/bootstrap", description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--dev", metavar="PATH", help="editable install of a local maestro checkout (dev override)")
    g.add_argument("--release", action="store_true", help="use the pin install and turn the dev override off")
    args = ap.parse_args(argv)
    dev = args.dev or (None if args.release else os.environ.get("MAESTRO_RUNTIME_DEV"))
    dev = Path(dev).expanduser().resolve() if dev else None  # before leaving the caller's cwd
    env = clean_env(os.getcwd())  # for every child process, including venv's ensurepip
    os.environ.clear()
    os.environ.update(env)
    STATE.mkdir(exist_ok=True)
    scratch = tempfile.mkdtemp(prefix="maestro-bootstrap-")
    os.chdir(scratch)  # no project-local module can shadow pip, venv or ensurepip
    try:
        with open(STATE / "bootstrap.lock", "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)  # one bootstrap at a time; released when the file closes
            for name in ("toolenv", "toolenv-dev"):
                recover(name)
            if dev:
                install_dev(dev)
            elif args.release:
                release()
            else:
                install_pin(read_pin())
                if (STATE / "toolenv-dev").exists():
                    say("note: the dev override (.maestro/toolenv-dev) is still on; ./dev/bootstrap --release "
                        "turns it off")
        return 0
    except Fail as e:
        if e.output:
            say("\n".join(e.output.strip().splitlines()[-15:]))
        say(f"bootstrap: {e.kind} error: {e}")
        say(HELP[e.kind])
        return EXIT[e.kind]
    finally:
        os.chdir(ROOT)
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
