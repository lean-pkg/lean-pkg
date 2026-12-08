"""Nested named inputs (LO field report): a named input after a leading ∃ (`∃ C, ∀ t, NamedInput … → …`) or inside
an ∧ heads no outer binder of the claim's declaration, so it could not be listed under `hypotheses`, and the claims
ledger called the claim verified. The probe now prints `nested-hyp:` / `nested-hyp-challenge:` lines; a listed name
found there is in the type (the claim stays conditional), and the unlisted-assumption warning reads them too."""

from __future__ import annotations

import re

import pytest

from lean_pkg import hypotheses as hyp

from .test_claims_ledger import binder, by_id, codes, cond_gated, hyp_line, hyp_log, ledger
from .test_hypotheses_ledger import detail


def nested_line(theorem, *binders, config=None) -> str:
    obj = {"v": 1, "theorem": theorem, "binders": list(binders)}
    if config:
        obj["config"] = config
    return hyp_line("nested-hyp-challenge" if config else "nested-hyp", **obj)


def nb(path, head, kind="def"):
    return {"path": path, "head": head, "kind": kind, "module": "Demo.Statements"}


B_ONLY = (binder(0, "Hyp.B"),)


def log_with(nested=(), nested_challenge=(), main=B_ONLY):
    return hyp_log(decls={"Demo.main": main, "Demo.main_of_b": B_ONLY},
                   challenge={"BetaAudit.Demo.main": main, "BetaAudit.Demo.main_of_b": B_ONLY,
                              "BetaAudit.Demo.proof_a": ()},
                   extra=list(nested) + list(nested_challenge))


def test_an_older_lean_pkg_skips_the_new_lines():
    """The compatibility contract: lean-pkg before 0.33.0 reads only lines matching ^hyp-[a-z-]+: and refuses an
    unknown one, so the new lines must not start with `hyp-`, and a section with them is still complete."""
    lines = [nested_line("Demo.main", nb("exists>#1", "Hyp.A")),
             nested_line("Demo.main", config="comparator.json")]
    assert not any(re.match(r"^(hyp-[a-z-]+):", x) for x in lines)
    fx = hyp.facts(log_with(nested=lines[:1]))
    assert fx["ok"] and fx["nested"] == {"Demo.main": [nb("exists>#1", "Hyp.A")]}
    assert hyp.facts(log_with())["nested"] == {}                       # a log written before the lines


@pytest.mark.parametrize("bad, why", [
    (hyp_line("nested-hyp", v=1, theorem="Demo.main", binders=[{"i": 0, "head": "Hyp.A"}]),
     "a binder is not {path, head, kind, module}"),
    (hyp_line("nested-hyp", v=1, theorem="Demo.main"), "missing ['binders']"),
    (hyp_line("nested-hyp-challenge", v=1, theorem="X", binders=[]), "missing ['config']"),
])
def test_a_malformed_nested_line_makes_the_section_incomplete(bad, why):
    fx = hyp.facts(log_with(nested=[bad]))
    assert not fx["ok"] and why in fx["why"]


def test_a_second_nested_line_for_one_theorem_is_refused():
    line = nested_line("Demo.main", nb("exists>#1", "Hyp.A"))
    other = nested_line("Demo.main")
    fx = hyp.facts(log_with(nested=[line, other]))
    assert not fx["ok"] and "a second `nested-hyp:` line for Demo.main" in fx["why"]


def test_a_listed_input_nested_under_an_exists_is_in_the_type(lp, env, capsys):
    """main lists Hyp.A and Hyp.B; Hyp.A sits after a leading ∃, so only nested-hyp shows it. At gate and at
    promote it is not `hypothesis-not-in-type`, and the claim is conditional, never verified."""
    cond_gated(env, log=log_with(
        nested=[nested_line("Demo.main", nb("exists>#1", "Hyp.A"))],
        nested_challenge=[nested_line("BetaAudit.Demo.main", nb("exists>#1", "Hyp.A"), config="comparator.json")]))
    for stage in ("gate", "promote"):
        _rc, data = ledger(lp, env, capsys, stage=stage)
        row = by_id(data)["main"]
        assert "hypothesis-not-in-type" not in codes(row), (stage, row["diagnostics"])
        assert row["status"] != "verified"


def test_without_the_nested_fact_it_is_still_refused_and_the_message_says_where_it_looked(lp, env, capsys):
    cond_gated(env, log=log_with())                                       # an older log: no nested-hyp lines
    _rc, data = ledger(lp, env, capsys, stage="gate")
    d = detail(by_id(data)["main"], "hypothesis-not-in-type")
    assert d == "Hyp.A is not the head of a hypothesis binder of Demo.main"
    cond_gated(env, log=log_with(nested=[nested_line("Demo.main", nb("and.2>#0", "Hyp.Z"))]))
    _rc, data = ledger(lp, env, capsys, stage="gate")
    d = detail(by_id(data)["main"], "hypothesis-not-in-type")
    assert d.endswith(", nor of one nested under an ∃ or an ∧ of its conclusion")


def test_the_challenge_theorem_needs_it_too_at_promote(lp, env, capsys):
    cond_gated(env, log=log_with(nested=[nested_line("Demo.main", nb("exists>#1", "Hyp.A"))]))
    _rc, data = ledger(lp, env, capsys)                                   # no nested-hyp-challenge line
    assert "of the Challenge theorem BetaAudit.Demo.main" in detail(by_id(data)["main"], "hypothesis-not-in-type")


def test_a_nested_axiom_is_inadmissible(lp, env, capsys):
    cond_gated(env, log=log_with(nested=[nested_line("Demo.main", nb("exists>#1", "Hyp.A", kind="axiom"))]))
    _rc, data = ledger(lp, env, capsys, stage="gate")
    assert "Hyp.A is an axiom, not a def" in detail(by_id(data)["main"], "hypothesis-inadmissible")


def test_an_unlisted_nested_package_input_warns_with_its_path(lp, env, capsys, monkeypatch):
    from lean_pkg import gate as gate_mod

    from .test_conditional_closeout import _beta, _check
    _beta(env, monkeypatch, binders=[])
    text = hyp_log(decls={"Demo.foo_le_bar": ()}, challenge={}, configs=(), facts=[],
                   extra=[nested_line("Demo.foo_le_bar", nb("exists>#1", "Hyp.A"))])
    monkeypatch.setattr(gate_mod, "sealed_log_text", lambda repo, rec, rel: text)
    rc, _text, data = _check(lp, env, capsys)
    w = [x for x in data["warnings"] if "open question 7" in x]
    assert rc == 0 and len(w) == 1, data["warnings"]
    assert "takes the assumption Hyp.A nested in its statement (at exists>#1), a Prop def of the package" in w[0]


def test_an_unlisted_nested_inductive_input_warns(lp, env, capsys, monkeypatch):
    from lean_pkg import gate as gate_mod

    from .test_conditional_closeout import _beta, _check
    _beta(env, monkeypatch, binders=[])
    text = hyp_log(decls={"Demo.foo_le_bar": ()}, challenge={}, configs=(), facts=[],
                   extra=[nested_line("Demo.foo_le_bar", nb("and.2>#3", "Hyp.A", kind="inductive"))])
    monkeypatch.setattr(gate_mod, "sealed_log_text", lambda repo, rec, rel: text)
    rc, _text, data = _check(lp, env, capsys)
    w = [x for x in data["warnings"] if "open question 7" in x]
    assert rc == 0 and len(w) == 1, data["warnings"]
    assert "takes the assumption Hyp.A nested in its statement (at and.2>#3), an inductive Prop of the package" in w[0]
