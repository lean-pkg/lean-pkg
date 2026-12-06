"""lean-pkg palomar verify (LO field reports): run Palomar's own intake, scripts/verify_submission.py prepare, on a
package's commit, judging the report (prepare exits 0 on every path), after asking GitHub, not local refs, that
the commit is on the public repository. GitHub, bundler and the verifier are faked here; the real run is in the PR."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

import pytest

from lean_pkg import core
from lean_pkg import palomar_verify as pv

C = "4cfdbb380ab3" + "0" * 28
P = "7877721fb1fda0cbde516be36597821dffcf0968"


def github(statuses: dict[str, str], branches=("main", "dev"), repo_status=200, fail=None):
    """A fake ci_github fetch: the repository, its branches, and compare/C...BRANCH -> statuses[BRANCH]."""
    asked: list[str] = []

    def fetch(path):
        asked.append(path)
        if fail and fail in path:
            from lean_pkg import ci_github
            raise ci_github.FetchError("network", "down")
        if path == "/repos/o/r":
            return repo_status, json.dumps({"default_branch": "main"}).encode()
        if path.startswith("/repos/o/r/branches"):
            return 200, json.dumps([{"name": b} for b in branches]).encode()
        b = path.rsplit("...", 1)[1]
        if b in statuses:
            return 200, json.dumps({"status": statuses[b]}).encode()
        return 404, b"{}"
    return fetch, asked


def test_pushed_is_asked_of_github_default_branch_first():
    fetch, asked = github({"main": "behind", "dev": "ahead"})
    res = pv.on_public_repo("o/r", C, fetch)
    assert res["ok"] is True and res["branch"] == "dev" and "on branch dev of https://github.com/o/r" in res["why"]
    assert asked[2].endswith(f"/compare/{C}...main")                  # the default branch first


def test_a_commit_on_no_branch_fails_naming_what_was_asked():
    """The field case: a commit pushed only to a second remote (or not at all) is on no branch of the public
    repository, whatever the local remote-tracking refs say."""
    fetch, _ = github({"main": "diverged"})                              # dev: 404, as for an unknown commit
    res = pv.on_public_repo("o/r", C, fetch)
    assert res["ok"] is False and "is on no branch of https://github.com/o/r (asked GitHub: main, dev)" in res["why"]


def test_no_answer_is_unknown_never_a_verdict():
    fetch, _ = github({}, fail="/compare/")
    assert pv.on_public_repo("o/r", C, fetch)["ok"] is None
    fetch, _ = github({}, repo_status=404)
    res = pv.on_public_repo("o/r", C, fetch)
    assert res["ok"] is False and "HTTP 404" in res["why"]


def test_the_report_decides_not_the_exit_status():
    assert pv.verdict({"status": "pending", "stage": "prepared", "errors": [], "warnings": []})[0] is True
    assert pv.verdict({"status": "fail", "stage": "intake", "errors": ["x"]})[0] is False
    assert pv.verdict({"status": "pending", "stage": "prepared", "errors": ["late"]})[0] is False
    assert pv.verdict(None) == (False, "no report: the verifier wrote no readable mechanical-report.json")


def test_the_event_has_the_workflow_shape():
    ev = pv.event("o/r", C, "comparator/config-palomar.json", "I am a responsible author or maintainer")
    i = ev["inputs"]
    assert i["request_id"] == "lp4cfdbb380a" and len(i["request_id"]) == 12 and i["request_id"].isalnum()
    assert i["mode"] == "preflight" and i["repository"] == "o/r" and i["commit"] == C
    assert json.loads(i["options"]) == {"comparator_config_path": "comparator/config-palomar.json",
                                        "authorization_relationship": "I am a responsible author or maintainer"}


def _lock(tmp_path, version="2.7.2"):
    (tmp_path / "Gemfile.lock").write_text(f"GEM\n  specs:\n\nBUNDLED WITH\n   {version}\n")
    return tmp_path


def test_bundler_is_chosen_by_the_lockfile_and_never_installed(tmp_path, monkeypatch):
    """The lab workstation: bundle 2.2.25 on PATH could not resolve the lockfile's platform gems (2.7.2)."""
    src = _lock(tmp_path)
    user = tmp_path / "gems"
    (user / "bin").mkdir(parents=True)
    ub = user / "bin" / "bundle"
    ub.write_text("#!/bin/sh\n")
    ub.chmod(0o755)
    calls = []

    def run(argv, **_k):
        calls.append(argv)
        if argv[:2] == ["ruby", "-e"]:
            return 0, str(user)
        if argv[0] == "/usr/bin/bundle":
            return (1, "can't find gem bundler (= 2.7.2)") if argv[1] == "_2.7.2_" else (0, "Bundler version 2.2.25")
        return 0, "Bundler version 2.7.2"
    real = os.access
    monkeypatch.setattr(pv.os, "access", lambda p, m: True if p == "/usr/bin/bundle" else real(p, m))
    assert pv.bundler_argv(src, lambda _n: "/usr/bin/bundle", run) == [str(ub), "_2.7.2_"]
    assert not any("install" in a for c in calls for a in c)
    with pytest.raises(core.Fail, match=r"gem install --user-install bundler:2.7.2"):
        pv.bundler_argv(src, lambda _n: "/usr/bin/bundle",
                        lambda argv, **k: (0, "/nowhere") if argv[0] == "ruby" else run(argv))

def test_a_python_other_than_311_is_refused():
    with pytest.raises(core.Fail, match=r"is 3\.12\.1, not 3\.11: requirements.txt pins the cp311 wheels"):
        pv.find_python("/usr/bin/python3.12", run=lambda argv, **k: (0, "3.12.1"))


FAKE_VERIFIER = r'''
import json, os, sys
args = sys.argv[1:]
out = args[args.index("--output") + 1]
ev = json.load(open(args[args.index("--event") + 1]))
want = open(os.path.join(os.path.dirname(__file__), "verdict")).read().strip()
report = {"status": want, "stage": "prepared" if want == "pending" else "intake",
          "errors": [] if want == "pending" else ["Relationship to the substantive formalization is not recognized"],
          "warnings": [], "request_id": ev["inputs"]["request_id"],
          "env_secrets": sorted(k for k in os.environ if "TOKEN" in k),
          "env_pythonpath": os.environ.get("PYTHONPATH"),
          "licensee": args[args.index("--licensee") + 1]}
json.dump(report, open(out, "w"))
sys.exit(0)
'''


def _fake_palomar(tmp_path, verdict="pending"):
    repo = tmp_path / "PalomarSubmission"
    (repo / "scripts").mkdir(parents=True)
    (repo / "scripts" / "verify_submission.py").write_text(FAKE_VERIFIER)
    (repo / "scripts" / "verdict").write_text(verdict + "\n")
    (repo / "requirements.txt").write_text("")
    _lock(repo)
    g = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.org"]
    subprocess.run(g[:3] + ["init", "-q"], check=True)
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-q", "-m", "fake"], check=True)
    return repo, subprocess.run(g[:3] + ["rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


@pytest.mark.parametrize("verdict, ok", [("pending", True), ("fail", False)])
def test_verify_end_to_end_against_a_fake_palomar(tmp_path, monkeypatch, verdict, ok):
    repo, pipeline = _fake_palomar(tmp_path, verdict)
    monkeypatch.setattr(pv, "PALOMAR_REPO", str(repo))
    venv = tmp_path / "venv"
    (venv / "bin").mkdir(parents=True)
    (venv / "bin" / "python").symlink_to(sys.executable)
    monkeypatch.setattr(pv, "find_python", lambda given, run=None: (sys.executable, (3, 11, 13)))
    monkeypatch.setattr(pv, "ensure_venv", lambda root, src, py, run=None: venv)
    monkeypatch.setattr(pv, "ensure_bundle", lambda src, run=None: ["/bin/true", "_2.7.2_"])
    monkeypatch.setenv("GH_TOKEN", "never-passed")
    monkeypatch.setenv("PYTHONPATH", "/somewhere/else")
    fetch, _ = github({"main": "identical"})
    pkg = {"name": "my-proof", "repo": "git@github.com:o/r.git"}
    res = pv.verify(pkg, C, "comparator/config-palomar.json", pipeline, "I am a responsible author or maintainer",
                    fetch, tmp_path / "out", cache=tmp_path / "cache")
    assert res["ran"] and res["ok"] is ok and res["exit"] == 0           # exit 0 either way: the report decides
    rep = res["report"]
    assert rep["env_secrets"] == [] and rep["env_pythonpath"] is None   # no token, no leaked PYTHONPATH
    assert rep["request_id"] == "lp" + C[:10]
    wrapper = pathlib.Path(rep["licensee"])                             # one program for --licensee
    assert wrapper.name == "bundle-wrapper.sh" and "'_2.7.2_'" in wrapper.read_text()
    lines = pv.report_lines(res)
    assert lines[-1].startswith("READY" if ok else "NOT READY")
    assert any(x.startswith("  not run: execute") for x in lines)
    assert (tmp_path / "out" / "submission-inputs.json").is_file() and res["report_sha256"]


def test_an_unpushed_commit_sets_nothing_up(tmp_path, monkeypatch):
    monkeypatch.setattr(pv, "ensure_clone", lambda *a, **k: pytest.fail("must not clone"))
    fetch, _ = github({})
    res = pv.verify({"name": "my-proof", "repo": "https://github.com/o/r"}, C, "c.json", P, "label", fetch,
                    tmp_path / "out", cache=tmp_path / "cache")
    assert res["ok"] is False and res["ran"] is False
    assert pv.report_lines(res)[-1] == "NOT READY: prepare was not run"
    assert not (tmp_path / "out").exists()


def test_the_cli_refuses_a_short_pipeline_commit_and_an_empty_label(lp, capsys):
    rc = lp.main(["palomar", "verify", "my-proof", "--pipeline-commit", "7877721", "--authorization", "x"])
    assert rc == 2 and "a full 40-hex PalomarSubmission commit" in capsys.readouterr().err
    rc = lp.main(["palomar", "verify", "my-proof", "--pipeline-commit", P, "--authorization", " "])
    assert rc == 2 and "the declaration the submitter makes" in capsys.readouterr().err
