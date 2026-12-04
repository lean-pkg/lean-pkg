#!/usr/bin/env python3
"""A public package's checkout must not commit with a personal address: `gate` (every form, `--check` included)
prints a stderr WARN and `doctor NAME` an `identity` warn line when the effective author or committer email is
not a GitHub noreply address. A field report: the registered checkout committed the evidence commit of a public
package with the global identity, a personal address, and only public-safety noticed, after the commit. Never a
refusal; the address itself is never printed, only its domain."""

from __future__ import annotations

import subprocess

import pytest

from lean_pkg import fresh_repo

from .conftest import read_reg, write_reg

NOREPLY = "12345+tester@users.noreply.github.com"
PERSONAL = "someone.private@uni.example.org"


@pytest.fixture(autouse=True)
def only_local_config(monkeypatch, tmp_path):
    """No global or system git identity and no identity env: what the checkout's own config says is all git has."""
    empty = tmp_path / "empty-gitconfig"
    empty.write_text("")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for v in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL", "GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME", "EMAIL"):
        monkeypatch.delenv(v, raising=False)


def identity(repo, email: str) -> None:
    subprocess.run(["git", "-C", str(repo), "config", "--local", "user.name", "Tester"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "--local", "user.email", email], check=True)


def make_public(env) -> None:
    reg = read_reg(env)
    reg["packages"]["beta"]["visibility"] = "public"
    write_reg(env, reg)


def test_the_warning_names_the_domain_never_the_address(env, monkeypatch):
    repo = env.repo_b
    identity(repo, PERSONAL)
    w = fresh_repo.identity_warning(repo, {"status": "public"}, "beta")
    assert w and "author: an address at uni.example.org" in w and "committer: an address at uni.example.org" in w
    assert "someone.private" not in w and "config user.email ID+LOGIN@users.noreply.github.com" in w
    assert fresh_repo.identity_warning(repo, {"status": "verified-private"}, "beta") is None   # not public history
    identity(repo, NOREPLY)
    assert fresh_repo.identity_warning(repo, {"status": "upstreamed"}, "beta") is None
    assert fresh_repo.identity_warning(repo, {"visibility": "public"}, "beta") is None
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", PERSONAL)          # the env override is what the commit would use
    w = fresh_repo.identity_warning(repo, {"status": "public"}, "beta")
    assert w and "committer: an address at uni.example.org" in w and "author:" not in w


def test_doctor_name_has_an_identity_line(lp, env, capsys):
    def doctor() -> str:
        capsys.readouterr()
        lp.main(["--registry", str(env.registry), "doctor", "beta"])
        return next(x for x in capsys.readouterr().out.splitlines() if " identity: " in x)
    identity(env.repo_b, PERSONAL)
    assert doctor().startswith("n/a identity: beta: not public")
    make_public(env)
    line = doctor()
    assert line.startswith("warn identity: beta: the checkout's commit identity is not a GitHub noreply address")
    assert "someone.private" not in line
    identity(env.repo_b, NOREPLY)
    assert doctor().startswith("ok identity: beta: the checkout commits as a GitHub noreply address")


def test_gate_check_warns_before_the_evidence_commit(lp, env, capsys):
    receipt = env.repo_b / ".lean-receipts" / "seed.json"
    argv = ["--registry", str(env.registry), "gate", "beta", "--check", "--receipt", str(receipt)]
    make_public(env)
    identity(env.repo_b, PERSONAL)
    capsys.readouterr()
    rc = lp.main(argv)
    err = capsys.readouterr().err
    assert rc == 0, err                                            # a warning, never a refusal
    assert "WARN: beta: the checkout's commit identity is not a GitHub noreply address" in err
    assert "someone.private" not in err
    identity(env.repo_b, NOREPLY)
    lp.main(argv)
    assert "commit identity" not in capsys.readouterr().err
