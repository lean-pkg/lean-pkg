#!/usr/bin/env python3
"""The registry is written without YAML anchors and aliases, and read so that no two records share a list. A
field report: records sharing default empty lists (aliases, depends_on, keywords) were written as `&idNNN` anchors
and `*idNNN` aliases, numbered in file order, so one anchor added by a write renumbered every later one: a
one-record `claims sync` rewrote 33,168 lines of lean-packages.yaml. Loaded, an alias is one Python object, so a
change to one record's list would also change every record sharing it."""

from __future__ import annotations

import difflib

import yaml

from lean_pkg import core


def _registry(shared: list) -> dict:
    """Three records; b and c reuse a's list objects, as records built from one default would."""
    rec = lambda name, extra=None: {"name": name, "local_path": f"/src/{name}", "aliases": shared,  # noqa: E731
                                    "depends_on": shared, "keywords": shared, **(extra or {})}
    return {"version": 3, "packages": {"a": rec("a"), "b": rec("b", {"claims": []}), "c": rec("c")}}


def test_a_save_writes_no_anchor_and_reloads_the_same(tmp_path):
    p = tmp_path / "lean-packages.yaml"
    data = _registry([])
    core.save_registry(p, data)
    text = p.read_text()
    assert "&id" not in text and "*id" not in text
    assert yaml.safe_load(text) == yaml.safe_load(yaml.safe_dump(data, sort_keys=False))


def test_records_loaded_from_an_anchored_file_share_no_list(tmp_path):
    p = tmp_path / "lean-packages.yaml"
    p.write_text(yaml.safe_dump(_registry([]), sort_keys=False))        # how lean-pkg 0.30.4 and older wrote it
    assert "&id" in p.read_text()
    data = core.load_registry(p)
    a, b = data["packages"]["a"], data["packages"]["b"]
    a["aliases"].append("x")
    assert b["aliases"] == [] and data["packages"]["c"]["depends_on"] == [] and a["aliases"] == ["x"]


def test_a_one_record_write_changes_only_that_records_lines(tmp_path):
    """The field case: a write to b leaves b's list shared with a later record (code reusing one default list), so
    the old dumper put a new anchor in b and renumbered the anchors of every later record."""
    p = tmp_path / "lean-packages.yaml"
    later = []                                                          # c and d share a list: an anchor in c
    rec = lambda name, lst: {"name": name, "local_path": f"/src/{name}", "aliases": lst}  # noqa: E731
    p.write_text(yaml.safe_dump({"version": 3, "packages": {
        "a": rec("a", []), "b": rec("b", []), "c": rec("c", later), "d": rec("d", later)}}, sort_keys=False))
    assert "&id001" in p.read_text()
    core.save_registry(p, core.load_registry(p))                       # the one-time rewrite (no-op before the fix)
    before = p.read_text()
    data = core.load_registry(p)
    data["packages"]["b"]["claims"] = [{"id": "b/one", "decl": "B.one"}]
    data["packages"]["b"]["keywords"] = data["packages"]["c"]["aliases"]   # one object, two records
    core.save_registry(p, data)
    after = p.read_text()
    lines = before.splitlines()
    first_b, first_c = lines.index("  b:"), lines.index("  c:")
    changed = [i for tag, i1, i2, _j1, _j2 in difflib.SequenceMatcher(a=lines, b=after.splitlines()).get_opcodes()
               if tag != "equal" for i in range(i1, max(i2, i1 + 1))]
    assert changed and all(first_b < i <= first_c for i in changed), changed   # an insert at b's end: at c's index
    assert after.splitlines()[-len(lines) + first_c:] == lines[first_c:]    # c and d: not one line changed
    assert "&id" not in after and "*id" not in after
