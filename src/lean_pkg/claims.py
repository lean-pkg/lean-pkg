# lean-pkg claims -- named, reusable results declared next to the Lean source
"""Claims: `claims.yaml` (schema `claims/1`) at a package repository's root.

A claim is a named mathematical object or result someone might reuse. The file
travels with the commit; the registry only caches the last synced copy (with
the commit it was read at) so search works offline. `claims sync` reads the
file at HEAD, `claims list` prints the cache, `claims check` re-validates it.
Nothing derived is typed by hand; nothing hand-authored is inferred.
"""

from __future__ import annotations

import pathlib
import re
import sys

import yaml

from . import core
from . import index as idx
from . import lean_scan
from . import statements_module as stm

CLAIMS_SCHEMA = "claims/1"
SUPPORTED_CLAIMS_SCHEMAS = (CLAIMS_SCHEMA,)
DEFAULT_CLAIMS_FILE = "claims.yaml"
CLAIMS_TOP_KEYS = ("schema", "package", "claims")
# `statements_module` (proposal 0003, #369): the one module of Prop definitions a Challenge may import, so a
# hypothesis can be named in the Challenge type (statements_module.py). Optional; absent means none.
OPTIONAL_TOP_KEYS = ("statements_module",)
CLAIM_KEYS = ("id", "decl", "kind", "summary", "aliases", "keywords", "file", "status",
              "superseded_by", "citation", "depends_on")
REQUIRED_CLAIM_KEYS = ("id", "decl", "kind", "summary", "file", "status")
CLAIM_DEFAULTS = {"aliases": [], "keywords": [], "superseded_by": None, "citation": None,
                  "depends_on": []}
CLAIM_KINDS = ("definition", "lemma", "theorem", "construction", "library")
CLAIM_STATUSES = ("reusable", "internal", "experimental", "superseded")
# Optional claim keys (#6 field report): accepted by claims/1, kept in the normalized claim only when set, so
# a claims file without them normalizes (and caches) exactly as before. `manuscript_findings` records what the
# formalization found in the manuscript (a misprint, a proof gap) without lowering any status;
# `statement_basis: corrected` says the claim is verified for the corrected statement (required with a misprint).
# `judged_as` (#CM): the comparator theorem name that judges this claim, when the Challenge theorem is not named
# after the claim's decl (`Audit.exit_mean` for `Pkg.integral_eval_exitTimeTrunc_Ioo`). It replaces the naming
# rule for that claim: the claim is covered by exactly that `theorem_names` entry and by nothing else, and the
# name credits no other claim (comparator_config.claim_covered).
# `hypotheses`, `discharges`, `witness` (proposal 0003, stage H2, #320): a conditional claim names the assumptions
# its declaration takes as explicit binders; a corollary claim says which hypotheses of another claim it removes,
# and with which proof claims; a witness claim shows that the hypotheses can hold together. Same package only
# (open question 2). Proposal 0011: `witness` is accepted on any claim, conditional or not; a claim that sets
# only `witness` stays verified when the facts to judge it are missing (its witness is then `unchecked`).
OPTIONAL_CLAIM_KEYS = ("statement_basis", "manuscript_findings", "judged_as", "hypotheses", "discharges", "witness",
                       "hypothesis_sources")
# hypothesis_sources: {listed hypothesis: {kind, cite}}. kind `imported`: the hypothesis is a published theorem the
# package takes as an input, not an unproved step of the paper (a field report: Royen's Gaussian correlation
# inequality). The claim stays conditional (nothing here proves it); the ledger and the page say "imported" and cite.
SOURCE_KINDS = ("imported",)
SOURCE_KEYS = ("kind", "cite")
CONDITIONAL_KEYS = ("hypotheses", "discharges", "witness")
DISCHARGE_KEYS = ("claim", "hypotheses", "proofs")
CROSS_PACKAGE_DISCHARGE = "cross-package discharge is not implemented (proposal 0003, open question 2)"
JUDGED_KINDS = ("theorem", "lemma")          # comparator_config.CLAIM_KINDS: what a configuration can judge
STATEMENT_BASES = ("as-printed", "corrected")
FINDING_KEYS = ("id", "kind", "location", "summary", "lean_evidence", "fixed_in")
FINDING_KINDS = ("misprint", "proof-gap")
LOCATION_KEYS = ("label", "tex_line", "page")
REQUIRED_LOCATION_KEYS = ("label",)
EVIDENCE_KEYS = ("decl", "file")
FIXED_IN_RE = re.compile(r"^arXiv:(\d{4}\.\d{4,5}|[a-z][a-z-]*(\.[A-Z]{2})?/\d{7})v[1-9][0-9]*$")
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
CLAIM_ID_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)/([a-z0-9][a-z0-9-]*)$")
KEYWORD_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def slug_of_decl(decl: str) -> str:
    """Kebab-case slug of a Lean name: `Demo.foo_le_bar` -> `demo-foo-le-bar`."""
    s = re.sub(r"[^a-z0-9]+", "-", str(decl).lower()).strip("-")
    return s or "claim"


def package_trust(pkg: dict) -> str:
    """The package's trust as the index computes it from the registry's evidence pointers:
    palomar (a registered, not withdrawn id), comparator, lower-tier, else none."""
    if any(p.get("id") and p.get("version") and not p.get("withdrawn_at")
           for p in (pkg.get("palomar") or []) if isinstance(p, dict)):
        return "palomar"
    gate = pkg.get("gate") or {}
    if gate.get("comparator"):
        return "comparator"
    if gate.get("receipt"):
        return "lower-tier"
    return "none"


# --------------------------------------------------------------------------
# schema: load, validate, dump

def load_claims_text(text: str, where: str) -> dict:
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise core.Fail(f"{where}: not valid YAML: {e}") from e
    if not isinstance(data, dict):
        raise core.Fail(f"{where}: top level is not a mapping")
    return data


def normalize_finding(f: dict) -> dict:
    """A manuscript finding in FINDING_KEYS order, its location with every LOCATION_KEYS key (null filled)."""
    out = {k: f.get(k) for k in FINDING_KEYS}
    loc = f.get("location")
    if isinstance(loc, dict):
        out["location"] = {k: loc.get(k) for k in LOCATION_KEYS}
    return out


def normalize_claim(c: dict) -> dict:
    """A claim with every key present, in CLAIM_KEYS order (defaults filled), then each OPTIONAL_CLAIM_KEYS key
    that is set (a null basis or an empty findings list is left out, so older caches compare equal)."""
    out = {k: (c[k] if k in c else CLAIM_DEFAULTS.get(k)) for k in CLAIM_KEYS}
    if c.get("statement_basis") is not None:
        out["statement_basis"] = c["statement_basis"]
    if c.get("judged_as") is not None:
        out["judged_as"] = c["judged_as"]
    if c.get("manuscript_findings"):
        fs = c["manuscript_findings"]
        out["manuscript_findings"] = [normalize_finding(f) if isinstance(f, dict) else f for f in fs] \
            if isinstance(fs, list) else fs
    if c.get("hypotheses"):                      # [] or absent: not conditional, normalized exactly as before
        out["hypotheses"] = c["hypotheses"]
    if c.get("discharges") is not None:
        d = c["discharges"]
        out["discharges"] = {k: d.get(k) for k in DISCHARGE_KEYS} if isinstance(d, dict) and set(d) == set(
            DISCHARGE_KEYS) else d
    if c.get("witness") is not None:
        out["witness"] = c["witness"]
    if c.get("hypothesis_sources"):
        out["hypothesis_sources"] = c["hypothesis_sources"]
    return out


def uses_conditional_keys(c) -> list[str]:
    """The CONDITIONAL_KEYS a claim sets: a non-empty hypotheses list, a discharges, a witness ([] for none)."""
    if not isinstance(c, dict):
        return []
    return [k for k in CONDITIONAL_KEYS if (c.get(k) if k == "hypotheses" else c.get(k) is not None)]


def findings_of(c) -> list[dict]:
    """A claim's manuscript findings that are mappings ([] when the key is absent or malformed)."""
    fs = c.get("manuscript_findings") if isinstance(c, dict) else None
    return [f for f in fs if isinstance(f, dict)] if isinstance(fs, list) else []


def _evidence_ref(e, claim_file) -> tuple[str, str] | None:
    """(decl, file) of one lean_evidence entry: a Lean name (looked up in the claim's file) or {decl, file}."""
    if isinstance(e, str):
        return e, claim_file
    if isinstance(e, dict) and set(e) == set(EVIDENCE_KEYS):
        return e.get("decl"), e.get("file")
    return None


def _finding_errors(f, where: str, claim_file) -> list[str]:
    if not isinstance(f, dict):
        return [f"{where} must be a mapping with keys {list(FINDING_KEYS)}"]
    extra = sorted(set(f) - set(FINDING_KEYS))
    missing = [k for k in FINDING_KEYS if k not in f]
    errors = []
    if extra:
        errors.append(f"{where}: unknown key(s) {extra} (a manuscript finding has exactly {list(FINDING_KEYS)})")
    if missing:
        errors.append(f"{where}: missing key(s) {missing}")
    if extra or missing:
        return errors
    if not (isinstance(f["id"], str) and SLUG_RE.match(f["id"])):
        errors.append(f"{where}.id must be a slug [a-z0-9][a-z0-9-]*, got {f['id']!r}")
    if f["kind"] not in FINDING_KINDS:
        errors.append(f"{where}.kind must be one of {FINDING_KINDS}, got {f['kind']!r}")
    loc = f["location"]
    if not isinstance(loc, dict):
        errors.append(f"{where}.location must be a mapping with keys {list(LOCATION_KEYS)} (label required)")
    else:
        lx = sorted(set(loc) - set(LOCATION_KEYS))
        lm = [k for k in REQUIRED_LOCATION_KEYS if k not in loc]
        if lx:
            errors.append(f"{where}.location: unknown key(s) {lx} (allowed {list(LOCATION_KEYS)})")
        if lm:
            errors.append(f"{where}.location: missing key(s) {lm} (the manuscript's label, e.g. a "
                          f"theorem or equation number)")
        if "label" in loc and not _one_line(loc["label"], 120):
            errors.append(f"{where}.location.label must be one line of at most 120 characters; "
                          f"{_line_why(loc['label'], 120)}")
        for k in ("tex_line", "page"):
            v = loc.get(k)
            if v is not None and not (isinstance(v, int) and not isinstance(v, bool) and v >= 1):
                errors.append(f"{where}.location.{k} must be null or a positive integer, got {v!r}")
    if not _one_line(f["summary"]):
        errors.append(f"{where}.summary must be one sentence (one line, at most 300 characters); "
                      f"{_line_why(f['summary'])}")
    ev = f["lean_evidence"]
    if not isinstance(ev, list):
        errors.append(f"{where}.lean_evidence must be a list of Lean declaration names or {{decl, file}} mappings")
    else:
        for j, e in enumerate(ev):
            ref = _evidence_ref(e, claim_file)
            if ref is None:
                errors.append(f"{where}.lean_evidence[{j}] must be a Lean declaration name or a mapping with "
                              f"exactly {list(EVIDENCE_KEYS)}, got {e!r}")
                continue
            decl, rel = ref
            if not lean_scan.is_name(decl) or decl == TODO:
                errors.append(f"{where}.lean_evidence[{j}] must name a Lean declaration, got {decl!r}")
            if isinstance(e, dict) and not (idx._is_rel(rel) and str(rel).endswith(".lean")):
                errors.append(f"{where}.lean_evidence[{j}].file must be a repo-relative .lean path, got {rel!r}")
    fx = f["fixed_in"]
    if fx is not None and not (isinstance(fx, str) and FIXED_IN_RE.match(fx)):
        errors.append(f"{where}.fixed_in must be null or arXiv:<id>v<N> (e.g. arXiv:2501.01234v2), got {fx!r}")
    return errors


def _optional_errors(c: dict, where: str) -> list[str]:
    """statement_basis and manuscript_findings (both optional). A claim with a misprint finding is verified only
    for the corrected statement, so it must say `statement_basis: corrected`; `corrected` without a recorded
    misprint names no correction and is refused too."""
    errors = []
    basis = c.get("statement_basis")
    if basis is not None and basis not in STATEMENT_BASES:
        errors.append(f"{where}.statement_basis must be null or one of {STATEMENT_BASES}, got {basis!r}")
    fs = c.get("manuscript_findings")
    if fs is None:
        fs = []
    if not isinstance(fs, list):
        return errors + [f"{where}.manuscript_findings must be a list of findings"]
    for j, f in enumerate(fs):
        errors += _finding_errors(f, f"{where}.manuscript_findings[{j}]", c.get("file"))
    judged = c.get("judged_as")
    if judged is not None:
        if not (isinstance(judged, str) and lean_scan.is_name(judged)) or judged == TODO:
            errors.append(f"{where}.judged_as must be null or the full Lean name of a comparator theorem (a "
                          f"theorem_names entry), got {judged!r}")
        elif c.get("kind") not in JUDGED_KINDS:
            errors.append(f"{where} ({c.get('id')}): judged_as is set but kind is {c.get('kind')!r}; a comparator "
                          f"configuration judges only {' and '.join(JUDGED_KINDS)} claims")
    errors += _conditional_errors(c, where)
    misprints = [f.get("id") for f in fs if isinstance(f, dict) and f.get("kind") == "misprint"]
    if misprints and basis != "corrected":
        errors.append(f"{where} ({c.get('id')}): misprint finding(s) {misprints} need statement_basis: corrected "
                      f"(the claim is verified for the corrected statement, not the printed one), got {basis!r}")
    if basis == "corrected" and not misprints:
        errors.append(f"{where} ({c.get('id')}): statement_basis corrected needs a misprint finding naming the "
                      f"correction")
    return errors


def _name_list_errors(v, where: str, what: str) -> list[str]:
    """A list of distinct fully qualified Lean names (the decl grammar), never the TODO placeholder."""
    if not isinstance(v, list):
        return [f"{where} must be a list of fully qualified Lean names ({what}), got {v!r}"]
    errors = []
    for j, x in enumerate(v):
        if x == TODO:
            errors.append(f"{where}[{j}] is the placeholder {TODO}; name the declaration of {what}")
        elif not (isinstance(x, str) and lean_scan.is_name(x)):
            errors.append(f"{where}[{j}] must be the fully qualified Lean name of {what}, got {x!r}")
    dups = sorted({x for x in v if isinstance(x, str) and v.count(x) > 1})
    if dups:
        errors.append(f"{where} repeats {dups} (list each name once)")
    return errors


def _conditional_errors(c: dict, where: str) -> list[str]:
    """hypotheses, discharges and witness on one claim (proposal 0003, stage H2); the rules that read another
    claim of the file are in _conditional_cross_errors."""
    errors = []
    cid, kind = c.get("id"), c.get("kind")
    hyps = c.get("hypotheses")
    if hyps is not None:
        errors += _name_list_errors(hyps, f"{where}.hypotheses", "an assumption (a def or inductive Prop)")
        if hyps and kind not in JUDGED_KINDS:
            errors.append(f"{where} ({cid}): hypotheses is set but kind is {kind!r}; only "
                          f"{' and '.join(JUDGED_KINDS)} claims take hypotheses")
    d = c.get("discharges")
    if d is not None:
        if not isinstance(d, dict) or set(d) != set(DISCHARGE_KEYS):
            got = sorted(map(str, d)) if isinstance(d, dict) else repr(d)
            errors.append(f"{where}.discharges must be a mapping with exactly the keys {list(DISCHARGE_KEYS)}, "
                          f"got {got}")
        else:
            if kind not in JUDGED_KINDS:
                errors.append(f"{where} ({cid}): discharges is set but kind is {kind!r}; a corollary is a "
                              f"{' or '.join(JUDGED_KINDS)} claim")
            t = d["claim"]
            if not (isinstance(t, str) and CLAIM_ID_RE.match(t)):
                errors.append(f"{where}.discharges.claim must be a claim id <package>/<slug>, got {t!r}")
            elif t == cid:
                errors.append(f"{where} ({cid}): discharges.claim names the claim itself; a corollary discharges "
                              f"hypotheses of another claim")
            dh = d["hypotheses"]
            errors += _name_list_errors(dh, f"{where}.discharges.hypotheses", "a discharged assumption")
            if isinstance(dh, list) and not dh:
                errors.append(f"{where}.discharges.hypotheses must name at least one hypothesis of "
                              f"discharges.claim")
            ps = d["proofs"]
            if not isinstance(ps, list) or not all(isinstance(x, str) and CLAIM_ID_RE.match(x) for x in ps):
                errors.append(f"{where}.discharges.proofs must be a list of claim ids <package>/<slug>, one per "
                              f"discharged hypothesis, got {ps!r}")
            else:
                if isinstance(dh, list) and len(ps) != len(dh):
                    errors.append(f"{where} ({cid}): discharges.proofs has {len(ps)} claim id(s) and "
                                  f"discharges.hypotheses {len(dh)}; give one proof claim per discharged "
                                  f"hypothesis, in the same order")
                if cid in ps:
                    errors.append(f"{where} ({cid}): discharges.proofs names the claim itself; a proof claim "
                                  f"proves the hypothesis, the corollary removes it")
    w = c.get("witness")
    if w is not None:
        if not (isinstance(w, str) and CLAIM_ID_RE.match(w)):
            errors.append(f"{where}.witness must be a claim id <package>/<slug>, got {w!r}")
        elif w == cid:
            errors.append(f"{where} ({cid}): witness names the claim itself; a witness is another claim showing "
                          f"that the hypotheses can hold together")
        # proposal 0011: any claim whose theorem has a hypothesis may name a witness, not only a conditional
        # one; a declaration with no hypothesis at all is caught by the probe (witness-type-mismatch)
    errors += _source_errors(c, where)
    return errors


def _source_errors(c: dict, where: str) -> list[str]:
    hs = c.get("hypothesis_sources")
    if hs is None:
        return []
    if not isinstance(hs, dict) or not hs:
        return [f"{where}.hypothesis_sources must be a non-empty mapping from a hypothesis the claim lists to "
                f"{{kind: imported, cite: TEXT}}, got {hs!r}"]
    own = [h for h in c.get("hypotheses") or [] if isinstance(h, str)]
    errors = []
    for name, v in hs.items():
        at = f"{where}.hypothesis_sources[{name!r}]"
        if name not in own:
            errors.append(f"{at}: {name} is not one of the claim's hypotheses ({', '.join(own) or 'none'})")
        if not isinstance(v, dict) or set(v) != set(SOURCE_KEYS):
            errors.append(f"{at} must be {{kind, cite}} exactly, got {v!r}")
        elif v["kind"] not in SOURCE_KINDS:
            errors.append(f"{at}.kind must be one of {', '.join(SOURCE_KINDS)}, got {v['kind']!r}")
        elif not isinstance(v["cite"], str) or not v["cite"].strip():
            errors.append(f"{at}.cite must name the published source (authors, year, where), got {v['cite']!r}")
    return errors


def imported_only(c: dict) -> bool:
    """Whether every hypothesis the claim lists is marked imported (hypothesis_sources)."""
    own = [h for h in c.get("hypotheses") or [] if isinstance(h, str)]
    hs = c.get("hypothesis_sources") if isinstance(c.get("hypothesis_sources"), dict) else {}
    return bool(own) and all(isinstance(hs.get(h), dict) and hs[h].get("kind") == "imported" for h in own)


def _conditional_cross_errors(claims: list, by_id: dict, pkg_name: str | None) -> list[str]:
    """The hypotheses rules that read another claim of the file: the discharges target, after following
    superseded_by, its proof claims and the witness claim."""
    errors: list[str] = []

    def _local(ref: str, cid: str, key: str) -> dict | None:
        if pkg_name and not ref.startswith(pkg_name + "/"):
            errors.append(f"{cid}: {key} {ref!r} is a claim of another package: {CROSS_PACKAGE_DISCHARGE}")
            return None
        if ref not in by_id:
            errors.append(f"{cid}: {key} {ref!r} is not a claim in this file")
            return None
        return by_id[ref]

    for c in claims:
        if not isinstance(c, dict) or not isinstance(c.get("id"), str):
            continue
        cid = c["id"]
        d = c.get("discharges")
        if isinstance(d, dict) and set(d) == set(DISCHARGE_KEYS):
            t = d["claim"]
            target = _local(t, cid, "discharges.claim") if (
                isinstance(t, str) and CLAIM_ID_RE.match(t) and t != cid) else None
            seen = [t]
            while target is not None and isinstance(target.get("superseded_by"), str) \
                    and target["superseded_by"] in by_id and target["superseded_by"] not in seen:
                seen.append(target["superseded_by"])           # a superseded target: follow superseded_by
                target = by_id[seen[-1]]
            tid = seen[-1]
            via = f" (superseded by {tid})" if tid != t else ""
            if target is not None and tid == cid:
                errors.append(f"{cid}: discharges.claim {t!r} is superseded by the claim itself")
            elif target is not None:
                th = target.get("hypotheses")
                th = [x for x in th if isinstance(x, str)] if isinstance(th, list) else []
                dh = [x for x in d["hypotheses"] if isinstance(x, str)] if isinstance(d["hypotheses"], list) \
                    else []
                if target.get("kind") not in JUDGED_KINDS:
                    errors.append(f"{cid}: discharges.claim {t!r}{via} has kind {target.get('kind')!r}; only a "
                                  f"{' or '.join(JUDGED_KINDS)} claim has hypotheses to discharge")
                missing = [x for x in dh if x not in th]
                if missing:
                    errors.append(f"{cid}: discharges.hypotheses {missing} are not hypotheses of {tid}{via} "
                                  f"(its hypotheses: {th})")
                own = c.get("hypotheses")
                own = [x for x in own if isinstance(x, str)] if isinstance(own, list) else []
                rest = [x for x in th if x not in dh]
                if not missing and set(own) != set(rest):
                    errors.append(f"{cid}: hypotheses {own} must equal the hypotheses of {tid}{via} minus the "
                                  f"discharged ones, {rest}")
            ps = d["proofs"]
            for p in ps if isinstance(ps, list) else []:
                if isinstance(p, str) and CLAIM_ID_RE.match(p) and p != cid:
                    pc = _local(p, cid, "discharges.proofs entry")
                    if pc is not None and pc.get("kind") not in JUDGED_KINDS:
                        errors.append(f"{cid}: discharges.proofs entry {p!r} has kind {pc.get('kind')!r}; a "
                                      f"proof claim is a {' or '.join(JUDGED_KINDS)} claim")
        w = c.get("witness")
        if isinstance(w, str) and CLAIM_ID_RE.match(w) and w != cid:
            wc = _local(w, cid, "witness")
            if wc is not None and wc.get("kind") not in JUDGED_KINDS:
                errors.append(f"{cid}: witness {w!r} has kind {wc.get('kind')!r}; a witness is a "
                              f"{' or '.join(JUDGED_KINDS)} claim")
    return errors


def dump_claims(doc: dict) -> str:
    ordered = {"schema": doc["schema"], "package": doc["package"],
               "claims": [normalize_claim(c) for c in doc["claims"]]}
    return yaml.safe_dump(ordered, sort_keys=False, default_flow_style=False,
                          allow_unicode=True, width=100)


SUMMARY_LIMIT = 300      # a longer claim or finding summary is refused (_one_line)
SUMMARY_WARN = 280       # #412: above this, `claims check` warns before the refusal


def summary_length_warnings(doc) -> list[str]:
    """WARN (never a failure) for each claim and manuscript-finding summary of SUMMARY_WARN + 1 to SUMMARY_LIMIT
    characters (counted as _one_line counts them): still accepted, one small edit away from the refusal."""
    out: list[str] = []
    claims = doc.get("claims") if isinstance(doc, dict) else None
    if not isinstance(claims, list):
        return out

    def check(s, where: str) -> None:
        if isinstance(s, str) and s.strip() and "\n" not in s.strip() and SUMMARY_WARN < len(s) <= SUMMARY_LIMIT:
            out.append(f"{where}.summary is {len(s)} characters, close to the {SUMMARY_LIMIT}-character limit "
                       f"(a longer one is refused); shorten it to {SUMMARY_WARN} or fewer")

    for i, c in enumerate(claims):
        if not isinstance(c, dict):
            continue
        where = f"claims[{i}]" + (f" ({c['id']})" if isinstance(c.get("id"), str) else "")
        check(c.get("summary"), where)
        findings = c.get("manuscript_findings")
        for j, f in enumerate(findings if isinstance(findings, list) else []):
            if isinstance(f, dict):
                check(f.get("summary"), f"{where}.manuscript_findings[{j}]")
    return out


def _one_line(s, limit: int = 300) -> bool:
    return isinstance(s, str) and bool(s.strip()) and "\n" not in s.strip() and len(s) <= limit


def _line_why(s, limit: int = 300) -> str:
    """Why `s` fails _one_line, for the error message (field report: a 301-character single-line citation was
    told only "must be null or one line")."""
    if not isinstance(s, str):
        return f"got {type(s).__name__}"
    if not s.strip():
        return "it is empty"
    if "\n" in s.strip():
        return f"it spans {len(s.strip().splitlines())} lines"
    return f"it is {len(s)} characters, over the {limit}-character limit"


def _claim_errors(c, i: int, package: str | None) -> list[str]:
    where = f"claims[{i}]"
    if not isinstance(c, dict):
        return [f"{where} must be a mapping"]
    errors = []
    extra = sorted(set(c) - set(CLAIM_KEYS) - set(OPTIONAL_CLAIM_KEYS))
    missing = [k for k in REQUIRED_CLAIM_KEYS if k not in c]
    if extra:
        errors.append(f"{where}: unknown key(s) {extra} (schema {CLAIMS_SCHEMA} allows "
                      f"{list(CLAIM_KEYS) + list(OPTIONAL_CLAIM_KEYS)})")
    if missing:
        errors.append(f"{where}: missing key(s) {missing}")
    if extra or missing:
        return errors
    errors += _optional_errors(c, where)             # on the claim as written: normalizing drops unknown keys
    c = normalize_claim(c)
    m = CLAIM_ID_RE.match(str(c["id"])) if isinstance(c["id"], str) else None
    if not m:
        errors.append(f"{where}.id must be <package>/<slug> with slug [a-z0-9][a-z0-9-]*, got {c['id']!r}")
    elif package is not None and m.group(1) != package:
        errors.append(f"{where}.id {c['id']!r} must start with the package name {package!r}/")
    if not lean_scan.is_name(c["decl"]):
        errors.append(f"{where}.decl must be a Lean declaration name (dotted; no spaces outside «»), "
                      f"got {c['decl']!r}")
    elif c["decl"] == TODO:
        errors.append(f"{where} ({c['id']}): decl is the `claims migrate` placeholder {TODO}; name the declaration")
    if isinstance(c["summary"], str) and c["summary"].strip().startswith(TODO):
        errors.append(f"{where} ({c['id']}): summary is the `claims migrate` placeholder "
                      f"{c['summary'].strip()[:40]!r}; write the one-sentence summary")
    if c["kind"] not in CLAIM_KINDS:
        errors.append(f"{where}.kind must be one of {CLAIM_KINDS}, got {c['kind']!r}")
    if c["status"] not in CLAIM_STATUSES:
        errors.append(f"{where}.status must be one of {CLAIM_STATUSES}, got {c['status']!r}")
    if not _one_line(c["summary"]):
        errors.append(f"{where}.summary must be one sentence (one line, at most 300 characters); "
                      f"{_line_why(c['summary'])}")
    if not (idx._is_rel(c["file"]) and str(c["file"]).endswith(".lean")):
        errors.append(f"{where}.file must be a repo-relative .lean path, got {c['file']!r}")
    if not isinstance(c["aliases"], list):
        errors.append(f"{where}.aliases must be a list of one-line phrases (at most 120 characters each)")
    else:
        for j, a in enumerate(c["aliases"]):
            if not _one_line(a, 120):
                errors.append(f"{where}.aliases[{j}] must be a one-line phrase (at most 120 characters); "
                              f"{_line_why(a, 120)}")
    if not isinstance(c["keywords"], list) or not all(
            isinstance(k, str) and KEYWORD_RE.match(k) for k in c["keywords"]):
        errors.append(f"{where}.keywords must be a list of lowercase tags ([a-z0-9-])")
    if c["citation"] is not None and not _one_line(c["citation"]):
        errors.append(f"{where}.citation must be null or one line of at most 300 characters; "
                      f"{_line_why(c['citation'])}")
    sb = c["superseded_by"]
    if sb is not None and not (isinstance(sb, str) and CLAIM_ID_RE.match(sb)):
        errors.append(f"{where}.superseded_by must be null or a claim id, got {sb!r}")
    if c["status"] == "superseded" and sb is None:
        errors.append(f"{where}: status superseded needs superseded_by (claims are never deleted)")
    if c["status"] != "superseded" and sb is not None:
        errors.append(f"{where}: superseded_by is set but status is {c['status']!r}, not superseded")
    if sb is not None and sb == c["id"]:
        errors.append(f"{where}: a claim cannot supersede itself")
    deps = c["depends_on"]
    if not isinstance(deps, list) or not all(isinstance(d, str) and CLAIM_ID_RE.match(d) for d in deps):
        errors.append(f"{where}.depends_on must be a list of claim ids <package>/<slug>")
    elif c["id"] in deps:
        errors.append(f"{where}: a claim cannot depend on itself")
    return errors


def validate_claims(doc, package: str | None = None) -> list[str]:
    """Every error in a `claims/1` document; [] when valid. Unknown keys are refused."""
    if not isinstance(doc, dict):
        return ["claims file is not a mapping"]
    errors: list[str] = []
    extra = sorted(set(doc) - set(CLAIMS_TOP_KEYS) - set(OPTIONAL_TOP_KEYS))
    missing = [k for k in CLAIMS_TOP_KEYS if k not in doc]
    if extra:
        errors.append(f"unknown key(s) {extra} (schema {CLAIMS_SCHEMA} allows "
                      f"{list(CLAIMS_TOP_KEYS) + list(OPTIONAL_TOP_KEYS)})")
    if missing:
        errors.append(f"missing key(s) {missing}")
        return errors
    if stm.KEY in doc:
        errors += stm.key_errors(doc[stm.KEY])
    if doc["schema"] not in SUPPORTED_CLAIMS_SCHEMAS:
        errors.append(f"schema must be one of {SUPPORTED_CLAIMS_SCHEMAS}, got {doc['schema']!r}")
    pkg_name = doc["package"]
    if not isinstance(pkg_name, str) or not idx.NAME_RE.fullmatch(pkg_name):
        errors.append(f"package {pkg_name!r} must be a registry name")
        pkg_name = None
    elif package is not None and pkg_name != package:
        errors.append(f"package {pkg_name!r} differs from {package!r}")
    claims = doc["claims"]
    if not isinstance(claims, list):
        return errors + ["claims must be a list"]
    for i, c in enumerate(claims):
        errors += _claim_errors(c, i, pkg_name)
    ids = [c.get("id") for c in claims if isinstance(c, dict)]
    dups = sorted({i for i in ids if isinstance(i, str) and ids.count(i) > 1})
    if dups:
        errors.append(f"duplicate claim id(s) {dups}")
    judged = [(c.get("judged_as"), c.get("id")) for c in claims if isinstance(c, dict)
              and isinstance(c.get("judged_as"), str)]
    for name in sorted({j for j, _ in judged if [k for k, _ in judged].count(j) > 1}):
        ids = ", ".join(str(i) for k, i in judged if k == name)
        errors.append(f"judged_as {name!r} is set on more than one claim ({ids}): a comparator theorem judges "
                      f"exactly one claim")
    fids = [f.get("id") for c in claims for f in findings_of(c)]
    fdups = sorted({i for i in fids if isinstance(i, str) and fids.count(i) > 1})
    if fdups:
        errors.append(f"duplicate manuscript finding id(s) {fdups} (a finding id is unique in the package)")
    by_id = {c["id"]: c for c in claims if isinstance(c, dict) and isinstance(c.get("id"), str)}
    for cid, c in by_id.items():
        sb = c.get("superseded_by")
        if isinstance(sb, str) and pkg_name and sb.startswith(pkg_name + "/") and sb not in by_id:
            errors.append(f"{cid}: superseded_by {sb!r} is not a claim in this file")
        seen = [cid]
        while isinstance(sb, str) and sb in by_id:
            if sb in seen:
                errors.append(f"supersession cycle: {' -> '.join(seen + [sb])}")
                break
            seen.append(sb)
            sb = by_id[sb].get("superseded_by")
    errors += _conditional_cross_errors(claims, by_id, pkg_name)
    for where, s in idx._strings(claims, "claims"):
        if idx.PRIVATE_PATH_RE.search(s):
            errors.append(f"{where} looks like a private local path: {s!r}")
    return sorted(set(errors), key=errors.index)


def schema_check_text(text: str, where: str, package: str | None = None) -> tuple[int | None, list[str]]:
    """(claim count, errors) for a claims file's text: YAML load plus `validate_claims`, the same
    schema check `claims sync` and `claims check` apply. The count is None when `claims` is not a list."""
    try:
        doc = load_claims_text(text, where)
    except core.Fail as e:
        return None, [str(e)]
    claims = doc.get("claims")
    return (len(claims) if isinstance(claims, list) else None), validate_claims(doc, package)


def decl_problems(read_file, claims: list[dict]) -> list[str]:
    """Each claim's declaration (its last name component, a «quoted» one kept whole) must occur in its file.
    `read_file(rel) -> str | None` reads the file at the commit being checked."""
    out = []
    for c in claims:
        text = read_file(c["file"])
        last = lean_scan.last_component(str(c["decl"]))
        if text is None:
            out.append(f"{c['id']}: file {c['file']} is not tracked at that commit")
        elif not lean_scan.occurs(last, text):
            out.append(f"{c['id']}: {last!r} does not occur in {c['file']}")
    return out


def evidence_problems(read_file, claims: list[dict]) -> list[str]:
    """`decl_problems` for every manuscript finding's lean_evidence entry: a Lean name is looked up in the
    claim's file, a {decl, file} entry in its own file, both read with `read_file` at the commit being checked.
    Malformed entries are skipped (the schema check reports them)."""
    refs = []
    for c in claims:
        for f in findings_of(c):
            ev = f.get("lean_evidence")
            for j, e in enumerate(ev if isinstance(ev, list) else []):
                ref = _evidence_ref(e, c.get("file"))
                if ref is None or not lean_scan.is_name(ref[0]) or not (
                        idx._is_rel(ref[1]) and str(ref[1]).endswith(".lean")):
                    continue
                refs.append({"id": f"{c.get('id')} finding {f.get('id')} lean_evidence[{j}]",
                             "decl": ref[0], "file": ref[1]})
    return decl_problems(read_file, refs)


def _reader(repo: pathlib.Path, rev: str):
    def read(rel: str) -> str | None:
        b = core.git_show_bytes(repo, rel, rev)
        return None if b is None else b.decode("utf-8", errors="replace")
    return read


# --------------------------------------------------------------------------
# coverage: is anything synced, and is there a legacy claims.json to migrate?

LEGACY_SUFFIX = "claims.json"
LEGACY_PRUNE = {".git", ".lake", "lake-packages", "node_modules", ".venv", "venv", "__pycache__", "build"}
LEGACY_LIMIT = 10


def find_legacy_claims(repo: pathlib.Path) -> list[str]:
    """Repo-relative paths of legacy `*claims.json` files in the working tree (build and VCS
    directories pruned; at most LEGACY_LIMIT, sorted). lean-pkg never reads them as claims."""
    import os
    found = []
    for d, dirs, files in os.walk(repo):
        dirs[:] = sorted(x for x in dirs if x not in LEGACY_PRUNE and not x.startswith("."))
        for f in files:
            if f.lower().endswith(LEGACY_SUFFIX):
                found.append(pathlib.Path(d, f).relative_to(repo).as_posix())
    return sorted(found)[:LEGACY_LIMIT]


def coverage(name: str, pkg: dict) -> dict:
    """What claims coverage a package has: `synced` (cached claims), `empty` (an empty list was
    synced), `unsynced` (claims.yaml committed at HEAD, nothing cached) or `none` (no cached claims
    and no claims.yaml at HEAD). claims_yaml is present|absent|unknown (no checkout)."""
    claims, commit = pkg.get("claims") or [], pkg.get("claims_synced_commit")
    rel = pkg.get("claims_file") or DEFAULT_CLAIMS_FILE
    repo = core.repo_path(pkg) if pkg.get("local_path") else None
    checkout = repo is not None and repo.is_dir() and core.git_head(repo) is not None
    if not checkout:
        yaml_state = "unknown"
    else:
        yaml_state = "present" if idx._is_rel(rel) and core.git_show_bytes(repo, rel, "HEAD") is not None \
            else "absent"
    legacy = find_legacy_claims(repo) if checkout and not claims else []
    if claims:
        cov = "synced"
    elif commit is not None:
        cov = "empty"
    elif yaml_state == "present":
        cov = "unsynced"
    else:
        cov = "none"
    hint = None
    if cov == "unsynced":
        hint = f"{rel} is committed at HEAD but not synced: lean-pkg claims sync {name}"
    elif cov == "none" and legacy:
        hint = (f"legacy {legacy[0]} is not read as claims: lean-pkg claims migrate {name} --from "
                f"{legacy[0]} --dry-run, then without --dry-run, finish the TODOs, commit {rel} and run "
                f"lean-pkg claims sync {name}")
    elif cov == "none" and checkout:
        hint = (f"write {rel} (schema {CLAIMS_SCHEMA}) at the repo root, commit it, then "
                f"lean-pkg claims sync {name}")
    elif cov == "none":
        hint = f"no checkout at local_path; sync from one: lean-pkg claims sync {name}"
    return {"coverage": cov, "cached_claims": len(claims), "claims_yaml": yaml_state,
            "claims_file": rel, "legacy_claims": legacy, "hint": hint}


def coverage_lines(name: str, c: dict) -> list[str]:
    out = [f"{name}: coverage: {c['coverage']} (cached_claims: {c['cached_claims']}, "
           f"{c['claims_file']}: {c['claims_yaml']})"]
    out += [f"  legacy: {x} (not read by lean-pkg; migrate it)" for x in c["legacy_claims"]]
    if c["hint"]:
        out.append(f"  next: {c['hint']}")
    return out


# --------------------------------------------------------------------------
# claims sync | list | check

def _tolerate_v2(pkg: dict) -> None:
    for k, d in core.V3_PACKAGE_DEFAULTS.items():
        pkg.setdefault(k, list(d) if isinstance(d, list) else d)


def pin_published(repo, commit: str) -> bool | None:
    """Is `commit` on a remote-tracking branch of the checkout (as of its last fetch)? None when the checkout
    has no remote. A claim pinned to an unpushed commit cannot be inspected by anyone reading the registered
    repository (field report)."""
    if not core.git(repo, "remote").stdout.strip():
        return None
    p = core.git(repo, "for-each-ref", "--count=1", "--contains", commit, "--format=%(refname)", "refs/remotes")
    return p.returncode == 0 and bool(p.stdout.strip())


def _unpublished_warning(name: str, head: str) -> None:
    print(f"lean-pkg: WARN: {name}: claims are pinned at {head[:12]}, which is on no remote-tracking branch of the "
          f"checkout (as of its last fetch): readers of the registered repository cannot inspect them; push it, "
          f"then claims sync {name}", file=sys.stderr)


def do_claims_sync(reg_path, reg, events_p, name: str) -> tuple[list[str], dict]:
    pkg = core.get_pkg(reg, name)
    _tolerate_v2(pkg)
    repo = core.repo_path(pkg)
    head = core.git_head(repo) if repo.is_dir() else None
    if head is None:
        raise core.Fail(f"{name}: no git checkout at local_path ({repo})")
    rel = pkg.get("claims_file") or DEFAULT_CLAIMS_FILE
    if not idx._is_rel(rel):
        raise core.Fail(f"{name}: claims_file must be repo-relative, got {rel!r}")
    blob = core.git_show_bytes(repo, rel, "HEAD")
    if blob is None:
        if not (repo / rel).exists():
            raise core.Fail(f"{name}: {rel} is missing in {repo} (write it at the repo root, schema "
                            f"claims/1, and commit it)")
        raise core.Fail(f"{name}: {rel} is not committed at HEAD {head[:12]} "
                        f"(untracked files do not count; commit it first)")
    doc = load_claims_text(blob.decode("utf-8", errors="replace"), rel)
    if isinstance(doc.get("package"), str) and doc["package"] != name:
        raise core.Fail(f"{name}: {rel} declares package {doc['package']!r}, not {name!r}")
    errors = validate_claims(doc, name)
    statements = stm.declared(doc)
    if not errors:
        read = _reader(repo, head)
        errors = decl_problems(read, doc["claims"]) + evidence_problems(read, doc["claims"])
        if statements is not None:
            errors += stm.problems(read, statements, head)
    if errors:
        raise core.Fail(f"{name}: {rel} refused: " + "; ".join(errors))
    extra = {stm.KEY: statements} if statements is not None else {}
    claims = [normalize_claim(c) for c in doc["claims"]]
    published = pin_published(repo, head)
    if published is False:
        _unpublished_warning(name, head)
    if pkg.get("claims") == claims and pkg.get("claims_synced_commit") == head:
        return ([f"{name}: claims already synced at {head[:12]}; nothing written"],
                {"ok": True, "name": name, "event": "claims-noop", "commit": head,
                 "claims": len(claims), "pin_published": published, **extra})
    pkg["claims_file"] = rel
    pkg["claims"] = claims
    pkg["claims_synced_commit"] = head
    core.record(reg, events_p, pkg, "claims-synced", commit=head, file=rel, claims=len(claims))
    core.save_registry(reg_path, reg)
    return ([f"{name}: {len(claims)} claim(s) synced from {rel} at {head[:12]}"]
            + ([f"{name}: statements module {statements} ({lean_scan.module_file(statements)}): the one module a "
                f"Challenge may import beyond Mathlib; trusted by declaration, read it"] if statements else []),
            {"ok": True, "name": name, "event": "claims-synced", "commit": head,
             "claims": len(claims), "pin_published": published, **extra})


def _targets(reg: dict, name: str | None) -> list[str]:
    if name is not None:
        core.get_pkg(reg, name)
        return [name]
    return sorted(reg.get("packages") or {})


def do_claims_list(reg: dict, name: str | None) -> tuple[list[str], dict]:
    rows = []
    for n in _targets(reg, name):
        pkg = reg["packages"][n]
        trust = package_trust(pkg)
        for c in pkg.get("claims") or []:
            row = {"package": n, "id": c.get("id"), "decl": c.get("decl"),
                   "kind": c.get("kind"), "status": c.get("status"), "trust": trust,
                   "summary": c.get("summary"),
                   "pin": pkg.get("claims_synced_commit")}
            if c.get("hypotheses"):              # proposal 0003: a claim with hypotheses is conditional, always
                row["conditional"] = True
                if imported_only(c):
                    row["imported"] = True
            rows.append(row)
    cov = coverage(name, reg["packages"][name]) if name is not None else None
    if not rows:
        if cov is not None:
            return coverage_lines(name, cov), {"ok": True, "claims": [], **cov}
        return (["no cached claims for any package; run `lean-pkg claims sync NAME`"],
                {"ok": True, "claims": []})
    head = ("ID", "KIND", "STATUS", "TRUST", "PIN", "DECL")
    table = [head] + [(r["id"], r["kind"], str(r["status"]) + (" (conditional: imported)" if r.get("imported") else
                                           " (conditional)" if r.get("conditional") else ""),
                       r["trust"], str(r["pin"] or "")[:12], r["decl"]) for r in rows]
    widths = [max(len(str(t[i])) for t in table) for i in range(len(head) - 1)]
    lines = ["  ".join(str(t[i]).ljust(widths[i]) for i in range(len(head) - 1)) + "  " + str(t[-1])
             for t in table]
    return [x.rstrip() for x in lines], {"ok": True, "claims": rows, **(cov or {})}


def do_claims_check(reg: dict, name: str | None) -> tuple[list[str], dict, int]:
    reports = []
    for n in _targets(reg, name):
        pkg = reg["packages"][n]
        claims = pkg.get("claims") or []
        commit = pkg.get("claims_synced_commit")
        rep = {"name": n, "ok": True, "claims": len(claims), "failures": [], "notes": [],
               "warnings": summary_length_warnings({"claims": claims})}
        if not claims and commit is None and name is None:
            continue
        if name is not None:
            rep.update(coverage(n, pkg))
            if rep["coverage"] in ("none", "unsynced"):
                rep["failures"].append(f"no claims coverage: coverage {rep['coverage']}, cached_claims 0, "
                                       f"{rep['claims_file']} {rep['claims_yaml']} at HEAD")
        rep["failures"] += validate_claims({"schema": CLAIMS_SCHEMA, "package": n, "claims": claims}, n)
        if claims and not core._HEX40.fullmatch(str(commit or "")):
            rep["failures"].append(f"claims_synced_commit must be 40 lowercase hex, got {commit!r}")
        repo = core.repo_path(pkg) if pkg.get("local_path") else None
        if not rep["failures"] and claims:
            if repo is None or not repo.is_dir() or core.git(repo, "cat-file", "-e", f"{commit}^{{commit}}").returncode:
                rep["notes"].append(f"decl check skipped: no checkout holding {str(commit)[:12]}")
            else:
                read = _reader(repo, commit)
                rep["failures"] += decl_problems(read, claims) + evidence_problems(read, claims)
                rel = pkg.get("claims_file") or DEFAULT_CLAIMS_FILE
                statements, sproblems = stm.at_commit(repo, rel, commit)
                if statements is not None:
                    rep[stm.KEY] = statements
                    rep["failures"] += sproblems
                if core.git_show_bytes(repo, rel, "HEAD") != core.git_show_bytes(repo, rel, commit):
                    rep["notes"].append(f"{rel} changed since {commit[:12]}; run `lean-pkg claims sync {n}`")
        rep["ok"] = not rep["failures"]
        reports.append(rep)
    ok = all(r["ok"] for r in reports)
    lines = []
    for r in reports:
        lines.append(f"{'PASS' if r['ok'] else 'FAIL'} {r['name']} ({r['claims']} claim(s))")
        lines += [f"  fail: {x}" for x in r["failures"]] + [f"  warn: {x}" for x in r["warnings"]] \
            + [f"  note: {x}" for x in r["notes"]]
        if r.get("coverage") in ("none", "unsynced"):
            lines += coverage_lines(r["name"], r)
    lines.append(f"{len(reports)} package(s) checked: " + ("all pass" if ok else "FAILED"))
    warnings = [f"{r['name']}: {w}" for r in reports for w in r["warnings"]]
    return lines, {"ok": ok, "packages": reports, "warnings": warnings}, (0 if ok else 1)


def do_claims_check_file(path: str, name: str | None = None) -> tuple[list[str], dict, int]:
    """`claims check --file PATH`: the schema check on a working-copy file, before it is committed.
    Reads no registry; NAME, when given, must be the file's `package`."""
    p = pathlib.Path(str(path)).expanduser()
    if not p.is_file():
        raise core.Fail(f"claims file not found: {p}")
    return do_claims_check_text(p.read_text(encoding="utf-8", errors="replace"), str(p), name)


def do_claims_check_text(text: str, where: str, name: str | None = None) -> tuple[list[str], dict, int]:
    """The schema check of `claims check --file` on a claims file's text read from `where` (a path, or
    `claims.yaml at <commit>` for verify's preflight)."""
    n, errors = schema_check_text(text, where, name)
    count = "?" if n is None else n
    try:
        warnings = summary_length_warnings(load_claims_text(text, where))
    except core.Fail:                                  # unreadable: the schema check already says why
        warnings = []
    if errors:
        lines = [f"FAIL {where}: {len(errors)} schema error(s) ({count} claim(s))"]
        lines += [f"  fail: {e}" for e in errors] + [f"  warn: {w}" for w in warnings]
        lines.append(f"FAIL {where}: fix the errors above before you commit the file you will gate")
    else:
        lines = [f"PASS {where}: schema ok ({count} claim(s))" + (f", {len(warnings)} warning(s)" if warnings else "")]
        lines += [f"  warn: {w}" for w in warnings]
    return lines, {"ok": not errors, "path": where, "claims": n, "errors": errors, "warnings": warnings}, \
        (1 if errors else 0)


# --------------------------------------------------------------------------
# claims migrate: a legacy claims.json -> a claims/1 skeleton in the checkout (never the registry)

LEGACY_FIELDS = {
    "id": ("id", "claim_id", "key", "slug", "label", "name"),
    "decl": ("decl", "lean_decl", "declaration", "lean_name", "lean_theorem", "lean", "theorem"),
    "kind": ("kind", "claim_kind", "type"),
    "summary": ("summary", "statement", "description", "title", "text", "claim"),
    "file": ("file", "lean_file", "lean_path", "path", "source"),
    "status": ("status",),
    "citation": ("citation", "paper_ref", "manuscript_ref", "reference", "ref", "locator", "paper"),
    "keywords": ("keywords", "tags"),
    "aliases": ("aliases",),
    "depends_on": ("depends_on", "dependencies", "deps"),
}
KIND_ALIASES = {"def": "definition", "proposition": "theorem", "prop": "theorem", "corollary": "theorem",
                "lem": "lemma", "thm": "theorem", "structure": "construction"}
TODO = "TODO"


def legacy_rows(data) -> list:
    """The rows of a legacy claims JSON: a list, a list under claims|rows|items|entries, or a
    mapping id -> row (the id is kept as `id`)."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ("claims", "rows", "items", "entries"):
            if isinstance(data.get(k), list):
                return data[k]
        if data and all(isinstance(v, dict) for v in data.values()):
            return [{"id": k, **v} for k, v in data.items()]
    raise core.Fail("legacy claims JSON: expected a list of rows, or rows under claims|rows|items|entries")


def _first(row: dict, keys) -> tuple[str | None, object]:
    for k in keys:
        if row.get(k) not in (None, "", []):
            return k, row[k]
    return None, None


def _clean(v, limit: int = 300) -> str | None:
    """A one-line string, or None when it is missing, multi-line-only or names a local path."""
    if not isinstance(v, str) or not v.strip():
        return None
    line = " ".join(v.split())
    if idx.PRIVATE_PATH_RE.search(line):
        return None
    return line if len(line) <= limit else line[: limit - 3].rstrip() + "..."


def migrate_rows(name: str, rows: list) -> tuple[dict, list[dict], list[str], int]:
    """(claims/1 document, per-claim TODO list, unmapped legacy keys, rows skipped). Mapped fields
    are copied; anything that cannot be mapped is a TODO marker sync will refuse (file TODO.lean)."""
    claims, todos, used, unmapped, skipped, ids = [], [], set(), set(), 0, {}
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            skipped += 1
            continue
        got = {}
        for field, keys in LEGACY_FIELDS.items():
            k, v = _first(row, keys)
            if k is not None:
                got[field] = v
                used.add(k)
        unmapped.update(k for k in row if k not in used and k not in
                        {x for keys in LEGACY_FIELDS.values() for x in keys})
        todo = []
        decl = got.get("decl") if isinstance(got.get("decl"), str) and got["decl"].strip() and \
            not any(ch.isspace() for ch in got["decl"].strip()) else None
        legacy_id = str(got.get("id")) if got.get("id") not in (None, "") else None
        base = slug_of_decl(legacy_id.rsplit("/", 1)[-1]) if legacy_id else \
            (slug_of_decl(decl) if decl else f"claim-{i + 1}")
        slug, n = base, 2
        while slug in ids.values():
            slug, n = f"{base}-{n}", n + 1
        if legacy_id:
            ids[legacy_id] = slug
        cid = f"{name}/{slug}"
        kind = str(got.get("kind") or "").strip().lower()
        kind = KIND_ALIASES.get(kind, kind)
        if kind not in CLAIM_KINDS:
            todo.append("kind (defaulted to theorem)")
            kind = "theorem"
        f = got.get("file")
        f = f if isinstance(f, str) and f.endswith(".lean") and idx._is_rel(f) else None
        summary = _clean(got.get("summary"))
        status = got.get("status") if got.get("status") in CLAIM_STATUSES and got.get("status") != "superseded" \
            else None
        if decl is None:
            todo.append("decl")
        if f is None:
            todo.append("file")
        if summary is None:
            todo.append("summary")
        if status is None:
            todo.append("status (defaulted to experimental)")
        kw = got.get("keywords") if isinstance(got.get("keywords"), list) else []
        kw = sorted({slug_of_decl(k) for k in kw if isinstance(k, str) and slug_of_decl(k) != "claim"})
        al = [a for a in (_clean(x, 120) for x in got.get("aliases") or [] if isinstance(x, str)) if a]
        claims.append({"id": cid, "decl": decl or TODO, "kind": kind,
                       "summary": summary or f"{TODO}: one sentence.", "aliases": al, "keywords": kw,
                       "file": f or f"{TODO}.lean", "status": status or "experimental",
                       "superseded_by": None, "citation": _clean(got.get("citation")),
                       "depends_on": [d for d in got.get("depends_on") or [] if isinstance(d, str)]})
        if todo:
            todos.append({"id": cid, "todo": todo})
    for c in claims:      # depends_on: keep only references to rows migrated here
        c["depends_on"] = sorted({f"{name}/{ids[d]}" for d in c["depends_on"] if d in ids} - {c["id"]})
    return ({"schema": CLAIMS_SCHEMA, "package": name, "claims": claims}, todos, sorted(unmapped), skipped)


def do_claims_migrate(reg: dict, name: str, src: str, out: str | None, dry_run: bool,
                      agent: str | None) -> tuple[list[str], dict, str]:
    import json
    pkg = core.get_pkg(reg, name)
    repo = core.repo_path(pkg) if pkg.get("local_path") else None
    if repo is None or not repo.is_dir():
        raise core.Fail(f"{name}: no checkout at local_path; nothing to migrate into")
    rel = out or pkg.get("claims_file") or DEFAULT_CLAIMS_FILE
    if not idx._is_rel(rel):
        raise core.UsageError(f"--out must be repo-relative, got {rel!r}")
    path = pathlib.Path(src).expanduser()
    path = path if path.is_absolute() else repo / path
    if not path.is_file():
        raise core.Fail(f"{name}: --from {src} is not a file (relative paths are read from the checkout)")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError) as e:
        raise core.Fail(f"{name}: --from {src} is not JSON: {e}") from e
    doc, todos, unmapped, skipped = migrate_rows(name, legacy_rows(data))
    header = [f"# Migrated by `lean-pkg claims migrate {name}` from a legacy claims JSON. A skeleton:",
              f"# fix every TODO (sync refuses each {TODO} placeholder), delete these comments, commit, then run",
              f"# `lean-pkg claims sync {name}`. Nothing here is verified; trust comes from receipts."]
    header += [f"# TODO {t['id']}: {', '.join(t['todo'])}" for t in todos]
    if unmapped:
        header.append("# legacy keys not mapped: " + ", ".join(unmapped))
    text = "\n".join(header) + "\n" + dump_claims(doc)
    n, k = len(doc["claims"]), len(todos)
    payload = {"ok": True, "name": name, "from": src, "out": rel, "dry_run": dry_run, "written": False,
               "claims": n, "todo": k, "todos": todos, "unmapped_keys": unmapped, "rows_skipped": skipped,
               "next": [f"edit {rel}: resolve the TODO markers", f"git add {rel} && git commit",
                        f"lean-pkg claims sync {name}"]}
    summary = (f"{name}: {n} claim(s) from {src}, {k} with TODO markers"
               + (f", {skipped} non-mapping row(s) skipped" if skipped else ""))
    exists = (repo / rel).exists()
    if dry_run:
        note = f" ({rel} already exists: the real run will refuse; pass --out)" if exists else ""
        return [summary, f"{rel} (dry run, nothing written){note}:"], payload, text
    if exists:
        raise core.Fail(f"{name}: {rel} already exists in the checkout; refusing to overwrite "
                        f"(pass --out another path, or --dry-run to print)")
    lease = pkg.get("lease")
    core.refuse_invalid_lease(name, lease)
    if core.lease_live(lease, core.dt.datetime.now(core.dt.timezone.utc)) and agent != lease.get("agent"):
        raise core.Fail(f"{name}: lease held by {lease.get('agent')} — pass --agent {lease.get('agent')}; "
                        f"nothing written")
    dest = repo / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(dest)
    payload["written"] = True
    return [summary, f"wrote {rel} (not committed, not synced; the registry is unchanged)",
            "next: " + "; ".join(payload["next"])], payload, text


# --------------------------------------------------------------------------
# CLI glue: lean_pkg.cli.main calls add_parsers(sub, add_json)

def _emit(args, out: list[str], payload: dict, rc: int = 0) -> int:
    if args.json_out:
        core.print_json(payload)
    else:
        print("\n".join(out))
    return rc


def cmd_claims(args) -> int:
    fn = getattr(args, "claims_fn", None)
    if fn is None:
        raise core.UsageError("claims needs an action: sync | list | check | migrate | ledger | mark | rebase")
    return fn(args)


def run_sync(args) -> int:
    reg_path, events_p = core.registry_path(args), core.events_path(args)
    reg = core.load_registry(reg_path)
    core.warn_lease(core.lease_actor(reg, args.name, args.agent, "claims sync"))
    out, payload = do_claims_sync(reg_path, reg, events_p, args.name)
    return _emit(args, *_with_reusable_warning(reg, [args.name], out, payload))


def run_list(args) -> int:
    out, payload = do_claims_list(core.load_registry(core.registry_path(args)), args.name)
    return _emit(args, out, payload)


def run_migrate(args) -> int:
    out, payload, text = do_claims_migrate(core.load_registry(core.registry_path(args)), args.name,
                                           args.from_path, args.out, args.dry_run, args.agent)
    if args.json_out:
        core.print_json({**payload, "yaml": text if args.dry_run else None})
        return 0
    print("\n".join(out + ([text.rstrip("\n")] if args.dry_run else [])))
    return 0


def run_check(args) -> int:
    name = args.name
    if getattr(args, "file", None) is None and name and name.endswith((".yaml", ".yml", ".json")) \
            and pathlib.Path(name).is_file():
        raise core.UsageError(f"claims check takes a package NAME, and {name!r} is a file: to schema-check it, "
                              f"run `lean-pkg claims check --file {name}`")
    if getattr(args, "file", None) is not None:
        out, payload, rc = do_claims_check_file(args.file, args.name)
        return _emit(args, out, payload, rc)
    reg = core.load_registry(core.registry_path(args))
    out, payload, rc = do_claims_check(reg, args.name)
    out, payload = _with_reusable_warning(reg, [r["name"] for r in payload["packages"]], out, payload, last=True)
    return _emit(args, out, payload, rc)


def _with_reusable_warning(reg: dict, names: list, out: list[str], payload: dict,
                           last: bool = False) -> tuple[list[str], dict]:
    """#6: WARN (never a failure) for each gated package with claims and none reusable."""
    from .claims_mark import no_reusable_warning
    warns = [w for n in names for w in [no_reusable_warning(n, reg["packages"][n])] if w]
    payload = {**payload, "warnings": list(payload.get("warnings") or []) + warns}
    lines = [f"WARN {w}" for w in warns]
    return ((out[:-1] + lines + out[-1:]) if last and out else out + lines), payload


def run_ledger(args) -> int:
    from . import ledger
    led = ledger.compute_ledger(core.load_registry(core.registry_path(args)), args.name, args.stage)
    return _emit(args, ledger.ledger_lines(led), led, 0 if led["ok"] else 1)


def add_parsers(sub, add_json) -> None:
    s = sub.add_parser("claims", help="claims.yaml: sync | list | check | migrate | ledger | mark | rebase (named reusable "
                                     "results)")
    add_json(s)
    s.set_defaults(fn=cmd_claims, claims_fn=None)
    csub = s.add_subparsers(dest="claims_cmd")
    a = csub.add_parser("sync", help="read claims.yaml at HEAD of the checkout; validate (TODO placeholders refused); "
                                           "cache; event")
    a.add_argument("name")
    a.add_argument("--agent", default=None,
                   help="the agent acting (recorded as the event's actor); another agent's live lease then refuses")
    add_json(a)
    a.set_defaults(fn=cmd_claims, claims_fn=run_sync)
    b = csub.add_parser("list", help="table of cached claims with status and trust")
    b.add_argument("name", nargs="?", default=None)
    add_json(b)
    b.set_defaults(fn=cmd_claims, claims_fn=run_list)
    c = csub.add_parser("check", help="re-validate cached claims; exit 0/1 (--file: a working-copy file)")
    c.add_argument("name", nargs="?", default=None)
    c.add_argument("--file", default=None, metavar="PATH",
                   help="schema-check this claims file (e.g. claims.yaml before you commit it) instead of the "
                        "registry cache; schema only (no checkout, so declarations are not looked up: "
                        "`claims sync` and `gate` do that); reads no registry; NAME, if given, must be "
                        "its package")
    add_json(c)
    c.set_defaults(fn=cmd_claims, claims_fn=run_check)
    m = csub.add_parser("migrate", help="legacy claims.json -> a claims/1 skeleton in the checkout "
                                        "(never the registry)")
    m.add_argument("name")
    m.add_argument("--from", dest="from_path", required=True, metavar="PATH",
                   help="the legacy JSON (relative paths are read from the checkout)")
    m.add_argument("--out", default=None, help="repo-relative output (default: claims_file, else claims.yaml)")
    m.add_argument("--dry-run", action="store_true", help="print the skeleton; write nothing")
    m.add_argument("--agent", default=None, help="your lease agent, when the package is leased")
    add_json(m)
    m.set_defaults(fn=cmd_claims, claims_fn=run_migrate)
    led = csub.add_parser("ledger", help="per-claim closure from the recorded evidence: verified only with zero "
                                         "diagnostics; read-only; exit 0 only when the package is ready")
    led.add_argument("name")
    led.add_argument("--stage", choices=("gate", "promote"), default="promote",
                     help="the authority required: gate (lower tier) or promote (also the comparator tier for "
                          "every reusable theorem and lemma; the default)")
    add_json(led)
    led.set_defaults(fn=cmd_claims, claims_fn=run_ledger)
    from .claims_mark import add_parser as add_mark_parser   # #6: lives in claims_mark.py
    add_mark_parser(csub, add_json, cmd_claims)
    from . import rebase
    rebase.add_parser(csub, add_json, cmd_claims)
