#!/usr/bin/env python3
"""The age of palomar check's pinned rules, and `palomar check --rules-status`. A field report: the rules were read
49 days before a run and the rules: line showed only dates; whether PalomarSubmission had changed them was
checked by hand with the GitHub API (71 commits ahead; of the three files only README.md had changed).
The age is now on the line, with a WARN past RULES_AGE_WARN_DAYS; --rules-status (network, the GitHub API only)
names which of the three files changed since the pin. Every request here goes to a fake fetch."""

from __future__ import annotations

import datetime as dt
import json

from lean_pkg import ci_github
from lean_pkg import palomar_check as pc

from .test_palomar_check import files, make_pkg, run

PIN = pc.RULES_SOURCE["commit"]
HEAD = "351a8fde2398f75215fc3e4ada37061d0ef4f151"
REPO = pc.RULES_API_REPO


def at(days: int):
    return lambda: dt.date.fromisoformat(pc.RULES_SOURCE["retrieved"]) + dt.timedelta(days=days)


def test_the_rules_line_gives_the_age_and_warns_when_old(lp, tmp_path, capsys, monkeypatch):
    _repo, reg = make_pkg(tmp_path, files())
    monkeypatch.setattr(pc, "_today", at(49))
    rc, data = run(lp, reg, capsys)
    assert rc == 0 and data["rules"]["age_days"] == 49 and data["rules"]["stale"] is True    # never a gap
    lp.main(["--registry", str(reg), "palomar", "check", "gamma"])
    out = capsys.readouterr().out
    assert f"read {pc.RULES_SOURCE['retrieved']}, 49 day(s) ago)" in out
    assert "WARN: the pinned rules were read 49 days ago (more than 30)" in out and "--rules-status" in out
    monkeypatch.setattr(pc, "_today", at(10))
    lp.main(["--registry", str(reg), "palomar", "check", "gamma"])
    out = capsys.readouterr().out
    assert "10 day(s) ago)" in out and "WARN: the pinned rules" not in out


def fake_api(monkeypatch, answers: dict):
    calls = []

    def fetch(path):
        calls.append(path)
        if path not in answers:
            return 404, b"{}"
        a = answers[path]
        if isinstance(a, Exception):
            raise a
        return a
    monkeypatch.setattr(ci_github, "api_fetch", lambda *a, **k: fetch)
    return calls


def answers(changed: dict[str, bool], missing_at_head: tuple = ()) -> dict:
    out = {f"{REPO}/commits/HEAD": (200, json.dumps({"sha": HEAD, "commit": {"committer": {"date": "2026-11-28T10:00:00Z"}}}).encode())}
    for rel in pc.RULES_SOURCE["files"]:
        out[f"{REPO}/contents/{rel}?ref={PIN}"] = (200, json.dumps({"sha": "a" * 40}).encode())
        if rel not in missing_at_head:
            out[f"{REPO}/contents/{rel}?ref={HEAD}"] = (200, json.dumps({"sha": ("b" if changed.get(rel) else "a") * 40}).encode())
    return out


def test_rules_status_names_the_changed_files(lp, capsys, monkeypatch):
    calls = fake_api(monkeypatch, answers({"README.md": True}))
    assert lp.main(["palomar", "check", "--rules-status"]) == 1          # no package, no registry read
    out = capsys.readouterr().out
    assert f"PalomarSubmission HEAD {HEAD[:12]} (committed 2026-11-28) against the pin {PIN[:12]}" in out
    assert "changed since the pin: README.md" in out
    assert "unchanged: browser-preflight-policy.json, toolchains.json" in out
    assert len(calls) == 7 and all(c.startswith(REPO) for c in calls)
    fake_api(monkeypatch, answers({}))
    assert lp.main(["palomar", "check", "--rules-status", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is True and data["changed"] == [] and data["head"] == HEAD
    fake_api(monkeypatch, answers({}, missing_at_head=("toolchains.json",)))
    assert lp.main(["palomar", "check", "--rules-status"]) == 1
    assert "changed since the pin: toolchains.json" in capsys.readouterr().out


def test_rules_status_never_concludes_without_an_answer(lp, capsys, monkeypatch):
    bad = answers({})
    bad[f"{REPO}/commits/HEAD"] = (500, b"{}")
    fake_api(monkeypatch, bad)
    assert lp.main(["palomar", "check", "--rules-status"]) == 1
    assert "the GitHub API answered 500" in capsys.readouterr().err
    bad[f"{REPO}/commits/HEAD"] = ci_github.FetchError("network", "timed out")
    fake_api(monkeypatch, bad)
    assert lp.main(["palomar", "check", "--rules-status"]) == 1
    assert "could not reach the GitHub API (timed out)" in capsys.readouterr().err


def test_a_check_without_a_package_is_a_usage_error(lp, capsys):
    assert lp.main(["palomar", "check"]) == 2
    assert "name the package" in capsys.readouterr().err
