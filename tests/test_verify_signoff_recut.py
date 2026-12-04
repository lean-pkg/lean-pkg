#!/usr/bin/env python3
"""verify cuts the receipts again when only lean-pkg-signoff.json changed since the gated commit. The file is not
a build input, so such a HEAD stays covered by the receipts (`already verified`); but the page and R11 read its
smoke marks at the receipts' commit as well as at HEAD (comparator_config.smoke_configs, a union), so a mark
dropped after the gate would count until some build-input change. A field report dropped a smoke mark and verify
said `already verified ... nothing to do`."""

from __future__ import annotations

import json

from .conftest import _git
from .test_command_tree_stage2 import VERIFY_SH, fake_steps, run, steps_of
from .test_page import prepare

SIGNOFF = "lean-pkg-signoff.json"
RUNNABLE = {"verify.sh": VERIFY_SH}   # what verify needs before it runs a step (comparator.json: the fixture's)


def _signoff(smoke: bool) -> str:
    cfg = {"smoke": {"reason": "a sanity theorem that tests the comparator set-up"}} if smoke else {}
    return json.dumps({"schema": "lean-pkg-signoff/1", "configs": {"comparator.json": cfg} if smoke else {}},
                      indent=2) + "\n"


def _commit(repo, rel: str, text: str) -> str:
    (repo / rel).write_text(text)
    _git(repo, "add", rel)
    _git(repo, "commit", "-q", "-m", rel)
    return _git(repo, "rev-parse", "HEAD").stdout.strip()


def test_a_changed_signoff_file_cuts_the_receipts_again(lp, env, capsys, monkeypatch, tmp_path):
    gated = prepare(env, extra=RUNNABLE)
    repo = env.repo_b
    head = _commit(repo, SIGNOFF, _signoff(smoke=False))           # a sidecar added after the gate: it differs
    calls, _ = fake_steps(monkeypatch, repo)
    rc, out, err = run(lp, capsys, "--registry", str(env.registry), "verify", "beta", "--unit", "v-verify",
                       "--work-dir", str(tmp_path / "w"))
    assert rc == 0, err
    assert "already verified" not in out
    assert (f"{SIGNOFF} changed since the gated commit {gated[:12]} (HEAD {head[:12]} is otherwise covered by its "
            f"receipts)") in out
    assert steps_of(calls)[:2] == ["receipt comparator", "receipt systemd"] and steps_of(calls)[-1] == "gate beta"
    assert any(w == head for w in calls[1])                          # the lower tier binds HEAD, not the gate
    calls.clear()
    rc, out, _err = run(lp, capsys, "--registry", str(env.registry), "--json", "verify", "beta", "--dry-run")
    data = json.loads(out)
    assert data["signoff_changed"] == gated and not data.get("already")


def test_dropping_a_mark_cuts_them_again_too_and_other_docs_do_not(lp, env, capsys, monkeypatch, tmp_path):
    """The field case: the mark was in the gated commit and HEAD drops it. A README edit alone stays covered."""
    repo = env.repo_b
    _commit(repo, SIGNOFF, _signoff(smoke=True))
    prepare(env, extra=RUNNABLE)                                     # gated with the mark
    calls, _ = fake_steps(monkeypatch, repo)
    _commit(repo, "README.md", "# beta\n\nA note.\n")
    rc, out, _err = run(lp, capsys, "--registry", str(env.registry), "verify", "beta")
    assert rc == 0 and "already verified" in out and calls == []     # docs-only: nothing to do, as before
    _commit(repo, SIGNOFF, _signoff(smoke=False))
    calls, _ = fake_steps(monkeypatch, repo)                         # the fake receipts bind the new HEAD
    rc, out, err = run(lp, capsys, "--registry", str(env.registry), "verify", "beta", "--unit", "v-verify",
                       "--work-dir", str(tmp_path / "w"))
    assert rc == 0, err
    assert f"{SIGNOFF} changed since the gated commit" in out and steps_of(calls)[0] == "receipt comparator"
