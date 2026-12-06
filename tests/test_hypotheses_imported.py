"""hypothesis_sources (field report): a named hypothesis that is a published theorem the package imports (Royen's
Gaussian correlation inequality) is told apart from an unproved step of the paper. The claim stays conditional,
since nothing proves the input here, but the ledger and the page say "imported" and give the citation."""

from __future__ import annotations

import copy
import json

import pytest
import yaml

from lean_pkg import claims as claims_mod
from lean_pkg import ledger as ledger_mod

from .test_claims_ledger import binder, hyp_log
from .test_conditional_outputs import STATEMENTS, _block, unqualified_verified

ROYEN = "Royen 2014; Latała and Matlak 2017"


def _doc(hyps, sources):
    from .conftest import CLAIMS_YAML
    doc = yaml.safe_load(CLAIMS_YAML)
    doc["claims"][0]["hypotheses"] = list(hyps)
    if sources is not None:
        doc["claims"][0]["hypothesis_sources"] = sources
    return doc


def test_a_valid_declaration_passes_and_round_trips():
    doc = _doc(["Hyp.A"], {"Hyp.A": {"kind": "imported", "cite": ROYEN}})
    assert claims_mod.validate_claims(doc) == []
    c = claims_mod.normalize_claim(doc["claims"][0])
    assert c["hypothesis_sources"] == {"Hyp.A": {"kind": "imported", "cite": ROYEN}}
    assert claims_mod.imported_only(c)
    assert "hypothesis_sources" not in claims_mod.normalize_claim(_doc(["Hyp.A"], None)["claims"][0])


@pytest.mark.parametrize("sources, needle", [
    ({"Hyp.B": {"kind": "imported", "cite": ROYEN}}, "Hyp.B is not one of the claim's hypotheses (Hyp.A)"),
    ({"Hyp.A": {"kind": "assumed", "cite": ROYEN}}, ".kind must be one of imported, got 'assumed'"),
    ({"Hyp.A": {"kind": "imported", "cite": " "}}, ".cite must name the published source"),
    ({"Hyp.A": {"kind": "imported"}}, "must be {kind, cite} exactly"),
    ({}, "must be a non-empty mapping"),
])
def test_a_bad_declaration_is_refused(sources, needle):
    errors = claims_mod.validate_claims(_doc(["Hyp.A"], sources))
    assert any(needle in e for e in errors), errors


def test_imported_only_needs_every_listed_hypothesis_imported():
    c = _doc(["Hyp.A", "Hyp.B"], {"Hyp.A": {"kind": "imported", "cite": ROYEN}})["claims"][0]
    assert not claims_mod.imported_only(c)


def test_the_ledger_text_marks_the_row_and_cites():
    row = {"id": "beta/main", "decl": "Demo.main", "status": "conditional", "required": True, "claim_status":
           "reusable", "diagnostics": [], "hypotheses": [
               {"decl": "Hyp.A", "state": "open", "by": None, "via": None,
                "source": {"kind": "imported", "cite": ROYEN}}]}
    led = {"name": "beta", "stage": "promote", "package_status": "ready", "required": 1,
           "counts": {"conditional": 1}, "reasons": [], "claims_source": "x", "bound_commit": None,
           "claims": [row], "ledger_digest": "sha256:0"}
    lines = ledger_mod.ledger_lines(led)
    assert "  conditional  beta/main (Demo.main) [imported]" in lines
    assert f"      hypothesis Hyp.A: outstanding; imported: {ROYEN}" in lines
    row["hypotheses"].append({"decl": "Hyp.B", "state": "open", "by": None, "via": None})
    assert "  conditional  beta/main (Demo.main)" in ledger_mod.ledger_lines(led)  # one unproved step: no tag


def _page_with_sources(env, monkeypatch, hyps, sources):
    """test_conditional_outputs._page with hypothesis_sources on beta/foo-le-bar."""
    from lean_pkg import gate as gate_mod

    from .test_page import COVERAGE, prepare
    doc = _doc(hyps, sources)
    cov = copy.deepcopy(COVERAGE)
    cov["rows"][0].update({"class": "inputs-supplied",
                           "inputs": [{"hypothesis": h, "text": f"the bound for {h}, Lemma 3.1"} for h in hyps]})
    prepare(env, cov, extra={"claims.yaml": yaml.safe_dump(doc, sort_keys=False), "Demo/Statements.lean": STATEMENTS})
    names = json.loads((env.repo_b / "comparator.json").read_text())["theorem_names"]
    bs = tuple(binder(i, h) for i, h in enumerate(hyps))
    log = hyp_log(decls={"Demo.foo_le_bar": bs}, challenge={n: bs for n in names}, facts=[])
    monkeypatch.setattr(gate_mod, "sealed_log_text", lambda repo, rec, rel: log)


def test_the_page_and_the_ledger_name_an_imported_hypothesis_with_its_citation(lp, env, capsys, monkeypatch):
    """The acceptance case: a claim whose only hypothesis is imported shows as imported, with its citation."""
    from .test_claims_ledger import by_id, ledger
    from .test_page import page_json
    _page_with_sources(env, monkeypatch, ["Hyp.A"], {"Hyp.A": {"kind": "imported", "cite": ROYEN}})
    _rc, led = ledger(lp, env, capsys)
    row = by_id(led)["foo-le-bar"]
    assert row["status"] == "conditional"                               # nothing here proves the input
    assert row["hypotheses"][0]["source"] == {"kind": "imported", "cite": ROYEN}
    rc, a = page_json(lp, env, capsys)
    block = _block(a["markdown"])
    assert rc == 0 and "Imported (published results taken as inputs, not proved here): " in block
    assert f"(the bound for Hyp.A, Lemma 3.1; imported from {ROYEN})" in block
    assert "Outstanding:" not in block
    assert unqualified_verified(a["markdown"]) == []                     # still never "verified" alone


def test_an_imported_and_an_unproved_hypothesis_are_listed_apart(lp, env, capsys, monkeypatch):
    from .test_page import page_json
    _page_with_sources(env, monkeypatch, ["Hyp.A", "Hyp.B"], {"Hyp.A": {"kind": "imported", "cite": ROYEN}})
    _rc, a = page_json(lp, env, capsys)
    block = _block(a["markdown"])
    imp, out = block.index("Imported ("), block.index("Outstanding:")
    assert imp < out and "Hyp.B" in block[out:] and "imported from" not in block[out:]
