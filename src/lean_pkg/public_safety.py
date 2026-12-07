# lean-pkg public-safety -- private strings in a package's tree and git history
"""`lean-pkg public-safety NAME [--history|--no-history] [--strict] [--repo DIR] [--baseline REF]` (#35, #36;
--repo and --baseline: a field report, scanning a branch before its push): before a package
goes public, scan what would be published (the working tree git would ship) and, by default,
everything the public flip exposes (every blob, commit message, author and committer identity,
annotated tag and branch or tag name reachable from any ref, the approach of lean-pkg's own
`make history`) for private patterns. Every path name, in the tree and every path a commit added, is
checked against the private block patterns (the patterns file's block lines and the record's derived
names; the built-in patterns stay on content): a receipt is named after its systemd unit, say. When the package is a subdirectory of its git repository, the
scan covers the whole repository (`--package-only`: the package directory alone), because promotion
makes the whole GitHub repository public. A symbolic link is scanned as its target string; UTF-8/16/32
text with a byte-order mark (and BOM-less UTF-16) is decoded; long lines are scanned whole, in
overlapping chunks, in bounded memory (LineScan); a binary file is scanned through its printable runs
and listed in `skipped[]`; bytes past MAX_SCAN_BYTES are listed there too and are a blocking
`unscanned` hit unless an `allow: GLOB: ^unscanned$` line covers the file. A gzip file or blob (#8: content starting with the
magic bytes 1f 8b, whatever its name) is stream-decoded up to `--gzip-limit` decoded bytes and its
decoded content is scanned in place of its compressed bytes (whose printable runs only produced false
positives); a decode that fails (corrupt, truncated, over the limit, over the compression-ratio guard)
keeps the hits of the part decoded so far, falls back to the compressed bytes and is a blocking
`unscanned` hit unless allowed. Patterns:

- the package's `.lean-pkg-private-patterns` file: one regular expression per line, `#` comments;
  a bare line or `block: REGEX` is blocking, `warn: REGEX` is warn-only, `allow: REGEX` exempts a
  matched string (a public URL, a declared address). Each of the three takes an optional path scope
  (#38): `allow: GLOB: REGEX` exempts, and `block: GLOB: REGEX` / `warn: GLOB: REGEX` report, only in
  files whose package-relative path matches GLOB (`*`, `**`, `?`; a GLOB without `/` matches the
  file name at any depth; a trailing `/` matches everything under that directory). A scoped line
  never applies to commit messages. The file itself lists private strings, so it must stay out of
  the public tree: tracked (or in history) it is a hit.
- the package's committed `.lean-pkg-public-allow` (#6): `allow:` lines that are public on purpose (a
  fixture address, a generic CI path); any other line is ignored with a warning. Inside that file every
  allow line applies whatever its path scope, and a line that a private block pattern (the patterns file's
  or a registry-derived name) matches is the blocking `public-allow-private` hit, which no allow line
  exempts. `repo export` writes it from the patterns file's allow lines its own scan used (#340).
- built-in defaults: absolute home paths, a cloud-sync folder path, `approvals/`, `notes/`,
  `*.private`, `TODO-private`, and email addresses other than the declared ones (the repository's
  commit and tag identities that are ordinary mail addresses, `consent[]` entries, `allow:` lines,
  reserved example domains, GitHub noreply, `git@` SSH remotes). A host-like identity address, one
  without a dotted domain (`user@hostname`) or under a local TLD (LOCAL_TLDS: an address under `.lan`), is
  not declared by being used: it is an `identity-email` hit.
- user and host names derived at scan time from the registry record's own `local_path`, `agent`
  and `workspace` fields and its lease (`agent`, `workspace`, `contact`; never stored). `allow:` lines see a derived token's whole non-space run
  (#38) and exempt it only where one of their matches covers the token, so allowing a public URL
  that contains the token does not exempt the bare token elsewhere.
- internal files by path: `approvals/`, `notes/`, `drafts/`, `scratch/`, `*.priv`, `*.private`.
- `receipt-raw-host`: a committed comparator receipt (`.lean-receipts/<c12>-comparator[.partial].json`,
  schema `comparator-receipt/*`) whose `host` is a host name, not a label (no `host_label`, not `h-` + 12
  hex): one written before host labels names its host in `host`, `job_id` and `host_policy`. Read from the
  receipt's own field, so it is caught whatever the host is called; an `allow:` line matching the name
  exempts it.
- the warn-only built-in family `latex-label` (#36): references to a LaTeX manuscript, which leak an
  unposted paper even with no path in them: cross-reference keys (`lem:`, `thm:`, `eq:`, `sec:`, ...),
  `main.tex`, ref/eqref/cite/label/input/include command fragments, Overleaf, arXiv ids. Calibrated
  for Lean sources (#37): equality-API names, `def-eq`/`defeq` and lowercase hyphen prose are not
  reported (see LATEX_LABEL_RE and the built-in allow list LATEX_LABEL_ALLOW).

Every hit has a `severity`: `"block"` (everything above but the warn-only family and `warn:` lines)
or `"warn"`. Warn hits are reported but do not fail the scan, promote or a fresh-history export;
`--strict` makes them fail the scan too.

Every hit carries its location, a pattern label and a redacted excerpt: each match is replaced by
`[…]`, so the raw private string is never printed. A pattern from the file is labelled by its line
number, never by its text. Read-only.

`promote` runs the scan (unless --skip-public-safety) and refuses while hits remain;
`publish NAME --public-safety` adds it to the publish checklist; `release NAME --fresh-repo DIR`
scans the exported tree before it writes the new repository.
"""

from __future__ import annotations

import argparse
import codecs
import io
import os
import pathlib
import re
import subprocess
import sys
import zlib

from . import core

PATTERNS_FILE = ".lean-pkg-private-patterns"
# #6 field report: the PUBLIC companion of the patterns file. It holds `allow:` lines only (a benign
# fixture address, a generic CI path), so it may be committed; `release --fresh-repo` carries the patterns
# file's allow lines into it. Any other line is ignored with a warning, and a line a private block pattern
# (the patterns file's own or a registry-derived name) matches is a blocking `public-allow-private` hit.
PUBLIC_ALLOW_FILE = ".lean-pkg-public-allow"
PUBLIC_ALLOW_PRIVATE = "public-allow-private"
INTERNAL_DIRS = ("approvals", "notes", "drafts", "scratch")
INTERNAL_SUFFIXES = (".priv", ".private")
REDACTED = "[…]"
CONTEXT = 20            # characters of context on each side of a redacted match (40 in all)
MAX_SCAN_BYTES = 64_000_000   # bytes of one file or blob scanned; the rest is listed as skipped (a block hit)
LINE_CHUNK = 20_000           # a longer line is scanned in overlapping chunks of this many characters
LINE_OVERLAP = 1_000          # overlap of two chunks: a match up to this long is never cut in two
SCAN_SLICE = 1 << 16          # characters of text handed to the line scanner at a time (bounds memory)
UNSCANNED = "unscanned"       # what an `allow:` line must match in full to exempt an unscanned portion
# #8: gzip content (magic 1f 8b) is decoded, as a stream, and the decoded content scanned.
GZIP_MAGIC = b"\x1f\x8b"
GZIP_LIMIT_ENV = "LEAN_PKG_GZIP_LIMIT"
GZIP_LIMIT_DEFAULT = 512 * 1024 ** 2   # decoded bytes of one gzip file or blob; 0 turns decoding off
GZIP_MAX_RATIO = 500                   # decoded:compressed bytes past which a decode is refused (a bomb) ...
GZIP_RATIO_FLOOR = 16 * 1024 ** 2      # ... once more than this many bytes are decoded
GZIP_CHUNK = 1 << 20                   # bytes read, and at most decoded, per step
GZIP_HEADER_MAX = 1 << 16              # a gzip member header (name, comment, extra field) longer than this is corrupt
DECODED, GZIP_HEADER = "gzip-decoded", "gzip-header"   # a hit's `encoding`
LISTED_ONLY = ("binary", "binary (gzip-decoded)")      # skipped[] reasons that are listed, never a hit
EMAIL_RE = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"
# reserved example domains, GitHub noreply, and git@host (an SSH remote, not a mailbox)
ALWAYS_ALLOWED_EMAIL = re.compile(
    r"@(?:[A-Za-z0-9-]+\.)*(?:example\.(?:com|org|net)|users\.noreply\.github\.com)$|^(?:noreply|git)@", re.I)
BUILTIN = (
    ("home-path", r"/home/[A-Za-z0-9._-]+/"),
    ("users-path", r"/Users/[A-Za-z0-9._-]+/"),
    ("cloud-sync-path", r"~/Dropbox/"),
    ("approvals-ref", r"(?<![A-Za-z0-9_.-])approvals/"),
    ("notes-ref", r"(?<![A-Za-z0-9_.-])notes/"),
    # Lean's own build artifacts (`X.olean.private`, `X.ilean.private`, module system) are not private files.
    ("private-file-ref", r"[A-Za-z0-9_-][A-Za-z0-9_./-]*(?<!\.olean)(?<!\.ilean)\.private\b"),
    ("todo-private", r"TODO-private"),
    ("email", EMAIL_RE),
)
# #36: a LaTeX manuscript's cross-reference keys, source file, commands, Overleaf and arXiv ids.
# Warn-only: rare in Lean sources, but a published paper may be cited legitimately.
# #37 calibration (Mathlib-style sources): a key is never part of a longer name (no letter, digit, `_`
# or `.` before it: `foo_eq_bar`, `Nat.eq:`); `key:` takes any label body (`eq:spectral`,
# `lem:bound-2.1`); `key-` is a label only when its body has a digit, a capital or an inner `.`, since
# all-lowercase hyphen tokens (`sec-intro`-like, `eq-of-foo`) are Lean prose; and `eq`, `def`, `ex`
# never take `-` (`def-eq`, `eq-of`, `ex-falso`).
_LL_BODY = r"[A-Za-z0-9_](?:[A-Za-z0-9_.-]*[A-Za-z0-9_])?"
LATEX_LABEL_RE = (r"(?<![A-Za-z0-9_.])(?:lem|thm|cor|prop|def|eq|sec|rem|ex|fig|tab|conj):" + _LL_BODY
                  + r"|(?<![A-Za-z0-9_.])(?:lem|thm|cor|prop|sec|rem|fig|tab|conj)-"
                    r"(?=[a-z_-]*[A-Z0-9]|[a-z_-]*\.[A-Za-z0-9])" + _LL_BODY
                  + r"|\bmain\.tex\b"
                  r"|\\(?:ref|eqref|cite|label|input|include)\{"
                  r"|\b(?:Overleaf|arXiv:\s*\d{4}\.\d{4,5}(?:v\d+)?)")
BUILTIN_WARN = (
    ("latex-label", LATEX_LABEL_RE),
)
# #37: Lean prose the latex-label family never reports, whatever the regex above admits.
LATEX_LABEL_ALLOW = ("def-eq", "defeq", "eq-of", "eq-iff", "ex-falso")
_LATEX_LABEL_ALLOW_RE = re.compile(r"(?:" + "|".join(re.escape(a) for a in LATEX_LABEL_ALLOW) + r")(?![A-Za-z0-9])",
                                   re.I)
BLOCK, WARN = "block", "warn"
PATH_READABLE = ("approvals-ref", "notes-ref", "private-file-ref", "todo-private", "latex-label")
DERIVED_MIN_LEN = 4
DERIVED_STOPWORDS = {"none", "null", "test", "main", "local", "default", "force", "true", "false"}
# Common words of a package's own workflow (git, Lean, lean-pkg) and everyday English. A lease's or record's
# workspace is free text ("public-allow commit"), and a word like these names no machine or person but sits in
# every receipt, log and commit message: as a derived pattern it only produced false hits (172 on one
# package for the word `commit`). Compared case-insensitively, a whole token only: `Heronfield`,
# `alice-laptop` or `node12` stay blocking.
DERIVED_COMMON_WORDS = frozenset({
    # git
    "commit", "commits", "push", "pull", "merge", "rebase", "branch", "clone", "fetch", "checkout", "stash",
    "worktree", "release", "tags", "diff",
    # Lean and Lake
    "lean", "lake", "mathlib", "toolchain", "build", "builds", "theorem", "lemma", "proof", "proofs",
    # lean-pkg's own vocabulary
    "receipt", "receipts", "gate", "regate", "comparator", "record", "index", "update", "notes", "claims",
    "lease", "verify", "check", "docs", "page", "public", "private", "allow", "audit", "publish", "promote",
    "export", "registry", "evidence", "package", "repin", "bump",
    # everyday English
    "with", "from", "into", "after", "before", "then", "this", "that", "work", "task", "step", "done", "only",
    "also", "more", "file", "files", "repo", "code", "data", "tests", "refresh", "rerun", "fresh", "review",
    "sync", "fixes", "pins",
})
_RUN_RE = re.compile(r"\S+")


class Pattern:
    __slots__ = ("label", "kind", "rx", "severity", "glob")

    def __init__(self, label: str, kind: str, rx: re.Pattern, severity: str = BLOCK,
                 glob: re.Pattern | None = None):
        self.label, self.kind, self.rx, self.severity, self.glob = label, kind, rx, severity, glob


# #38: `TAG: GLOB: REGEX`. GLOB is the text before the first colon followed by whitespace; it has no
# whitespace, colon, backslash or parenthesis, and at least one of `/ * ? .`, so `allow: https://...`
# and `block: (?i)foo: bar` stay global regexes (write `\:` to keep a `WORD.WORD: ...` regex global).
_SCOPE_RE = re.compile(r"^([A-Za-z0-9_.*?/!+-]+):\s+(\S.*)$")


def split_scope(text: str) -> tuple[str | None, str]:
    """(GLOB or None, REGEX) of the text after a pattern line's tag."""
    m = _SCOPE_RE.match(text)
    if m and any(c in m.group(1) for c in "/*?."):
        return m.group(1), m.group(2)
    return None, text


def glob_regex(glob: str) -> re.Pattern:
    """A package-relative path glob as a full-match regex: `**/` any directories (or none), `**` any
    characters, `*` and `?` within one path segment; no `/` (but a trailing one): the file name at any
    depth; a trailing `/`: everything under that directory."""
    g, under = (glob[:-1], True) if glob.endswith("/") else (glob, False)
    out, i = [], 0
    while i < len(g):
        if g.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif g.startswith("**", i):
            out.append(".*")
            i += 2
        elif g[i] == "*":
            out.append("[^/]*")
            i += 1
        elif g[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(g[i]))
            i += 1
    rx = "".join(out)
    if "/" not in g:
        rx = "(?:.*/)?" + rx
    if g.startswith("/"):
        rx = rx[1:] if rx.startswith("/") else rx
    if under:
        rx += "/.*"
    return re.compile(rx + r"\Z")


def internal_path(rel: str) -> str | None:
    """The internal-file rule a package-relative path falls under, else None."""
    parts = pathlib.PurePosixPath(rel).parts
    for d in INTERNAL_DIRS:
        if d in parts[:-1]:
            return f"internal-dir {d}/"
    for suf in INTERNAL_SUFFIXES:
        if rel.endswith(suf):
            return f"internal-file *{suf}"
    return None


def read_patterns_file(root: pathlib.Path) -> tuple[list[Pattern], list[tuple], list[str], bool]:
    """(patterns, allow entries (regex, path glob regex or None), problems, present) from
    <root>/.lean-pkg-private-patterns."""
    p = root / PATTERNS_FILE
    if not p.is_file():
        return [], [], [], False
    pats: list[Pattern] = []
    allow: list[tuple[re.Pattern, re.Pattern | None]] = []
    problems: list[str] = []
    for n, raw in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        tag, _, rest = line.partition(":")
        tag = tag if tag in ("allow", "block", "warn") else None
        text = rest.strip() if tag else line
        glob, text = split_scope(text) if tag else (None, text)
        is_allow = tag == "allow"
        try:
            rx = re.compile(text)
        except re.error as e:
            problems.append(f"{PATTERNS_FILE}:{n}: not a valid regular expression ({e.msg}); skipped")
            continue
        grx = glob_regex(glob) if glob else None
        if is_allow:
            allow.append((rx, grx))
        else:
            pats.append(Pattern(f"{PATTERNS_FILE}:{n}", "file", rx, WARN if tag == "warn" else BLOCK, grx))
    return pats, allow, problems, True


def read_public_allow(root: pathlib.Path) -> tuple[list[tuple], list[str], bool]:
    """(allow entries (regex, path glob regex or None), problems, present) from <root>/.lean-pkg-public-allow:
    `allow: REGEX` and `allow: GLOB: REGEX` lines only; `#` comments and blank lines skipped; any other line
    (block:, warn:, a bare regex) is ignored and named in problems, since this file is published."""
    p = root / PUBLIC_ALLOW_FILE
    if p.is_symlink() or not p.is_file():
        return [], ([f"{PUBLIC_ALLOW_FILE} is a symbolic link; not read"] if p.is_symlink() else []), False
    allow: list[tuple[re.Pattern, re.Pattern | None]] = []
    problems: list[str] = []
    for n, raw in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        tag, _, rest = line.partition(":")
        if tag != "allow":
            problems.append(f"{PUBLIC_ALLOW_FILE}:{n}: not an `allow:` line; ignored (this file is public: block "
                            f"and warn lines belong in {PATTERNS_FILE})")
            continue
        glob, text = split_scope(rest.strip())
        try:
            allow.append((re.compile(text), glob_regex(glob) if glob else None))
        except re.error as e:
            problems.append(f"{PUBLIC_ALLOW_FILE}:{n}: not a valid regular expression ({e.msg}); skipped")
    return allow, problems, True


def allow_lines(root: pathlib.Path) -> list[tuple[int, str]]:
    """(line number, stripped text) of every `allow:` line of <root>/.lean-pkg-private-patterns."""
    p = root / PATTERNS_FILE
    if not p.is_file():
        return []
    return [(n, raw.strip()) for n, raw in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1)
            if raw.strip().partition(":")[0] == "allow"]


def allow_line_numbers(root: pathlib.Path) -> list[int]:
    """The line number of each allow entry read_patterns_file returns for <root>, in its order (the
    `allow:` lines whose regular expression compiles): what Scanner.used_allow_lines reports."""
    p = root / PATTERNS_FILE
    if not p.is_file():
        return []
    out = []
    for n, raw in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = raw.strip()
        tag, _, rest = line.partition(":")
        if not line or line.startswith("#") or tag != "allow":
            continue
        try:
            re.compile(split_scope(rest.strip())[1])
        except re.error:
            continue
        out.append(n)
    return out


def private_matches(sc: "Scanner", text: str) -> list[str]:
    """Labels of the blocking private patterns (the patterns file's, the registry-derived names) that match
    `text` anywhere, no allow line applied: what may never be published inside an allow line."""
    return [p.label for p in sc.patterns
            if p.kind in ("file", "derived") and p.severity == BLOCK and p.glob is None and p.rx.search(text)]


def _tokens(value) -> list[str]:
    out = []
    for tok in re.split(r"[\s/@:]+", str(value or "")):
        tok = tok.strip()
        if len(tok) >= DERIVED_MIN_LEN and tok.casefold() not in DERIVED_STOPWORDS \
                and tok.casefold() not in DERIVED_COMMON_WORDS and re.search(r"[A-Za-z]", tok):
            out.append(tok)
    return out


def derived_patterns(pkg: dict) -> list[Pattern]:
    """User and host names from the record's own local_path, agent and workspace fields and its lease's
    agent, workspace and contact (a session address such as `alice-laptop/paper-1` names a machine), derived
    now (never stored). Labels name the field, never the value."""
    found: dict[str, str] = {}
    try:
        absolute = str(core.repo_path(pkg))
    except (KeyError, TypeError, ValueError):
        absolute = ""
    m = re.match(r"^/(?:home|Users)/([^/]+)/", absolute)
    if m and len(m.group(1)) >= 2:
        found.setdefault(m.group(1), "registry local_path (user)")
    lease = pkg.get("lease") if isinstance(pkg.get("lease"), dict) else {}
    for field, value in (("agent", pkg.get("agent")), ("workspace", pkg.get("workspace")),
                         ("lease.agent", lease.get("agent")), ("lease.workspace", lease.get("workspace")),
                         ("lease.contact", lease.get("contact"))):
        for tok in _tokens(value):
            found.setdefault(tok, f"registry {field}")
    pats = []
    for tok, label in found.items():
        rx = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(tok) + r"(?![A-Za-z0-9_])", re.I)
        pats.append(Pattern(label, "derived", rx))
    return pats


# The last label of a host-only or local mail domain: an identity address there names a machine, not a
# mailbox (an address under `.lan`), so it is never declared by being used, and it is an `identity-email` hit.
LOCAL_TLDS = frozenset({"lan", "local", "localdomain", "localhost", "home", "internal", "intranet", "corp",
                        "private", "test", "invalid", "example"})


def public_identity_email(email: str) -> bool:
    """A commit or tag address that is declared by being used: a mail address whose domain has a dot and
    whose last label is not a local or host-only TLD (LOCAL_TLDS)."""
    e = email.strip()
    if not re.fullmatch(EMAIL_RE, e):
        return False
    domain = e.rsplit("@", 1)[1]
    return "." in domain and domain.rsplit(".", 1)[1].casefold() not in LOCAL_TLDS


def declared_emails(pkg: dict, repo: pathlib.Path | None) -> set[str]:
    """The author's declared addresses: the repository's commit (author, committer) and tagger
    addresses that are ordinary mail addresses (public_identity_email: dotted domain, not a local or
    host-only TLD), plus any address in the record's consent entries. A host-like identity
    (`user@hostname`, an address under `.lan`) is not declared: it is an `identity-email` hit."""
    out: set[str] = set()
    if repo is not None and core.git_head(repo):
        p = core.git(repo, "log", "--all", "--format=%ae%n%ce")
        t = core.git(repo, "for-each-ref", "refs/tags", "--format=%(taggeremail)")
        found = p.stdout.splitlines() + [x.strip().strip("<>") for x in t.stdout.splitlines()]
        out.update(x.strip().casefold() for x in found if x.strip() and public_identity_email(x))
    for c in pkg.get("consent") or []:
        if isinstance(c, dict):
            for v in c.values():
                out.update(e.casefold() for e in re.findall(EMAIL_RE, str(v)))
    return out


IDENTITY_EMAIL = Pattern("identity-email", "builtin", re.compile(r"(?!)"))


class Scanner:
    def __init__(self, pkg: dict, patterns_root: pathlib.Path, repo_for_emails: pathlib.Path | None,
                 scope_prefix: str = "", gzip_limit: int | None = None,
                 public_allow_root: pathlib.Path | None = None):
        """scope_prefix: when the scan root is a repository whose package is the subdirectory
        `scope_prefix` (with its trailing `/`), path-scoped lines apply to the package-relative part of
        a path under it and never to a path outside the package. gzip_limit: decoded bytes of one gzip
        file or blob (None: $LEAN_PKG_GZIP_LIMIT, else GZIP_LIMIT_DEFAULT; 0: no decoding)."""
        self.scope_prefix = scope_prefix
        self.gzip_limit = resolve_gzip_limit(gzip_limit)
        self.decoded: list[dict] = []
        file_pats, self.allow, self.problems, self.file_present = read_patterns_file(patterns_root)
        pub, pub_problems, self.public_allow_present = read_public_allow(public_allow_root or patterns_root)
        self.n_public_allow, self.n_private_allow = len(pub), len(self.allow)
        self.allow = self.allow + pub
        self.problems = self.problems + pub_problems
        builtin = [Pattern(label, "builtin", re.compile(rx)) for label, rx in BUILTIN]
        builtin += [Pattern(label, "builtin", re.compile(rx), WARN) for label, rx in BUILTIN_WARN]
        self.derived = derived_patterns(pkg)
        self.patterns = file_pats + builtin + self.derived
        self.n_file = len(file_pats)
        self.n_file_warn = sum(1 for p in file_pats if p.severity == WARN)
        self.n_scoped = sum(1 for p in file_pats if p.glob is not None)
        self.n_allow_scoped = sum(1 for _a, g in self.allow[:self.n_private_allow] if g is not None)
        self.emails = declared_emails(pkg, repo_for_emails)
        self._active: dict = {}
        # #340: which allow entries exempted something (indexes into self.allow), so `repo export` carries
        # only the lines its own scan used. re.compile caches, so one regex object can stand for several
        # entries with the same text: each of them is marked used.
        ns = allow_line_numbers(patterns_root)
        self._allow_ns = ns if len(ns) == self.n_private_allow else [None] * self.n_private_allow
        self._allow_idx: dict[int, list[int]] = {}
        for i, (rx, _g) in enumerate(self.allow):
            self._allow_idx.setdefault(id(rx), []).append(i)
        self.used_allow: set[int] = set()
        self._recording = True

    def _used(self, rx: re.Pattern) -> None:
        if self._recording:
            self.used_allow.update(self._allow_idx.get(id(rx), ()))

    def _first_allow(self, text: str, allow: list[re.Pattern]) -> bool:
        """Whether an allow regex in `allow` matches anywhere in `text`; the first that does is marked used."""
        for a in allow:
            if a.search(text):
                self._used(a)
                return True
        return False

    def used_allow_lines(self) -> list[int]:
        """#340: the line numbers of the patterns file's `allow:` lines that exempted something in what
        this scanner scanned (redacting a hit's location for the report does not count)."""
        return sorted({self._allow_ns[i] for i in self.used_allow
                       if i < self.n_private_allow and self._allow_ns[i] is not None})

    def active(self, path: str | None) -> tuple[list[Pattern], list[re.Pattern]]:
        """(patterns, allow regexes) that apply to a file at `path` (None: a commit message or a
        location string; path-scoped lines never apply there)."""
        if path is not None and self.scope_prefix:
            path = path[len(self.scope_prefix):] if path.startswith(self.scope_prefix) else None
        if path not in self._active:
            def hit(g):
                return g is None or (path is not None and g.fullmatch(path) is not None)
            # #6: inside the public allow file every allow line applies whatever its path scope (the file
            # quotes them); private strings there are caught by private_matches, which no allow line exempts
            own = path is not None and path.rsplit("/", 1)[-1] == PUBLIC_ALLOW_FILE
            self._active[path] = ([p for p in self.patterns if hit(p.glob)],
                                  [a for a, g in self.allow if own or hit(g)])
        return self._active[path]

    def allowed(self, pat: Pattern, text: str, allow: list[re.Pattern] | None = None) -> bool:
        if self._first_allow(text, self.active(None)[1] if allow is None else allow):
            return True
        if pat.label == "email":
            return text.casefold() in self.emails or bool(ALWAYS_ALLOWED_EMAIL.search(text))
        if pat.label == "latex-label":
            return bool(_LATEX_LABEL_ALLOW_RE.match(text))
        return False

    def unscanned_allowed(self, path: str | None) -> bool:
        """An unscanned portion of `path` is exempt only where an `allow:` line applying to it matches
        the word `unscanned` in full (`allow: GLOB: ^unscanned$`)."""
        for a in self.active(path)[1]:
            if a.fullmatch(UNSCANNED):
                self._used(a)
                return True
        return False

    def identity_hits(self, name: str, email: str) -> list[tuple[int, Pattern, str]]:
        """Hits in a commit or tag identity `name <email>`: every pattern, as for any text, and
        `identity-email` (in place of the email family) for a host-like address, one without a dotted
        domain (`user@hostname`) or under a local TLD (such as `.lan`), unless an `allow:` line, a
        consent entry or the always-allowed list (example domains, GitHub noreply) covers it."""
        text = f"{name} <{email}>"
        spans = self.spans(text)
        e = email.strip()
        at = len(name) + 2                 # where the address starts in text
        if public_identity_email(e):       # an ordinary address is declared by being used
            spans = [x for x in spans if not (x[2].label == "email" and x[0] >= at)]
        elif e and not (
                e.casefold() in self.emails or ALWAYS_ALLOWED_EMAIL.search(e)
                or self._first_allow(e, self.active(None)[1])):
            spans = [x for x in spans if not (x[2].label == "email" and x[0] >= at)]
            spans = sorted(spans + [(at, at + len(email), IDENTITY_EMAIL)], key=lambda x: (x[0], -x[1]))
        return self._line_hits(1, text, spans, set())

    def _line_hits(self, n: int, line: str, spans, seen: set) -> list[tuple[int, Pattern, str]]:
        hits = []
        if not spans:
            return hits
        red, starts = _redact(line, spans)
        for (_s, _e, pat), pos in zip(spans, starts, strict=False):
            if pat.label in seen:
                continue
            seen.add(pat.label)
            lo, hi = max(0, pos - CONTEXT), min(len(red), pos + len(REDACTED) + CONTEXT)
            hits.append((n, pat, " ".join(red[lo:hi].split())))
        return hits

    def spans(self, line: str, path: str | None = None) -> list[tuple[int, int, Pattern]]:
        pats, allow = self.active(path)
        out = []
        for pat in pats:
            if pat.kind == "derived":
                out += self._derived_spans(pat, line, allow)
                continue
            for m in pat.rx.finditer(line):
                if m.end() > m.start() and not self.allowed(pat, m.group(0), allow):
                    out.append((m.start(), m.end(), pat))
        return sorted(out, key=lambda s: (s[0], -s[1]))

    def _derived_spans(self, pat: Pattern, line: str, allow: list[re.Pattern]) -> list[tuple[int, int, Pattern]]:
        """#38: a derived token is judged inside its surrounding non-space run: an allow line exempts
        an occurrence only when one of its matches in the run covers it (a public URL holding the
        token), never the bare token everywhere. The reported span stays the token itself."""
        out: list[tuple[int, int, Pattern]] = []
        if not pat.rx.search(line):
            return out
        for run in _RUN_RE.finditer(line):
            text = run.group(0)
            toks = [(m.start(), m.end()) for m in pat.rx.finditer(text) if m.end() > m.start()]
            if not toks:
                continue
            cover = [(a.start(), a.end(), rx) for rx in allow for a in rx.finditer(text) if a.end() > a.start()]
            for s, e in toks:
                by = next((rx for a, b, rx in cover if a <= s and e <= b), None)
                if by is None:
                    out.append((run.start() + s, run.start() + e, pat))
                else:
                    self._used(by)
        return out

    def redact(self, text: str) -> str:
        """text with every non-allowed match of every pattern replaced by […]."""
        return _redact(text, self.spans(text))[0]

    def redact_path(self, path: str) -> str:
        """A location with private names replaced by […]; the directory-name rules (notes/, ...) are
        kept readable, since they are reported as internal files by path."""
        recording, self._recording = self._recording, False   # redacting a location uses no allow line
        try:
            spans = [s for s in self.spans(path) if s[2].label not in PATH_READABLE]
        finally:
            self._recording = recording
        return _redact(path, spans)[0]

    def scan_text(self, text: str, path: str | None = None, first_line: int = 1) -> list[tuple[int, Pattern, str]]:
        """(line number, pattern, redacted excerpt): one hit per pattern per line. `path`: the
        package-relative file the text is from, for path-scoped lines (#38). A line longer than
        LINE_CHUNK characters is scanned whole, in chunks overlapping by LINE_OVERLAP. first_line: the
        number of the text's first line. The text is read a slice at a time (LineScan), so no copy of
        a long line, or list of all lines, is made."""
        ls = LineScan(self, path, first_line)
        ls.feed(text, final=True)
        return ls.hits


class LineScan:
    """scan_text over text that arrives in pieces (a decoded stream): the same lines (str.splitlines
    boundaries, a \\r\\n split between two pieces included), the same chunks of a line longer than
    LINE_CHUNK (offsets 0, LINE_CHUNK - LINE_OVERLAP, ...; the last chunk ends with the line, a line of
    LINE_CHUNK characters or fewer is one chunk), the same one hit per pattern per line, the same line
    numbers. Memory is bounded by LINE_CHUNK plus SCAN_SLICE characters, whatever the line length.
    Hits accumulate in `hits` (take() drains them); feed(..., final=True) ends the text."""

    def __init__(self, sc: "Scanner", path: str | None = None, first_line: int = 1):
        self.sc, self.path, self.n = sc, path, first_line
        self.hits: list[tuple[int, Pattern, str]] = []
        self.buf, self.pos, self.started, self.seen, self.cr = "", 0, False, set(), False

    def take(self) -> list[tuple[int, Pattern, str]]:
        hits, self.hits = self.hits, []
        return hits

    def feed(self, text: str, final: bool = False) -> None:
        if not text:
            self._piece("", final)
        for i in range(0, len(text), SCAN_SLICE):
            self._piece(text[i:i + SCAN_SLICE], final and i + SCAN_SLICE >= len(text))

    def _piece(self, text: str, final: bool) -> None:
        if self.cr:                       # a \r held back: a \n first in this piece makes one \r\n break
            text, self.cr = "\r" + text, False
        if not final and text.endswith("\r"):
            text, self.cr = text[:-1], True
        for part in text.splitlines(True):
            line = part.splitlines()[0]
            self._add(line)
            if len(line) < len(part):     # the part ends with a line break
                self._end()
        if final and self.started:        # a last line with no line break
            self._end()

    def _add(self, s: str) -> None:
        if not s:
            return
        self.started = True
        self.buf, self.pos = self.buf[self.pos:] + s, 0
        while len(self.buf) - self.pos > LINE_CHUNK:     # not the line's last chunk
            self._chunk(self.buf[self.pos:self.pos + LINE_CHUNK])
            self.pos += LINE_CHUNK - LINE_OVERLAP

    def _chunk(self, chunk: str) -> None:
        self.hits += self.sc._line_hits(self.n, chunk, self.sc.spans(chunk, self.path), self.seen)

    def _end(self) -> None:
        if self.started:
            self._chunk(self.buf[self.pos:])
        self.buf, self.pos, self.started, self.seen = "", 0, False, set()
        self.n += 1


def _redact(line: str, spans) -> tuple[str, list[int]]:
    """(redacted line, position in it of each span's placeholder). Overlapping spans share one."""
    out, starts, cursor, last = [], [], 0, None
    pos = 0
    for s, e, _pat in spans:
        if last is not None and s < cursor:      # overlaps the previous match: same placeholder
            starts.append(last)
            cursor = max(cursor, e)
            continue
        out.append(line[cursor:s])
        pos += s - cursor
        last = pos
        starts.append(pos)
        out.append(REDACTED)
        pos += len(REDACTED)
        cursor = e
    out.append(line[cursor:])
    return "".join(out), starts


_BOMS = ((b"\xff\xfe\x00\x00", "utf-32-le"), (b"\x00\x00\xfe\xff", "utf-32-be"), (b"\xef\xbb\xbf", "utf-8-sig"),
         (b"\xff\xfe", "utf-16-le"), (b"\xfe\xff", "utf-16-be"))
_PRINTABLE_RUN = re.compile(rb"[\x20-\x7e\t]{4,}")


def _utf16_guess(data: bytes) -> str | None:
    """A BOM-less UTF-16 text: NUL in (nearly) every other byte of the first 8000 and in no other."""
    sample = data[:8000]
    if len(sample) < 8:
        return None
    even, odd = sample[0::2], sample[1::2]
    ze, zo = even.count(0) / len(even), odd.count(0) / len(odd)
    if zo > 0.6 and ze < 0.05:
        return "utf-16-le"
    if ze > 0.6 and zo < 0.05:
        return "utf-16-be"
    return None


def decode_blob(data: bytes) -> tuple[str, bool]:
    """(text to scan, binary). A UTF-8/16/32 byte-order mark, or BOM-less UTF-16, is decoded as such;
    other data with a NUL in its first 8000 bytes is binary, and its text is its printable ASCII runs
    of 4+ characters, one per line (what `strings` shows: metadata, embedded paths; compressed or
    otherwise encoded content is not inspected)."""
    for bom, enc in _BOMS:
        if data.startswith(bom):
            return data.decode(enc, errors="replace").lstrip("﻿"), False
    if b"\0" in data[:8000]:
        enc = _utf16_guess(data)
        if enc:
            return data.decode(enc, errors="replace"), False
        return "\n".join(m.group(0).decode("ascii") for m in _PRINTABLE_RUN.finditer(data)), True
    return data.decode("utf-8", errors="replace"), False


def _decode(data: bytes) -> str | None:
    """Compatibility: the text of data, None for binary (see decode_blob)."""
    text, binary = decode_blob(data[:MAX_SCAN_BYTES])
    return None if binary else text


def _hit(sc: Scanner, where: str, path: str, line, pat_label: str, kind: str, excerpt: str,
         commit: str | None = None, severity: str = BLOCK, encoding: str | None = None) -> dict:
    h = {"where": where, "path": sc.redact_path(path), "line": line, "pattern": pat_label, "kind": kind,
         "severity": severity, "excerpt": excerpt}
    if where == "history":
        h["commit"] = commit
    if encoding:
        h["encoding"] = encoding     # #8: found in the decoded content (or header) of a gzip file
    return h


# A path name is published like the file's content (a receipt's name carries its unit name, say). It is checked
# against the block lines of the patterns file and the patterns derived from the record: the private strings. The
# built-in patterns stay on content: their directory rules (notes/, approvals/) are internal_path's job here.
PATH_NAME_KINDS = ("file", "derived")


def private_block_labels(sc: Scanner, text: str) -> list[str]:
    """The labels of the private block patterns (PATH_NAME_KINDS, not path-scoped) that match `text`."""
    return sorted({p.label for _n, p, _e in sc.scan_text(text) if p.kind in PATH_NAME_KINDS and p.severity == BLOCK})


def path_name_hits(sc: Scanner, where: str, rel: str, commit: str | None = None) -> list[dict]:
    """A hit per private block pattern that matches the path name `rel` itself (directories included)."""
    return [_hit(sc, where, rel, None, p.label, "path-name", f"in the path name: {excerpt}", commit, p.severity)
            for _n, p, excerpt in sc.scan_text(rel) if p.kind in PATH_NAME_KINDS and p.severity == BLOCK]


def unit_name_warning(unit: str, repo: pathlib.Path, registry=None) -> str | None:
    """`receipt systemd`: a warning when the unit name holds a private string (a lab machine's name, say): the
    unit name is copied into the receipt's job_id, its file names and the unit properties, all published with
    the package, while the host itself is recorded only as a hash label. Matched: the private block patterns of
    the checkout's patterns file, those derived from its registry record when one is found (best effort), and
    this machine's host and user names (receipt.local_identity). Never a refusal."""
    pkg: dict = {"local_path": str(repo)}
    try:
        data = core.load_registry(core.registry_path(registry)) if registry is not None else None
        for rec in ((data or {}).get("packages") or {}).values():
            if isinstance(rec, dict) and core.repo_path(rec).resolve() == repo.resolve():
                pkg = rec
                break
    except Exception:          # no registry here: the patterns file and the host name still apply
        pass
    labels = private_block_labels(Scanner(pkg, repo, None), unit)
    from .receipt import local_identity          # this machine's host and user names, as the receipt scan blocks
    for tok, family in local_identity().items():
        if family not in labels and re.search(r"(?<![A-Za-z0-9])" + re.escape(tok) + r"(?![A-Za-z0-9])", unit, re.I):
            labels.append(family)
    if not labels:
        return None
    return (f"--unit {unit}: the unit name matches {', '.join(labels)}; it is copied into the receipt's job_id, "
            f"its file names and the unit properties, which are published with the package (the host is recorded "
            f"only as a hash label): name the unit after the package and its version instead")


def _skip(sc: Scanner, skipped: list[dict], hits: list[dict], where: str, path: str, reason: str,
          commit: str | None = None, unscanned_bytes: int | None = None) -> None:
    """Record a file or blob not (fully) scanned. A binary one (or a gzip one whose decoded content is
    binary) is listed only (its printable runs were scanned); any other unscanned portion is also a blocking `unscanned` hit, unless an `allow:` line
    for the path matches `unscanned` in full."""
    rec = {"where": where, "path": sc.redact_path(path), "reason": reason}
    if commit:
        rec["commit"] = commit
    if unscanned_bytes is not None:
        rec["unscanned_bytes"] = unscanned_bytes
    if reason not in LISTED_ONLY:
        rec["allowed"] = sc.unscanned_allowed(path)
        if not rec["allowed"]:
            hits.append(_hit(sc, where, path, None, UNSCANNED, "skipped",
                             f"not scanned: {reason}" + (f" ({unscanned_bytes} bytes)" if unscanned_bytes else ""),
                             commit))
    skipped.append(rec)


# A comparator receipt that names its host (written before host labels, lean-pkg 0.10.0 and earlier): the
# host name is read from the receipt's own `host` field, so it is caught whatever the host is called, not only
# when a registry field or pattern happens to hold the same string. Only committed comparator receipts
# (.lean-receipts/<c12>-comparator[.partial].json, schema comparator-receipt/*) are parsed; a receipt
# whose `host` is a label (`host_label` set, or an `h-` + 12 hex label) is never a hit.
RECEIPT_HOST = "receipt-raw-host"
_RECEIPT_HOST_PAT = Pattern(RECEIPT_HOST, "builtin", re.compile(r"(?!)"))
_COMPARATOR_RECEIPT_RE = re.compile(r"(?:^|/)\.lean-receipts/[^/]+-comparator(?:\.partial)?\.json$")


def receipt_host_hit(sc: Scanner, text: str, rel: str) -> tuple[int | None, str] | None:
    """(line, redacted excerpt) when `rel` is a comparator receipt whose `host` is a raw host name that no
    `allow:` line applying to `rel` matches; else None."""
    if not _COMPARATOR_RECEIPT_RE.search(rel):
        return None
    import json
    try:
        rec = json.loads(text)
    except ValueError:
        return None
    if not isinstance(rec, dict) or not str(rec.get("schema") or "").startswith("comparator-receipt/"):
        return None
    from .comparator_receipt import raw_host_problem
    if raw_host_problem(rec) is None:
        return None
    host = str(rec["host"]).strip()
    if sc.allowed(_RECEIPT_HOST_PAT, host, sc.active(rel)[1]):
        return None
    line = next((n for n, ln in enumerate(text.splitlines(), 1) if '"host"' in ln), None)
    return line, (f'"host": "{REDACTED}": a comparator receipt naming its host (no host_label); the same name is '
                  f'in job_id and host_policy')


def _scan_bytes(sc: Scanner, data: bytes, size: int, where: str, rel: str, hits: list[dict],
                skipped: list[dict], commit=None, commit_of=None) -> None:
    """Scan one file's or blob's bytes (data: at most MAX_SCAN_BYTES of its `size` bytes). commit_of():
    the commit to label history hits with, computed only when there is one."""
    text, binary = decode_blob(data)
    rh = None if binary else receipt_host_hit(sc, text, rel)
    if rh is not None:
        if commit is None and commit_of is not None:
            commit = commit_of()
        hits.append(_hit(sc, where, rel, rh[0], RECEIPT_HOST, "builtin", rh[1], commit))
    found = sc.scan_text(text, rel)
    if found and commit_of is not None:
        commit = commit_of()
    for n, pat, excerpt in found:
        hits.append(_hit(sc, where, rel, None if binary else n, pat.label, pat.kind, excerpt, commit,
                         pat.severity))
    if binary:
        _skip(sc, skipped, hits, where, rel, "binary", commit)
    if size > len(data):
        if commit is None and commit_of is not None:
            commit = commit_of()
        _skip(sc, skipped, hits, where, rel, f"over the {MAX_SCAN_BYTES}-byte scan cap", commit, size - len(data))


_SIZE_RE = re.compile(r"^\s*(\d+)\s*(?:([KMG])(?:i?B)?|B)?\s*$", re.I)


def parse_size(text: str) -> int:
    """A byte count: digits with an optional K, M or G suffix (powers of 1024; `KiB`, `MB` and so on
    are read the same way). ValueError otherwise."""
    m = _SIZE_RE.match(str(text))
    if not m:
        raise ValueError(f"not a byte count: {text!r} (digits, optionally with K, M or G)")
    return int(m.group(1)) * 1024 ** " KMG".index((m.group(2) or " ").upper())


def gzip_limit_arg(text: str) -> int:
    """argparse type of --gzip-limit."""
    try:
        return parse_size(text)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e)) from None


def resolve_gzip_limit(value: int | None) -> int:
    """--gzip-limit, else $LEAN_PKG_GZIP_LIMIT, else GZIP_LIMIT_DEFAULT. A malformed env value is
    refused, never ignored: a silent default could decode less than the caller asked for."""
    if value is not None:
        return int(value)
    env = os.environ.get(GZIP_LIMIT_ENV, "").strip()
    if not env:
        return GZIP_LIMIT_DEFAULT
    try:
        return parse_size(env)
    except ValueError as e:
        raise core.Fail(f"{GZIP_LIMIT_ENV}: {e}") from None


class _GzipStop(Exception):
    """A gzip decode that did not reach the end: args[0] is the skipped[] reason."""


def _gzip_header(buf: bytes) -> tuple[int, list[bytes]] | None:
    """(length, [name, comment, extra field]) of the gzip member header at the start of buf, or None
    when buf is too short to hold it. RFC 1952: FEXTRA 4, FNAME 8, FCOMMENT 16, FHCRC 2."""
    if len(buf) < 10:
        return None
    flg, i, fields = buf[3], 10, []
    if flg & 4:
        if len(buf) < i + 2:
            return None
        n = int.from_bytes(buf[i:i + 2], "little")
        if len(buf) < i + 2 + n:
            return None
        fields.append(buf[i + 2:i + 2 + n])
        i += 2 + n
    for bit in (8, 16):
        if flg & bit:
            end = buf.find(b"\0", i)
            if end < 0:
                return None
            fields.append(buf[i:end])
            i = end + 1
    if flg & 2:
        i += 2
    return (i, fields) if len(buf) >= i else None


def gunzip_stream(read, compressed_size: int, limit: int):
    """Decode gzip content read with read(n): yields ("header", bytes) for each member header's name,
    comment and extra field and ("data", bytes) for decoded content, at most GZIP_CHUNK at a time.
    Multiple members (concatenated gzip) are decoded in turn; zero padding after the last is allowed.
    Raises _GzipStop(reason) after yielding at most `limit` decoded bytes: corrupt data or CRC, a
    truncated stream, more than `limit` decoded bytes, or more than GZIP_MAX_RATIO decoded bytes per
    compressed byte once past GZIP_RATIO_FLOOR (a decompression bomb)."""
    total = 0
    ratio_cap = max(GZIP_RATIO_FLOOR, GZIP_MAX_RATIO * max(compressed_size, 1))
    buf = read(GZIP_CHUNK)
    while True:                                   # one gzip member per pass
        while _gzip_header(buf) is None and len(buf) < GZIP_HEADER_MAX:
            more = read(GZIP_CHUNK)
            if not more:
                break
            buf += more
        head = _gzip_header(buf)
        if head is None:
            raise _GzipStop("gzip corrupt" if len(buf) >= GZIP_HEADER_MAX else "gzip truncated")
        for field in head[1]:
            if field:
                yield "header", field
        d = zlib.decompressobj(wbits=31)
        while not d.eof:
            try:
                out = d.decompress(buf, GZIP_CHUNK)
            except zlib.error:
                raise _GzipStop("gzip corrupt") from None
            buf = d.unconsumed_tail
            if out:
                if total + len(out) > limit:
                    if limit - total > 0:
                        yield "data", out[:limit - total]
                    raise _GzipStop(f"gzip over the {limit}-byte decode limit")
                total += len(out)
                if total > ratio_cap:
                    raise _GzipStop(f"gzip over the {GZIP_MAX_RATIO}:1 compression-ratio guard")
                yield "data", out
                continue
            if not d.eof and not buf:
                buf = read(GZIP_CHUNK)
                if not buf:
                    raise _GzipStop("gzip truncated")
        buf = d.unused_data
        while len(buf) < 2:
            more = read(GZIP_CHUNK)
            if not more:
                break
            buf += more
        if buf[:2] == GZIP_MAGIC:
            continue                              # the next member
        while True:                               # trailing bytes: zero padding only
            if buf.strip(b"\0"):
                raise _GzipStop("gzip corrupt")
            buf = read(GZIP_CHUNK)
            if not buf:
                return


def _scan_gzip(sc: Scanner, opener, size: int, where: str, rel: str, hits: list[dict], skipped: list[dict],
               commit_of=None) -> str | None:
    """#8: scan the decoded content of one gzip file or blob (opener(): a fresh binary reader of its
    bytes) as a stream: text through an incremental decoder (a multi-byte sequence split between two
    reads is never cut) and a LineScan (line numbers are those of the decoded text; a long line is
    scanned in its overlapping chunks without being held whole) or, when the decoded content is binary
    (a .tar.gz), through its printable runs, each one line of a LineScan. Memory stays bounded by the
    chunk sizes, not by the length of a line or of the content. Hits carry `encoding`. Returns None when
    the decode reached the end, else the failure reason (hits of the decoded part are kept)."""
    state = {"commit": None, "mode": None, "carry": b"", "decoded": 0, "dec": None, "strip": False,
             "run": False}
    lines = LineScan(sc, rel)

    def commit():
        if state["commit"] is None and commit_of is not None:
            state["commit"] = commit_of()
        return state["commit"]

    def add(found, encoding, numbered=True):
        for n, pat, excerpt in found:
            hits.append(_hit(sc, where, rel, n if numbered else None, pat.label, pat.kind, excerpt, commit(),
                             pat.severity, encoding))

    def text_batch(data: bytes, final: bool) -> None:
        text = state["dec"].decode(data, final)
        if state["strip"] and text:      # decode_blob: a BOM-decoded text is lstripped of U+FEFF
            text = text.lstrip("\ufeff")
            state["strip"] = not text
        lines.feed(text, final)
        add(lines.take(), DECODED)

    def binary_batch(data: bytes, final: bool) -> None:
        # the printable runs of 4+ characters, one line each (decode_blob); a run reaching the end of
        # the data continues in the next read: fed as it comes once it is 4 long, else carried
        data, state["carry"] = state["carry"] + data, b""
        i = 0
        if state["run"]:                 # the run open at the end of the last read
            i = re.match(rb"[\x20-\x7e\t]*", data).end()
            lines.feed(data[:i].decode("ascii"))
            if i == len(data) and not final:
                return
            lines.feed("\n")
            state["run"] = False
        for m in re.finditer(rb"[\x20-\x7e\t]+", data[i:]):
            run = m.group(0)
            if i + m.end() == len(data) and not final:
                if len(run) >= 4:
                    lines.feed(run.decode("ascii"))
                    state["run"] = True
                else:
                    state["carry"] = run
            elif len(run) >= 4:
                lines.feed(run.decode("ascii") + "\n")
        if final:
            lines.feed("", True)
        add(lines.take(), DECODED, numbered=False)

    def feed(data: bytes, final: bool) -> None:
        if state["mode"] is None:
            state["carry"] += data
            if len(state["carry"]) < 8000 and not final:
                return
            head, data, state["carry"] = state["carry"], state["carry"], b""
            enc = "utf-8"
            if head.startswith(b"\xef\xbb\xbf"):
                state["mode"], data = "text", data[3:]
            elif any(head.startswith(bom) for bom, _enc in _BOMS):
                # UTF-16/32 with a byte-order mark: decoded as decode_blob does (BOM kept, then lstripped)
                state["mode"], state["strip"] = "text", True
                enc = next(e for bom, e in _BOMS if head.startswith(bom))
            elif b"\0" in head[:8000] and _utf16_guess(head):
                state["mode"], enc = "text", _utf16_guess(head)
            elif b"\0" in head[:8000]:
                state["mode"] = "binary"
            else:
                state["mode"] = "text"
            state["dec"] = codecs.getincrementaldecoder(enc)(errors="replace")
        if state["mode"] == "binary":
            binary_batch(data, final)
        else:
            text_batch(data, final)

    reason = None
    with opener() as fh:
        try:
            for kind, data in gunzip_stream(fh.read, size, sc.gzip_limit):
                if kind == "header":            # the original file name, a comment: ISO 8859-1 text
                    add(sc.scan_text(data.decode("latin-1"), rel), GZIP_HEADER, numbered=False)
                else:
                    state["decoded"] += len(data)
                    feed(data, False)
        except _GzipStop as e:
            reason = e.args[0]
    feed(b"", True)
    rec = {"where": where, "path": sc.redact_path(rel), "compressed_bytes": size,
           "decoded_bytes": state["decoded"], "content": "binary" if state["mode"] == "binary" else "text",
           "complete": reason is None}
    if state["commit"]:
        rec["commit"] = state["commit"]
    sc.decoded.append(rec)
    if state["mode"] == "binary":
        _skip(sc, skipped, hits, where, rel, "binary (gzip-decoded)", state["commit"])
    return reason


def _scan_file_or_blob(sc: Scanner, opener, size: int, where: str, rel: str, hits: list[dict],
                       skipped: list[dict], commit_of=None) -> None:
    """One file's or blob's bytes (opener(): a fresh binary reader of them): gzip content (#8) is
    decoded and scanned; anything else, or a gzip decode that failed, is scanned as before (the first
    MAX_SCAN_BYTES bytes, see _scan_bytes), the failure then listed as a blocking `unscanned` portion."""
    with opener() as fh:
        data = fh.read(MAX_SCAN_BYTES)
    reason = None
    if sc.gzip_limit > 0 and data[:2] == GZIP_MAGIC:
        reason = _scan_gzip(sc, opener, size, where, rel, hits, skipped, commit_of)
        if reason is None:
            return
    _scan_bytes(sc, data, size, where, rel, hits, skipped, commit_of=commit_of)
    if reason is not None:
        _skip(sc, skipped, hits, where, rel, reason + ": the compressed bytes were scanned as before",
              commit_of() if commit_of is not None else None)


def tree_files(root: pathlib.Path, git_mode: bool = True) -> tuple[list[str], set[str], bool]:
    """(package-relative files git would ship, the tracked ones, is a git checkout). Outside a git
    checkout, or with git_mode False (an export directory): every file under root except VCS metadata,
    a symbolic link to a directory included (as a file: its target is what is scanned)."""
    if git_mode and core.git(root, "rev-parse", "--is-inside-work-tree").returncode == 0:
        p = core.git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        files = sorted({x for x in p.stdout.split("\0") if x})
        t = core.git(root, "ls-files", "-z", "--cached")
        return files, {x for x in t.stdout.split("\0") if x}, True
    files = []
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x != ".git"]
        links = [x for x in dirs if os.path.islink(os.path.join(d, x))]
        for nm in names + links:
            files.append(os.path.relpath(os.path.join(d, nm), root).replace(os.sep, "/"))
    return sorted(files), set(), False


def is_patterns_file(rel: str) -> bool:
    return rel.rsplit("/", 1)[-1] == PATTERNS_FILE


def scan_tree(sc: Scanner, root: pathlib.Path, git_mode: bool = True,
              skipped: list[dict] | None = None,
              base_paths: set[str] | None = None,
              unchanged: set[str] | None = None) -> tuple[list[dict], list[str], bool]:
    """(hits, warnings, patterns file tracked). A symbolic link is scanned as its target string (what
    git stores and publishes); files not fully scanned go to skipped. base_paths (--baseline): the paths
    tracked at the baseline; a path-name hit on one of them is pre-existing, decided here, where the path is
    still unredacted (the hit's own path is redacted, so it cannot be matched afterwards). unchanged
    (--baseline): tracked files byte-identical to their blob at the baseline; their content is not read again,
    since any hit in it would be pre-existing (LO field report: the tree scan, decompressing large receipts, took
    over 10 minutes with a baseline whose history walk was short)."""
    files, tracked, is_git = tree_files(root, git_mode)
    hits: list[dict] = []
    warnings: list[str] = []
    skipped = [] if skipped is None else skipped
    pf_tracked = False
    for rel in files:
        named = path_name_hits(sc, "tree", rel)
        if base_paths is not None and rel in base_paths:
            for h in named:
                h["baseline"] = "pre-existing"
        hits += named
        if is_patterns_file(rel):
            if is_git and rel in tracked:
                pf_tracked = True
                warnings.append(f"{PATTERNS_FILE} is tracked: it lists the private strings, so publishing it "
                                f"publishes them (git rm --cached {PATTERNS_FILE}, and add it to .gitignore)")
                hits.append(_hit(sc, "tree", rel, None, "patterns-file", "internal-file",
                                 "the patterns file itself is tracked"))
            elif not is_git:
                hits.append(_hit(sc, "tree", rel, None, "patterns-file", "internal-file",
                                 "the patterns file is in the tree"))
            continue
        if unchanged is not None and rel in unchanged:
            continue                              # byte-identical at the baseline: every hit would be pre-existing
        rule = internal_path(rel)
        if rule:
            hits.append(_hit(sc, "tree", rel, None, rule, "internal-file", "internal file by path"))
        f = root / rel
        if rel.rsplit("/", 1)[-1] == PUBLIC_ALLOW_FILE and f.is_file() and not f.is_symlink():
            # an allow line exempts its own text from every pattern, so a private string written into
            # the public allow file is looked for here with no allow line applied
            for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                for label in private_matches(sc, line):
                    hits.append(_hit(sc, "tree", rel, n, PUBLIC_ALLOW_PRIVATE, "internal-file",
                                     f"an allow line holds a private string ({label}); this file is published"))
        if f.is_symlink():
            try:
                target = os.readlink(f)
            except OSError:
                _skip(sc, skipped, hits, "tree", rel, "unreadable symbolic link")
                continue
            for n, pat, excerpt in sc.scan_text(target, rel):
                hits.append(_hit(sc, "tree", rel, n, pat.label, pat.kind, excerpt, severity=pat.severity))
            continue
        if not f.is_file():
            continue
        try:
            size = f.stat().st_size
            _scan_file_or_blob(sc, lambda f=f: open(f, "rb"), size, "tree", rel, hits, skipped)
        except OSError:
            _skip(sc, skipped, hits, "tree", rel, "unreadable")
            continue
    return hits, warnings, pf_tracked


def _clean_blob_shas(root: pathlib.Path) -> set[str]:
    """Blob ids of tracked files whose working-tree bytes are the index's: already scanned as tree
    (a symbolic link's blob is its target string, which the tree scan reads too)."""
    dirty = set(core.git(root, "diff", "--name-only", "--relative").stdout.split("\n"))
    out = set()
    for line in core.git(root, "ls-files", "-s").stdout.splitlines():
        meta, _, path = line.partition("\t")
        parts = meta.split()
        if len(parts) >= 2 and path not in dirty:
            out.add(parts[1])
    return out


def _batch(root: pathlib.Path, args: list[str], stdin: bytes) -> bytes:
    p = subprocess.run(["git", "-C", str(root), *args], input=stdin, capture_output=True,
                       env=core.scrubbed_env(), check=False)
    return p.stdout if p.returncode == 0 else b""


def _batch_objects(root: pathlib.Path, shas: list[str]):
    """(sha, size, bytes) of each object, read with one cat-file --batch."""
    if not shas:
        return
    data = _batch(root, ["cat-file", "--batch"], ("\n".join(shas) + "\n").encode())
    i = 0
    while i < len(data):
        nl = data.index(b"\n", i)
        head = data[i:nl].decode().split()
        i = nl + 1
        if len(head) < 3 or head[1] == "missing":
            continue
        size = int(head[2])
        body, i = data[i:i + size], i + size + 1
        yield head[0], size, body


def _introducing_commit(root: pathlib.Path, sha: str) -> str | None:
    p = core.git(root, "log", "--all", "--format=%H", f"--find-object={sha}")
    lines = [x for x in p.stdout.split() if x]
    return lines[-1] if lines else None


def _parse_tag(body: bytes) -> tuple[str, str, str, str]:
    """(tag name, tagger name, tagger email, message) of an annotated tag object."""
    text = body.decode("utf-8", errors="replace")
    head, _, msg = text.partition("\n\n")
    tag = tname = temail = ""
    for line in head.splitlines():
        if line.startswith("tag "):
            tag = line[4:]
        elif line.startswith("tagger "):
            m = re.match(r"tagger (.*?) <([^>]*)>", line)
            if m:
                tname, temail = m.group(1), m.group(2)
    return tag, tname, temail, msg


def _short_ref(ref: str) -> str | None:
    """The published name of a branch, tag or remote-tracking ref (refs/remotes/R/x -> x); None for
    other refs (notes, stash, scratch namespaces), which carry no name of their own on GitHub."""
    parts = ref.split("/")
    if len(parts) >= 3 and parts[1] in ("heads", "tags"):
        return "/".join(parts[2:])
    if len(parts) >= 4 and parts[1] == "remotes":
        return "/".join(parts[3:])
    return None


def scan_history(sc: Scanner, root: pathlib.Path, skipped: list[dict] | None = None,
                 exclude: str | None = None) -> list[dict]:
    """Every blob reachable from any ref under the scanned directory (once each, labelled by one path
    it had and the commit that introduced it; a symbolic link's blob is its target string), every
    commit message touching it, every author and committer identity of those commits, every annotated
    tag (name, tagger identity, message) and every branch and tag name. Root is the repository top
    when the whole repository is scanned. exclude (--baseline): a commit; blobs, commit messages and
    identities reachable from it are not scanned (pre-existing); annotated tags and ref names still are."""
    skipped = [] if skipped is None else skipped
    prefix = core.git(root, "rev-parse", "--show-prefix").stdout.strip()
    skip = _clean_blob_shas(root)
    not_base = ["--not", exclude] if exclude else []
    listing = core.git(root, "rev-list", "--all", "--objects", *not_base).stdout
    check = _batch(root, ["cat-file", "--batch-check=%(objecttype) %(objectname) %(rest)"],
                   listing.encode()).decode("utf-8", errors="replace")
    blobs: dict[str, str] = {}
    tags: list[str] = []
    for line in check.splitlines():
        parts = line.split(" ", 2)
        if len(parts) >= 2 and parts[0] == "tag" and parts[1] not in tags:
            tags.append(parts[1])
            continue
        if len(parts) < 3 or parts[0] != "blob" or parts[1] in blobs:
            continue
        path = parts[2]
        if prefix:
            if not path.startswith(prefix):
                continue
            path = path[len(prefix):]
        blobs[parts[1]] = path
    hits: list[dict] = []
    internal_seen: set[str] = set()
    to_read = []
    for sha, path in blobs.items():
        if sha in skip:
            continue                              # the same bytes are in the working tree: a tree hit
        if is_patterns_file(path):
            if path not in internal_seen:
                internal_seen.add(path)
                hits.append(_hit(sc, "history", path, None, "patterns-file", "internal-file",
                                 "the patterns file is in the history", _introducing_commit(root, sha)))
            continue
        rule = internal_path(path)
        if rule and path not in internal_seen:
            internal_seen.add(path)
            hits.append(_hit(sc, "history", path, None, rule, "internal-file", "internal file by path",
                             _introducing_commit(root, sha)))
        to_read.append(sha)
    for sha, size, body in _batch_objects(root, to_read):
        _scan_file_or_blob(sc, lambda b=body: io.BytesIO(b), size, "history", blobs[sha], hits, skipped,
                           commit_of=lambda s=sha: _introducing_commit(root, s))
        if blobs[sha].rsplit("/", 1)[-1] == PUBLIC_ALLOW_FILE:   # its allow lines never exempt themselves
            for n, line in enumerate(body.decode("utf-8", errors="replace").splitlines(), 1):
                for label in private_matches(sc, line):
                    hits.append(_hit(sc, "history", blobs[sha], n, PUBLIC_ALLOW_PRIVATE, "internal-file",
                                     f"an allow line holds a private string ({label}); this file is published",
                                     _introducing_commit(root, sha)))
    scope = ["--", "."] if prefix else []
    # path names: every path a commit added (renames as adds), each once, labelled by the oldest commit adding it;
    # one still in the tree is a tree hit already
    in_tree = set(core.git(root, "ls-files", "-z").stdout.split("\0"))
    added: dict[str, str] = {}
    commit = None
    for line in core.git(root, "log", "--all", *not_base, "--no-renames", "--diff-filter=A", "--name-only",
                         "--format=%x00%H", *scope).stdout.splitlines():
        if line.startswith("\0"):
            commit = line[1:].strip()
            continue
        path = line.strip()
        if prefix:
            if not path.startswith(prefix):
                continue
            path = path[len(prefix):]
        if path and commit:
            added[path] = commit                    # git log lists newest first: the last one seen is the oldest
    for path, sha in added.items():
        if path not in in_tree:
            hits += path_name_hits(sc, "history", path, sha)
    log = core.git(root, "log", "--all", *not_base, "--format=%H%x00%B%x1e", *scope)
    for rec in log.stdout.split("\x1e"):
        sha, _, msg = rec.strip("\n").partition("\0")
        if not sha:
            continue
        for n, pat, excerpt in sc.scan_text(msg):
            hits.append(_hit(sc, "history", "commit-message", n, pat.label, pat.kind, excerpt, sha.strip(),
                             pat.severity))
    # author and committer identities: published with every commit; each distinct one once, labelled
    # by the oldest commit carrying it (git log lists newest first)
    idents: dict[tuple[str, str], str] = {}
    log = core.git(root, "log", "--all", *not_base, "--format=%H%x00%an%x00%ae%x00%cn%x00%ce", *scope)
    for line in log.stdout.splitlines():
        f = line.split("\0")
        if len(f) == 5:
            idents[(f[1], f[2])] = f[0]
            idents[(f[3], f[4])] = f[0]
    for (name, email), sha in idents.items():
        for _n, pat, excerpt in sc.identity_hits(name, email):
            hits.append(_hit(sc, "history", "commit-identity", None, pat.label, pat.kind, excerpt, sha,
                             pat.severity))
    # annotated tags: name, tagger identity and message
    for sha, _size, body in _batch_objects(root, tags):
        tag, tname, temail, msg = _parse_tag(body)
        found = [("tag-name", n, p, ex) for n, p, ex in sc.scan_text(tag)]
        if tname or temail:
            found += [("tag-identity", None, p, ex) for _n, p, ex in sc.identity_hits(tname, temail)]
        found += [("tag-message", n, p, ex) for n, p, ex in sc.scan_text(msg)]
        for where, n, pat, excerpt in found:
            hits.append(_hit(sc, "history", where, n, pat.label, pat.kind, excerpt, sha, pat.severity))
    # branch and tag names (refs/remotes/R/x counts as x: what a push publishes)
    names: dict[str, None] = {}
    for ref in core.git(root, "for-each-ref", "--format=%(refname)").stdout.splitlines():
        short = _short_ref(ref.strip())
        if short and short != "HEAD":
            names.setdefault(short, None)
    for short in names:
        for _n, pat, excerpt in sc.scan_text(short):
            hits.append(_hit(sc, "history", "ref-name", None, pat.label, pat.kind, excerpt, None, pat.severity))
    return hits


def blocking(hits: list[dict], strict: bool = False) -> list[dict]:
    """The hits that fail a scan: severity block, or every hit under --strict."""
    return [h for h in hits if strict or h.get("severity", BLOCK) == BLOCK]


def warn_families(hits: list[dict]) -> str:
    """The pattern families of the warn hits, for a summary line (file lines collapse to the file)."""
    fams = sorted({PATTERNS_FILE if h["kind"] == "file" else h["pattern"]
                   for h in hits if h.get("severity") == WARN})
    return ", ".join(fams)


def repository_scope(root: pathlib.Path) -> tuple[pathlib.Path, str] | None:
    """(repository top, the package's prefix with its trailing `/`) when root is a subdirectory of its
    git repository, else None."""
    p = core.git(root, "rev-parse", "--show-toplevel")
    top = p.stdout.strip()
    if p.returncode != 0 or not top or os.path.realpath(top) == os.path.realpath(root):
        return None
    prefix = core.git(root, "rev-parse", "--show-prefix").stdout.strip()
    return pathlib.Path(top), prefix


def scan(pkg: dict, root: pathlib.Path, history: bool = True,
         patterns_root: pathlib.Path | None = None, source_repo: pathlib.Path | None = None,
         export: bool = False, strict: bool = False, whole_repo: bool = False,
         gzip_limit: int | None = None, public_allow_root: pathlib.Path | None = None,
         used_allow: set[int] | None = None, baseline: str | None = None) -> dict:
    """The scan result as the --json payload body: ok, hits[], tree_hits, history_hits, block_hits,
    warn_hits, strict, scope, skipped[], decoded[] (gzip files and blobs decoded, #8), gzip_limit,
    patterns_source, warnings[]. ok: no blocking hit (strict: no
    hit). export=True: root is a plain exported directory (every file, no git, no history);
    patterns_root/source_repo then name the package checkout whose patterns file and consent apply
    (default: root). whole_repo=True (promotion): when root is a subdirectory of its git repository,
    the whole repository is scanned (tree, every blob, every commit), since making the GitHub
    repository public publishes all of it; the package's patterns file still applies. used_allow (#340):
    a set that receives the line numbers of the patterns file's `allow:` lines the scan used. baseline
    (LO field report, --baseline REF): history reachable from REF is not scanned, a tree hit whose pattern
    and excerpt the same file at REF also has is pre-existing, and ok counts the new hits only; each hit
    carries baseline: new | pre-existing."""
    scope, prefix = "package", ""
    if whole_repo and not export:
        rs = repository_scope(root)
        if rs is not None:
            patterns_root, source_repo = patterns_root or root, source_repo or root
            root, prefix = rs
            scope = "repository"
    sc = Scanner(pkg, patterns_root or root, source_repo or root, scope_prefix=prefix, gzip_limit=gzip_limit,
                 public_allow_root=public_allow_root)
    skipped: list[dict] = []
    base = resolve_baseline(root, baseline) if baseline is not None else None
    base_paths = set(core.git(root, "ls-tree", "-r", "--name-only", "-z", base).stdout.split("\0")) - {""} \
        if base is not None else None
    unchanged = unchanged_since(root, base) if base is not None else None
    tree, warnings, pf_tracked = scan_tree(sc, root, git_mode=not export, skipped=skipped, base_paths=base_paths,
                                           unchanged=unchanged)
    history = bool(history and not export and core.git_head(root) is not None)
    hist = scan_history(sc, root, skipped, base) if history else []
    hits = tree + hist
    if base is not None:
        old = preexisting_tree_hits(sc, root, base, tree)
        for h in hits:
            h["baseline"] = "pre-existing" if h.get("baseline") == "pre-existing" or any(h is o for o in old) \
                else "new"
    if used_allow is not None:
        used_allow.update(sc.used_allow_lines())
    source = {"file": PATTERNS_FILE if sc.file_present else None, "file_patterns": sc.n_file,
              "public_allow_file": PUBLIC_ALLOW_FILE if sc.public_allow_present else None,
              "public_allow": sc.n_public_allow,
              "allow": sc.n_private_allow, "allow_scoped": sc.n_allow_scoped, "scoped_patterns": sc.n_scoped,
              "tracked": pf_tracked,
              "builtin": [label for label, _rx in BUILTIN + BUILTIN_WARN],
              "warn_only": [label for label, _rx in BUILTIN_WARN], "file_warn_patterns": sc.n_file_warn,
              "latex_label_allow": list(LATEX_LABEL_ALLOW),
              "derived": sorted({p.label for p in sc.derived}),
              "internal_paths": [f"{d}/" for d in INTERNAL_DIRS] + [f"*{s}" for s in INTERNAL_SUFFIXES]}
    n_warn = sum(1 for h in hits if h["severity"] == WARN)
    new = [h for h in hits if h.get("baseline", "new") == "new"]
    return {"ok": not blocking(new, strict), "hits": hits,
            "baseline": {"ref": baseline, "commit": base, "new_hits": len(new),
                         "preexisting_hits": len(hits) - len(new),
                         "unchanged_files": len(unchanged or ())} if base is not None else None, "tree_hits": len(tree), "history_hits": len(hist),
            "block_hits": len(hits) - n_warn, "warn_hits": n_warn, "strict": bool(strict),
            "latex_label_hits": sum(1 for h in hits if h["pattern"] == "latex-label"),
            "history_scanned": history, "scope": scope, "package_prefix": prefix,
            "skipped": skipped,
            "skipped_blocking": sum(1 for s in skipped if s["reason"] not in LISTED_ONLY and not s.get("allowed")),
            "decoded": sc.decoded, "gzip_limit": sc.gzip_limit,
            "builtins_only": sc.n_file - sc.n_file_warn == 0,
            "patterns_source": source, "warnings": sc.problems + warnings}


def resolve_baseline(root: pathlib.Path, ref: str) -> str:
    """The commit --baseline REF names (a branch, a remote branch, a tag or a SHA), else a Fail."""
    p = core.git(root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    if p.returncode != 0 or not p.stdout.strip():
        raise core.Fail(f"--baseline {ref}: not a commit in this repository (fetch it first, e.g. origin/main)")
    return p.stdout.strip()


def unchanged_since(root: pathlib.Path, base: str) -> set[str]:
    """Tracked paths (relative to root) whose index blob equals their blob at `base` and whose working copy is
    clean: their bytes are the baseline's, so the tree scan need not read them."""
    def blobs(out: str, field: int) -> dict[str, str]:
        found = {}
        for entry in out.split("\0"):
            meta, _, path = entry.partition("\t")
            parts = meta.split()
            if path and len(parts) == 3:
                found[path] = parts[field]
        return found
    at_base = blobs(core.git(root, "ls-tree", "-r", "-z", base).stdout, 2)      # mode type sha
    in_index = blobs(core.git(root, "ls-files", "-s", "-z").stdout, 1)          # mode sha stage
    dirty = set(core.git(root, "diff", "--name-only", "-z").stdout.split("\0"))
    return {p for p, sha in in_index.items() if at_base.get(p) == sha and p not in dirty}


def preexisting_tree_hits(sc: Scanner, root: pathlib.Path, base: str, tree: list[dict]) -> list[dict]:
    """The tree hits already at the baseline: the file is byte-identical at `base`, or the same file at `base`
    has a hit with the same pattern and excerpt (lines may have moved); a hit about the path itself (an internal
    file, the patterns file) is pre-existing when the path is tracked at `base`. A hit's path is redacted, so
    a hit in a file whose own path holds a private name is never found at `base`: it stays new."""
    old: list[dict] = []
    seen: dict[str, tuple[str | None, set]] = {}
    for h in tree:
        rel = h["path"]
        if rel not in seen:
            at_base = core.git(root, "rev-parse", "--verify", "--quiet", f"{base}:./{rel}").stdout.strip() or None
            here = core.git(root, "hash-object", "--", rel).stdout.strip() if (root / rel).is_file() else None
            found: set = set()
            if at_base and at_base != here:
                text, _binary = decode_blob(core.git_show_bytes(root, rel, base) or b"")
                found = {(p.label, ex) for _n, p, ex in sc.scan_text(text, rel)}
            # "same" needs a blob at the baseline: a path at neither side (a redacted one) is never pre-existing
            seen[rel] = ("same" if at_base is not None and at_base == here else at_base, found)
        at_base, found = seen[rel]
        if at_base == "same" or (at_base and (h["line"] is None or (h["pattern"], h["excerpt"]) in found)):
            old.append(h)
    return old


BUILTINS_ONLY_NOTE = (f"  note: no project-specific patterns: built-ins only (no blocking line in {PATTERNS_FILE}); "
                      "0 hits means none of these patterns matched, not that nothing private is there")

SCOPE_NOTE = ("scanned the repository root: the package is a subdirectory, and promotion publishes the "
              "whole repository")


def skipped_note(result: dict) -> str:
    """'' or the summary-line note on what was not (fully) scanned."""
    sk = result.get("skipped") or []
    dec = result.get("decoded") or []
    note = f"; {len(dec)} gzip file(s)/blob(s) decoded" if dec else ""
    if not sk:
        return note
    nb = sum(1 for s in sk if s["reason"] in LISTED_ONLY)
    other = len(sk) - nb
    parts = [f"{nb} binary (printable text only)"] if nb else []
    if other:
        parts.append(f"{other} not scanned in full ({result.get('skipped_blocking', other)} blocking)")
    return note + f"; {len(sk)} file(s)/blob(s) not fully scanned: " + ", ".join(parts)


def hit_line(h: dict) -> str:
    enc = {DECODED: " (decoded)", GZIP_HEADER: " (gzip header)"}.get(h.get("encoding") or "", "")
    loc = h["path"] + enc + (f":{h['line']}" if h.get("line") else "")
    if h["where"] == "history":
        loc = f"{str(h.get('commit') or '?')[:12]} {loc}"
    mark = "WARN " if h.get("severity") == WARN else ""
    return f"  {mark}{h['where']:<7}  {loc}  [{h['pattern']}]  {h['excerpt']}"


def report_lines(name: str, result: dict, quiet: bool = False) -> list[str]:
    """The human report. The summary line names no path (#38): it is pasted into release notes
    verbatim, and the checkout is the one the registry record names. With hits, the verdict line comes
    right after the summary and patterns lines and again last; blocking hits are listed before the
    warn-only ones, which follow under a count line. With no hit and no blocking line in the patterns
    file, a note line says the built-ins alone ran (field report). quiet (#44): the summary, patterns, note, warn-only count
    and verdict lines only, the verdict once; no WARN or hit line. --json is not affected."""
    src = result["patterns_source"]
    n = len(result["hits"])
    nb, nw = result["block_hits"], result["warn_hits"]
    lines = [f"public-safety for {name}: {n} hit(s) ({result['tree_hits']} tree, "
             f"{result['history_hits']} history" + ("" if result["history_scanned"] else "; history not scanned")
             + f"); {nb} blocking, {nw} warning(s)" + (" (--strict: warnings block)" if result["strict"] else "")
             + f"; {result['latex_label_hits']} from latex-label" + skipped_note(result)
             + (f"; {SCOPE_NOTE}" if result.get("scope") == "repository" else ""),
             f"  patterns: {src['file'] or 'no ' + PATTERNS_FILE} ({src['file_patterns']} pattern(s), "
             f"{src['allow']} allow, {src['file_warn_patterns']} warn-only, "
             f"{src['scoped_patterns'] + src['allow_scoped']} path-scoped) + {len(src['builtin'])} built-in + {len(src['derived'])} registry-derived "
             f"({', '.join(src['derived']) or 'none'}) + internal paths"
             + (f"; {PUBLIC_ALLOW_FILE}: {src['public_allow']} allow" if src.get("public_allow_file") else "")]
    if not n and result.get("builtins_only"):   # field report: the built-ins cannot know a project's own private terms
        lines.append(BUILTINS_ONLY_NOTE)
    base = result.get("baseline")
    old = [h for h in result["hits"] if h.get("baseline") == "pre-existing"]
    if base:
        lines.append(f"  baseline {base['ref']} ({base['commit'][:12]}): {base['new_hits']} new hit(s), "
                     f"{base['preexisting_hits']} pre-existing in the tree; history reachable from it not scanned, "
                     f"and {base.get('unchanged_files', 0)} file(s) unchanged since it not read again")
    fail = blocking([h for h in result["hits"] if h.get("baseline", "new") == "new"], result["strict"])
    rest = [h for h in result["hits"] if not any(h is f for f in fail) and not any(h is o for o in old)]
    if not n:
        verdict = "ok: no private pattern found"
    elif base and not fail:
        verdict = (f"ok: no new blocking hit since {base['ref']} ({len(old)} pre-existing, "
                   f"{len(rest)} new warning(s))")
    elif not fail:
        verdict = (f"ok: 0 blocking hit(s), {nw} warning(s) ({warn_families(result['hits'])}): review each; "
                   f"a `block: REGEX` line in {PATTERNS_FILE} or --strict makes them blocking")
    else:
        verdict = (f"{len(fail)} blocking hit(s): fix the tree (and rewrite history), or publish a fresh-history "
                   f"tree with `lean-pkg repo export {name} DIR`")
    if quiet:
        if rest:
            lines.append(f"  warn-only hit(s): {len(rest)} ({warn_families(rest)}); they do not block")
        return lines + [verdict]
    if n:
        lines.append(verdict)   # also up front: dozens of warn lines must not push the verdict out of view
    lines += [f"  WARN {w}" for w in result["warnings"]]
    lines += [f"  skipped: {s['where']} {(s.get('commit') or '')[:12] + ' ' if s.get('commit') else ''}{s['path']}  "
              f"({s['reason']}" + ("; allowed by an `allow: ... unscanned` line" if s.get("allowed") else "") + ")"
              for s in result.get("skipped") or []]
    lines += [f"  decoded: {d['where']} {(d.get('commit') or '')[:12] + ' ' if d.get('commit') else ''}{d['path']}  "
              f"(gzip, {d['compressed_bytes']} -> {d['decoded_bytes']} bytes, {d['content']}"
              + ("" if d["complete"] else "; incomplete, see skipped") + ")"
              for d in result.get("decoded") or []]
    lines += [hit_line(h) for h in fail]           # blocking hits first, then the warn-only ones as a group
    if old:
        lines.append(f"  pre-existing hit(s) (already at {base['ref']}): {len(old)}; they do not block here")
        lines += [hit_line(h) for h in old]
    if rest:
        lines.append(f"  warn-only hit(s): {len(rest)} ({warn_families(rest)}); they do not block")
        lines += [hit_line(h) for h in rest]
    lines.append(verdict)
    return lines


def refusal(name: str, n: int, n_warn: int = 0) -> str:
    extra = f" (+{n_warn} warning(s))" if n_warn else ""
    return (f"public-safety: {n} hit(s){extra} — fix the tree, or publish a fresh-history tree with "
            f"`repo export`; see `lean-pkg public-safety {name}`")


def checklist_item(pkg: dict, repo: pathlib.Path) -> tuple[tuple[str, str], dict]:
    """The promote/publish checklist line and the counts for the JSON payload. The whole repository is
    scanned when the package is a subdirectory of it: the flip publishes all of it."""
    result = scan(pkg, repo, history=True, whole_repo=True)
    n, nb, nw = len(result["hits"]), result["block_hits"], result["warn_hits"]
    counts = {"skipped": False, "hits": n, "tree_hits": result["tree_hits"],
              "history_hits": result["history_hits"], "block_hits": nb, "warn_hits": nw,
              "scope": result["scope"], "unscanned": len(result["skipped"]),
              "unscanned_blocking": result["skipped_blocking"]}
    where = " (whole repository: the package is a subdirectory)" if result["scope"] == "repository" else ""
    if nb:
        return ("✗", refusal(pkg["name"], nb, nw) + where), counts
    if nw:   # #36: warn-only hits (latex-label, `warn:` lines) never block on their own
        return ("WARN", f"public-safety{where}: 0 blocking hit(s), {nw} warning(s) ({warn_families(result['hits'])}) "
                        f"— review with `lean-pkg public-safety {pkg['name']}`"), counts
    return ("✓", f"public-safety{where}: no private pattern in the tree or the history"
                 + skipped_note(result)), counts


NOREPLY_EMAIL_RE = re.compile(r"(?:[0-9]+\+)?[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\[bot\])?"
                              r"@users\.noreply\.github\.com", re.I)


def identity_item(repo: pathlib.Path) -> tuple[str, str] | None:
    """#339: the publish checklist line listing the distinct author and committer addresses of the commits
    the flip makes public (every ref of the repository): `✓` when each is a GitHub noreply address, else a
    `WARN` (an address in public history is cheapest to fix before the first push). None without commits."""
    if core.git_head(repo) is None:
        return None
    p = core.git(repo, "log", "--all", "--format=%ae%n%ce")
    emails = sorted({x.strip() for x in p.stdout.splitlines() if x.strip()}, key=str.casefold)
    if p.returncode != 0 or not emails:
        return None
    other = [e for e in emails if not NOREPLY_EMAIL_RE.fullmatch(e)]
    if not other:
        return ("✓", f"commit identities going public: {', '.join(emails)} (GitHub noreply)")
    return ("WARN", f"commit identities going public: {', '.join(emails)}; not a GitHub noreply address: "
                    f"{', '.join(other)} (every commit's author and committer address is published; a fresh "
                    f"history: `repo export NAME DIR --author 'NAME <ID+LOGIN@users.noreply.github.com>'`)")


def cmd_public_safety(args) -> int:
    reg = core.load_registry(core.registry_path(args))
    registered = core.repo_path(core.get_pkg(reg, args.name))
    override = None
    if getattr(args, "repo", None) is not None:     # LO field report: a second clone, no scratch registry
        from . import gate as gate_mod
        reg, override = gate_mod.repo_override(reg, args.name, args.repo)
        if note := gate_mod.repo_override_note(override):
            print(note, file=sys.stderr)
    pkg = core.get_pkg(reg, args.name)
    repo = core.repo_path(pkg)
    if not repo.is_dir():
        raise core.Fail(f"{args.name}: local_path does not exist: {repo}")
    # the patterns file is untracked: a second clone usually has none, so the registered checkout's applies
    patterns_root = repo if (repo / PATTERNS_FILE).is_file() or override is None else registered
    if patterns_root != repo:
        print(f"lean-pkg: public-safety: {args.repo} has no {PATTERNS_FILE}; using the registered checkout's",
              file=sys.stderr)
    result = scan(pkg, repo, history=args.history, strict=args.strict,
                  whole_repo=not getattr(args, "package_only", False),
                  gzip_limit=getattr(args, "gzip_limit", None), patterns_root=patterns_root,
                  baseline=getattr(args, "baseline", None))
    if getattr(args, "json_out", False):
        core.print_json(dict(result, name=args.name, repo_override=override))
    else:
        print("\n".join(report_lines(args.name, result, quiet=getattr(args, "quiet", False))))
    return 0 if result["ok"] else 1


def add_parsers(sub, add_json) -> None:
    s = sub.add_parser("public-safety", help="read-only: scan the package's tree and git history for private "
                                             "patterns (exit 1 on hits; publish --yes runs it)")
    s.add_argument("name")
    s.add_argument("--history", action=argparse.BooleanOptionalAction, default=True,
                   help="also scan every blob and commit message reachable from any ref (default: on)")
    s.add_argument("--strict", action="store_true",
                   help="warn-only hits (latex-label, `warn:` lines) fail the scan too (exit 1)")
    s.add_argument("--package-only", action="store_true",
                   help="scan only the package directory even when it is a subdirectory of its repository "
                        "(default: the whole repository then, which is what promote publishes; the package "
                        "directory alone is what `release --fresh-repo` exports)")
    s.add_argument("--gzip-limit", type=gzip_limit_arg, default=None, metavar="BYTES",
                   help="decode gzip files and blobs (content starting 1f 8b) up to this many decoded bytes "
                        "each and scan the decoded content (K, M, G suffixes; default: $LEAN_PKG_GZIP_LIMIT, "
                        "else 512M; 0: no decoding, the compressed bytes are scanned as binary)")
    s.add_argument("--repo", default=None, metavar="DIR",
                   help="scan the checkout DIR instead of the registered local_path for this call (never saved; "
                        "a git work tree with the package's repo as a remote); without a patterns file in DIR the "
                        "registered checkout's applies")
    s.add_argument("--baseline", default=None, metavar="REF",
                   help="only new hits count: history reachable from REF (a branch, origin/main, a tag or a "
                        "SHA) is not scanned, and a tree hit the same file at REF also has is pre-existing; "
                        "exit 0 when no new hit blocks")
    s.add_argument("--quiet", action="store_true",
                   help="only the summary, patterns, warn-only count and verdict lines; no per-hit line "
                        "(--json is unchanged)")
    add_json(s)
    s.set_defaults(fn=cmd_public_safety)
