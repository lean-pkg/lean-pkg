"""`lean-pkg palomar verify NAME --pipeline-commit SHA --authorization LABEL [--rev REV] [--config PATH]
[--repo DIR] [--out DIR] [--python PY] [--json]`: run the intake stage of Palomar's own verifier on a package's commit.

Network opt-in. `palomar check` predicts from a pinned subset of Palomar's rules; Palomar's intake is
`scripts/verify_submission.py prepare` (the source cloned from GitHub at the commit, licensee, ORCID, the
formalization contract, the comparator configuration). This runs that program, at the PalomarSubmission
commit given, the way its workflow does, and reports the verdict of the report it writes (LO field report: done
by hand, with these traps):

- `prepare` exits 0 on every path: the verdict is the report (`status` pending and `stage` prepared with no
  errors), never the exit status;
- `requirements.txt` pins the cp311 wheels by hash (the workflow runs Python 3.11): pip on 3.12 refuses
  PyYAML, and `--require-hashes` is never dropped to get past it, so a Python 3.11 is required (`--python`);
- licensee comes from the clone's own Ruby bundle (`bundle install` with `deployment` and `vendor/bundle`);
- `request_id` is twelve lowercase alphanumerics (`lp` and the commit's first ten hex digits here);
- the `authorization_relationship` option is a declaration the submitter makes: there is no default, and
  the label is passed to the verifier, which checks it.

First (LO field report on `commit.not_pushed`): the commit must be on a branch of the package's public GitHub
repository, asked of GitHub (the compare API, against the default branch and then the others), not of local
remote-tracking refs, which a private mirror or a stale fetch can satisfy. `prepare` clones from there, so a
commit it lacks is a Fail before anything is set up.

Nothing is written to the package checkout or the registry. The PalomarSubmission clone, its venv and its
bundle are cached per pipeline commit under `~/.cache/lean-pkg/palomar/<sha>/`; each run's event file, work
directory and report go under `--out` (default `~/.local/state/lean-pkg/palomar-verify/<name>-<commit12>-<UTC
time>/`, outside the repository: a preflight record in it would change the commit you then register). No token
is passed to the verifier. Only `prepare` runs: `execute` needs the pinned bubblewrap (`palomar host-check`)."""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import pathlib
import re
import subprocess

from . import core

PALOMAR_REPO = "https://github.com/PalomarRegistry/PalomarSubmission.git"
PALOMAR_NWO = "PalomarRegistry/PalomarSubmission"
SHA40 = re.compile(r"^[0-9a-f]{40}$")
PYTHON = (3, 11)                    # the workflow's Python; requirements.txt pins its wheels by hash
TIMEOUT = 900
MAX_BRANCHES = 30                   # branches asked after the default one
_SECRET_ENV = re.compile(r"TOKEN|SECRET|PASSWORD|CREDENTIAL", re.I)
# not passed to the venv, pip or the verifier: a leaked PYTHONPATH lets pip see packages outside the venv, so
# --require-hashes can skip a locked one, and lean-pkg's own path must not shadow the verifier's imports
_PY_ENV = ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "VIRTUAL_ENV", "PYTHONSAFEPATH")


def clean_env(extra: dict | None = None) -> dict:
    env = {k: v for k, v in os.environ.items() if not _SECRET_ENV.search(k) and k not in _PY_ENV}
    return {**env, **(extra or {})}


def _run(argv: list[str], cwd=None, env=None, timeout: int = TIMEOUT) -> tuple[int, str]:
    try:
        p = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        return 127, f"{argv[0]}: not found"
    except subprocess.TimeoutExpired:
        return 124, f"{argv[0]}: no answer within {timeout} s"
    return p.returncode, (p.stdout + p.stderr).strip()


def _tail(text: str, n: int = 6) -> str:
    return " | ".join(text.strip().splitlines()[-n:])[:600]


# ---------------------------------------------------------------------------------------------------------
# is the commit on the public repository? (a field report: commit.not_pushed reads local refs)

def on_public_repo(nwo: str, commit: str, fetch) -> dict:
    """{ok, branch, asked, why}: whether `commit` is reachable from a branch of GitHub repository `nwo`, by
    the compare API (`compare/COMMIT...BRANCH` is `ahead` or `identical` exactly when the branch contains it),
    the default branch first. ok None: GitHub did not answer, so nothing is claimed."""
    from . import ci_github
    asked = f"https://github.com/{nwo}"

    def get(path):
        try:
            status, body = fetch(path)
        except ci_github.FetchError as e:
            return None, f"no answer from GitHub ({e.kind})"
        if status != 200:
            return status, None
        return status, json.loads(body)

    st, repo = get(f"/repos/{nwo}")
    if st != 200 or not isinstance(repo, dict):
        why = repo if isinstance(repo, str) else f"HTTP {st} for the repository (missing, private or renamed?)"
        return {"ok": None if st is None else False, "branch": None, "asked": asked, "why": why}
    default = str(repo.get("default_branch") or "main")
    st, branches = get(f"/repos/{nwo}/branches?per_page=100")
    names = [default] + [b.get("name") for b in branches or [] if isinstance(b, dict)
                         and b.get("name") and b.get("name") != default][:MAX_BRANCHES]
    for b in names:
        st, cmp_ = get(f"/repos/{nwo}/compare/{commit}...{b}")
        if st is None:
            return {"ok": None, "branch": None, "asked": asked, "why": cmp_}
        if st == 200 and isinstance(cmp_, dict) and cmp_.get("status") in ("ahead", "identical"):
            return {"ok": True, "branch": b, "asked": asked, "why": f"on branch {b} of {asked}"}
    return {"ok": False, "branch": None, "asked": asked,
            "why": f"commit {commit[:12]} is on no branch of {asked} (asked GitHub: {', '.join(names)}); "
                   f"Palomar clones the commit from there"}


# ---------------------------------------------------------------------------------------------------------
# the PalomarSubmission clone, its venv and its bundle (cached per pipeline commit)

def ensure_clone(root: pathlib.Path, pipeline: str, run=_run, url: str | None = None) -> pathlib.Path:
    url = url or PALOMAR_REPO
    src = root / "src"
    if not (src / ".git").is_dir():
        src.parent.mkdir(parents=True, exist_ok=True)
        rc, out = run(["git", "clone", "-q", "--no-checkout", url, str(src)])
        if rc != 0:
            raise core.Fail(f"palomar verify: could not clone {url}: {_tail(out)}")
    if run(["git", "-C", str(src), "cat-file", "-e", f"{pipeline}^{{commit}}"])[0] != 0:
        rc, out = run(["git", "-C", str(src), "fetch", "-q", "origin", pipeline])
        if rc != 0:
            raise core.Fail(f"palomar verify: --pipeline-commit {pipeline} is not a commit of {url}: {_tail(out)}")
    rc, out = run(["git", "-C", str(src), "checkout", "-q", "--detach", "--force", pipeline])
    head = run(["git", "-C", str(src), "rev-parse", "HEAD"])[1].strip()
    if rc != 0 or head != pipeline:
        raise core.Fail(f"palomar verify: could not check out {pipeline} in {src}: {_tail(out)}")
    return src


def python_version(python: str, run=_run) -> tuple[int, ...] | None:
    rc, out = run([python, "-c", "import sys; print('%d.%d.%d' % sys.version_info[:3])"])
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", out.strip()) if rc == 0 else None
    return tuple(int(x) for x in m.groups()) if m else None


def find_python(given: str | None, run=_run) -> tuple[str, tuple[int, ...]]:
    """The interpreter to build the venv from: --python, else python3.11 on PATH, else a uv-managed 3.11."""
    import shutil
    cands = [given] if given else [shutil.which("python3.11")] + sorted(
        str(p) for p in pathlib.Path.home().glob(".local/share/uv/python/cpython-3.11.*/bin/python3.11"))
    for c in [c for c in cands if c]:
        # the real path: a venv made through a symlink to a uv-managed interpreter (~/.local/bin/python3.11)
        # finds no standard library ("No module named 'encodings'", seen on the lab workstation)
        c = os.path.realpath(c)
        v = python_version(c, run)
        if v and v[:2] == PYTHON:
            return c, v
        if given:
            raise core.Fail(f"palomar verify: --python {given} is {'.'.join(map(str, v)) if v else 'not runnable'}"
                            f", not {PYTHON[0]}.{PYTHON[1]}: requirements.txt pins the cp311 wheels by hash")
    raise core.Fail("palomar verify: no Python 3.11 found (python3.11 on PATH or a uv-managed one); "
                    "`uv python install 3.11`, or pass --python. Palomar's requirements.txt pins the cp311 wheels "
                    "by hash, so another version cannot install them")


def _stamp(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""


def ensure_venv(root: pathlib.Path, src: pathlib.Path, python: str, run=_run) -> pathlib.Path:
    venv = root / "venv"
    marker = venv / ".lean-pkg-requirements.sha256"
    want = _stamp(src / "requirements.txt")
    if marker.is_file() and marker.read_text().strip() == want:
        return venv
    rc, out = run([python, "-m", "venv", "--clear", str(venv)], env=clean_env())
    if rc != 0:
        raise core.Fail(f"palomar verify: could not make a venv with {python}: {_tail(out)}")
    rc, out = run([str(venv / "bin" / "python"), "-m", "pip", "install", "--disable-pip-version-check",
                   "--require-hashes", "--no-deps", "-r", str(src / "requirements.txt")], env=clean_env())
    if rc != 0:
        raise core.Fail(f"palomar verify: pip refused PalomarSubmission's requirements.txt (hash-pinned): {_tail(out)}")
    marker.write_text(want + "\n")
    return venv


def bundled_with(lock: pathlib.Path) -> str | None:
    """The bundler version a Gemfile.lock names (its `BUNDLED WITH` section), else None."""
    m = re.search(r"^BUNDLED WITH\n\s+(\d+(?:\.\d+)+)", lock.read_text() if lock.is_file() else "", re.M)
    return m.group(1) if m else None


def bundler_argv(src: pathlib.Path, which=None, run=_run) -> list[str]:
    """How to run bundler for the clone: `bundle _X_` where X is the lockfile's BUNDLED WITH version (an older
    bundler cannot resolve its platform gems: on the lab workstation 2.2.25 reported nokogiri 1.19.4-x86_64-linux
    "removed" from rubygems.org), else plain `bundle` when it is that version or newer. Never installs a gem."""
    import shutil
    first = (which or shutil.which)("bundle")
    if not first:
        raise core.Fail("palomar verify: no `bundle` on PATH: the verifier runs licensee from PalomarSubmission's "
                        "Ruby bundle (install Ruby and bundler)")
    want = bundled_with(src / "Gemfile.lock")
    if not want:
        return [first]

    def ver(argv):
        rc, out = run([*argv, "--version"])
        m = re.search(r"(\d+(?:\.\d+)+)", out) if rc == 0 else None
        return tuple(int(x) for x in m.group(1).split(".")) if m else None

    # the one on PATH, then the user gem directory's (where `gem install --user-install` puts it, often not on
    # PATH, and a system `bundle` there cannot activate it: "can't find gem bundler (= X)")
    rc, udir = run(["ruby", "-e", "print Gem.user_dir"])
    cands = [first] + ([str(pathlib.Path(udir.strip()) / "bin" / "bundle")] if rc == 0 and udir.strip() else [])
    want_t = tuple(int(x) for x in want.split("."))
    have = None
    for bundle in dict.fromkeys(c for c in cands if os.access(c, os.X_OK)):
        if ver([bundle, f"_{want}_"]) == want_t:
            return [bundle, f"_{want}_"]
        v = ver([bundle])
        if v is not None and v >= want_t:
            return [bundle]
        have = have or v
    raise core.Fail(f"palomar verify: PalomarSubmission's Gemfile.lock was made with bundler {want}, and this host "
                    f"has {'.'.join(map(str, have)) if have else 'an unknown version'}, which cannot resolve its "
                    f"platform gems: `gem install --user-install bundler:{want}` (lean-pkg installs nothing; it "
                    f"also looks in the user gem directory)")


def ensure_bundle(src: pathlib.Path, run=_run, which=None) -> list[str]:
    argv0 = bundler_argv(src, which, run)
    marker = src / ".bundle" / ".lean-pkg-gemfile-lock.sha256"
    want = _stamp(src / "Gemfile.lock")
    if marker.is_file() and marker.read_text().strip() == want:
        return argv0
    env = clean_env({"BUNDLE_GEMFILE": str(src / "Gemfile")})
    for argv in (["config", "set", "--local", "deployment", "true"], ["config", "set", "--local", "path", "vendor/bundle"],
                 ["install", "--jobs", "4"]):
        rc, out = run([*argv0, *argv], cwd=str(src), env=env)
        if rc != 0:
            raise core.Fail(f"palomar verify: `bundle {' '.join(argv)}` failed in {src}: {_tail(out)}")
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(want + "\n")
    return argv0


# ---------------------------------------------------------------------------------------------------------
# the run

def event(nwo: str, commit: str, config: str, authorization: str) -> dict:
    return {"inputs": {"repository": nwo, "commit": commit, "request_id": "lp" + commit[:10], "mode": "preflight",
                       "execution_profile": "",
                       "options": json.dumps({"comparator_config_path": config,
                                              "authorization_relationship": authorization})}}


def verdict(report: dict | None) -> tuple[bool, str]:
    if not isinstance(report, dict):
        return False, "no report: the verifier wrote no readable mechanical-report.json"
    status, stage, errors = report.get("status"), report.get("stage"), report.get("errors") or []
    ok = status == "pending" and stage == "prepared" and not errors
    return ok, f"status {status}, stage {stage}, {len(errors)} error(s), {len(report.get('warnings') or [])} warning(s)"


def licensee_command(bundle: list[str], out: pathlib.Path) -> str:
    """The verifier's --licensee takes one program, which it runs as `PROGRAM exec licensee ...` (the workflow
    passes `bundle`): with a version selector, a two-line wrapper in the run directory."""
    if len(bundle) == 1:
        return bundle[0]
    w = out / "bundle-wrapper.sh"
    w.write_text("#!/bin/sh\nexec " + " ".join(f"'{x}'" for x in bundle) + ' "$@"\n')
    w.chmod(0o755)
    return str(w)


def prepare(src: pathlib.Path, venv: pathlib.Path, bundle: list[str], ev: dict, out: pathlib.Path,
            run=_run) -> dict:
    out.mkdir(parents=True, exist_ok=False)
    (out / "submission-inputs.json").write_text(json.dumps(ev, indent=2) + "\n")
    env = clean_env()
    env.update({"PALOMAR_JOB_STARTED_AT": str(int(datetime.datetime.now().timestamp())),
                "BUNDLE_GEMFILE": str(src / "Gemfile"), "PATH": f"{venv / 'bin'}{os.pathsep}{env.get('PATH', '')}"})
    rc, text = run([str(venv / "bin" / "python"), str(src / "scripts" / "verify_submission.py"), "prepare",
                    "--event", str(out / "submission-inputs.json"), "--work-dir", str(out / "work"),
                    "--output", str(out / "mechanical-report.json"), "--licensee", licensee_command(bundle, out)],
                   cwd=str(out), env=env)
    (out / "prepare.log").write_text(text + "\n")
    rp = out / "mechanical-report.json"
    try:
        report = json.loads(rp.read_text())
    except (OSError, ValueError):
        report = None
    ok, line = verdict(report)
    return {"ok": ok, "exit": rc, "verdict": line, "report": report, "report_path": str(rp),
            "report_sha256": _stamp(rp) or None, "out": str(out)}


def default_out(name: str, commit: str) -> pathlib.Path:
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return pathlib.Path.home() / ".local" / "state" / "lean-pkg" / "palomar-verify" / f"{name}-{commit[:12]}-{stamp}"


def verify(pkg: dict, commit: str, config: str, pipeline: str, authorization: str, fetch,
           out: pathlib.Path, python: str | None = None, run=_run,
           cache: pathlib.Path | None = None) -> dict:
    name = pkg["name"]
    nwo = core.gh_nwo(str(pkg.get("repo") or ""))
    if not nwo:
        raise core.Fail(f"{name}: repo {pkg.get('repo')!r} is not a GitHub repository; Palomar clones public "
                        f"GitHub repositories only")
    res: dict = {"name": name, "commit": commit, "config": config, "pipeline_commit": pipeline,
                 "repository": f"https://github.com/{nwo}"}
    res["pushed"] = on_public_repo(nwo, commit, fetch)
    if not res["pushed"]["ok"]:
        res.update(ok=False, ran=False, verdict=res["pushed"]["why"])
        return res
    root = (cache or pathlib.Path.home() / ".cache" / "lean-pkg" / "palomar") / pipeline
    src = ensure_clone(root, pipeline, run)
    py, version = find_python(python, run)
    venv = ensure_venv(root, src, py, run)
    bundle = ensure_bundle(src, run)
    res["python"] = ".".join(map(str, version))
    res.update(ran=True, **prepare(src, venv, bundle, event(nwo, commit, config, authorization), out, run))
    return res


def report_lines(res: dict) -> list[str]:
    head = (f"{res['name']}: Palomar verifier prepare at {res['commit'][:12]} ({res['config']}), PalomarSubmission "
            f"{res['pipeline_commit'][:12]}")
    pushed = res["pushed"]
    lines = [head, f"  pushed: {'ok' if pushed['ok'] else 'FAIL' if pushed['ok'] is False else 'UNKNOWN'}: "
                   f"{pushed['why']}"]
    if not res.get("ran"):
        lines.append("NOT READY: prepare was not run" if pushed["ok"] is False else
                     "UNKNOWN: prepare was not run (GitHub did not answer)")
        return lines
    rep = res.get("report") or {}
    lines.append(f"  python {res['python']}; prepare exit {res['exit']} (it exits 0 on every path: the report decides)")
    lines.append(f"  report: {res['verdict']}")
    for e in rep.get("errors") or []:
        lines.append(f"    error: {json.dumps(e, ensure_ascii=False)[:300]}")
    for w in rep.get("warnings") or []:
        lines.append(f"    warning: {json.dumps(w, ensure_ascii=False)[:300]}")
    lines.append(f"  record: {res['out']} (report sha256 {res['report_sha256'] or 'none'})")
    lines.append("  not run: execute (the pinned bubblewrap sandbox; see `lean-pkg palomar host-check`)")
    lines.append("READY: Palomar's prepare stage passed (status pending, stage prepared, no error)" if res["ok"]
                 else "NOT READY: Palomar's prepare stage did not pass")
    return lines


def cmd_verify(args) -> int:
    from . import ci_github
    from . import palomar_check
    pipeline = str(args.pipeline_commit).strip().lower()
    if not SHA40.fullmatch(pipeline):
        raise core.UsageError("--pipeline-commit: a full 40-hex PalomarSubmission commit (the README asks for the "
                              "full commit, as Palomar pins submitted source)")
    if not str(args.authorization or "").strip():
        raise core.UsageError("--authorization LABEL: the declaration the submitter makes, one of the labels of "
                              "AUTHORIZATION_RELATIONSHIPS in PalomarSubmission's scripts/submission_contract.py")
    from . import gate as gate_mod
    reg = core.load_registry(core.registry_path(args))
    if getattr(args, "repo", None) is not None:
        reg, override = gate_mod.repo_override(reg, args.name, args.repo)
        if note := gate_mod.repo_override_note(override):
            print(note, file=core.sys.stderr)
    pkg = core.get_pkg(reg, args.name)
    repo = core.repo_path(pkg)
    if not repo.is_dir():
        raise core.Fail(f"{args.name}: local_path does not exist: {repo}")
    commit, _how = palomar_check.resolve_commit(pkg, repo, args.rev)
    config = args.config or pkg.get("palomar_config")
    if not config:
        raise core.UsageError(f"{args.name}: name the submission's comparator configuration (--config PATH, or "
                              f"`lean-pkg update {args.name} --palomar-config PATH`)")
    out = pathlib.Path(args.out).expanduser() if args.out else default_out(args.name, commit)
    res = verify(pkg, commit, config, pipeline, args.authorization.strip(), ci_github.api_fetch(), out,
                 python=args.python)
    if getattr(args, "json_out", False):
        core.print_json({k: v for k, v in res.items() if k != "report"} | {"report": res.get("report")})
    else:
        print("\n".join(report_lines(res)))
    return 0 if res["ok"] else 1


def add_parser(psub, add_json) -> None:
    p = psub.add_parser("verify", help="network: run Palomar's own verifier (scripts/verify_submission.py prepare, "
                                       "at --pipeline-commit) on the package's commit, after checking the commit is "
                                       "on its public GitHub repository; exit 0 ready / 1 not")
    p.add_argument("name")
    p.add_argument("--pipeline-commit", required=True, metavar="SHA",
                   help="the full PalomarSubmission commit whose verifier runs (no default)")
    p.add_argument("--authorization", required=True, metavar="LABEL",
                   help="options.authorization_relationship: the submitter's declaration, one of "
                        "AUTHORIZATION_RELATIONSHIPS in scripts/submission_contract.py (no default)")
    p.add_argument("--rev", default=None, metavar="REV", help="the commit (default: as palomar check: the "
                                                               "gate-bound commit, else HEAD)")
    p.add_argument("--config", default=None, metavar="PATH",
                   help="the submission's comparator configuration (default: the record's palomar_config)")
    p.add_argument("--repo", default=None, metavar="DIR",
                   help="read the commit from this checkout instead of the registered one (as palomar check)")
    p.add_argument("--out", default=None, metavar="DIR", help="where the event, work directory and report go "
                                                               "(must not exist; default under "
                                                               "~/.local/state/lean-pkg/palomar-verify/)")
    p.add_argument("--python", default=None, metavar="PY", help="a Python 3.11 (default: python3.11 on PATH, "
                                                                 "else a uv-managed 3.11)")
    add_json(p)
    p.set_defaults(fn=cmd_verify, palomar_fn="verify")
