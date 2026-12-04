#!/usr/bin/env python3
"""Path names are published like file contents. A field report: a public package's receipt files are named after
the systemd unit (`...-v080-<machine>.service-...`), so lab machine names were public in 12 paths, and
public-safety never looked at a path name. It now checks every path name, in the tree and in the history, against
the private block patterns (the patterns file's block lines and the record's derived names; the built-in patterns
stay on content), and `receipt systemd` warns when the unit name holds such a name or this machine's own."""

from __future__ import annotations

import json
import pathlib

from lean_pkg import public_safety as ps

from .conftest import _git, make_repo, repo_head
from .test_public_safety import make_env, run

WORD = "nodeheron"                      # a lab machine's name, in the package's private patterns
PATTERNS = f"block: (?i){WORD}\n"
RECEIPT = f".lean-receipts/0123456789ab-systemd-user-pkg-v1-{WORD}.service-{'a' * 32}-h-0123456789ab.json"


def payload(lp, capsys, reg, *extra) -> dict:
    run(lp, reg, "public-safety", "pkg", "--json", *extra)
    return json.loads(capsys.readouterr().out)


def test_a_private_name_in_a_tree_path_is_a_blocking_hit(lp, tmp_path, capsys):
    repo = make_repo(tmp_path / "pkg-repo", extra_files={".lean-pkg-private-patterns": PATTERNS, RECEIPT: "{}\n"})
    _git(repo, "rm", "-q", "--cached", ".lean-pkg-private-patterns")
    _git(repo, "commit", "-q", "-m", "untrack the patterns file")
    reg = make_env(tmp_path, repo)
    p = payload(lp, capsys, reg, "--no-history")
    hits = [h for h in p["hits"] if h["kind"] == "path-name"]
    assert p["ok"] is False and len(hits) == 1, p["hits"]
    h = hits[0]
    assert h["where"] == "tree" and h["pattern"] == ".lean-pkg-private-patterns:1" and h["severity"] == "block"
    assert h["path"].startswith(".lean-receipts/") and "[…]" in h["path"] and "[…]" in h["excerpt"]
    assert WORD not in json.dumps(p)                                   # the name is never printed


def test_a_removed_path_is_a_history_hit_once_and_a_tree_path_is_not_repeated(lp, tmp_path, capsys):
    repo = make_repo(tmp_path / "pkg-repo", extra_files={"Main.lean": "theorem t : True := trivial\n"})
    (repo / ".lean-pkg-private-patterns").write_text(PATTERNS)         # untracked: read, never published
    (repo / ".lean-receipts").mkdir()
    (repo / RECEIPT).write_text("{}\n")
    _git(repo, "add", "-f", RECEIPT)
    _git(repo, "commit", "-q", "-m", "receipt")
    added = repo_head(repo)
    _git(repo, "rm", "-q", RECEIPT)
    _git(repo, "commit", "-q", "-m", "drop the receipt")
    kept = f"logs/run-{WORD}.txt"                                      # still in the tree: a tree hit only
    (repo / "logs").mkdir()
    (repo / kept).write_text("ok\n")
    _git(repo, "add", kept)
    _git(repo, "commit", "-q", "-m", "log")
    reg = make_env(tmp_path, repo)
    hits = [h for h in payload(lp, capsys, reg)["hits"] if h["kind"] == "path-name"]
    assert sorted((h["where"], h.get("commit")) for h in hits) == [("history", added), ("tree", None)], hits


def test_built_in_patterns_and_warn_lines_do_not_apply_to_path_names(lp, tmp_path, capsys):
    """notes/ is an internal directory by path (its own hit); a warn line and the e-mail pattern match no name."""
    repo = make_repo(tmp_path / "pkg-repo", extra_files={
        ".lean-pkg-private-patterns": f"warn: (?i){WORD}\n", f"docs/{WORD}.md": "ok\n",
        "notes/plan.md": "ok\n", "people/a@b.example.md": "ok\n"})
    _git(repo, "rm", "-q", "--cached", ".lean-pkg-private-patterns")
    _git(repo, "commit", "-q", "-m", "untrack")
    reg = make_env(tmp_path, repo)
    p = payload(lp, capsys, reg, "--no-history")
    assert not [h for h in p["hits"] if h["kind"] == "path-name"], p["hits"]
    assert ("notes/plan.md", "internal-dir notes/") in {(h["path"], h["pattern"]) for h in p["hits"]}


def test_a_name_derived_from_the_record_is_checked_in_path_names(lp, tmp_path, capsys):
    repo = make_repo(tmp_path / "pkg-repo", extra_files={RECEIPT: "{}\n"})
    reg = make_env(tmp_path, repo, workspace=WORD)
    hits = [h for h in payload(lp, capsys, reg, "--no-history")["hits"] if h["kind"] == "path-name"]
    assert [h["pattern"] for h in hits] == ["registry workspace"]


def test_the_unit_name_warning(tmp_path, monkeypatch):
    from lean_pkg import receipt
    monkeypatch.setattr(receipt.getpass, "getuser", lambda: "idtester")
    monkeypatch.setattr(receipt.socket, "gethostname", lambda: "kq7box.lab.example.org")
    repo = pathlib.Path(tmp_path)
    (repo / ".lean-pkg-private-patterns").write_text(PATTERNS)
    w = ps.unit_name_warning(f"pkg-v1-{WORD}.service", repo)
    assert w and ".lean-pkg-private-patterns:1" in w and "job_id, its file names" in w
    assert "local host name" in ps.unit_name_warning("pkg-v1-kq7box.service", repo)
    assert ps.unit_name_warning("pkg-v1-verify.service", repo) is None
    assert ps.unit_name_warning("pkg-v1-kq7boxes.service", repo) is None   # matched as a word only
