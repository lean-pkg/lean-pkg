#!/usr/bin/env python3
"""core.render_cache: one page render memoizes the reads and scans it repeats (git_show_bytes, lean_scan._mask
and declarations, comparator_config._components). A field report: a 6,632-claim companion's page --site did not
finish in 5 h and took about 9 minutes with these memoized. The memo lives only inside the scope, returns copies
of mutable results, and changes no byte of any output."""

from __future__ import annotations

from lean_pkg import comparator_config as cc
from lean_pkg import core, lean_scan
from lean_pkg import page as page_mod

from .conftest import _git, read_reg
from .test_page import prepare

LEAN = "namespace Demo\n\n/-- a doc -/\ntheorem a : True := trivial -- comment\n\nend Demo\n"


def test_the_memo_lives_only_inside_the_scope(tmp_path):
    _git(tmp_path, "init", "-q")
    (tmp_path / "f.txt").write_text("one\n")
    _git(tmp_path, "add", "f.txt")
    _git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-q", "-m", "f")
    assert core._RENDER_MEMO is None
    with core.render_cache():
        assert core.git_show_bytes(tmp_path, "f.txt") == b"one\n"
        with core.render_cache():                               # nested: the outer memo, not a new one
            assert core.git_show_bytes(tmp_path, "f.txt") == b"one\n"
            assert len(core._RENDER_MEMO["git_show_bytes"]) == 1
        assert core._RENDER_MEMO is not None                    # the inner exit keeps the outer memo
    assert core._RENDER_MEMO is None
    (tmp_path / "f.txt").write_text("two\n")
    _git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-q", "-am", "g")
    assert core.git_show_bytes(tmp_path, "f.txt") == b"two\n"   # outside a scope: never a stale read


def test_a_scope_reads_each_file_once(tmp_path, monkeypatch):
    calls = []
    real = core._git_show_bytes_uncached
    monkeypatch.setattr(core, "_git_show_bytes_uncached", lambda *a: calls.append(a) or real(*a))
    _git(tmp_path, "init", "-q")
    (tmp_path / "f.txt").write_text("x\n")
    _git(tmp_path, "add", "f.txt")
    _git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-q", "-m", "f")
    for _ in range(3):
        core.git_show_bytes(tmp_path, "f.txt")
    assert len(calls) == 3
    with core.render_cache():
        for _ in range(3):
            core.git_show_bytes(tmp_path, "f.txt")
    assert len(calls) == 4


def test_memoized_results_are_copies():
    with core.render_cache():
        masked, docs = lean_scan._mask(LEAN)
        docs.append((0, 0, "tampered"))
        assert lean_scan._mask(LEAN)[1] != docs and lean_scan._mask(LEAN)[0] == masked
        decls = lean_scan.declarations(LEAN)
        decls.clear()
        assert [d[2] for d in lean_scan.declarations(LEAN)] == ["Demo.a"]
        parts = cc._components("Demo.«a»")
        parts.append("x")
        assert cc._components("Demo.«a»") == ["Demo", "a"]
    assert [d[2] for d in lean_scan.declarations(LEAN)] == ["Demo.a"]   # the same answers outside a scope
    assert cc._components("Demo.«a»") == ["Demo", "a"] and cc._components("not a name!") is None


def test_a_cached_render_is_byte_identical_to_an_uncached_one(env, monkeypatch):
    prepare(env)
    pkg = read_reg(env)["packages"]["beta"]
    cached, facts_c, warn_c = page_mod.render_all(pkg, env.repo_b)
    assert core._RENDER_MEMO is None
    calls = []
    real = core._git_show_bytes_uncached
    monkeypatch.setattr(core, "_git_show_bytes_uncached", lambda *a: calls.append(a) or real(*a))
    plain, facts_p, warn_p = page_mod._render_all(pkg, env.repo_b)     # no scope: nothing memoized
    uncached_reads = len(calls)
    calls.clear()
    again, _f, _w = page_mod.render_all(pkg, env.repo_b)
    assert cached == plain == again and facts_c == facts_p and warn_c == warn_p
    assert set(cached) == {"readme", "verification.md", "coverage.md", "html"}
    assert len(calls) < uncached_reads                                # the scope reads each file once
