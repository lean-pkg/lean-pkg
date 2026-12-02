# 0016: A summary README page block that links the full page

Status: draft. Author: drafted by the AI operations agent at Le Chen's request, from a field report.
Created: 2026-12-02.
Decided: (date and maintainer, once accepted or declined). Implemented in: (release).

## Summary

Let a package choose, in `coverage.yaml`, a summary README page block instead of the full one. The summary
block keeps every section of today's block except the per-result blocks, which become a table with one line per
result linking the full page. The full page lives either in the repository (a `page --site` page, which `page
--check` keeps current) or on a published site (an https URL). Both the summary and the full page carry the
same page digest and bound commit, so a reader can tell that the page they opened belongs to the README they
came from. `page --check` (rule R1) accepts a current summary block. This is for authors of paper companions
whose full page is too large for a README.

## Motivation

A field report (2026-11-30) from `stratonovich-ham-second-moment-lean`, a public paper
companion with 118 results, on lean-pkg 0.30.1. `lean-pkg page NAME --write` appended the full per-result page
to `README.md`: about 36,000 lines, taking the README from 99 KB to 3.6 MB, more than the repository's front page
displays. The maintainer chose not to commit it. `page NAME --check` therefore stays STALE (exit 1) on R1:
"README.md has no page block (`lean-pkg page NAME --write` appends it)". The package already publishes the full
page from `page --site` on its gh-pages site (`verification.html`, `coverage.html`).

Today there is no way out. `--site` and `--html` write the full page elsewhere, but the README block is always the
full block, and R1 accepts nothing smaller. Every large companion either commits an unreadable README or lives
with a failing `page --check`, which then hides any real staleness behind the expected failure.

## Design

### The key

`coverage.yaml` gains an optional top-level key `page`:

```yaml
page:
  readme: summary                                   # full (the default) or summary
  full_page: docs/verification.md                   # a committed page --site page, or ...
  # full_page: https://chenle02.github.io/stratonovich-ham-second-moment-lean/verification.html
```

- `readme`: `full` or `summary`. Absent `page`, or `readme: full`, means today's behavior exactly.
- `full_page` is required with `readme: summary` and refused with `readme: full`. It is either a path relative
  to the package directory, ending in `.md` or `.html`, to the page `page --site DIR` or `page --html PATH`
  writes, or an `https://` URL (no userinfo, no fragment) of that page as published.
- Library packages (`kind: library`) take the same key.

### The summary block

Between the same `lean-pkg:page` markers, in the same order as today:

| Section | In the summary block |
|---|---|
| Verification at a glance | as today, plus one line: where the full page is (`full_page`, as a link), and its page digest and bound commit |
| The paper's results in Lean (*Main results*) | a table instead of the per-result blocks: number, title, class, and whether it is verified (with the conclusion strength of [proposal 0010](0010-coverage-conclusion-strength.md) when it is weaker or a special case), each row linking the result's anchor on the full page |
| Not formalized | as today |
| What the checks establish | as today |
| How this was checked | as today (receipts, ledger digest, Reproduce commands) |
| Citation, License, Acknowledgments | as today |

For the reported package that is about 120 table lines plus the fixed sections, instead of 36,000 lines. Nothing
on the summary block is new data: it is the full page with the per-result blocks folded into a table.

### The page digest

The full page (README block, `verification.md`, the `--html` file) gains one line in *How this was checked*:
`Page digest: sha256:<hex> at commit <c12>`, where the digest is the SHA-256 of the full page's Markdown with that
line removed. The summary block prints the same line. `receipt check` reads neither the line nor the table: its
page checks (commit, pins, evidence, trust boundary) read sections the summary keeps unchanged.

### `page --write` and `page --check`

- `page --write` writes the summary block when `readme: summary`. With `full_page` a path, it also writes that
  page (as `--site` or `--html` would), so the two are written together; with a URL it writes the README only and
  prints `next: publish the full page at URL` with the `--site`/`--html` command.
- `page --check` with `readme: summary`: R1 is met by a current summary block. With `full_page` a path, the full
  page is checked too, as `--site`/`--html` are today, and a stale or missing one fails. With a URL, nothing
  offline can check it: the output says so in one line (`full page: URL, not checked offline; site check --live
  checks it`), and the check does not fail for it.
- `page --json` gains `readme_mode` (`full` or `summary`), `full_page` and `page_digest`.
- [Proposal 0012](0012-site-standard.md)'s `site check --live URL` compares the published page's digest line with
  the one the README states, once that check exists.

## Compatibility and migration

- **Schema string.** `coverage/1` stays `coverage/1`. Like proposals 0010, 0011 and 0015, this widens what the
  version accepts without changing anything it accepted before. A file without `page` is checked and rendered
  exactly as today, except for the new digest line on every full page.
- **The digest line.** Every package's README block gains one line, so `page --check` reports every existing block
  as stale after the upgrade until `page --write` is run once. That is one docs-only commit per package, which
  keeps its receipts bound where the package has the docs-only opt-in (`lean-pkg-binding.yaml`). The release's
  upgrade record says so. If that is judged too disruptive, the
  digest line can appear only when `readme: summary` (open question 3).
- **Older lean-pkg.** A file with `page` is refused by an older lean-pkg, `unknown key(s) page`. That is loud, not
  silent; such a package needs the release that ships this, recorded in its `lean_pkg_version`.
- **Migration command.** None: no existing file changes meaning.
- **Goldens.** `page --json` and `coverage check --json` gain keys; the page text goldens gain the digest line.

## Trust model

What a receipt proves, and what `gate`, `promote`, `publish` and `index check` accept, do not change.

What changes is where a reader finds the Lean statements. The page's first instruction is that the reader
compares each paper statement with its Lean statement. In summary mode those statements are not in the README;
they are on the full page. What could mislead:

- **A missing or stale full page.** With a path, `page --check` fails as for `--site` today. With a URL, nothing
  offline checks it: the published page may be missing, from another commit, or edited by hand. The digest and
  commit line on both pages lets a reader, and `site check --live`, see a mismatch; the summary states where the
  statements are and never says they were checked against the site. Whether readers follow and compare is
  unknown.
- **A summary that says more than the full page.** The table is generated from the same data as the full page,
  and its verified and conclusion-strength words are the full page's. A test pins that each table line's status
  equals the status of the same result on the full page.
- **Hiding a weak result in a table.** The conclusion strength of proposal 0010 is shown in the table, and Not
  formalized stays whole in the README.

Tests to pin it: the summary and full page carry the same digest and commit; R1 accepts a current summary and
refuses a stale one; a path `full_page` that is stale fails `page --check`; a URL `full_page` never fails it and
is named in the output; a weaker or special-case result shows its strength in the table; `readme: summary`
without `full_page`, and `full_page` with `readme: full`, are refused by `coverage check`.

## Alternatives

- **Fold each result into a `<details>` element.** The README stays as large (3.6 MB in the field report), and
  the size, not the length on screen, is what keeps it from displaying.
- **A command-line flag only (`page --write --readme summary`).** `page --check` and `receipt check` need the mode
  without a flag, so it has to be committed. A flag could still be added as a shortcut that writes the key.
- **The key in `lean-pkg-binding.yaml`.** That file is a build input, so changing the README mode would unbind
  the receipts. `coverage.yaml` is not a build input and already holds what the page says.
- **Shorter Lean statements on the page.** The page shows the comparator's Challenge statements, printed whole
  (#454) so that they round-trip; a page whose statements are elided is not one a reader can compare.
- **Leave R1 failing for large packages.** That is today's workaround. It turns `page --check` into a check that
  is expected to fail, so a real stale block goes unnoticed.

## Open questions

1. **Where the key lives.** `coverage.yaml` (as designed) or a new small file next to it.
2. **Table or counts.** One line per result (as designed), or only the counts of Verification at a glance with
   the link. The table keeps each result visible; counts are shorter.
3. **The digest line on every page, or only in summary mode.** On every page it lets any reader match a site to
   a README, at the cost of one re-render per package after the upgrade.
4. **URL without a committed copy.** Should a URL `full_page` be allowed at all, given that nothing offline checks
   it, or should a summary always point to a committed page (which the site may also publish)?
5. **`publish`.** Should `publish` require, for a URL `full_page`, that the URL answers and carries the same
   digest (a network check, like `--corroborate`)?

The reporting package's maintainers are asked to review this draft as the field reviewers.

## AI assistance

Drafted by Claude Code (the AI operations agent) at Le Chen's request, from the field report quoted
above, `docs/page.md`, the page renderer (`page.py`) and the page checks of `receipt check`. The maintainer
reviews and decides.
