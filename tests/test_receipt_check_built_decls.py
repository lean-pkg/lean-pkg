#!/usr/bin/env python3
"""receipt check's coverage item counts a compared theorem that is a declaration Lean generates (a structure
field, an @[ext] lemma) when the lower-tier receipt that binds X read it from the built environment (its
claim_axioms), as coverage check NAME does with the registry's gate receipt (#463). A field report: receipt check
refused 106 such theorems that coverage check NAME and verify's preflight accepted, because the referee's record
names no gate receipt, so R11 found no claim_axioms."""

from __future__ import annotations

import json

import yaml

from lean_pkg import receipt_check as rc

from .conftest import _git
from .test_verify_preflight import CLAIMS_GENERATED, COVERAGE, GENERATED, LEAN, commit


def _package(tmp_path, missing: list[str]) -> tuple:
    repo = tmp_path / "pkg"
    repo.mkdir(parents=True)
    _git(repo, "init", "-q")
    cfg = {"challenge_module": "Challenge", "solution_module": "Solution",
           "theorem_names": ["Demo.main_bound", GENERATED]}
    x = commit(repo, {"claims.yaml": CLAIMS_GENERATED, "Demo/Main.lean": LEAN, "comparator.json": json.dumps(cfg),
                      "coverage.yaml": yaml.safe_dump(COVERAGE, sort_keys=False)})
    lower = {"commit": x, "claim_axioms": {"checked": 2 - len(missing), "nonstandard": [], "missing": missing}}
    comp = {"commit": x, "configs": [{"path": "comparator.json", "theorem_names": cfg["theorem_names"]}]}
    commit(repo, {f".lean-receipts/{x[:12]}-lower.json": json.dumps(lower),
                  f".lean-receipts/{x[:12]}-comparator.json": json.dumps(comp)})
    found = {"lower": [{"path": f".lean-receipts/{x[:12]}-lower.json", "data": lower}]}
    return repo, x, found


def _coverage(repo, x, found) -> dict:
    c = rc.Checks(repo)
    rc.coverage_check(c, repo, rc.referee_pkg("v", False, f".lean-receipts/{x[:12]}-comparator.json"), found)
    return next(i for i in c.items if i["id"] == "coverage")


def test_the_lower_receipt_that_binds_x_backs_a_generated_declaration(tmp_path):
    repo, x, found = _package(tmp_path, [])
    item = _coverage(repo, x, found)
    assert item["verdict"] == rc.PASS, item["detail"]


def test_without_that_evidence_r11_still_refuses_it(tmp_path):
    repo, x, found = _package(tmp_path, [GENERATED])                  # the build lacked it
    item = _coverage(repo, x, found)
    assert item["verdict"] == rc.FAIL and f"'{GENERATED}'" in item["detail"]
    repo, x, _found = _package(tmp_path / "no-lower", [])
    item = _coverage(repo, x, {"lower": []})                           # no lower-tier receipt found
    assert item["verdict"] == rc.FAIL and f"'{GENERATED}'" in item["detail"]
