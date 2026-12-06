#!/usr/bin/env python3
"""`public-safety NAME --baseline REF` counts only new hits, and `--repo DIR` scans a second clone without a
scratch registry. A field report: before each push of a branch, the whole history was rescanned (about 13 min on
a public package) and the same 8 blocking hits, already public on main, were sorted from new ones by hand; the
second clone needed a registry copy with local_path rewritten. History reachable from REF is not scanned; a tree
hit the same file at REF also has is pre-existing; ok (and the exit code) counts the new hits only."""

from __future__ import annotations

import json
import subprocess

from .conftest import _git, make_repo, repo_head
from .test_public_safety import SECRET_PATH, SECRET_WORD, history_leak_repo, make_env, run


def payload(lp, capsys, reg, *extra) -> tuple[int, dict]:
    rc = run(lp, reg, "public-safety", "pkg", "--json", *extra)
    return rc, json.loads(capsys.readouterr().out)


def test_history_reachable_from_the_baseline_is_not_scanned_and_new_history_is(lp, tmp_path, capsys):
    repo, leaked = history_leak_repo(tmp_path)                     # an old commit holds a private path
    reg = make_env(tmp_path, repo)
    base = repo_head(repo)
    assert run(lp, reg, "public-safety", "pkg") == 1                # without a baseline: the old hit blocks
    capsys.readouterr()
    rc, p = payload(lp, capsys, reg, "--baseline", base)
    assert rc == 0 and p["ok"] is True and p["hits"] == []
    assert p["baseline"] == {"ref": base, "commit": base, "new_hits": 0, "preexisting_hits": 0,
                             "unchanged_files": 3}                  # the baseline is HEAD: no tracked file is read
    (repo / "NOTES.txt").write_text(f"see {SECRET_PATH}\n")         # a new leak, then removed: history only
    _git(repo, "add", "NOTES.txt")
    _git(repo, "commit", "-q", "-m", "notes")
    new = repo_head(repo)
    _git(repo, "rm", "-q", "NOTES.txt")
    _git(repo, "commit", "-q", "-m", "drop notes")
    rc, p = payload(lp, capsys, reg, "--baseline", base)
    assert rc == 1 and [(h["where"], h["commit"], h["baseline"]) for h in p["hits"]] == [("history", new, "new")]
    assert leaked not in json.dumps(p)                              # the old leak is not reported


def test_a_tree_hit_already_at_the_baseline_is_pre_existing_even_if_its_line_moved(lp, tmp_path, capsys):
    repo = make_repo(tmp_path / "pkg-repo", extra_files={
        ".lean-pkg-private-patterns": f"{SECRET_WORD}\n", "Main.lean": f"-- see {SECRET_WORD}\ntheorem t : True := trivial\n"})
    _git(repo, "rm", "-q", "--cached", ".lean-pkg-private-patterns")
    _git(repo, "commit", "-q", "-m", "untrack")
    base = repo_head(repo)
    reg = make_env(tmp_path, repo)
    (repo / "Main.lean").write_text(f"-- header\n-- see {SECRET_WORD}\ntheorem t : True := trivial\n")
    _git(repo, "commit", "-q", "-am", "a line above")
    rc, p = payload(lp, capsys, reg, "--baseline", base, "--no-history")
    assert rc == 0 and [h["baseline"] for h in p["hits"]] == ["pre-existing"]
    assert p["baseline"]["preexisting_hits"] == 1 and p["baseline"]["new_hits"] == 0
    run(lp, reg, "public-safety", "pkg", "--baseline", base, "--no-history")
    out = capsys.readouterr().out
    assert f"ok: no new blocking hit since {base}" in out and "pre-existing hit(s) (already at" in out
    (repo / "Main.lean").write_text(f"-- header\n-- see {SECRET_WORD}\n-- and {SECRET_WORD} again here\n")
    _git(repo, "commit", "-q", "-am", "a new line")
    rc, p = payload(lp, capsys, reg, "--baseline", base, "--no-history")
    assert rc == 1 and sorted(h["baseline"] for h in p["hits"]) == ["new", "pre-existing"]


def test_a_baseline_that_is_not_a_commit_is_refused(lp, tmp_path, capsys):
    repo, _leaked = history_leak_repo(tmp_path)
    reg = make_env(tmp_path, repo)
    assert run(lp, reg, "public-safety", "pkg", "--baseline", "origin/nope") == 1
    assert "--baseline origin/nope: not a commit in this repository" in capsys.readouterr().err


def test_repo_scans_a_second_clone_with_the_registered_patterns_file(lp, tmp_path, capsys):
    repo = make_repo(tmp_path / "pkg-repo", extra_files={"Main.lean": "theorem t : True := trivial\n"})
    (repo / ".lean-pkg-private-patterns").write_text(f"{SECRET_WORD}\n")      # untracked, as it should be
    reg = make_env(tmp_path, repo)
    clone = tmp_path / "second-clone"
    subprocess.run(["git", "clone", "-q", str(repo), str(clone)], check=True)
    _git(clone, "remote", "set-url", "origin", "git@github.com:example/pkg.git")
    (clone / "Branch.lean").write_text(f"-- {SECRET_WORD}\n")
    _git(clone, "add", "Branch.lean")
    _git(clone, "commit", "-q", "-m", "branch work")
    rc = run(lp, reg, "public-safety", "pkg", "--json", "--no-history", "--repo", str(clone))
    cap = capsys.readouterr()
    p = json.loads(cap.out)
    assert rc == 1 and [h["path"] for h in p["hits"]] == ["Branch.lean"]
    assert p["repo_override"]["path"] == str(clone.resolve())
    assert "has no .lean-pkg-private-patterns; using the registered checkout's" in cap.err
    assert SECRET_WORD not in cap.out


def test_a_path_name_hit_already_at_the_baseline_is_pre_existing(lp, tmp_path, capsys):
    """A path-name hit's own path is redacted, so it is matched at the baseline before redaction: a receipt named
    after a machine, already public on main, does not block; a new one does."""
    word = "nodeheron"
    old = f".lean-receipts/0123456789ab-systemd-user-pkg-v1-{word}.service-{'a' * 32}-h-0123456789ab.json"
    repo = make_repo(tmp_path / "pkg-repo", extra_files={old: "{}\n"})
    (repo / ".lean-pkg-private-patterns").write_text(f"block: (?i){word}\n")       # untracked
    base = repo_head(repo)
    new = old.replace("-v1-", "-v2-")
    (repo / new).write_text("{}\n")
    _git(repo, "add", "-f", new)
    _git(repo, "commit", "-q", "-m", "a new receipt")
    reg = make_env(tmp_path, repo)
    rc, p = payload(lp, capsys, reg, "--baseline", base)
    named = sorted(h["baseline"] for h in p["hits"] if h["kind"] == "path-name")
    assert rc == 1 and named == ["new", "pre-existing"], p["hits"]
    assert word not in json.dumps(p)
    _git(repo, "rm", "-q", new)
    _git(repo, "commit", "-q", "-m", "drop it")
    rc, p = payload(lp, capsys, reg, "--baseline", base)
    hist = [h for h in p["hits"] if h["kind"] == "path-name" and h["where"] == "history"]
    assert rc == 1 and len(hist) == 1                                  # the removed new path, in the history


def test_a_file_unchanged_since_the_baseline_is_not_read_again(lp, tmp_path, capsys, monkeypatch):
    """LO field report: with a baseline, the tree scan still decompressed every large receipt on each call. A file
    byte-identical at the baseline is not read (its hits would be pre-existing); a changed file still is."""
    from lean_pkg import public_safety as ps
    repo = make_repo(tmp_path / "pkg-repo", extra_files={
        ".lean-pkg-private-patterns": f"{SECRET_WORD}\n", "Old.lean": f"-- {SECRET_WORD}\n", "New.lean": "-- ok\n"})
    _git(repo, "rm", "-q", "--cached", ".lean-pkg-private-patterns")
    _git(repo, "commit", "-q", "-m", "untrack")
    base = repo_head(repo)
    (repo / "New.lean").write_text(f"-- {SECRET_WORD} new\n")
    _git(repo, "commit", "-q", "-am", "a new private word")
    reg = make_env(tmp_path, repo)
    read: list[str] = []
    real = ps._scan_file_or_blob
    monkeypatch.setattr(ps, "_scan_file_or_blob", lambda sc, opener, size, where, rel, *a, **k:
                        read.append(rel) or real(sc, opener, size, where, rel, *a, **k))
    rc, p = payload(lp, capsys, reg, "--baseline", base, "--no-history")
    assert rc == 1 and [h["path"] for h in p["hits"]] == ["New.lean"]        # only the changed file was read
    assert "Old.lean" not in read and "New.lean" in read
    assert p["baseline"]["unchanged_files"] >= 1
    (repo / "Old.lean").write_text(f"-- {SECRET_WORD}\n-- edited, not committed\n")   # a dirty copy is read again
    read.clear()
    payload(lp, capsys, reg, "--baseline", base, "--no-history")
    assert "Old.lean" in read
