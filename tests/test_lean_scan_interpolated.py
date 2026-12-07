#!/usr/bin/env python3
"""lean_pkg.lean_scan reads an interpolated string (`s!"…"`, `m!"…"`, `f!"…"`) to its real end.

The `{…}` holes of an interpolated string are Lean terms, and a term may hold its own string literal.
The scanner used to end the outer string at the first `"` inside a hole, so a valid file could be
refused (an unmatched `}`, an unclosed string or comment) or its later declarations missed by search.
"""

from __future__ import annotations

import importlib

import pytest


@pytest.fixture()
def scan(lp):
    return importlib.import_module("lean_pkg.lean_scan")


TAIL = "\n\ntheorem t : True := trivial\n\ntheorem u : True := trivial\n"
CASES = {
    "brace in a nested string": 'def m (x : Nat) : String := s!"{f "a}"} y"',
    "escaped quote in a nested string": 'def m (x : Nat) : String := s!"{h "\\"" x}"',
    "comment opener in a nested string": 'def m : String := s!"{k "/-"}"',
    "line comment opener in a nested string": 'def m (x : Nat) : String := m!"{g "-- not" x} y"',
    "nested interpolated string": 'def m (x : Nat) : String := s!"a {s!"b {x} \\"c\\""} d"',
    "char literal and brace in a hole": "def m (c : Char) : String := f!\"{if c = '}' then \"}\" else \"{\"}\"",
    "escaped brace in the text": 'def m (x : Nat) : String := s!"\\{ re := {x} }"',
}


@pytest.mark.parametrize("src", CASES.values(), ids=CASES.keys())
def test_every_declaration_after_an_interpolated_string_is_read(scan, src):
    text = src + TAIL
    assert [d[2] for d in scan.declarations(text)][-2:] == ["t", "u"]
    assert [s.key for s in scan.decl_spans(text, "")[0]][-2:] == ["t", "u"]
    out = scan.strip_comments(text)
    assert len(out) == len(text) and "theorem t" in out and "theorem u" in out


@pytest.mark.parametrize("src", CASES.values(), ids=CASES.keys())
def test_the_whole_interpolated_string_is_one_string_region(scan, src):
    start = src.index('!"') + 1
    regions = [r for r in scan._lex(src + TAIL) if r[2] == "string"]
    assert (start, len(src), "string") in regions


def test_a_quote_inside_a_comment_in_a_hole_does_not_open_a_string(scan):
    src = 'def m (x : Nat) : String := s!"{x /- a " b -/} -- {x -- c "\n}"' + TAIL
    assert [d[2] for d in scan.declarations(src)] == ["m", "t", "u"]


@pytest.mark.parametrize("src", [
    'def m (x : Nat) : String := s!"{x"\n',          # the hole never closes
    'def m (x : Nat) : String := s!"{x}\n',          # the string never closes
    'def m : String := s!"{f "a}"\n',               # the nested string never closes
])
def test_an_unclosed_interpolated_string_is_refused(scan, src):
    with pytest.raises(scan.ScanError):
        scan.strip_comments(src)


def test_a_plain_string_with_braces_is_unchanged(scan):
    src = 'def m : String := "{ x" ++ "}"' + TAIL
    assert [d[2] for d in scan.declarations(src)] == ["m", "t", "u"]
    assert [r for r in scan._lex(src) if r[2] == "string"] == [(18, 23, "string"), (27, 30, "string")]
