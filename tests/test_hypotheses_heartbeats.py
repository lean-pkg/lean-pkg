"""HypProbe heartbeats (field report: 83 Challenge theorems). The challenge probe ran in one Core context whose
heartbeat count started once, so the whole run's work shared Lean's default budget; it ran out in the witness
search after printing every hyp-challenge line; the run exited 1, so the job wrote a Challenge hyp-error and no
Challenge facts (hyp-done counted 0). Each step on one theorem now has
its own budget (the real-Lean test is in test_hypotheses_probe.py). A witness search that runs out of its own
budget prints a hyp-skip whose reason starts with WITNESS_SKIP: the ledger reads it as unchecked, never as a
witness-type-mismatch, and it does not touch that theorem's corollary search."""

from __future__ import annotations

from lean_pkg import hypotheses as hyp

from .test_claims_ledger import by_id, codes, hyp_line, hyp_log, ledger
from .test_hypotheses_ledger import _witness_setup, detail

WSKIP = f"{hyp.WITNESS_SKIP} (maxHeartbeats 200000): its witness facts are not read"


def test_the_python_prefix_is_the_lean_one():
    assert f'def WITNESS_SKIP : String := "{hyp.WITNESS_SKIP}"' in hyp.SCRIPT.read_text(encoding="utf-8")


def test_a_witness_skip_is_kept_apart_from_a_corollary_skip():
    many = hyp_line("hyp-skip", theorem="X.t", reason="13 distinct hypothesis constants, more than 12")
    fx = hyp.facts(hyp_log(extra=[many, hyp_line("hyp-skip", theorem="X.t", reason=WSKIP)]))
    assert fx["ok"]
    assert fx["skips"] == {"X.t": "13 distinct hypothesis constants, more than 12"}
    assert fx["witness_skips"] == {"X.t": WSKIP}


def test_a_witness_search_that_ran_out_is_unchecked_not_a_mismatch(lp, env, capsys):
    _witness_setup(env, [hyp_line("hyp-skip", theorem="BetaAudit.Demo.main", reason=WSKIP)])
    _rc, data = ledger(lp, env, capsys)
    main = by_id(data)["main"]
    assert main["witness"] == {"claim": "beta/wit", "state": "unchecked"}
    assert "witness-type-mismatch" not in codes(main)
    assert "the witness search for BetaAudit.Demo.main was not completed" in detail(main, "hypotheses-unchecked")
    assert not any("corollary search was skipped" in d["detail"] for r in data["claims"] for d in r["diagnostics"])


def test_the_section_report_names_the_witness_search():
    text = hyp_log(extra=[hyp_line("hyp-skip", theorem="X.t", reason=WSKIP)])
    _summary, refusals, lines = hyp.judge_structure(text)
    assert refusals == []
    assert any(x.startswith("· hypotheses: witness search skipped for X.t (the witness search ran out") for x in lines)
