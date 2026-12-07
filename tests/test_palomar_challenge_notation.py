#!/usr/bin/env python3
"""palomar check warns when a Challenge defines notation, syntax, macros, elaborators or delaborators.

Such a command can make a theorem print as something other than what the kernel checks (`notation "‖" x "‖"
=> f x` reads as a norm whatever `f` is), so a reader of the Challenge must read it. lean-pkg cannot judge
what it means: it is a `warn` gap, never an error, like `challenge.import`.
"""

from __future__ import annotations

import json

import pytest

from .test_palomar_check import files, make_pkg

CLAIMS = """\
schema: claims/1
package: gamma
claims:
- id: gamma/foo
  decl: Gamma.foo
  kind: theorem
  summary: A trivial fact.
  file: Gamma/Main.lean
  status: reusable
"""


def pkg(tmp_path, body: str):
    fm = files(**{"Challenge.lean": f"module\n\npublic import Mathlib\n\n{body}\ntheorem Gamma.foo : True := sorry\n",
                  "claims.yaml": CLAIMS})
    return make_pkg(tmp_path, fm)


def check(lp, reg, capsys, *argv):
    rc = lp.main(["--registry", str(reg), "palomar", "check", "gamma", *argv])
    return rc, capsys.readouterr().out


@pytest.mark.parametrize("line, kind", [
    ('notation "‖" x "‖" => Nat.succ x', "notation"),
    ('local notation "𝔼" => Nat.succ', "notation"),
    ("scoped[Gamma] notation3 \"∑ \"(...)\", \"r:67:(scoped f => f 0) => r", "notation"),
    ("infixl:65 \" +' \" => Nat.add", "notation"),
    ('prefix:max "√" => Nat.sqrt', "notation"),
    ('macro "triv" : term => `(True)', "macro"),
    ("macro_rules | `(foo) => `(True)", "macro"),
    ('syntax "foo" : term', "syntax"),
    ('elab "bar" : term => return Lean.mkConst ``True', "elab"),
    ("@[app_unexpander Nat.succ] def unexpandSucc : Lean.PrettyPrinter.Unexpander := fun _ => throw ()", "delab"),
    ("@[delab app.Nat.succ] def delabSucc : Lean.PrettyPrinter.Delaborator.Delab := failure", "delab"),
])
def test_each_kind_is_a_warn_gap_naming_the_line(lp, tmp_path, capsys, line, kind):
    _repo, reg = pkg(tmp_path, line)
    rc, out = check(lp, reg, capsys, "--json")
    data = json.loads(out)
    (g,) = [x for x in data["gaps"] if x["code"] == "challenge.notation"]
    assert rc == 0 and data["ready"] is True
    assert g["severity"] == "warn" and g["paths"] == ["Challenge.lean"]
    assert f"{kind} (line 5)" in g["detail"]
    assert g["fix"].startswith("state the Challenge with Mathlib's own notation")


def test_one_gap_lists_every_command(lp, tmp_path, capsys):
    _repo, reg = pkg(tmp_path, 'notation "‖" x "‖" => Nat.succ x\n\nmacro "triv" : term => `(True)')
    rc, out = check(lp, reg, capsys, "--json")
    (g,) = [x for x in json.loads(out)["gaps"] if x["code"] == "challenge.notation"]
    assert "notation (line 5), macro (line 7)" in g["detail"]
    rc, text = check(lp, reg, capsys)
    assert rc == 0 and any(ln.startswith("  WARN  challenge.notation: comparator.json: challenge_module Challenge "
                                         "defines notation (line 5), macro (line 7)") for ln in text.splitlines())


@pytest.mark.parametrize("body", [
    '-- notation "x" => y',
    '/-- macro "triv" : term => `(True) -/\ndef Gamma.s : String := "syntax foo"',
    "theorem Gamma.notation_ok : True := trivial",
    "def Gamma.syntaxTree : Nat := 1",
    "theorem Gamma.elab_free (elab : Nat) : elab = elab := rfl",
    "open Nat in\ntheorem Gamma.bar : True := trivial",
])
def test_comments_strings_names_and_binders_are_not_commands(lp, tmp_path, capsys, body):
    _repo, reg = pkg(tmp_path, body)
    rc, out = check(lp, reg, capsys, "--json")
    assert rc == 0 and not [x for x in json.loads(out)["gaps"] if x["code"] == "challenge.notation"]
