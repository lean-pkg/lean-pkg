#!/usr/bin/env python3
"""R11 accounts for supporting lemmas: a compared theorem that no row names passes `coverage check` when it is
the declaration of a claim claims.yaml marks internal or reusable (a helper the package declares as such needs
no row). It still fails when it is the declaration of no claim, or of an experimental or superseded claim (the
error names the claim and its status). Smoke configurations are unchanged."""

from __future__ import annotations

import json

import pytest

from lean_pkg import coverage as cov
from .conftest import CLAIMS_YAML, DEMO_LEAN
from .test_coverage_offline import CONFIG, offline, package, status

LEAN = DEMO_LEAN.replace("end Demo", "theorem helper : True := trivial\n\nend Demo")


def claims_with_helper(helper_status: str) -> str:
    extra = ("  superseded_by: beta/foo-le-bar\n" if helper_status == "superseded" else "  superseded_by: null\n")
    return CLAIMS_YAML + (
        "- id: beta/helper\n"
        "  decl: Demo.helper\n"
        "  kind: lemma\n"
        "  summary: A supporting lemma no row names.\n"
        "  file: Demo/Main.lean\n"
        f"  status: {helper_status}\n" + extra +
        "  citation: null\n"
        "  depends_on: []\n")


def config_with(*names: str) -> dict:
    cfg = json.loads(json.dumps(CONFIG))
    cfg["theorem_names"] = list(cfg["theorem_names"]) + list(names)
    return cfg


@pytest.mark.parametrize("helper_status", ["internal", "reusable"])
def test_a_compared_internal_or_reusable_claim_needs_no_row(lp, capsys, tmp_path, helper_status):
    d = package(tmp_path, claims=claims_with_helper(helper_status), config=config_with("BetaAudit.Demo.helper"),
                lean=LEAN)
    rc, data, _err = offline(lp, capsys, tmp_path, d)
    assert status(data, "comparator theorems") == "pass", data["errors"]
    assert rc == 0 and not any("Demo.helper" in e for e in data["errors"])
    detail = next(c["detail"] for c in data["checks"] if c["check"] == "comparator theorems")
    assert "each of 2 theorem(s)" in detail and "or of an internal or reusable claim (R11)" in detail


@pytest.mark.parametrize("helper_status", ["experimental", "superseded"])
def test_a_compared_experimental_or_superseded_claim_still_fails_and_says_why(lp, capsys, tmp_path,
                                                                            helper_status):
    d = package(tmp_path, claims=claims_with_helper(helper_status), config=config_with("BetaAudit.Demo.helper"),
                lean=LEAN)
    rc, data, _err = offline(lp, capsys, tmp_path, d)
    errs = [e for e in data["errors"] if "'BetaAudit.Demo.helper'" in e]
    assert rc == 1 and status(data, "comparator theorems") == "fail" and len(errs) == 1
    assert f"is the declaration of claim 'beta/helper', whose status is '{helper_status}'" in errs[0]
    assert "lean-pkg claims mark" in errs[0]


def test_a_compared_theorem_of_no_claim_still_fails(lp, capsys, tmp_path):
    d = package(tmp_path, claims=claims_with_helper("internal"), config=config_with("BetaAudit.Demo.orphan"),
                lean=LEAN)
    rc, data, _err = offline(lp, capsys, tmp_path, d)
    errs = [e for e in data["errors"] if "'BetaAudit.Demo.orphan'" in e]
    assert rc == 1 and len(errs) == 1
    assert "of no claim a row names and of no internal or reusable claim" in errs[0]


def test_an_internal_claim_counts_only_when_its_file_declares_it(lp, capsys, tmp_path):
    """The decl rule is the same as for a row's claim: a decl its file does not declare credits nothing."""
    d = package(tmp_path, claims=claims_with_helper("internal"), config=config_with("BetaAudit.Demo.helper"),
                lean=DEMO_LEAN)                     # Demo/Main.lean declares no Demo.helper
    rc, data, _err = offline(lp, capsys, tmp_path, d)
    assert rc == 1 and any("'BetaAudit.Demo.helper'" in e for e in data["errors"])


def test_an_unreadable_internal_claim_file_skips_the_check_offline(lp, capsys, tmp_path):
    claims = claims_with_helper("internal").replace("summary: A supporting lemma no row names.\n  file: "
                                                    "Demo/Main.lean", "summary: A supporting lemma no row "
                                                    "names.\n  file: Demo/Helpers.lean")
    d = package(tmp_path, claims=claims, config=config_with("BetaAudit.Demo.helper"), lean=LEAN)
    rc, data, _err = offline(lp, capsys, tmp_path, d)
    assert rc == 0 and status(data, "comparator theorems") == "skipped"
    detail = next(c["detail"] for c in data["checks"] if c["check"] == "comparator theorems")
    assert "Demo/Helpers.lean" in detail


def _doc() -> dict:
    return {"rows": [{"claims": ["beta/foo-le-bar"]}]}


def _claims(helper_status: str) -> dict:
    return {"beta/foo-le-bar": {"decl": "Demo.foo_le_bar", "file": "Demo/Main.lean", "status": "reusable"},
            "beta/helper": {"decl": "Demo.helper", "file": "Demo/Main.lean", "status": helper_status}}


def test_a_smoke_configuration_is_unchanged():
    """A smoke check may compare an internal claim's theorem (it credits nothing), but never a row's claim."""
    read = {"Demo/Main.lean": LEAN}.get
    cfgs = [{"path": "smoke.json", "theorem_names": ["BetaAudit.Demo.helper"]}]
    assert cov.theorem_mapping_problems(_doc(), _claims("internal"), cfgs, {"smoke.json"}, read, "t") == []
    cfgs = [{"path": "smoke.json", "theorem_names": ["BetaAudit.Demo.foo_le_bar"]}]
    errs = cov.theorem_mapping_problems(_doc(), _claims("internal"), cfgs, {"smoke.json"}, read, "t")
    assert len(errs) == 1 and "marks as a smoke check" in errs[0]


def test_accounted_statuses_are_internal_and_reusable_only():
    from lean_pkg.claims import CLAIM_STATUSES
    assert set(cov.ACCOUNTED_STATUSES) == {"internal", "reusable"} <= set(CLAIM_STATUSES)


# --- a declaration Lean generates: in no file's text, but in the built environment (LO field report) -----------

GENERATED = "Demo.Good.smooth"          # a structure field: `structure Good ... smooth : ...` declares no such line


def _claims_generated(status: str = "internal") -> dict:
    return {**_claims("internal"), "beta/good-smooth": {"decl": GENERATED, "file": "Demo/Main.lean", "status": status}}


def test_a_generated_internal_claim_counts_when_the_build_has_it():
    """R11 reads a claim's file to see that it declares the decl; a field projection or an @[ext] lemma is
    declared by Lean, not by a line of the file. The gate receipt's claim_axioms read it from the built
    environment (`built`), and that is enough."""
    read = {"Demo/Main.lean": LEAN}.get
    cfgs = [{"path": "helpers.json", "theorem_names": [f"BetaAudit.{GENERATED}"]}]
    errs = cov.theorem_mapping_problems(_doc(), _claims_generated(), cfgs, set(), read, "t")
    assert len(errs) == 1 and "of no claim a row names and of no internal or reusable claim" in errs[0]
    assert cov.theorem_mapping_problems(_doc(), _claims_generated(), cfgs, set(), read, "t",
                                        frozenset({GENERATED})) == []


def test_the_built_environment_credits_no_other_claim():
    read = {"Demo/Main.lean": LEAN}.get
    cfgs = [{"path": "helpers.json", "theorem_names": [f"BetaAudit.{GENERATED}"]}]
    errs = cov.theorem_mapping_problems(_doc(), _claims_generated("experimental"), cfgs, set(), read, "t",
                                        frozenset({GENERATED}))
    assert len(errs) == 1 and "whose status is 'experimental'" in errs[0]
    cfgs = [{"path": "helpers.json", "theorem_names": ["BetaAudit.Demo.orphan"]}]
    errs = cov.theorem_mapping_problems(_doc(), _claims_generated(), cfgs, set(), read, "t",
                                        frozenset({GENERATED, "Demo.orphan"}))
    assert len(errs) == 1 and "'BetaAudit.Demo.orphan'" in errs[0]      # a built name that is no claim's decl


def _git(repo, *args) -> str:
    import subprocess
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.org",
                           *args], check=True, capture_output=True, text=True).stdout.strip()


def _claims_file(*decls: str) -> str:
    return "schema: claims/1\npackage: beta\nclaims:\n" + "".join(
        f"- id: beta/c{i}\n  decl: {d}\n  kind: lemma\n  file: Demo/Main.lean\n  status: internal\n"
        for i, d in enumerate(decls))


def test_built_decls_reads_the_receipts_claim_axioms_against_claims_at_its_commit(tmp_path):
    _git(tmp_path, "init", "-q")
    (tmp_path / "claims.yaml").write_text(_claims_file("Demo.foo_le_bar", GENERATED))
    _git(tmp_path, "add", "claims.yaml")
    _git(tmp_path, "commit", "-q", "-m", "claims")
    commit = _git(tmp_path, "rev-parse", "HEAD")
    rec = {"commit": commit, "claim_axioms": {"checked": 2, "nonstandard": [], "missing": []}}
    assert cov.built_decls(tmp_path, rec) == {"Demo.foo_le_bar", GENERATED}
    rec["claim_axioms"] = {"checked": 1, "nonstandard": [], "missing": [GENERATED]}
    assert cov.built_decls(tmp_path, rec) == {"Demo.foo_le_bar"}
    for bad in ({"checked": 3, "nonstandard": [], "missing": []},       # does not add up: trust nothing
                {"checked": True, "nonstandard": [], "missing": []},
                {"checked": 2, "nonstandard": []}):
        assert cov.built_decls(tmp_path, {"commit": commit, "claim_axioms": bad}) == frozenset()
    assert cov.built_decls(tmp_path, {"commit": commit}) == frozenset()             # no claim_axioms
    assert cov.built_decls(tmp_path, {"commit": commit[:12], "claim_axioms": rec["claim_axioms"]}) == frozenset()
    assert cov.built_decls(tmp_path, None) == frozenset()


def test_scope_problems_takes_the_built_environment_from_the_gate_receipt(tmp_path):
    (tmp_path / "Demo").mkdir()
    (tmp_path / "Demo" / "Main.lean").write_text(LEAN)
    (tmp_path / "claims.yaml").write_text(_claims_file("Demo.foo_le_bar", GENERATED))
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "package")
    commit = _git(tmp_path, "rev-parse", "HEAD")
    (tmp_path / ".lean-receipts").mkdir()
    comp = {"commit": commit, "configs": [{"path": "helpers.json", "theorem_names": [f"BetaAudit.{GENERATED}"]}]}
    (tmp_path / ".lean-receipts" / "c.json").write_text(json.dumps(comp))
    lower = {"commit": commit, "claim_axioms": {"checked": 2, "nonstandard": [], "missing": []}}
    (tmp_path / ".lean-receipts" / "g.json").write_text(json.dumps(lower))
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "receipts")
    doc = {"rows": [{"claims": ["beta/c0"]}]}
    claims = {"beta/c0": {"decl": "Demo.foo_le_bar", "file": "Demo/Main.lean", "status": "reusable"},
              "beta/c1": {"decl": GENERATED, "file": "Demo/Main.lean", "status": "internal"}}
    pkg = {"gate": {"comparator": ".lean-receipts/c.json", "receipt": ".lean-receipts/g.json"}}
    assert [e for e in cov.scope_problems(pkg, doc, claims, tmp_path) if GENERATED in e] == []
    pkg = {"gate": {"comparator": ".lean-receipts/c.json"}}             # no gate receipt: the file rule alone
    assert any(GENERATED in e for e in cov.scope_problems(pkg, doc, claims, tmp_path))
