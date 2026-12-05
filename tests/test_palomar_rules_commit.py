#!/usr/bin/env python3
"""`palomar check --rules-commit SHA` and a rules: line that names each part's source. A field report: --rules FILE
replaced only the policy, while the licence file names, the formalization.yaml minimum and the Challenge limits
(from README.md) stayed pinned, and the rules: line then named only the file. --rules-commit takes the policy and
the toolchain minimum from one PalomarSubmission commit and compares README.md's two rule sections there with the
pin's; the line says where each part came from, and a WARN names README sections that changed. Every request
goes to a fake fetch."""

from __future__ import annotations

import base64
import json

from lean_pkg import ci_github
from lean_pkg import palomar_check as pc

from .test_palomar_check import files, make_pkg

PIN = pc.RULES_SOURCE["commit"]
SHA = "351a8fde2398f75215fc3e4ada37061d0ef4f151"
REPO = pc.RULES_API_REPO
README = ("# Palomar Submission\n\n## Required source layout\n\nA LICENSE file.\n\n## Licensing\n\nx\n\n"
          "## Lean source requirements\n\nChallenge at most 1000 lines.\n")


def content(text: str) -> tuple[int, bytes]:
    return 200, json.dumps({"content": base64.b64encode(text.encode()).decode()}).encode()


def fake_api(monkeypatch, readme_there: str, minimum: str = "v4.36.0") -> list[str]:
    policy = json.loads(json.dumps(pc.DEFAULT_POLICY))
    answers = {
        **{f"{REPO}/commits/{ref}": (200, json.dumps({"sha": SHA, "commit": {"committer": {"date": "2026-11-28T1"}}}).encode())
           for ref in (SHA, SHA[:12])},
        f"{REPO}/contents/browser-preflight-policy.json?ref={SHA}": content(json.dumps(policy)),
        f"{REPO}/contents/toolchains.json?ref={SHA}": content(json.dumps({"schema_version": 2, "minimum": minimum})),
        f"{REPO}/contents/README.md?ref={SHA}": content(readme_there),
        f"{REPO}/contents/README.md?ref={PIN}": content(README),
    }
    calls: list[str] = []

    def fetch(path):
        calls.append(path)
        return answers.get(path, (404, b"{}"))
    monkeypatch.setattr(ci_github, "api_fetch", lambda *a, **k: fetch)
    return calls


def rules_lines(lp, reg, capsys, *argv) -> tuple[int, list[str]]:
    rc = lp.main(["--registry", str(reg), "palomar", "check", "gamma", *argv])
    out = capsys.readouterr().out.splitlines()
    return rc, [x for x in out if x.startswith(("rules: ", "WARN: README"))]


def test_rules_commit_takes_policy_and_minimum_there_and_says_readme_matches(lp, tmp_path, capsys, monkeypatch):
    _repo, reg = make_pkg(tmp_path, files())
    calls = fake_api(monkeypatch, README.replace("## Licensing\n\nx", "## Licensing\n\nchanged elsewhere"))
    rc, lines = rules_lines(lp, reg, capsys, "--rules-commit", SHA[:12])
    assert rc == 1                                                       # the package's v4.35.0 is below v4.36.0
    assert lines == [f"rules: policy and toolchains.json from PalomarSubmission@{SHA[:12]} (committed 2026-11-28); "
                     f"README rules pinned at {PIN[:12]}, their sections identical at {SHA[:12]}; toolchain minimum "
                     f"v4.36.0; 4 .lean file(s), 0 without a module header"]
    assert all(c.startswith(REPO) for c in calls)


def test_a_changed_readme_section_is_named_and_warned(lp, tmp_path, capsys, monkeypatch):
    _repo, reg = make_pkg(tmp_path, files())
    fake_api(monkeypatch, README.replace("A LICENSE file.", "A LICENSE file. Also CC-BY-4.0."),
             minimum="v4.35.0-rc2")
    rc, lines = rules_lines(lp, reg, capsys, "--rules-commit", SHA)
    assert rc == 0 and f"sections changed at {SHA[:12]}: Required source layout" in lines[0]
    assert lines[1].startswith(f"WARN: README section(s) Required source layout changed between the pin {PIN[:12]}")


def test_the_rules_line_names_each_part_for_the_pin_and_for_rules_file(lp, tmp_path, capsys):
    _repo, reg = make_pkg(tmp_path, files())
    _rc, lines = rules_lines(lp, reg, capsys)
    assert lines[0].startswith(f"rules: policy, toolchains.json and README rules from PalomarSubmission@{PIN[:12]}")
    f = tmp_path / "policy.json"
    f.write_text(json.dumps(pc.DEFAULT_POLICY))
    _rc, lines = rules_lines(lp, reg, capsys, "--rules", str(f))
    assert lines[0].startswith(f"rules: policy from --rules {f}; toolchains.json and README rules pinned at {PIN[:12]}")


def test_rules_and_rules_commit_are_exclusive_and_failures_conclude_nothing(lp, tmp_path, capsys, monkeypatch):
    _repo, reg = make_pkg(tmp_path, files())
    f = tmp_path / "policy.json"
    f.write_text(json.dumps(pc.DEFAULT_POLICY))
    assert lp.main(["--registry", str(reg), "palomar", "check", "gamma", "--rules", str(f), "--rules-commit", SHA]) == 2
    assert "exclusive" in capsys.readouterr().err
    fake_api(monkeypatch, README)
    assert lp.main(["--registry", str(reg), "palomar", "check", "gamma", "--rules-commit", "deadbeef0"]) == 1
    assert "the GitHub API answered 404" in capsys.readouterr().err
    assert lp.main(["--registry", str(reg), "palomar", "check", "gamma", "--rules-commit", "not-a-sha"]) == 2
