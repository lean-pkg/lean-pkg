#!/usr/bin/env python3
"""A package declares the comparator configuration it submits to Palomar (registry `palomar_config`,
`lean-pkg update NAME --palomar-config REL`): `palomar check` then judges only it by default. Without the
declaration every tracked configuration is judged, as before, and each now gets its own verdict line. A field
report: a library gate configuration whose Challenge imports the package's reference modules by design was judged
as if it were the submission (11 warnings, each asking to rewrite it), next to the real submission configuration."""

from __future__ import annotations

import json

import yaml

from lean_pkg import palomar_check as pc

from .test_palomar_check import CONFIG, codes, files, make_pkg, run

BAD = dict(CONFIG, judged_as={})                       # an unknown key: an error gap for that configuration
TWO = {"comparator/config-gate.json": json.dumps(BAD)}


def declare(reg, value) -> None:
    data = yaml.safe_load(reg.read_text())
    data["packages"]["gamma"]["palomar_config"] = value
    reg.write_text(yaml.safe_dump(data, sort_keys=False))


def test_without_a_declaration_each_configuration_has_its_own_verdict(lp, tmp_path, capsys):
    _repo, reg = make_pkg(tmp_path, files(**TWO))
    rc, data = run(lp, reg, capsys)
    assert rc == 1 and data["config_source"] == "every configuration"                 # the verdict needs them all
    per = {p["config"]: p for p in data["per_config"]}
    assert per["comparator.json"]["ready"] is True and per["comparator/config-gate.json"]["ready"] is False
    assert per["comparator/config-gate.json"]["error"] >= 1
    assert lp.main(["--registry", str(reg), "palomar", "check", "gamma"]) == 1
    out = capsys.readouterr().out
    assert "  config comparator.json: READY" in out and "  config comparator/config-gate.json: NOT READY" in out
    assert "--palomar-config REL" in out


def test_a_declared_submission_is_judged_alone(lp, tmp_path, capsys):
    repo, reg = make_pkg(tmp_path, files(**TWO))
    declare(reg, "comparator.json")
    rc, data = run(lp, reg, capsys)
    assert rc == 0 and data["configs"] == ["comparator.json"] and data["per_config"] == []
    assert data["config_source"] == "palomar_config" and "comparator.unknown_key" not in codes(data)
    lp.main(["--registry", str(reg), "palomar", "check", "gamma"])
    assert "config comparator.json: the declared submission (palomar_config)" in capsys.readouterr().out
    pkg = yaml.safe_load(reg.read_text())["packages"]["gamma"]
    from lean_pkg import core
    assert pc.summary(pkg, repo, core.git_head(repo))["ready"] is True      # gate --check and publish agree
    rc, data = run(lp, reg, capsys, "--config", "comparator/config-gate.json")   # --config still wins
    assert rc == 1 and data["config_source"] == "--config"


def test_a_declared_configuration_that_is_not_tracked_is_an_error(lp, tmp_path, capsys):
    _repo, reg = make_pkg(tmp_path, files())
    declare(reg, "comparator/config-palomar.json")
    rc, data = run(lp, reg, capsys)
    gap = codes(data)["comparator.path_missing"]
    assert rc == 1 and gap["detail"].startswith("palomar_config comparator/config-palomar.json is not a comparator")
    assert "--palomar-config REL" in gap["fix"]


def test_update_sets_and_clears_the_declaration(lp, tmp_path, capsys):
    _repo, reg = make_pkg(tmp_path, files(**TWO))
    base = ["--registry", str(reg), "update", "gamma"]
    assert lp.main(base + ["--palomar-config", "comparator.json"]) == 0
    assert yaml.safe_load(reg.read_text())["packages"]["gamma"]["palomar_config"] == "comparator.json"
    assert lp.main(base + ["--palomar-config", ""]) == 0
    assert yaml.safe_load(reg.read_text())["packages"]["gamma"].get("palomar_config") is None
    capsys.readouterr()
    assert lp.main(base + ["--palomar-config", "../outside.json"]) != 0
