# Changelog

All notable changes to lean-pkg are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/). While 0.x, a minor bump marks a
new command or flag, a roadmap milestone, or a format change of an on-disk
schema (always with a migration); a patch carries only fixes and docs. The
full policy, and the criteria for 1.0.0, are in RELEASING.md, "When to tag".

## [Unreleased]

## [0.34.0] - 2026-12-31

### Added

- `lean-pkg palomar verify NAME --pipeline-commit SHA --authorization
  LABEL [--rev REV] [--config PATH] [--repo DIR] [--out DIR] [--python PY]`
  (#478), network opt-in: asks GitHub that the commit is on a branch of the
  package's public repository, then runs Palomar's own intake
  (`scripts/verify_submission.py prepare` at that PalomarSubmission commit,
  in a Python 3.11 venv with its hash-pinned requirements, licensee from its
  bundle) and reports the verdict of the report it writes, since `prepare`
  exits 0 on every path. No default authorization label; nothing written to
  the checkout or the registry; `execute` is not run. Field reports: the
  intake was run by hand around five traps, and `palomar check`'s
  `commit.not_pushed` reads local refs, which a private mirror satisfies.
- `lean-pkg palomar host-check [--json]` (#476): read-only and offline,
  whether this host can run the `execute` stage of Palomar's verifier (the
  pinned bubblewrap 0.12.0, user namespaces and the AppArmor restriction,
  the build tools, passwordless sudo, cgroup delegation). Exit 0 ready, 1
  with gaps; with a gap it names Palomar's reusable workflow, which needs
  none of them. A field report: `prepare` ran on a lab host, `execute` could
  not, and the reason took a manual investigation.
- `lean-pkg receipt systemd --host-label LABEL` (#493), as `receipt
  comparator` has: names the host LABEL in `job_id`, the three file names,
  the properties file's `Hostname=` line and the README entry, instead of
  the hashed label, which anyone who knows the host's name can recompute
  and which is the same in every package. It works with `--run` and with
  `--properties-file`, so a kept run can be collected again without a
  build; such a receipt has no `producer` key, as before. A LABEL holding
  the host's name is refused. Without the option the output is unchanged.

### Changed

- `coverage check`'s unlisted-assumption warning (proposal 0003, open
  question 7) also names a binder headed by an inductive `Prop` of the
  package, such as a `structure ... : Prop`, outer or nested, as it named a
  `Prop` `def` (#492): those are the two kinds a listed hypothesis may be.
  A field report: a package whose named inputs are structures got no
  warning for an input that no claim listed. The warning says "an
  inductive Prop of the package"; it never changes an exit code.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.25836309](https://doi.org/10.5281/zenodo.25836309)

## [0.33.0] - 2026-12-07

### Added

- Optional claims.yaml key `hypothesis_sources` (#479): `{HYPOTHESIS:
  {kind: imported, cite: TEXT}}` marks a listed hypothesis as a published
  theorem the package takes as an input, not an unproved step of the paper.
  The claim stays conditional; the ledger text tags the row `[imported]`
  and cites, `claims list` says `(conditional: imported)`, and the page
  lists it as "Imported" with its citation, apart from "Outstanding". A
  field report: a package taking Royen's Gaussian correlation inequality as
  a hypothesis had to explain it in the claim summary.

### Changed

- A named input stated after a leading `∃` or inside an `∧` of a claim's
  conclusion is now seen (#477). The verify scripts' hypotheses probe
  prints a `nested-hyp:` line after each `hyp-decl` (and
  `nested-hyp-challenge:` after each `hyp-challenge`); a hypothesis listed
  under `hypotheses` that heads such a binder is in the type, so the claim
  is conditional, and `coverage check` warns about an unlisted one with its
  path. A field report: `∃ C, ∀ t, NamedInput … → …` heads no outer
  binder, so the input could not be listed and the claims ledger called the
  claim verified. lean-pkg before 0.33.0 skips the new lines.

### Fixed

- lean-pkg's Lean scanner reads an interpolated string (`s!"…"`, `m!"…"`,
  `f!"…"`) to its real end (#483; #481). A string literal inside a `{…}`
  hole ended the outer string early, so a valid file could be refused by
  `decl_spans` and `strip_comments` (the extraction ledger, the statements
  module check) or have its later declarations missed by search. Each hole
  is now read as a term; plain strings read as before.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.24958567](https://doi.org/10.5281/zenodo.24958567)

## [0.32.0] - 2026-12-07

### Added

- `palomar check` warns when a Challenge defines notation, `syntax`, a
  macro, an elaborator or a delaborator (#484; #482): one `warn` gap,
  `challenge.notation`, lists each with its line, since such a command can
  make a theorem print as something other than what the kernel checks. The
  comparator guide's "Do not weaken the statement" checklist gains an
  item 7.
- `receipt check --json` lists every unlisted assumption in
  `unlisted_assumptions[]` (#489; #486); the text output, which shows the
  first and a count, now says so. Absent when there is none.

### Changed

- `claims ledger`: the `hypothesis-not-in-type` detail says why a
  Challenge binder headed by a renamed copy (`<Prefix>.X`) does not count
  as `X` and points to the comparator guide (#490; #487). The rule is
  unchanged.

### Fixed

- `public-safety --baseline REF` no longer reads the content of a tracked
  file that is byte-identical to its blob at REF (#475): every hit in it
  would be pre-existing, so the verdict is unchanged. A field report: with
  a baseline whose history walk covered 11 commits, the tree scan still
  decompressed every large receipt and took over 10 minutes. JSON
  `baseline.unchanged_files` counts the files not read.
- The hypotheses probe of the verify scripts gives each step on one theorem
  its own heartbeat budget (#480). The whole Challenge run shared Lean's
  default budget, so a package with 83 Challenge theorems ran out in the
  witness search; the run exited 1, so the section held a Challenge
  `hyp-error` and no Challenge facts. A witness search that runs
  out of its own budget prints a `hyp-skip` and is unchecked;
  `LEAN_PKG_HYP_HEARTBEATS` sets the budget. Regenerate `verify.sh` and
  re-gate to use it.
- `page NAME --site DIR` no longer replaces a hand-maintained
  `verification.md` or `coverage.md` (#488; #485): a file without lean-pkg's
  `(site output)` note is refused before anything is written, and
  `page --check --site` reports it as `refused`, not `stale`.

### Documentation

- Skills: `lean-paper-companion` gains a comparator-tier subsection (run
  `claims ledger` with every gate; restate copied definitions from the
  source), and `lean-fidelity-audit-taxonomy` a printed-statement-drift
  trap (#491).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.24942407](https://doi.org/10.5281/zenodo.24942407)

## [0.31.0] - 2026-12-04

### Added

- For a public package (status `public` or `upstreamed`, or visibility
  `public`), `gate` prints a stderr WARN and `doctor NAME` a warn
  `identity` line when the checkout's effective author or committer email
  is not a GitHub noreply address (#467). The evidence commit made in that
  checkout is public history; a field report found one made with a
  personal address, which `public-safety` noticed only after the commit.
  Only the address's domain is printed; never a refusal.
- `receipt systemd` warns when the unit name holds a private name (a
  `block:` line of the package's private patterns, a name derived from its
  registry record, or this machine's host or user name): the unit name is
  copied into the receipt's job_id, file names and unit properties (#469).
- A package can declare the comparator configuration it submits to Palomar
  (`lean-pkg update NAME --palomar-config REL`, registry `palomar_config`;
  `''` clears it): `palomar check` then judges only that configuration by
  default (#470). Without the declaration it judges every configuration, as
  before, and now prints one verdict per configuration (`per_config` in
  `--json`). A field report: a library gate configuration whose Challenge
  imports the package's reference modules by design drew 11 warnings asking
  to rewrite it, next to the real submission configuration.
- `public-safety --baseline REF` counts only new hits (#471): history
  reachable from REF is not scanned, a tree hit the same file at REF also
  has is pre-existing, and the exit code counts the new hits only; JSON
  `baseline` {ref, commit, new_hits, preexisting_hits} and a `baseline`
  on each hit. `public-safety --repo DIR` scans another clone for one call,
  with the registered checkout's untracked patterns file when DIR has none.
  A field report: each push of a branch rescanned the whole history
  (about 13 minutes) and the same 8 hits, already public on main, were
  sorted out by hand; the second clone needed a scratch registry.
- `palomar check --rules-status` (network: the GitHub API only; no
  package needed) names which of the three pinned PalomarSubmission rule
  files changed between the pin and its HEAD; exit 0 unchanged, 1 changed
  (#473). The `rules:` line now gives the pinned rules' age, with a WARN
  past 30 days (JSON `rules.age_days`, `rules.stale`). A field report: the
  rules were read 49 days before a run, and whether they had changed was
  checked by hand.
- `palomar check --rules-commit SHA` (network: the GitHub API) takes the
  policy (`browser-preflight-policy.json`) and the toolchain minimum
  (`toolchains.json`) from one PalomarSubmission commit (#474). The
  README-derived rules (licence file names, the formalization.yaml minimum,
  the Challenge limits) stay pinned: README.md's two rule sections at that
  commit are compared with the pin's, and a WARN names any that changed.
  The `rules:` line now names the source of each part, for the pinned
  rules and `--rules FILE` too. A field report: `--rules FILE` replaced
  only the policy, and the line named only the file.

### Changed

- `public-safety` checks path names (#469): every path in the tree and
  every path a commit added, against the private block patterns (the
  patterns file's `block:` lines and the record's derived names; the
  built-in patterns stay on content). A field report found lab machine
  names in 12 public receipt paths, named after their systemd units, which
  no scan looked at. A package whose paths hold a private name now fails
  the scan.

### Fixed

- A registry write no longer rewrites tens of thousands of lines (#468).
  The registry was dumped with YAML anchors for values records share
  (mostly empty `aliases`, `depends_on` and `keywords` lists), numbered in
  file order, so one new anchor renumbered every later anchor and alias: a
  one-record `claims sync` changed 33,168 lines of a 175,000-line registry.
  The registry is now written without anchors, and on reading each record
  gets its own copy of a shared value, so a change to one record's list can
  no longer change another's. The first write of a registry that still has
  anchors writes them out once.
- `receipt check` accepts a compared theorem that is a declaration Lean
  generates (a structure field, an `@[ext]` lemma) when the lower-tier
  receipt that binds X read it from the built environment (#472), as
  `coverage check NAME` and `verify`'s preflight do. Its record names no
  gate receipt, so R11 there found no `claim_axioms`: a field report's 106
  such theorems failed `receipt check` after `verify` passed. `verify`'s
  preflight line now counts the compared theorems that needed the receipt,
  not every generated declaration it confirmed (137 for 106).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.24851833](https://doi.org/10.5281/zenodo.24851833)

## [0.30.4] - 2026-12-04

### Changed

- `verify` cuts both receipts again at `HEAD` when `lean-pkg-signoff.json`
  differs from the gated commit, instead of saying `already verified`
  (#466). The file is not a build input, so the old receipts still covered
  `HEAD`; but the page and rule R11 read its smoke marks at the receipts'
  commit too, so a dropped mark kept counting until a build input changed.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.24836492](https://doi.org/10.5281/zenodo.24836492)

## [0.30.3] - 2026-12-04

### Changed

- `verify`'s preflight accepts a compared theorem that is the declaration
  of an `internal` or `reusable` claim Lean generates (a structure field,
  an `@[ext]` lemma) when the gate receipt committed at `HEAD` read it
  from the built environment (its `claim_axioms`), as `coverage check
  NAME`, `page --check` and `receipt check` have since 0.30.2 (#465). The
  preflight runs before the build and read only the claims' files, so a
  field report's 106 generated helper declarations stopped `verify`
  unless their configuration was marked as a smoke check. The check's
  line names the receipt it relied on; `coverage check --file` is
  unchanged.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.24826152](https://doi.org/10.5281/zenodo.24826152)

## [0.30.2] - 2026-12-02

### Changed

- `coverage check` (rule R11), `page --check` and `receipt check` accept a
  compared theorem that is the declaration of an `internal` or `reusable`
  claim Lean generates (a structure field, an `@[ext]` lemma) when the
  gate receipt's `claim_axioms` read that declaration from the built
  environment (#463). R11 read only the claim's file, where no line states
  such a declaration: 106 helper theorems of a field report were refused.
  The offline form (`--file`, `verify`'s preflight) has no receipt and is
  unchanged.

### Fixed

- The page's smoke-check line no longer says that the smoke theorems
  "state nothing of this package" when some of them name claims of the
  package (a configuration of the package's own helper claims marked as a
  smoke check, 3,270 theorems in a field report): it says how many name
  claims and that a smoke check credits no claim (#462). Counted by name,
  so a declaration Lean generates counts too.
- `page` (and `site check`, `publish`, which render the page) no longer
  takes hours on a large package (#464). One render read the same files
  and scanned the same Lean text for every claim, and recomputed the
  judged_as names of every claim per theorem: a 6,632-claim companion's
  `page --site` was stopped after 5 h. A render now reads each file and
  scans each text once (`core.render_cache`, scoped to the render) and
  computes the judged_as names once: that page renders in 6 min 45 s, and
  a 268-claim one in 38 s instead of 563 s. Every output is byte-identical.

### Documentation

- docs/upgrades/0.30.1: the record of docs-only PR #458 gains its `# Docs:`
  line and the sentence that it was read for this record, which were
  missing at the cut (#460). A documented change to a released page:
  RELEASING.md, "Released records", and a pin in the test.
- Proposal 0016 (draft): a summary README page block that links the full
  page, chosen in `coverage.yaml`, for companions whose full page is too
  large for a README (#461).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.24762717](https://doi.org/10.5281/zenodo.24762717)

## [0.30.1] - 2026-11-30

### Changed

- `receipt systemd` refuses a `Result=oom-kill` unit naming its memory peak
  and its `MemoryMax` (in GiB; it named only `MemoryMax`, in bytes) and how
  to raise the cap, `lean-pkg verify NAME --memory-max SIZE` or `receipt
  systemd --run --memory-max SIZE`, with a suggested size of 1.5 times the
  larger of the two (#459). The memory WARN is no longer printed for an
  OOM-killed unit: it said a larger build "is OOM-killed" about a build
  that already was.

### Documentation

- docs/stacks/lts-2026.10: the release-gate run of RELEASING.md step 3a
  for 0.30.0 (#458): the five declared entries on one host, with timings,
  peak memory, receipt SHA-256s and the digest check. No failing entry;
  the failures recorded are pre-existing package data (binding opt-in,
  REUSE data, an unbacked Easley acknowledgement).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.24690284](https://doi.org/10.5281/zenodo.24690284)

## [0.30.0] - 2026-11-21

### Added

- Extension keys in `coverage.yaml`, proposal 0015 (#457): `coverage/1`
  accepts keys named `x-...` at the top level and on rows (paper and
  library). They are for tools that build something else from the file,
  such as a book appendix. lean-pkg checks their shape: the name, a value
  that is a scalar or a list or mapping of scalars nested at most two
  levels, at most 4000 bytes as JSON, and at most 16 on one object. It
  never reads, judges or shows them: no placeholder or length rule applies,
  and the page never prints them. `coverage check` names each one after its
  verdict, with where it appears, so a misspelled one is visible, and
  `--json` gains `extension_keys`. `formalization anchor --write` and
  `claims rebase` keep them. An `x-` key anywhere else, and every other
  unknown key, is still refused. An older lean-pkg refuses a file that uses
  one.
- Declared controls, first stage of proposal 0014 (#453): a package may commit
  `lean-pkg-controls.yaml` (`controls/1`) listing `must-fail`, `refutes` and
  `compiles` controls. The verify scripts (`receipt slurm --template` and the
  `verify.sh` that `lean-pkg new` writes) run each control alone, after the
  hypotheses section, through lean-pkg's `ControlsProbe.lean`, which
  elaborates the file as `lean FILE` does, and seal a `controls/1` section in
  the verify log: per control the exit, the first error message, setup
  errors, `expect`, negation and axioms of the listed theorems, and where each
  target occurs. `lean-pkg verify`'s preflight refuses a declaration the job
  could not read. The gate does not read the section yet (the next stage).
  See docs/formats.md, "Declared controls".

- `gate` (not `gate --check`) and `update` take their `--agent` from
  `$LEAN_PKG_AGENT` when none is given (#449): an agent working under its
  own lease no longer has every first `gate` or `update` refused until it
  passes `--agent HOLDER`. The value is checked against a live lease exactly
  as a typed `--agent` is, so it never gets past another agent's lease; a
  typed `--agent` wins, and an empty value counts as unset. See
  `lean-pkg help environment`.
- The writing `gate` ends with `next: lean-pkg claims sync NAME` (with its
  `--agent`) when the package tracks a claims file at the gated commit and
  the registry's claims cache was read neither there nor at `HEAD` (#450):
  after a gate, `claims_synced_commit` stayed null until a separate
  `claims sync`, which nothing said. `gate --json` gains `next_command`
  (that command, or `null`). Printed, never run.
- `receipt systemd --run` warns when the unit's `MemoryPeak` exceeds 80%
  of its `MemoryMax`, naming `--memory-max` and a cap of 1.5 times the peak
  (#452): a 32-module package peaked at 7.3 GiB under the 8G default, and a
  slightly larger build would have been OOM-killed with no receipt. The
  receipt is written as before; `--json` gains `memory_warning`.
  `lean-pkg verify --memory-max BYTES` passes the cap to its `receipt
  systemd` step.

### Changed

- `coverage check` (rule R11) accounts for a compared theorem that no row
  names when it is the declaration of a claim `claims.yaml` marks `internal`
  or `reusable` (#455): a package whose comparator compares hundreds of
  supporting lemmas no longer needs a row for each, or fails on them. A
  theorem that is the declaration of no claim still fails, and one that is
  the declaration of an `experimental` or `superseded` claim now fails with
  that claim and its status named. The offline form reads those claims'
  Lean files too; `receipt check`'s coverage line says so. Smoke checks are
  unchanged.

### Fixed

- `comparator config --challenge-from-type` (the type driver) prints a deep
  statement whole (#454). Lean's `pp.deepTerms` is false by default, so a
  statement nested deeper than 50 printed with an elided `⋯`, which the
  round-trip check refused; the driver now sets `pp.deepTerms true` and a
  large `pp.maxSteps`.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.24432261](https://doi.org/10.5281/zenodo.24432261)

## [0.29.0] - 2026-11-09

### Added

- `lean-pkg site check [NAME] [--dir DIR] [--no-registry]`, phase 1 of the
  accepted site standard (proposal 0012, #444): a read-only check of a
  package's documentation site of any kind, a Jekyll site, an MkDocs site or
  a static site served as committed (`.nojekyll`). It fails on a generated
  page (`verification.md`, `coverage.md`) that is stale or not linked,
  Markdown inside an HTML block, mathematics with no MathJax in the head, the
  noindex meta tag missing while the package is private (or left once it is
  public), a served copy of a build input, and an `index.html` shadowing
  `index.md`. Counts, versions and commits written by hand outside generated
  blocks, and the opt-in key, are warnings until `site render` (phase 2) can
  write them. Without `NAME`, or with `--no-registry`, it runs in the checkout
  with no registry (the CI form). See docs/site.md, a new guide.

- Every line lean-pkg appends to the event log names the lean-pkg that
  wrote it (proposal 0013, #447): an additive `producer` key
  `{lean_pkg, install, commit, dirty}`, with the release, the install kind
  (`installed`, `editable` or `unknown`, as `--version` detects it) and, for
  an editable checkout, its full `HEAD` and whether it was modified. Event
  lines stay `v: 1`, so an older lean-pkg reads them as before; a line
  without the key was written before and means producer unknown. The key
  carries no path, host or user name and is not copied into `history[]`.
  See docs/formats.md, "Event log".

### Documentation

- Proposal 0011, non-vacuity witnesses on coverage rows, is marked
  implemented in 0.28.0 (#443), in its status line and the proposals table.
- Proposal 0010, the strength of a row's conclusion in coverage.yaml, is
  marked implemented in 0.26.0 (#445), in its status line and the proposals
  table.
- Proposals 0001 (the paper's statement), 0005 (per-claim axioms), 0006 (the
  claim-to-comparator mapping) and 0007 (`built_on` credits) are marked
  implemented in the releases that shipped them, 0.11.0, 0.14.0, 0.14.0 and
  0.15.0 (#448), in their status lines and the proposals table.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.24095258](https://doi.org/10.5281/zenodo.24095258)

## [0.28.0] - 2026-11-09

### Added

- Non-vacuity witnesses on coverage rows (proposal 0011, #437): a `claims.yaml`
  `witness` is accepted on any claim, not only a conditional one, and a claim
  that sets only `witness` keeps its status when the facts to judge it are
  missing. A `coverage.yaml` row (paper or library) may name the `witness` of
  one of its claims; `lean-pkg page` then says **Hypotheses can be met.**
  with the probe's state (checked, not yet checked, wrong type), the header
  counts the verified results with a checked witness, and `coverage check
  --json` gains `witnesses`, `page --json` `verified_with_witness`. Files
  without the key render as before; a file that uses it needs this release
  or later. See docs/page.md, "Hypotheses that can be met (a witness)".

### Changed

- The comparator runner's default evidence directory moved out of `.lake/`,
  which `lake clean` and disk cleanups delete whole (#442): stage logs,
  `stages.json`, the olean manifest, unit logs and the read-only
  `attempts/NNN/` now go to `<project>/.lean-pkg-evidence/comparator-receipt/`.
  The runner creates `.lean-pkg-evidence/` with a `.gitignore` holding `*`
  (git ignores the directory, that file included) and a `README` saying what
  it holds, and never rewrites either. Evidence an earlier run left under
  `.lake/comparator-receipt` is used in place by a run, `--attempts` and
  `--verify-oleans` while the new default does not exist, with one stderr
  line giving the `mv` that keeps it; lean-pkg never moves or deletes
  evidence. `--evidence-dir` is unchanged; `comparator host-check --routes`
  packs the new directory and notes the old one. See docs/comparator.md,
  "Stages and `--prepare`" (where the evidence lives).

### Fixed

- `lean-pkg page` no longer calls an internal result "work in progress" when
  the build accepted it and only the statement comparison is missing (#441).
  A result block whose claims that are not verified are all internal theorems
  or lemmas that no comparator configuration judged, with no other problem
  recorded (or open only for `no-comparator-config`, issue 398), now reads
  "**Built, not compared.** Lean accepts the proof (the build passed), but its
  statement has not been compared by a second checker, which lean-pkg needs
  before it counts the result as verified." Display only: the ledger status
  (`out-of-scope`), the verified counts and `page --json` are unchanged, and
  an internal definition or a claim with any other problem keeps "Not yet
  verified".

### Documentation

- The README, the documentation's front page and llms.txt say in one line that
  lean-pkg is unrelated to `leanpkg`, the build tool of Lean 3, after the
  names were found to be confusable (#439).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.24085127](https://doi.org/10.5281/zenodo.24085127)

## [0.27.0] - 2026-11-07

### Added

- `receipt comparator --out PATH` (`comparator-receipt --out`) writes the
  receipt to `PATH` and its per-configuration logs beside it, instead of
  `.lean-receipts/` in the checkout, so a probe or rehearsal receipt stays
  out of the package tree (#435). The receipt still names its logs under
  `.lean-receipts/`, so copying the files there makes it a receipt the gate
  reads. `PATH` must not exist; not with `--prepare` or `--estimate`. The
  help now says that `--evidence-dir` moves only the stage logs and
  `stages.json`
  ([receipt comparator](docs/commands/receipt-comparator.md)).
- `gate --expect-branch NAME` (#438): a release branch gated before its merge
  is now stated as intended. When the checkout is on `NAME`, the `WARN:
  evaluating branch NAME, not the default D` becomes a note; on another
  branch a `WARN` names both. Never a refusal; `gate --check` repeats the flag
  in its `next:` command ([gate](docs/commands/gate.md)).

### Changed

- `formalization render --help` says that `--write --no-registry` still
  checks the lease (#436): the command writes `formalization.yaml` into the
  package's checkout, so another agent's live lease refuses unless `--agent
  HOLDER` (or `--force --reason`), although nothing is written to the
  registry. Help text only; the check is unchanged.

- `page --check --site DIR` also reads the hand-written pages under `DIR`
  (#428): an HTML block (`<details>`, `<div>`, `<section>`, ...) that holds
  Markdown without a `markdown` attribute exits 1, naming the file and line,
  because GitHub Pages and MkDocs publish its tables and code fences as
  literal text while github.com shows them rendered. Write the tag as
  `<details markdown="1">`. `page --check --site --json` gains `html_blocks[]`
  ([docs/page.md](docs/page.md#hand-written-pages-beside-the-generated-ones)).
- Index: `markovprocess-pilot` re-pinned at `6e94db2aea80` (#429), the commit
  that moves its MarkovProcess dependency to `2486404` (its upstream `main`,
  Lean and Mathlib v4.35.0). Re-gated with lean-pkg 0.26.0 at that commit:
  lower tier `receipt systemd --run` of `verify.sh`, comparator receipt
  (toolchain mechanism, all 3 configurations pass). Entry replaced with `index
  add --from-registry` (headline and its `judged_as`, field tags, consent and
  notes kept; the `built_on` pin is `2486404`; the DOIs add release v0.1.2,
  which Zenodo filed under a new concept DOI), and `index check` re-derives it
  from the bytes at the pin.

### Fixed

- `receipt comparator` (`comparator-receipt`) no longer refuses a tree that
  is dirty only because of the receipts of the commit being receipted
  (#433): untracked `.lean-receipts/<c12>-*` files for HEAD and the
  `.lean-receipts/README.md` that `receipt systemd` writes are exempt from the
  dirty-tree check, so the lower-tier receipt made for the same commit just
  before no longer has to be moved aside and back (both tiers bind HEAD). A
  modified tracked receipt, or a receipt for another commit, still counts.
- `receipt systemd --run` accepts systemd's own value forms (#434):
  `--runtime-max` takes any finite systemd time span, such as `1h 30min`
  (the form systemd prints; it was refused) or `1.5h`, and a bare
  `--cpu-quota 200` is read as `200%` (it reached `systemd-run`, which
  refused it). When `systemd-run` itself fails, the refusal names it and no
  longer adds "the unit wrote no verify log", which read like a verify
  failure.
- `public-safety` no longer turns common workflow words into private
  patterns (#432). A record's or lease's `workspace` is free text, and each of
  its tokens became a blocking pattern: a lease taken with the workspace
  "public-allow commit" made `commit` private, and one package then reported
  172 false hits, because every receipt and log says "commit". Words such as
  `commit`, `push`, `receipt`, `gate`, `lean`, `notes` or `refresh` (git, Lean
  and lean-pkg vocabulary, and everyday English) are no longer derived; an
  identifier in the same text, such as a machine name, still is.

### Documentation

- Fourteen links on the documentation site returned 404 (#427): a relative
  `.md` link whose text wrapped onto the next line was published unconverted,
  because jekyll-relative-links matches link text on one line. The text of
  each such link is now on one line, and the proposal 0003 prototype link
  opens the directory on GitHub, since Pages serves no listing for it.
- Proposal 0011, non-vacuity witnesses on coverage rows, accepted 2026-11-07
  (#430): proposal 0003's `witness` on any claim with a hypothesis, a row
  `witness` key, and a page line saying the result's hypotheses can be met
  ([docs/proposals](docs/proposals/README.md)).
- The ten wrapped links left in the released upgrade pages 0.17.0, 0.18.1,
  0.19.0 and 0.20.0 now convert on the site too (#431): only their line
  breaks moved. A released record keeps its words; a test compares each
  released page with its tag, and another refuses relative `.md` link text
  that crosses a line (RELEASING.md, "Released records").

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.24041994](https://doi.org/10.5281/zenodo.24041994)

## [0.26.0] - 2026-11-06

### Added

- `update NAME --path NEW` keeps verified evidence it can check (#426): a
  gate or comparator receipt that is not bound to the new HEAD is kept, by
  hash, when the new checkout holds the receipt's commit in its history (an
  ancestor of HEAD), that commit is the one the gate event recorded, and the
  receipt file at the new path is byte-identical to the copy at the old
  checkout, the one the gate checked (so the old checkout must be on this
  host). The package then stays `verified-private`, JSON and the `relocated`
  event list it in `kept_by_hash`, and `next:` names `lean-pkg gate NAME
  --check --regate --receipt R` for the new HEAD. This makes a scratch clone
  usable for rehearsing a re-gate against a scratch registry copy, without
  editing the registry file by hand. Anything that cannot be checked is
  cleared as before; the claims cache still follows HEAD alone.
- `coverage.yaml` paper rows may say how their Lean conclusion relates to
  the paper's (proposal 0010, #419): `conclusion: full | weaker |
  special-case` (absent means `full`) and `conclusion_scope`, one line saying
  what the Lean proves (required for `weaker` and `special-case`, refused
  otherwise; both refused on an `outside` row and on a library row). The
  class still names only the hypotheses. `lean-pkg page` never calls a
  verified weaker or special-case result the bare "Verified.": it says
  "Verified: a weaker statement." or "Verified: a special case.", adds a
  "Conclusion." line with the scope (also in `--site` and `--html`), and the
  header's verified line counts them; `coverage check --json` gains
  `conclusions` and `page --json` `verified_conclusions`. The schema string
  stays `coverage/1`: nothing changes for files without the keys, and a file
  that uses them needs this release or later (an older lean-pkg refuses
  them). See docs/page.md, "A weaker conclusion or a special case".
- `status NAME` names the gated commit on a host without the checkout (#423):
  `scope.gate` gains `recorded_commit`, the commit of the latest
  `gate-passed` or `regated` event for the current `gate.receipt` (matched by
  receipt, not by position), and `commit_source` (`checkout`, `recorded` or
  null). When the receipt cannot be read from a checkout, the text line is
  `gated source commit: <c12> (recorded by the gate; ... not checked
  against one)` instead of `unreadable`. `commit` and `readable` keep their
  meaning: read from the receipt in the checkout. Asked for by a field
  report from a host that judges packages it has no checkout of.

### Changed

- `gate --help` says what `--check --regate` does (#424), the combination
  `next` recommends: `--regate`'s entry adds that with `--check` it also runs
  the checks `--regate` adds (status verified-private or public; the
  receipt's commit descends from the gated commit, or `--reason`), shown as
  a `regate:` line, and writes nothing. Help text only.
- `comparator host-check` no longer reads like a failure on a judge-only
  host (#425): when the `toolchain` mechanism (what Palomar runs) is usable,
  a check only the `legacy` mechanism needs that is not `ok` prints as
  `n/a ITEM: DETAIL (only the legacy mechanism needs it; toolchain is ok)`
  (a missing `cargo`, a low Landlock ABI), and a failing legacy mechanism as
  `mechanism legacy: n/a (not Palomar-predictive; not needed here: toolchain
  is ok): ...`. With toolchain failing, nothing changes. Text only: in
  `--json` every check keeps its `level` and gains `required_by`, the
  mechanisms that need it (`[]` for an advisory check such as `lake-path`).
  The verdict and exit code are unchanged.

- The install docs use PyPI (#421): lean-pkg is on PyPI from 0.25.0, so
  README.md, the quickstart, getting-started, the documentation index, the
  comparator and pi-lambda walkthroughs, the trust model and the agent
  contract's header (`lean-pkg llms`, llms.txt) say `pipx install lean-pkg`
  instead of `pipx install git+https://github.com/lean-pkg/lean-pkg.git`.
  getting-started keeps the Git URL for running unreleased code. Lines that
  pin an older version (receipts.md's job install, page.md's CI example) and
  the upgrade notice of `registry recommend` are unchanged.
- The upgrade notice of `registry recommend` (and doctor's `recommended`
  line) installs from PyPI (#422): for a recommended release of 0.25.0 or
  later the route is `pipx install --force 'lean-pkg==X.Y.Z'`, not
  `pipx install --force 'git+https://github.com/lean-pkg/lean-pkg.git@vX.Y.Z'`.
  A recommendation before 0.25.0, which is not on PyPI, keeps the git-tag
  route, and an editable install keeps `git -C <checkout> pull --ff-only`.

### Fixed

- `comparator config --from-claims --challenge-from-type` / `--emit-script`
  found no type for a claim whose `decl` is written relative to its
  namespace (`decl: baz` inside `namespace Demo`), which `claims sync`
  accepts: Lean was asked for `baz` and answered "unknown constant" (a
  package reported 0 of 46 filled). The scaffold now resolves such a decl,
  from the claim's file at HEAD, to the one declaration whose qualified name
  ends in it, asks Lean for that name, closes the Solution with
  `exact @_root_.<full name>`, and records it as `name` beside `decl` (#418).
  Crediting is unchanged: a claim counts as covered only with its fully
  qualified `decl`.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.24025862](https://doi.org/10.5281/zenodo.24025862)

## [0.25.0] - 2026-11-02

### Added

- `lean-pkg seal-bundle` renders a seal job's bundle from receipts (#414):
  the package's job template filled with the commit and its tree, the dependency revisions from `lake-manifest.json`, the module lists
  (each umbrella's imports, which must equal its `.lean` files), the counts
  read from each receipt's sealed verify log and the inline hashes, plus a
  reproducible `source.tgz` and `INPUT-SHA256SUMS`. A second package's receipt
  must have verified the bundled tree (only its `.lean-receipts/` may differ).
  `--check DIR` re-derives an existing bundle and lists every difference.
  Spec `seal-bundle/1`; writes only `--out`, never a receipt or the registry.

### Changed

- `doctor` on a new machine exits 0 (#416): with no registry configured
  (no `--registry`, no `$LEAN_PKG_REGISTRY`, no `~/.lean-pkg/registry`) and
  no `./lean-packages.yaml`, the registry line is `n/a registry: none yet`
  with the `lean-pkg registry init` command, not a `warn` and exit 1. A
  registry that was named and is missing or unreadable still fails. The
  refusal for a missing registry names `lean-pkg registry init` (it said
  the old spelling `lean-pkg init`).
- Docs for newcomers (#416), from a walk through the quickstart in a new
  Linux account: the install step gives elan's command and the Git identity
  `lean-pkg new` needs, `cd ~/src` became `mkdir -p ~/src && cd ~/src`, and
  the page records the time measured (about 4 minutes). Site
  acknowledgments are general: `page.md`'s section is "Site
  acknowledgments", with the built-in `easley` profile as its example.
  Wording that assumed one research group's setup is gone, and
  `scripts/private-boundary-check.sh` refuses its tooling names in the tree
  (a tree-only list; the release records keep their wording).
- Packaging is ready for PyPI (#415): the long description is the new
  `PYPI.md`, a short page whose links are all absolute (README.md's relative
  links and images would break on PyPI); `project.urls`, keywords and
  classifiers for Python 3.11 to 3.14; and a `Publish to PyPI` workflow, run
  by hand only, that builds the sdist from a release tag and the wheel from
  the unpacked sdist, checks both, and uploads through Trusted Publishing
  (RELEASING.md, checklist step 8). Nothing is published yet.
- `claims check` warns on a summary close to its limit (#412): a claim or manuscript-finding `summary` of 281 to 300
  characters passes with a `warn:` line, so a later small edit does not
  meet the 300-character refusal unannounced. `claims check --file` adds
  `warnings[]` to `--json`; with `NAME`, each package's report and the
  top-level `warnings[]` carry them. The refusal is unchanged.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23901343](https://doi.org/10.5281/zenodo.23901343)

## [0.24.0] - 2026-10-30

### Added

- `palomar check` reports a Challenge or Solution module root a dependency
  shadows (#405; #404): when the top-level root of a comparator
  configuration's `challenge_module` or `solution_module` is also a
  top-level `R.lean` or `R/` of a dependency's source tree, the `error` gap
  `challenge.module_root_shadowed` or `solution.module_root_shadowed`
  (Palomar's own code). Still offline: each dependency `lake-manifest.json`
  pins is read from its `.lake/packages/<name>` checkout only at the pinned
  revision (a path dependency inside the repository from the commit), at its
  root and each literal `srcDir`. A dependency not read is named in
  `not_checked`, and a bare `Challenge`, `Solution` or `Main` root is then
  the `warn` gap `challenge.module_root_generic` or
  `solution.module_root_generic`; when every dependency was read,
  `not_checked` drops the shadowing clause.

- `receipt systemd --run --contracts-preflight` and `receipt slurm
  --contracts-preflight` compare every comparator configuration before
  receipt work (#409; LO-20261030-04). They run the contracts-only
  diagnostic (`comparator check --contracts-only`) before the unit is
  created, or before the job is submitted (a `receipt slurm` mode of its
  own, `[--repo DIR]`, exit 0/1). A configuration that differs, a configured
  module that is not built (the refusal names the `lake build` to run) and a
  diagnostic that cannot run refuse, and nothing is run or written. A match
  prints a check line and is never part of the receipt; `--json` carries
  `contracts_preflight`. docs/receipts.md gains "Receipt order: the
  comparator receipt first" (`comparator-receipt` refuses untracked files,
  which include a lower-tier receipt's sidecars under `.lean-receipts/`) and
  "Contracts preflight".

### Changed

- `comparator check --contracts-only` names a `let` kept on one side (#408;
  LO-20261030-04): when the first differing subterm of a type or value is a
  `let` on one side only (a Challenge keeping a `let` alias that the
  Solution's statement unfolds, or the reverse), the `hint` says that the two
  are definitionally equal but `lake comparator` compares the stored terms,
  and how to write them alike. Display only: the verdict, counts and exit
  code are unchanged. docs/comparator.md gains "A `let` kept on one side" and
  "Before receipt work" (build the configured modules and run the
  contracts-only diagnostic before launching `receipt systemd` or `receipt
  slurm`); docs/how-to.md and the two receipt command pages point to it.

- `page --write` no longer writes `lean-pkg-binding.yaml` (#410;
  LO-20261030-05). On a gated package whose docs-only opt-in is only in the
  registry record, it used to write the file into the working tree. The
  file is a build input: added after the gated commit it unbinds the current
  receipts, so it never belongs in the documentation commit, and a renderer
  client could miss the side effect. `page --write` now prints the move as
  deferred advice (run `lean-pkg update NAME --write-binding-file` and commit
  the file on its own right before the next verify run). `--json` gains
  `outputs[]` (the files of this documentation commit) and `deferred[]` (the
  migration), and `binding_file` keeps its keys with `state: deferred`.
  `page --write --write-binding-file` writes the file as before. The
  registry-route step and its `WARN: deprecated` line are unchanged.

### Fixed

- `doctor --upgrade-from` no longer reads a wrapped help-text line as an
  option of the command (#411). It read each command's options from the help
  goldens and counted any indented line that began with a `--flag`, so a
  continuation line starting with a `--flag` mention became an option. The
  0.23.0 to 0.24.0 delta listed a nonexistent
  `receipt slurm --contracts-only`, and six older phantoms
  (`new --license-spdx`, `--format` on `receipt comparator` and
  `receipt slurm`, `repo --fresh-repo`, `lean-pkg --yes`,
  `verify --regate`) had cancelled out. Only argparse's option lines, at
  exactly two spaces, are read now. A test checks every option it reads
  against the CLI parser.

- A `lake-manifest.json` package name that Lake writes escaped
  (`«dep-with-hyphens»`, Lean's `ToJson Name`) is read as the directory Lake
  checks it out under (`.lake/packages/dep-with-hyphens`, Lake's
  `name.toString (escape := false)`) (#407; #406). `comparator check
  --contracts-only` and the duplicate-constant probe, `palomar check`'s
  dependency scan, `receipt slurm`'s dependency closure and `exercise
  --project` looked for `.lake/packages/«dep-with-hyphens»` and called the
  dependency not checked out. Two entries that decode to the same package,
  and a name Lake would not write or one that decodes to a path, are refused.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23866040](https://doi.org/10.5281/zenodo.23866040)

## [0.23.0] - 2026-10-29

### Added

- `report --expected TEXT`, `--workaround TEXT` and `--blocking yes|no`, for
  reports an intake channel can triage (#389): `--expected` fills What you
  expected, `--workaround` adds a Workaround section after it and
  `--blocking` a `**Blocking**: yes` (or `no`) line before Version; each
  renders only when given, and the two texts are redacted like `--body`. The
  first line of every report body (dry run, filed, `--json`) is the marker
  `<!-- lean-pkg-report/1 -->`, and `--json` gains `schema:
  "lean-pkg-report/1"`.

- `registry recommend X.Y.Z` and an offline notice when the running
  lean-pkg is older than the release a shared registry recommends
  (#395; #388). The registry gains the optional top-level key `lean_pkg:
  {recommended: X.Y.Z}` (additive: the schema stays version 3, and an
  older lean-pkg ignores the key and keeps it), written only by `registry
  recommend` (committed mode as other registry writes; log-only event
  `registry-recommended`). On an older lean-pkg, every writing command
  (registry writes, and `receipt slurm`, `systemd`, `ci` and `comparator`
  outside their read-only forms) ends with one stderr line `lean-pkg:
  notice: this is lean-pkg A.B.C; the registry recommends X.Y.Z (upgrade:
  ...)`, never a refusal and without network access; a registry write's
  `--json` gains `lean_pkg_skew {running, recommended}` (absent when not
  older). `doctor` prints a `recommended` line (warn when older or
  malformed), and `registry validate` checks the key's shape. Versions
  compare on `X.Y.Z`, so a development build `0.23.0.dev1` counts as
  0.23.0.

### Changed

- `palomar prepare` writes a staged handoff checklist as the bundle's
  `README.txt` (#403; #402), so a prepared bundle no longer reads as ready
  to submit: 1 static readiness (what lean-pkg checked at the commit, and
  that it is not Palomar's full preflight), 2 the full mechanical preflight
  (PalomarSubmission's reusable workflow `.github/workflows/submission.yml`
  with `mode: full` and `execution_profile: palomar-standard-v1`, `uses:`
  and `pipeline_commit` pinned to the same full commit the live contract
  names; a local `lake build`, a repository CI job or a standalone
  comparator run is not equivalent; continue only on `status: pass`), 3 the
  approval fields to show the user before intake (`repository`, `commit`,
  `comparator_config_path` pre-filled, the headline configuration when one
  is declared; `authorization_relationship` for the user to state), 4
  intake, proof and cleanup per Palomar's live agent contract
  (https://submit.palomar-registry.org/llms.txt, linked, not copied), 5
  editorial review, 6 registration only on the user's decision, 7 the
  `record ... palomar-submitted` command as before. lean-pkg still makes no
  network request and automates none of them. Additive JSON: `handoff`
  {stages[], approval_fields, agent_contract, full_preflight}, in the dry
  run too. The bundle, its MANIFEST and the refusals are otherwise
  unchanged.

- `gate --check` prints its Palomar advisory (`WARN: palomar: not
  submittable ...`) only for a package that aims at Palomar (#391; #387):
  `upstream_target: palomar` or a recorded Palomar entry, and a status other
  than scratch, archived or upstreamed, the predicate `registry audit`
  already used. For any other package, such as a verified-private one with
  no Palomar plans, whose gaps (licence, public repository) cannot apply
  before publication, it stays quiet. Additive JSON: `palomar_check` gains
  `skipped`, null for a package aiming at Palomar and `"not aiming at
  Palomar"` for any other, whose readiness fields are still filled.
  `publish --dry-run`, `palomar check` and the verdict are unchanged.

- `gate --check` can become the writing gate without retyping it
  (#390; #386). `gate NAME --check --agent A` runs the check, with one
  stderr note that `--check` takes no lease and `--agent A` is for the
  writing gate; it was a usage error (exit 2). `--check
  --refresh-formalization` stays refused (it writes). A passing check, on
  a status the writing gate takes, ends with `next: lean-pkg gate NAME
  --receipt R ... --agent A`: the evidence flags it was given
  (`--comparator`, `--regate`, `--reason`, `--refuse-private`,
  `--refuse-dirty`), shell-quoted, and `--agent A`, else the placeholder
  `AGENT`. `--json` gains `next_command` (that string, or `null` when the
  check fails or the status needs another step first). After `--check
  --repo DIR` away from the registered `local_path`, a line adds that the
  writing gate binds the registered checkout: run it there, or move the
  record with `update NAME --path DIR --reason TEXT`, which the writing
  gate's own `--repo` refusal now also says.

- `palomar port-modules` names what it did not read, scopes `--write` to
  the package, and `verify` suggests it (#394; #392). The plan still reads
  HEAD only; untracked `.lean` files of the package (its exclusions apply)
  are now listed: `N untracked .lean file(s) under DIR/ not read
  (port-modules reads HEAD): commit them first`, and the verdict says
  `nothing to port at HEAD (N untracked .lean file(s) not read)` instead of
  a bare `nothing to port`. `--write` checks `git status -- <package dir>`
  (and the files it writes, all inside it): a modified or untracked path
  inside the package still refuses, paths elsewhere in the repository (a
  manuscript beside an embedded package) no longer do; the refusal names
  the scope checked. For a package at the repository root nothing changes.
  Additive JSON: `untracked_lean[]` and `clean_scope` (the package
  directory, `.` at the root). `verify`'s step 0 runs port-modules' import
  scan at HEAD: a module-headed file importing a non-module file of the
  package (which fails to build) is a warning naming the files and `next:
  lean-pkg palomar port-modules NAME --dry-run`, never a refusal; the
  step-0 `--json` output gains `module_imports[]` and `warnings[]`.

- `status`, `gate NAME --check`, `lease list` and the lease warning name the
  registry commit their lease state was read from (#393; #385): on a registry
  git clone the lease line ends `(as of registry <sha7>, committed 6h ago)`,
  `status` now also prints the line for a live lease (`lease: live, expires
  in ...`) and for none, and `--json` gains `registry_state` {root, commit,
  committed_at, age_seconds, branch, upstream, behind, ahead, dirty} (null
  outside a git clone). A clone behind the `origin/<branch>` it last fetched
  prints one stderr warning, `registry clone is N commit(s) behind
  origin/<branch> as last fetched (lease state may be stale)`, with the `git
  pull --ff-only` that fixes it. Local refs only: read-only commands still
  never fetch. Field report: on a second machine `gate --check` warned that a
  lease was EXPIRED and held by another agent while the live lease, pushed
  from the first machine, was the reporter's own.

- `receipt comparator` (`comparator-receipt`) points a statement or constant
  mismatch refusal to the contracts-only diagnostic (#400; #397). When a
  refused configuration's judge log carries Lake's `Challenge and solution
  theorem statement do not match` or `Const does not match between challenge
  and target`, the refusal ends with one stderr line `next: lean-pkg
  comparator check NAME --contracts-only`, printed once per run however many
  configurations or units failed that way, with `--repo DIR` when the run's
  checkout is not the registered one. NAME comes from a best-effort,
  read-only registry lookup (the package whose `local_path` is the checkout,
  else the one whose `repo` is a git remote of it); with no match the line
  keeps the literal `NAME` and names the docs section. `stages.json` gains
  `next_command` (that command, `null` otherwise), as do a kept attempt's
  `attempt.json` and its `--attempts --json` row. Display only: the
  comparison, the checker, every verdict, the exit code and what the run
  writes are unchanged; other failures (an illegal axiom, a missing theorem,
  a build error, a judge that failed before judging, a timeout) get no such
  line. Field report: the headers were byte-identical and the reporter
  isolated module-local `_proof_1` names by hand, which the diagnostic
  reports directly.

### Fixed

- `page` no longer calls a published paper an unposted draft (#399; #396).
  When `coverage.yaml` `manuscript.version` is `unposted` and the registry
  record's `paper.status` is `published` (`update NAME --paper-status
  published`), the page cites the paper as `*Title* (published; the exact
  source the paper numbers refer to is not publicly anchored)` and its note
  reads **Published; source not publicly anchored**: a reader cannot check
  the paper numbers against a posted version, and the note names how to
  anchor one (an arXiv version with `formalization anchor`, or a public
  `{repo, commit, sha256}` source). The README block and the `--site` and
  `--html` files carry the same text, and `page --check` treats it as the
  current rendering. `--json` gains `paper_status` (the record's status, or
  null) and `manuscript_note` (`"published-unanchored"`, else null);
  `manuscript` and `private_manuscript` are unchanged. Every other case
  renders as before, and `unposted` still needs `--allow-private-manuscript`.
  Field report: a companion to a journal paper whose exact source had no
  public anchor was rendered as "Manuscript not yet posted".

- `page`: a result row whose claims that are not verified are open only
  because no comparator configuration names them (ledger reason
  `no-comparator-config`) now reads "**Built, not compared.** Lean accepts
  the proof (the build passed), but its statement has not yet been compared
  by a second checker, which this result requires." instead of "Not yet
  verified ... read the Lean statement below as work in progress", which
  told a reader the proof was unfinished (#401; #398). Display only: ledger
  statuses, the verified counts and the *Ledger* column of `coverage.md` are
  unchanged, and a row with any other open reason, or a blocked, unknown or
  conditional claim, keeps the old wording.

### Documentation

- Proposals 0002, 0003, 0008 and 0009 are implemented in 0.22.0 (#384):
  their status lines, the proposals table and the plan rows say so.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23765770](https://doi.org/10.5281/zenodo.23765770)

## [0.22.0] - 2026-10-28

### Added

- Lower-tier receipt schema marker (#324; the format freeze of the 1.0
  command tree, section 6, item 1): `receipt slurm` and `receipt systemd`
  (alias `receipt local`) write `"schema": "lower-receipt/1"` as the first
  key of every receipt. Additive: a receipt without the key (every receipt
  written before) is version 0 and is judged exactly as before by `gate`,
  `gate --check`, `receipt check`, the claims ledger, `next`, `page`,
  `palomar`, `index check` and `formalization`, forever. A receipt naming a
  newer `lower-receipt/N` is refused with `... this lean-pkg is older than
  the receipt: upgrade lean-pkg` (exit 1), and any other `schema` value is
  refused as malformed ([receipts](docs/receipts.md#lower-tier-receipt-schema),
  [on-disk formats](docs/formats.md)).
- Event-line version key (#324; section 6, item 2): every line lean-pkg
  appends to `lean-package-events.jsonl` carries `v: 1`; a line without
  `v` is version 0 and is read as before. The one reader that interprets
  events (the prior-art note of `lease claim`) skips a line with a newer or
  unreadable `v` and prints a warning naming the upgrade. Every event name
  and its keys are documented in [On-disk formats](docs/formats.md#event-log)
  and in `lean-pkg llms`, from the new `EVENT_KEYS` table in the code; the
  test suite fails when a call in the source can write an event, or any
  test writes an event key, that the table does not list.
  `doctor --upgrade-from` reports `event_line_version` among its named
  constants.
- Offline coverage check (#335; #328): `lean-pkg coverage check --file
  coverage.yaml [--claims claims.yaml] [--comparator comparator.json ...]`,
  without `NAME`, validates `coverage.yaml` before the package is registered
  or the file is committed, as `claims check --file` does for `claims.yaml`.
  It reads no registry record and no receipt, and runs every check that needs
  neither: the `coverage/1` schema and its length limits (the 400-character
  summary among them), the manuscript version, `lean_pkg_version`, the claims
  file's `claims/1` schema, each row's claim ids, a warning for each reusable
  claim no row names, and each comparator theorem the declaration of a claim a
  row names. The checks that need the registry, the checkout at `HEAD` or a
  receipt are listed as skipped. Verdict first and last; exit 0 or 1;
  `--json` adds `offline`, `claims_file`, `comparator[]`, `checks[]` and
  `skipped[]` to the payload of the registered form, which is unchanged
  ([coverage check](docs/commands/coverage-check.md)).
- A compute receipt from a GitHub Actions run, level 1 (#338; stage S1 of
  proposal 0008, #318): a new built-in-only scheduler `github-actions`
  (job id `gha-<run_id>-<run_attempt>`) and built-in site profile of the
  same name, and an additive `ci` block of `lower-receipt/1` naming the run
  ([on-disk formats](docs/formats.md#the-ci-block)). `gate`, `gate --check`,
  `receipt check` and every reader of a recorded receipt refuse a block that
  fails any level-1 rule, each named (provider, `server_url` github.com
  only, `job_id` = `gha-<run_id>-<run_attempt>`, `head_sha` = `commit`,
  `push` or `workflow_dispatch` only, a GitHub-hosted runner, naming
  `receipt local` for a self-hosted one, `verify_log_sha256` =
  `report_sha256`, `workflow_ref` of the same repository, the workflow
  file rehashed when its commit is in the clone, else a shown skip); unknown
  keys inside it are ignored. Such a receipt backs `coverage.yaml`
  `compute: [{cluster: github-actions, jobs: [gha-R-A]}]`; a `gha-` receipt
  without the block still gates and backs nothing, and the refusal names
  it (the near-miss hints are now per scheduler). Level 1 is offline
  consistency, as forgeable as `slurm-<J>`: the page never carries the
  GitHub Actions sentence at level 1, and a README that does fails
  `page --check` and the `publish --dry-run` page line. `page --json`
  gains `level`, `levels`, `sentence` per site under `sites`; the legacy
  top-level key stays `easley` only, in its old shape. A package profile
  naming the `github-actions` scheduler, and an acknowledgement with the
  `{runs}` token outside a built-in level-2 profile, are refused
  ([compute sites](docs/sites.md#github-actions)).
- `lean-pkg receipt ci` (#348; stage S2 of proposal 0008, #318): a
  lower-tier receipt written inside a GitHub Actions job, `job_id`
  `gha-<run_id>-<run_attempt>`, with the `ci` block built from the
  runner's variables (`job_workflow` from the OIDC token's
  `job_workflow_ref` claim when the job has `id-token: write`, else null;
  the token is never written). It refuses, writing nothing, outside GitHub
  Actions, on a self-hosted runner (naming `receipt local`), with a runner
  variable missing, on an event other than `push` and `workflow_dispatch`,
  on a server other than github.com, with `--receipt-commit` other than
  `GITHUB_SHA` (its default; `--commit` is accepted as before), with the
  workflow file missing at `GITHUB_WORKFLOW_SHA`, and on every refusal of
  `receipt slurm`. Built-in redactions: the checkout, `GITHUB_WORKSPACE`,
  `RUNNER_TEMP`, `RUNNER_TOOL_CACHE`, `$HOME` and `/home/runner`. It prints
  one `::notice title=lean-pkg-receipt::receipt_sha256=... report_sha256=...`
  line binding the written bytes and appends to the step summary.
  `receipt ci --collect RUN [--attempt N]` downloads the run's receipt
  artifact with `gh`, checks it as `gate --check` does and copies it into
  `.lean-receipts/`, never committing or pushing; `receipt ci --template`
  prints the caller workflow. lean-pkg ships the reusable workflow
  `.github/workflows/verify.yml` (`on: workflow_call` only;
  `contents: read`, `id-token: write`; every action pinned to a commit) that a
  package calls pinned to a 40-hex lean-pkg commit
  ([writing the receipt in CI](docs/sites.md#writing-the-receipt-in-ci),
  [receipt ci](docs/commands/receipt-ci.md)).
- `--corroborate`: a GitHub Actions receipt corroborated against the
  public run API, level 2 (#355; stage S3 of proposal 0008, #318).
  `receipt check --corroborate [--github OWNER/REPO]`, `page --corroborate`
  and `publish --dry-run --corroborate` ask `api.github.com` (https only, a
  timeout, a redirect elsewhere refused) about the attempt each receipt
  names: completed with success on the receipt's commit, of the workflow
  file and event the `ci` block names, in the package's repository by
  numeric id (a fork's run does not back); exactly one `lean-pkg-receipt`
  annotation in its jobs whose hashes are the committed receipt and log
  bytes, written by a successful job in the GitHub-hosted runner group; and
  the workflow file at `ci.workflow_sha`, hashing to
  `ci.workflow_file_sha256`, calls lean-pkg's `verify.yml` at a 40-hex
  commit equal to `ci.job_workflow` whose content is in the shipped pin
  list `src/lean_pkg/data/verify-workflow-pins.yaml` (kept by `make docs`).
  A 404, 403 or 429 (naming `GH_TOKEN`), a network error and a redirect off
  `api.github.com` fail closed, named; the level is never stored. `receipt
  check` gains one row per check and `--json` `ci {level, rows}`, `github`
  and `network: true`; the page renders the GitHub Actions sentence only
  when every listed job reaches level 2, `{runs}` filled with the runs'
  links (`page --json` `sites.github-actions` gains `corroboration` and
  `runs`). `GH_TOKEN` or `GITHUB_TOKEN` only raises the rate limit and is
  never printed or written. Without the flag nothing changes: no network,
  no sentence, and a README carrying it fails `page --check` with a
  `--corroborate` hint
  ([corroborating the run](docs/receipts.md#corroborating-the-run-level-2---corroborate)).
- Level 3, an attested GitHub Actions receipt (#363; stage S4 of
  proposal 0008, #318): `verify.yml` runs `receipt ci --attest`, which
  records `ci.attestation` (`<c12>-gha-<run>-<attempt>.sigstore.json`),
  then signs the receipt and its redacted log with
  `actions/attest-build-provenance` (pinned to a 40-hex commit; the job and
  the `receipt ci --template` caller gain `attestations: write`), copies
  the Sigstore bundle beside them and uploads it with them; `--collect`
  copies it, refusing a bundle the artifact lacks or whose subjects are not
  exactly the receipt and its log. `receipt check --attested
  [--trusted-root FILE]` and `page --attested` verify the committed bundle
  with `gh attestation verify --repo ci.repository --signer-workflow
  lean-pkg/lean-pkg/.github/workflows/verify.yml --deny-self-hosted-runners`
  (an optional outside tool, as `sacct` is; offline with
  `--custom-trusted-root`), and the certificate's repository and id,
  commit, run and attempt, signer and runner against the `ci` block. A
  bundle not committed, a subject mismatch, a missing `gh`, a verifier
  exiting non-zero and a certificate naming another identity each fail
  closed, named. `receipt check` gains `ci level 3 CHECK` rows and `--json`
  `attested` and `trusted_root`; `page --json` `sites.<name>.level` and
  `levels` reach 3, and the GitHub Actions sentence renders at level 3,
  which survives the run's records expiring. Without `--attested` gh never
  runs, and a receipt naming a bundle gets a `ci attestation` skip row; the
  receipt listings skip `*.sigstore.json`
  ([attesting the run](docs/receipts.md#attesting-the-run-level-3---attested)).
- `publish NAME --dry-run --attested [--trusted-root FILE]` (#364; a
  follow-up to stage S4 of proposal 0008, #318): the read-only checklist's
  page line rendered as `page --check --attested` renders it (level 3), so
  a README carrying the GitHub Actions sentence passes it after the run has
  expired from the GitHub API, when `--corroborate` can no longer succeed:
  after expiry, check with `--attested` instead of `--corroborate` (under
  both flags level 3 needs both answers). Not with `--yes`; `--trusted-root`
  needs `--attested` and an existing file (exit 2). With `--attested` the
  `--json` `page` gains `sites` {name: {level, levels}} and `warnings[]`
  (also on stderr)
  ([attesting the run](docs/receipts.md#attesting-the-run-level-3---attested)).
- The comparator tier in CI (#358; stage S5 of proposal 0008, #318):
  `lean-pkg receipt comparator` (the `comparator-receipt` program)
  recognizes a GitHub-hosted runner (`GITHUB_ACTIONS=true` and
  `RUNNER_ENVIRONMENT=github-hosted`) as a host-policy context, checked
  before the others, and records `host_policy` `GitHub Actions run R attempt
  A`, `job_id` `gha-R-A` and the additive `ci` block of `receipt ci`, less
  `verify_log_sha256` (a comparator receipt's logs are bound by
  `configs[].log_sha256`). On a hosted runner it refuses, writing nothing,
  with a runner variable missing or malformed, on an event other than `push`
  and `workflow_dispatch`, on a server other than github.com, with the
  workflow file missing at `GITHUB_WORKFLOW_SHA`, or when `GITHUB_SHA` is
  not the checkout's `HEAD`. `GITHUB_ACTIONS` without `RUNNER_ENVIRONMENT`,
  or a self-hosted runner, is not recognized: the other rules apply, as
  before. `gate`, `gate --check` and `receipt check` refuse a comparator
  `ci` block that fails level 1 (the lower-tier rules, `host_policy` equal
  to the run, no `verify_log_sha256`), and `receipt check` shows a
  `comparator R: ci` row; a comparator receipt backs `compute:
  [{cluster: github-actions, jobs: [gha-R-A]}]` only with a block that
  passes, the CI counterpart of the sacct seal a Slurm claim needs
  (`slurm_job_of` is unchanged). `verify.yml` gains the input `comparator`
  (default false) and the job `comparator`, which lifts Ubuntu's AppArmor
  restriction on unprivileged user namespaces for `bwrap`, fails unless
  `lean-pkg comparator host-check --routes` says `route judge: yes`, and
  uploads `lean-pkg-comparator-receipt-<run>-<attempt>`
  ([on a GitHub-hosted runner](docs/comparator.md#on-a-github-hosted-runner)).
- `repo export --author 'NAME <EMAIL>'` and `--allow-author-email`
  (#344; #339): `--author` names the author and committer of the export
  commit; `--allow-author-email` accepts an address that is not a GitHub
  noreply one. `repo export --json` gains `identity` {author, committer,
  source, noreply} and `public_allow` gains `unused` and `present`
  (additive). `publish --dry-run` gains the checklist line `commit
  identities going public: ...`, listing the distinct author and committer
  addresses of every ref the flip publishes (`✓` when each is a GitHub
  noreply address, else a `WARN` naming the others; never a failure)
  ([repo export](docs/commands/repo-export.md)).
- Conditional claims, stage H1 (#350; #320, proposal 0003): the
  lower-tier verify scripts (`receipt slurm --template` and the `verify.sh`
  of `lean-pkg new`) append a `hyp-probe/1` section to the verify log after
  the claim-axioms lines, before the seal. A core-Lean program,
  `HypProbe.lean`, prints facts only: the `Prop` hypotheses of every claim
  `decl` (head, kind, module, explicitness) and, only when `claims.yaml`
  uses `hypotheses`, `discharges` or `witness`, the Challenge facts
  (`hyp-corollary`, `hyp-proof`, `hyp-witness`), compared by `Expr.eqv`
  with equal binder annotations and universe parameters renamed
  positionally, never unfolded. The Challenge is built into a side log,
  `hyp-challenge-build.log`, outside the sealed log, so its `sorry`
  warnings never reach `sorry_count`. `receipt slurm`, `receipt systemd`
  and `--check` refuse a malformed section (no `hyp-done`, counts that do
  not match, a line twice, malformed JSON, a line after `hyp-done`, a
  redaction that alters a line); `hyp-error` and `hyp-skip` are reported,
  never refused. No receipt key (`report_sha256` seals the section), and a
  log without the section is accepted as before; no command reads the
  facts yet. `python3 -m lean_pkg.hypotheses --repo DIR [--json]` prints
  the section for a built checkout
  ([on-disk formats](docs/formats.md#the-hypotheses-section-of-the-verify-log-hyp-probe1),
  [receipts](docs/receipts.md#hypotheses-section-hyp-probe1)).
- Conditional claims, stage H2 (#354; #320, proposal 0003): `claims/1`
  accepts three optional keys, and the schema string stays `claims/1`.
  `hypotheses` (theorem and lemma claims) lists the assumptions the
  declaration takes as explicit binders: distinct fully qualified names,
  never `TODO`; `[]` or absent normalizes exactly as before. `discharges
  {claim, hypotheses, proofs}` (exact keys) says which hypotheses of another
  claim of the file a corollary removes, with one proof claim each: the
  target, after following `superseded_by`, is a theorem or lemma whose
  hypotheses include every discharged name, and this claim's hypotheses
  equal the rest; a `Q/slug` target or proof is refused with `cross-package
  discharge is not implemented (proposal 0003, open question 2)`. `witness`
  names a theorem or lemma claim showing the hypotheses can hold together,
  only on a claim with hypotheses. Every refusal names the claim and the
  key. Fail closed until the ledger evaluates discharge: a claim that sets
  any of the keys gets the new ledger code `hypotheses-unchecked` (class
  open), so it is never `verified` on the ledger, the page or in
  `promote`. `claims list` marks a claim with hypotheses `(conditional)`
  (`--json`: `conditional: true` on that row). A `coverage/1` `inputs`
  entry may be `{hypothesis: Name, text: one line}`; `coverage check`, in
  both forms, refuses a hypothesis named twice in a row or not in the
  `hypotheses` of a claim the row names (the offline check adds the entry
  `input hypotheses` only when a row has such an input). An older lean-pkg
  refuses files that use the keys, so a package that uses them needs this
  release in its CI pin. Packages without the keys: claims, ledger, digest,
  page and JSON unchanged
  ([conditional claims](docs/prior-art.md#conditional-claims),
  [ledger codes](docs/lifecycle.md#claims-ledger),
  [coverage.yaml](docs/page.md#coverageyaml)).
- Conditional claims, stage H3 (#359; #320, proposal 0003): the claims
  ledger judges `hypotheses`, `discharges` and `witness` from the
  `hyp-probe/1` facts of the gate receipt's sealed verify log at the
  gate-bound commit, recomputed on every call and never stored. A claim
  with `hypotheses` gets the new status `conditional` (never `verified`,
  even with every hypothesis discharged); a claim that `depends_on` one
  inherits its outstanding hypotheses (`depends-on-conditional`, to a fixed
  point; an edge Lean shows to be stale is named). New codes:
  `hypothesis-not-in-type` and `hypothesis-inadmissible` (failed: a listed
  hypothesis is not an explicit binder of the declaration, or of its
  Challenge theorem at the promote stage, or is not a `def` or inductive
  `Prop`), `hypothesis-open` (conditional), `discharge-type-mismatch`
  (failed), `discharge-not-compared` (open) and `witness-type-mismatch`
  (failed). A hypothesis is discharged only at the promote stage, with a
  clean comparator tier, through a corollary whose Challenge type is the
  claim's minus exactly the discharged binders and proof claims of exactly
  the hypothesis (a proof quantifying over data is attribution: the
  corollary alone is the evidence), each credited by exactly one non-smoke
  comparator name at that commit. `hypotheses-unchecked` now means the facts
  are missing (no section, a part of the probe that did not run, a skipped
  search, ambiguous credit), no longer that nothing evaluates the keys.
  Rows gain `hypotheses`, `discharges` and `witness`, and the ledger
  `counts.conditional`, `conditional_required` and `outstanding_hypotheses`,
  only when a claim uses the keys; `next` names an outstanding hypothesis as
  a possible next step. A claims file without the keys gives the same
  ledger, byte for byte, and the same `ledger_digest`
  (`tests/golden/ledger-no-keys.json`). The page, `status`, `receipt check`
  and the index show conditional results as stage H4 (below) describes; a
  `ready` ledger with conditional required claims says so on the page
  ("every required claim is verified or conditional (proved under its
  stated hypotheses) ...; N of M required
  claim(s) verified, K conditional (outstanding hypotheses: ...)", then "A
  conditional result says nothing when an outstanding assumption is
  false."), never "every required claim is closed"
  ([conditional claims](docs/lifecycle.md#conditional-claims)).
- Conditional claims, stage H4 (#366; #320, proposal 0003): the outputs
  say what the claims ledger judged, and the word *verified* never stands
  alone on a row, headline or claim with an outstanding hypothesis. `page`:
  a row whose claims are verified or conditional gets the capsule
  **Conditional.** and "Verified under assumptions `Hyp.A`, `Hyp.B`.
  Discharged: `Hyp.A` (proved by `demo/proof-a`; corollary
  `demo/main-of-b`, compared at `<commit>`). Outstanding: `Hyp.B` (the
  coverage input's text).", or "Verified (all assumptions discharged:
  ...)", each hypothesis linked to its declaration at the gate-bound commit
  when the module the sealed log names is a file of the package; a name that
  is not a plain token is counted, never dropped. The fixed paragraph adds
  "A conditional result says nothing when an outstanding assumption is
  false.", the counts line the conditional count (never in the verified
  one), the coverage gloss what *conditional* means, and `page --json`
  `conditional_rows` ([conditional results](docs/page.md#conditional-results)).
  `status`: `claims: 3 (1 verified, 2 conditional; outstanding hypotheses:
  Hyp.B) (claims ledger, promote stage: ready)` and `--json`
  `scope.claims.ledger`. `receipt check`: a `hypotheses` check recomputing
  the discharge states from the sealed log
  (`PASS hypotheses: 2 conditional claim(s); discharged Hyp.A
  (demo/main-of-b); outstanding Hyp.B`), failing on a failed-class code, an
  unreadable log or a missing section; `--json` `hypotheses`
  ([the hypotheses check](docs/receipts.md#the-hypotheses-check-of-receipt-check)).
  The index: claims of `index-entry/2` gain the optional derived keys
  `status: conditional` and `open_hypotheses`, written by `index add` and
  recomputed by `index check --clone`; the render reads "comparator,
  conditional on 1 assumption"; trust tiers are unchanged
  ([conditional claims](docs/index-catalog.md#conditional-claims)). Every
  output of a package whose claims use none of the keys is byte for byte as
  before (`tests/test_outputs_golden.py`, a golden written by the pre-H4
  code).
- Conditional claims, stage H5 (#368; #320, proposal 0003, open
  question 7): `coverage check NAME` warns, and never refuses, for each
  assumption a theorem mapped by a `same-assumptions` or `inputs-supplied`
  row takes that is not listed: a binder of the claim's declaration headed
  by a `Prop` `def` of the package, per the `hyp-decl` lines of the gate
  receipt's sealed verify log (hash-checked), that neither the claim's
  `hypotheses` nor a `{hypothesis, text}` input of the row names; `--json`
  lists it in `warnings`. `receipt check` appends the first one to its
  `coverage` check, which still passes. No log, no `hyp-probe/1` section, a
  head from Mathlib or another dependency, an inductive `Prop` or a library
  coverage: no warning, and the output is byte for byte as before
  ([unlisted assumptions](docs/page.md#unlisted-assumptions)).
- `search` marks a conditional claim (#368; #320): a registry claim that
  lists `hypotheses`, or an index claim whose derived `status` is
  `conditional`, reads `(theorem, reusable (conditional), trust ...)`, and its
  `--json` hit gains `conditional: true`; other hits are unchanged.
- The statements module of conditional claims is declared (#371; #369,
  #320, proposal 0003): `claims.yaml` takes an optional top-level key
  `statements_module: Demo.Statements` (`claims/1`, additive), the one
  module of `Prop` definitions a Challenge may import so that a hypothesis
  is named in the Challenge type. The schema refuses a list, a path, a
  module of Mathlib or Lean core and a malformed name; `claims sync`,
  `claims check NAME` and the claims check of `gate`, `gate --check` and
  `receipt check` refuse, at the commit they read, a module whose file is
  not committed there or whose text (lean-pkg's scanner, not Lean's
  elaborator) holds anything but `def`, `abbrev`, `inductive` or
  `structure` declarations typed `Prop` (or `... → Prop`), or imports
  beyond Mathlib's vocabulary: a theorem, lemma, axiom, opaque, instance,
  example, `sorry` or other command is refused, each naming its line.
  `claims sync` prints the module and its `--json` gains
  `statements_module`; the page adds an **Assumptions module.** paragraph
  linking the module and links a hypothesis into it when the sealed log
  names no module; `comparator config --challenge-from-type` treats the
  module's constants as Mathlib vocabulary. A package without the key is
  byte for byte as before
  ([A statements module for conditional claims](docs/comparator.md#a-statements-module-for-conditional-claims)).
- `palomar check` warns about a Challenge's imports (#371; #369): each
  module a Challenge imports beyond Mathlib's vocabulary is a `warn` gap,
  never an error: `challenge.statements_module` for the declared statements
  module ("trusted by declaration, read it", with lean-pkg's refusal when
  the module fails its check) and `challenge.import` for any other module.
  A Challenge that imports Mathlib only gets neither; whether Palomar
  accepts a Challenge that imports a statements module is not confirmed.

- The committed docs-only opt-in, `lean-pkg-binding.yaml` (#349; #319,
  proposal 0002, stage G1): a package opts in to the docs-only descendant
  rule with a file committed in its own directory (`schema:
  lean-pkg-binding/1`, `docs_descendants: true`, optional `build_inputs`).
  Every command that binds a receipt to its commit X through the one binding
  function (`gate`, `gate --regate`, `gate --check`, `comparator`, `publish`,
  `audit`, `next`, `palomar prepare`, `update --path`, the claims ledger)
  reads it at X and nowhere else: never the working tree, HEAD or a commit
  between. The file is strict and fails closed (an unknown or repeated key,
  an anchor, alias or explicit tag, a `docs_descendants` that is not the
  literal `true`/`false`, a symlink, gitlink or directory at the path, more
  than 64 KiB: it does not opt in, and the output names the file and the
  key); a copy under `.lean-receipts/`, at the repository root above a
  subdirectory package or in a nested package is not the package's. `new`
  and `update NAME --write-binding-file` write it (stage G3, below), or write
  it by hand ([docs-only descendants](docs/receipts.md#docs-only-descendants-opt-in),
  [on-disk formats](docs/formats.md)); `receipt check` and a registry-less
  `index check` read it too (stage G2, below).
- Additive `opt_in: {source, commit, path}` (#349; #319) in the
  `gate-passed`, `regated`, `comparator-attached` and `comparator-replaced`
  events and the `--json` of `gate`, `gate --check` and `comparator`
  (attach and `--check`) when the docs-only rule admitted HEAD: `source` is
  `committed` (the file at X, `path` `lean-pkg-binding.yaml`) or `registry`
  (the record, `path` null). An evidence-only admission carries none.
- `receipt check --evidence-only` (#356; #319, proposal 0002, stage G2):
  the referee's strict rule over the author's committed opt-in. Only an
  evidence-only descendant of X binds; the `opt-in` check is `SKIP` with
  `ignored: --evidence-only`, and the validators apply the same rule.
  `--docs-descendants` and `--evidence-only` together are a usage error
  (exit 2) ([Checking a published package's receipts](docs/receipts.md#checking-a-published-packages-receipts-receipt-check)).
- `update NAME --write-binding-file` (#360; #319, proposal 0002, stage
  G3): the migration off the registry route. It writes
  `lean-pkg-binding.yaml` into the package directory from the record's
  `docs_descendants: true` and `build_inputs`; nothing is staged or
  committed and the registry is not written (so it is not a registry write
  for committed mode). It writes nothing (exit 0) when the record does not
  opt in; an identical file is a no-op; a different file, a symlink or a
  directory at the path is refused (exit 1, untouched). `--dry-run` prints
  the file; with a field, `--status` or `--path` it is a usage error
  (exit 2). It prints the advice to commit the file on its own right before
  the next verify run: a commit that adds it after the receipts' commit
  unbinds them until that run. `--json` {event, state, path, written,
  dry_run, docs_descendants, build_inputs, content, advice, problem}
  ([docs-only descendants](docs/receipts.md#writing-the-file)).
- `lean-pkg new` writes `lean-pkg-binding.yaml` (`docs_descendants: true`,
  with a comment saying what it permits) (#360; #319, stage G3), so a
  scaffolded package's README page can follow the verified commit without
  new receipts once the file is committed with the package; `new
  --evidence-only` leaves it out. `--json` gains `binding_file` (the file,
  or null).
- Declaration-level extraction ledger (#367; #329, proposal 0009, stage
  S2): `lean-pkg-extract ledger --repo SRC --commit C --target TDIR
  [--target-commit T] --from-module SRC/Path.lean:New.Module ...
  [--namespace OLD=NEW] [--rename OLD=NEW] [--drop NAME:REASON]
  [--new NAME:REASON] [--allow-differs NAME:REASON] --ledger PATH` (flags,
  or an `@ARGSFILE`) compares a library ported by hand with the private
  modules it came from, declaration by declaration, read from both
  repositories at their commits. The method `text/1` strips comments,
  applies the namespace and rename maps to the source and compares the
  normalized texts by SHA-256: each declaration is IDENTICAL, DROPPED,
  DIFFERS, NEW or MISSING, and each module pair gets a context row
  (`open`, `variable`, `namespace`, ...). MISSING, an undeclared NEW and a
  DIFFERS not allowed fail (exit 1, nothing written); every map entry must
  act on something and every declared drop, new declaration and allowed
  difference needs a one-line reason. Otherwise the ledger is written once:
  the new format `lean-pkg-extract-ledger/1`, refused inside SRC, inside
  the target, over a symlink or an existing file, private, and read by no
  gate, page or index. `lean-pkg-extract recheck --ledger PATH --repo SRC
  --target TDIR [--commit C] [--target-commit T]` reads a ledger strictly
  and recomputes it from its own map: at the recorded commits every field
  must match; at newer ones nothing may fail, and the drift is listed.
  Verdict first and last, `--json`
  ([extraction ledger](docs/extract.md#declaration-level-extraction-ledger),
  [on-disk formats](docs/formats.md)).
- `lean-pkg-extract decls` writes the target modules of a
  declaration-level extraction and records their ledger (#373; #329,
  proposal 0009, stage S3): with the flags of `ledger` (no `--target`,
  `--new` or `--allow-differs`) plus `--output DIR`, each mapped source
  module is read at the commit and written as its target module, the
  namespace and rename maps applied as `ledger` applies them, `--drop`
  declarations left out with their docstrings, imports of mapped modules
  rewritten and every comment but docstrings removed; an import of an
  unextracted module of the source is refused. `--scaffold NAME [--author
  TEXT] [--license SPDX]` also writes the package (`lean-toolchain` copied
  from the source commit, its `lake-manifest.json` with only the root name
  changed, a `lakefile.toml` requiring the direct dependencies, a README
  skeleton and the package files of `lean-pkg new`, now
  `scaffold.package_files()`; `new` writes the same bytes) and runs
  `git init`, nothing committed. The tree is compared with the source
  (text/1, IDENTICAL by construction) before anything is written, then
  staged beside DIR, scanned with public-safety, the ledger written
  (`target.commit: null`) and the tree moved into place with one
  `os.replace`; any refusal or failure leaves nothing behind. DIR must be
  absent or empty, not a symbolic link and (resolved) outside SRC; a
  leftover staging directory is refused. `--dry-run` writes nothing. The
  staged write is the shared helper the file-level `write` (two-tracks gap
  17) will use ([writing the target
  modules](docs/extract.md#writing-the-target-modules-decls)).
- The elaborated-type method `types/1` of the extraction ledger
  (#377; #329, proposal 0009, stage S4): `lean-pkg-extract ledger
  --method types` compares the elaborated types of the declarations both
  sides have, besides their text, in two steps, since lean-pkg never runs
  Lean. `--emit-script DIR` writes two Lean programs (`source.lean`,
  `target.lean`; core Lean, deterministic, naming only the compared
  declarations, no `--ledger` needed); each runs in its own checkout with
  `lake env lean --run` and prints, per declaration, a canonical
  serialization of its elaborated type (constants renamed by the map on the
  source side, generated names included; binder names left out; universe
  parameters by position; an inductive type with its constructors), never a
  pretty-printed one. `--from-output SOURCE.out TARGET.out` reads both
  outputs (`lean-pkg-extract-types/1`) strictly: an output of another
  program (its hash), at another commit, of a dirty or non-git checkout,
  truncated, duplicated, out of order, with a declaration missing or a
  declaration list that does not match, or of a different Lean build than
  the other side is refused. A text DIFFERS whose types are equal is shown
  as `DIFFERS (types equal)` and clears the failure for a statement (a
  theorem, axiom, opaque constant or inductive type; the text difference
  stays in the ledger), not for a definition, whose value is not compared;
  an IDENTICAL text whose types differ fails unless allowed. The ledger
  stays `lean-pkg-extract-ledger/1` with `method: types/1` and the optional
  keys `source_type_sha256`, `target_type_sha256`, `types_cleared` and
  `types`; a `text/1` ledger is unchanged, byte for byte. `recheck` reads
  the method the ledger records: a `types/1` ledger needs `--from-output`
  (and takes `--emit-script`), a `text/1` ledger refuses both
  ([the comparison `types/1`](docs/extract.md#the-comparison-types1),
  [on-disk formats](docs/formats.md)).
- A public summary of an extraction ledger (#380; #329, proposal 0009,
  stage S5): `lean-pkg-extract recheck --public-summary PATH` writes, when
  the recheck passes, the report `lean-pkg-extract-ledger-summary/1`, which
  may be published: the method, the SHA-256 of the ledger file rechecked,
  whether the recheck ran at the ledger's own commits, the target commit
  and target module names, per declaration the target name, target module,
  verdict, `target_sha256` and `source_sha256` (a hash commitment a holder
  of the source can verify), each module's context row, and the totals. It
  leaves out source paths, source module and declaration names (a DROPPED
  row has `target: null`, since the name it would have had is the mapped
  source name), every reason, the warnings and the source commit
  (`--include-source-commit` adds it). Rows are sorted by target-side values
  only; the file is deterministic. PATH must be new, not a symbolic link and
  outside SRC (inside the target is allowed); the summary is staged beside
  PATH and scanned with public-safety (the source repository's patterns
  file applies), and a blocking hit, like a refused or failing recheck,
  writes nothing (exit 1). `--json` adds `public_summary` {written, sha256,
  include_source_commit, public_safety}; without the flag `recheck` is
  unchanged, byte for byte ([a public summary of a
  ledger](docs/extract.md#a-public-summary-of-a-ledger), [on-disk
  formats](docs/formats.md)).

### Changed

- `search` counts a registered package it could not search as making the
  search incomplete (#378; #376): a package with no path, no checkout, no git
  HEAD or a failing `git grep` makes the registry block `incomplete` (counted
  by reason, never named), adds `registry` to `truncated_sources`, sets
  `complete` to false and makes `--require-complete` exit 1, and
  `search --record` names the registry under "Not fully searched" instead
  of "Not found in registry". Breaking for a script that relied on
  `complete` being true for such a search.
- Command-line consistency (#322): `--commit`, `--push` and
  `--no-commit` appear in the help of the commands that can write the
  registry (and of `verify`, which passes them on) only; a read-only command
  (`list`, `next`, `public-safety`, `claims check`, ...) still accepts them,
  as before, with its `ignored: read-only command` note. The split is
  derived from `is_write_invocation`, the predicate behind committed mode.
  The command reference shows `[common flags]` only on those commands (it
  also listed them on `new` and the `receipt` commands, which never
  accepted them). `doctor --upgrade-from` does not list the hidden flags
  as removed (`command_tree.HELP_HIDDEN_FLAGS`).
- The package checkout is `--repo DIR` on every command (#322):
  `lean-pkg receipt comparator` (and the `comparator-receipt` program),
  `python3 -m lean_pkg.claim_axioms` and `python3 -m lean_pkg.dup_constants`
  said `--project`, which stays a permanent alias (RELEASING.md, "Aliases
  and deprecations") with a stderr note in text mode; `lean-pkg help aliases`
  lists the programs' aliases too. The commands lean-pkg prints (`verify`'s
  comparator step, `next`, `repo export`) say `--repo`. `lean-exercise
  --project`, a prebuilt Mathlib project and not the package checkout, is
  unchanged.
- Tests and CI hygiene (#323): the suite no longer writes
  `src/lean_pkg/__pycache__` (the bootstrap test's `lean-pkg` stub now
  inherits `PYTHONPYCACHEPREFIX` and `PYTHONDONTWRITEBYTECODE`), and a
  session-end check fails a run in which bytecode appears under `src/`
  while the run itself writes none there (#310). CI: `timeout-minutes` on
  both jobs, a pip cache keyed on `pyproject.toml`, superseded pull
  request runs cancelled (never a run on main), and Python 3.13 and 3.14
  in the matrix; the `test` extra adds `pytest-timeout` with a 300 s
  suite default, and the tests that run the real Lean toolchain carry
  longer limits sized to their own (#311). The `test` extra adds
  `jsonschema` and `setuptools`, so the five tests that skipped without
  them run (#312). `make public-safety` uses `lean-pkg registry init`;
  the unreachable `tomllib` fallbacks in `build_scope.py` and
  `lake_hygiene.py` are gone (`requires-python >= 3.11`); `make test`
  says on stderr when it runs serially because pytest-xdist is missing
  (#313).
- Python lint (#333, #314): `make lint` runs `ruff check` on `src/`,
  `scripts/` and `tests/` with pyflakes, syntax-error and bugbear rules
  (`F`, `E9`, `B`; pyproject.toml `[tool.ruff.lint]`), and `make check`
  includes it; it prints `lint: SKIPPED` when ruff is not installed, and
  CI installs ruff 0.17.2. The first pass fixed every finding without a
  behavior change: unused imports and variables, placeholder-less
  f-strings, unused loop variables renamed with `_`, `raise ... from` in
  `except` blocks (66; only a traceback's wording changes), explicit
  `strict=False` on `zip()` (13). Kept with a reason: `F811` in `tests/`
  (fixtures imported from a shared module and named as test parameters),
  and four `B023` lambdas called within their loop iteration.
- `lean-pkg verify NAME` runs a preflight as step 0 (#335; #325): the
  `claims/1` check of `claims check --file` on the claims file committed at
  `HEAD` and, when `coverage.yaml` is committed, the offline coverage check
  (#328) against the files and comparator configurations committed there.
  A refusal stops verify with that message before any receipt work: no
  receipt, no unit, nothing written. Files only in the working tree are not
  read. Placeholder text and an unposted manuscript are warnings in the
  preflight (`coverage check` and `page` still refuse them), so the paper
  scaffold of `lean-pkg new` verifies as before. The preflight runs under
  `--dry-run` too, and `--json` `steps[]` begins with `0/3 preflight`
  ([verify](docs/commands/verify.md)).
- The docs-only opt-in and its admission line name their source (#349;
  #319): the text line reads `✓ HEAD <H12> is a docs-only descendant of
  <X12> (N non-build file(s): ...; opted in at <X12> by
  lean-pkg-binding.yaml)`, or `...; opted in by the registry record)` on the
  registry route (it said `; opted in)`), and so does `publish --dry-run`'s
  `gate receipt bound to HEAD` line; a refusal under the opt-in says
  `docs-only rule (<source>)`. Precedence for commands that read a registry:
  a record `docs_descendants: false` vetoes a committed `true`; a record
  `true` still opts in when X has no file; once the file exists at X it
  decides, and a record `true` is then ignored. `build_inputs` is the
  union of the file's globs and the record's. `lean-pkg-binding.yaml` is
  always a build input under the docs-only rule, so adding, editing or
  removing it after X is refused, and a file added after X is named:
  `lean-pkg-binding.yaml was added after <X12>; the opt-in is read at the
  bound commit only`. The hint on a refusal the docs rule would have
  admitted now names the file first. `index check` with a registry applies
  the same precedence at the pin (stricter: a committed `false` or an
  invalid file there vetoes the record's `true`), and its check note says
  which decided (`overridden by lean-pkg-binding.yaml at <pin12>`, or
  `the registry record opts in` only when the pin has no file).
- `receipt check` and a public `index check` apply the committed opt-in
  (#356; #319, proposal 0002, stage G2). `receipt check` reads
  `lean-pkg-binding.yaml` at the bound commit X (never at the published ref
  or in the referee's working tree) and applies it by default: a new
  `opt-in` check before `binding` (`PASS opt-in: lean-pkg-binding.yaml at
  <X12> opts in to docs-only descendants (build_inputs: N glob(s))`, or
  `SKIP` naming a file that says `false`, does not validate, was added after
  X or is ignored), the `binding` line `docs-only descendant of <X12> (...;
  opted in at <X12> by lean-pkg-binding.yaml)`, and the rule line
  `evidence-only or docs-only descendants (docs-only: the author's opt-in,
  lean-pkg-binding.yaml committed at <X12>; --evidence-only to refuse
  them)`. `--docs-descendants` stays the referee's choice for a package
  without the file, printed as before; a committed `false` or invalid file
  overrides it, and the output says so. `--json` `docs_descendants` is now
  true whenever the docs-only rule was applied, and it gains
  `evidence_only` and `opt_in {source, commit, path, build_inputs, file,
  problems}` (`source` `committed`, `referee` or null). Exit codes are
  unchanged, and without the file and without a flag the output is
  byte-for-byte as before. `index add` and `index check` read the file at
  the entry's pin with or without a registry: without one, a committed
  `true` admits a tag on a docs-only descendant and the receipts committed
  in one, and the check note says `lean-pkg-binding.yaml at <pin12> opts
  in`; a file added after the pin, a `false` or an invalid file is named in
  the refusal; with a registry, its record's precedence applies as before,
  and a record's `docs_descendants: false` now vetoes the file there. The
  refusal of a tag the docs-only rule would admit names both routes (the
  file, then the record) and reads `...; not opted in)` where it printed
  the admission line without its last clause
  ([docs-only descendants](docs/receipts.md#docs-only-descendants-opt-in),
  [trust model](docs/trust-model.md#re-verify-a-page-yourself),
  [index catalog](docs/index-catalog.md)).
- Internal: the shared core moved from cli.py to core.py (#345, #317);
  cli.py re-exports every moved name for one release; no change to the
  CLI or its JSON.
- Internal: lean-pkg's modules import the shared core from core.py
  directly (#351, #317); cli.py keeps its re-exports for one release; no
  change to the CLI or its JSON.
- Internal: gate, audit/validate and the argument parser move out of
  cli.py into gate.py, audit.py and cli_parser.py (#353, #317); cli.py
  keeps re-exports for one release; no change to the CLI or its JSON.

- `formalization render NAME --write` refreshes derived keys without
  `--force` (#347; #341). After a re-gate moves the receipts,
  `formalization.yaml`'s derived keys (`status.evidence` and the rest) are
  stale; `--write` used to refuse any differing file without `--force`, so
  the routine refresh needed the flag that otherwise overrides a safety
  check. It now rewrites the file when its
  [kept view](docs/formalization.md#the-kept-view) equals the render's (the
  same canonical view `formalization kept` hashes) and no YAML comment below
  the header would be dropped, and says so: `refreshed derived keys:
  status.evidence, ...; every kept key unchanged` (`--json`
  `refreshed_derived`, additive). When a kept key or such a comment differs
  it refuses as before, now naming them, and `--force` writes the render
  over them (`--json` `kept_overwritten`). `publish NAME`'s stale line and
  `audit`'s `formalization-drift` detail give the complete repair command:
  `lean-pkg formalization render NAME --write` for derived-only staleness
  (or `gate NAME --receipt R --refresh-formalization` after a new
  receipt), `--force` only when a kept key differs. `verify` still does not
  refresh the file (the issue's option (b)).
- `promote` accepts a package whose required claims are `verified` or
  `conditional` (#359; #320, proposal 0003, open question 1): the claims
  ledger is `ready` with conditional required claims, and the checklist
  line, also in `publish --dry-run`, prints them and the outstanding
  hypotheses: `claims ledger ready: N required claim(s) verified or
  conditional (conditional: K; outstanding hypotheses: Hyp.B)`. A trust-model
  change: a published conditional result says nothing when an outstanding
  hypothesis is false. Only packages whose claims use `hypotheses` can
  reach it; for every other package `ready` still means every required
  claim `verified`
  ([conditional claims](docs/lifecycle.md#conditional-claims)).

- `page --write` writes `lean-pkg-binding.yaml` (#360; #319, proposal
  0002, stage G3). For a gated package without the file at its gated
  commit it keeps the receipts bound through the registry route as before
  (when the record says nothing: its own `update NAME
  --accept-docs-descendants` invocation; a record `false` is left alone),
  now with the deprecation `WARN` (`--json` `deprecations[]`), and writes
  the file into the working tree, never staged and never over an existing
  path (`--json` `binding_file` {path, state, written}), with the advice to
  commit README.md without it and the file on its own right before the next
  verify run. With the file at the gated commit it does nothing about the
  opt-in ([the docs-only opt-in](docs/page.md#the-docs-only-opt-in)).

### Deprecated

- The registry route of the docs-only opt-in (#360; #319, proposal 0002,
  stage G3): the record's `docs_descendants: true` with no
  `lean-pkg-binding.yaml` at the receipts' commit, and `update NAME
  --accept-docs-descendants`, which sets it. Replacement: the committed
  file (`lean-pkg update NAME --write-binding-file`, then commit it on its
  own right before the next verify run). It keeps working, with a stderr
  `WARN: deprecated: ...` line and a `deprecations[]` entry in `--json`
  (`{id: registry-docs-descendants, message, replacement,
  earliest_removal: 1.0.0, removal_rule}`) in `gate`, `gate --check` and
  `comparator` when the docs-only rule admitted HEAD through the record, in
  `publish` (read-only checklist, plus a `WARN` item) whenever the opt-in
  exists only in the record, in `update --accept-docs-descendants` and in
  `page --write`. A package with the file at that commit, or with neither,
  prints none of them. Removed no earlier than the latest of 1.0.0, one
  minor release after this one, and two minor releases plus 60 days
  (RELEASING.md). The veto `--no-accept-docs-descendants`
  (`docs_descendants: false`) and `build_inputs` are not deprecated.

### Fixed

- The page's Evidence table names a GitHub Actions receipt's job (#382;
  #381): `gha-<run>-<attempt>` when the receipt's `ci` block passes level 1,
  as it names a Slurm receipt's `slurm-<J>`; it showed a dash.
- `verify.yml`'s comparator job uploads only the checked-out commit's
  comparator receipt and logs (#379; #318), named from `GITHUB_SHA`, not every
  comparator receipt in `.lean-receipts/` (found by the third live run).
- `verify.yml` uploads the receipts from `.lean-receipts/` (#375; #318):
  `actions/upload-artifact` skips hidden directories unless
  `include-hidden-files: true`, so both uploads failed after the receipts,
  the redacted log and the Sigstore bundle were written (found by the second
  live run). A caller pinned before this fix must pin a commit at or after it.
- `verify.yml` installs the lean-pkg commit named by the job's OIDC token
  (#374; #318): it read `github.job_workflow_sha`, which is empty inside a
  called workflow's jobs on GitHub-hosted runners, so both jobs failed at
  the install step (found by the first live run). A new step exports the
  `job_workflow_sha` claim, only when `job_workflow_ref` is lean-pkg's own
  `verify.yml` at that commit; the token is never printed or written. A
  caller pinned before this fix must pin a commit at or after it.
- The Lean declaration scanner follows Lean's scopes one name component at
  a time (#362): after `namespace A.B`, `end B` closes `B` only, so the
  declarations after it are `A.x` (they lost the `A.` prefix; 125 of 8487
  Mathlib files had such an `end`), and `end A.B` closes both. A `theorem`,
  `def` or `namespace` line inside a syntax quotation (`` `(...) ``,
  `` `(command| ...) ``) is no longer read as a declaration, and
  `class abbrev` is read (keyword `class`). The qualified names change in
  `search`'s declaration fallback, in which claim `decl`s count as fully
  qualified (`claims ledger`, `coverage check`, `comparator config`,
  `claims mark`) and in the page's statement lookup. A claim `decl` written
  as the old misread name is no longer credited to a comparator name: write
  Lean's fully qualified name.
- The Lean declaration scanner reads a declaration after a prefix command's
  `in` on the same line (#370): `variable (p) in protected lemma zero_le`
  (Mathlib's `DyckWord`), `open X in theorem t`, and the same after
  `set_option`, `omit`, `include`, `attribute`, `unseal` and `#guard_msgs`,
  with the declaration's modifiers, attributes and docstring. It was missed
  in `search`, the claims commands' qualified names, the page's statement
  lookup and `lean-exercise`, which now refuses a Challenge with
  `open X in def f ...` on one line as it refuses any `def` there.
- `make docs` writes no `__pycache__` into the tree (#352): its python3 steps
  now share a private bytecode cache, as `make test` and `make goldens` do.
- `new` globs the library's root module (#334, #326): `lakefile.toml`
  writes `globs = ["MOD", "MOD.+"]`, as published lean-pkg packages do,
  and the scaffold writes `MOD.lean`, an empty root module for the
  library's imports, so a bare `lake build` still passes. With `MOD.+`
  alone Lake never built `MOD.lean`, and a Solution that imported the
  library through it failed with `object file ... MOD.olean of module MOD
  does not exist`. The getting-started template changes with it.
- `new` pins the newest stable Lean release, not a release candidate
  (#334, #327): without `--stack` (the default of `--kind library`, and of
  `--kind paper` when no stack is current) the pins come from a table
  lean-pkg ships (no network, as before), and the newest release in Lean's
  version order wins, so a stable release beats its own release
  candidates; a release candidate is pinned only when no stable release is
  newer. The pins are now `leanprover/lean4:v4.35.0` and Mathlib `v4.35.0`
  (they were `v4.35.0-rc2`). The output says when the pins are a release
  candidate, and `--json` adds `release_candidate` (additive).
- `report` (#336, #330): a registry with a live lease no longer blocks
  every report. The blocking guard scanned the whole body, the report's
  own fixed prose included, so a registry-derived name that is also an
  ordinary word (a workspace such as `/home/...` yields `home`, which the
  header's "home directory" contains) refused any report ("a blocking
  private pattern remains after redaction (registry workspace)"). The
  guard now scans each redacted section (the user's title, `--command`,
  `--body`, `--from-log`, `--package`, and every section report attaches
  itself), line by line as before, and a refusal names the section, in
  text ("in your text (--body)", "in an attached section (doctor)") and
  in `--json` (additive `sections[]` {section, origin user|attached,
  families}). A private name in the user's own text is still redacted to
  `[…]`, not refused, as before; the guard refuses only what redaction
  left. In the attached sections, every record's and lease's `agent`,
  `workspace` and `contact` value becomes `<agent>`, `<workspace>`,
  `<contact>`. Local paths no longer keep most of their layout
  (`[…]workspace/svn/<checkout>/index`: the home directory became `~`,
  then the `~/Dropbox/` built-in became `[…]`, leaving the rest): the
  paths doctor and the version line name become placeholders whole,
  wherever they are: `<lean-pkg-install>` (lean-pkg's package directory),
  `<lean-pkg-checkout>` (an editable install's checkout), `<python>`,
  `<registry-repo>` (the git work tree holding the registry),
  `<index-dir>`, and `<events-path>` (an event log that is not the
  registry's sibling).
- `repo export` sets the export commit's identity explicitly (#344;
  #339). The one root commit meant for public history took whatever
  identity git found, the global `user.email` included, so a personal
  address could enter public history, and public-safety did not flag it.
  The author and committer are now `--author 'NAME <EMAIL>'`, else
  `user.name` and `user.email` of the source repository's local git config
  (`git config --local`); the global identity is never used. With neither,
  the export refuses ("no identity for the export commit: pass --author
  ...", exit 1, nothing written), and an address that is not a GitHub
  noreply one (`ID+LOGIN@users.noreply.github.com` or
  `LOGIN@users.noreply.github.com`) refuses unless `--allow-author-email`
  is given; the dry run refuses the same way. The export's own
  public-safety scan now checks that identity and the commit message (it
  checked git's ambient identity, and the message only with
  `--from-tree`), so a private pattern in either refuses, with the flag or
  without. Breaking for a script that relied on the global identity: see
  the upgrade record.
- `repo export` carries only the `allow:` lines its own scan used (#344;
  #340). Every `allow:` line of `.lean-pkg-private-patterns` was copied
  into the committed `.lean-pkg-public-allow`, unused ones included, and an
  allow pattern names what it allows (a homepage URL spelling a user id,
  test fixtures), so the public repository gained a file that leaked them
  and allowed nothing. The scan now records which allow lines exempted
  something in the staged tree, the commit message or the identity, and
  only those are carried; an unused line is dropped and counted (`N unused
  allow line(s) dropped`, JSON `public_allow.unused`), never printed, and
  when none was used no `.lean-pkg-public-allow` is written. Only a carried
  line holding a private string refuses the export now; an unused one is
  dropped.

### Documentation

- Plan (#321): docs/design/improvement-plan-2026-10.md lists the next work,
  each row with its evidence and issue (#310 to #320): test and CI hygiene,
  a Python linter, the format freeze (1.0 command tree, section 6), command
  line consistency, the cli.py split, the CI-runner receipt and proposals
  0002 and 0003, both accepted 2026-10-26 as written.
- On-disk formats (#324; section 6, item 3): docs/formats.md lists every
  format lean-pkg reads or writes, its owner (lean-pkg or an outside
  project: formalization.yaml, Palomar), current and accepted versions,
  migration command, and the rule for changes within a version (a new
  optional key keeps the version; a new required key, a removed key or a
  changed meaning bumps it). Linked from docs/index.md, docs/receipts.md
  and the 1.0 command tree.
- Proposal 0008 (#331, draft): a compute receipt from a CI runner, GitHub
  Actions first: the `github-actions` scheduler and `gha-<run>-<attempt>`
  job ids, an additive `ci` block in `lower-receipt/1`, and three
  corroboration levels (offline, `--corroborate` against the GitHub API,
  a Sigstore attestation); for the maintainer's decision (#318).
- Plan rows 10 to 15 (#332): issues #325 to #330 added to
  docs/design/improvement-plan-2026-10.md, with a wave 2b for the small fixes
  (#325 to #328, #330) between the linter and the cli.py split; rows 10 to 14
  are done (#334, #335, #336).
- Proposal 0008 accepted (#337): the CI-runner receipt, GitHub Actions
  first, accepted 2026-10-26 with the recommended answers; implementation
  in stages S1 to S5 (#318).
- Proposal 0009 (#342, draft): declaration-level extraction with a
  rename map and an extraction ledger: `lean-pkg-extract ledger`, `decls`
  and `recheck`, the evidence format `lean-pkg-extract-ledger/1` with the
  comparison methods `text/1` and later `types/1`, kept out of the exported
  tree and read by no gate; for the maintainer's decision (#329).
- Comparator under the module system, and what `page --check` covers
  (#343): docs/comparator.md explains why a proved Reference copy is
  refused when both sides are Lean modules (proof auxiliaries from
  `inferInstanceAs` and from `simp` with an `↔` lemma get module-private
  names), with the two workarounds, reproduced on Lean v4.35.0 fixtures;
  docs/page.md lists what `page --check` compares and what it never reads
  (prose outside the markers, other files), with an assumed-versus-derived
  checklist for hand-written prose.
- Conditional claims, stage H0 (#346; #320): docs/comparator.md states
  the planned statements-module rule (a Challenge of a package with
  conditional claims may import one declared, trusted module of `Prop`
  definitions, linked on the page; `palomar check` warns; Palomar's
  acceptance is not confirmed), and docs/formats.md the planned
  `hyp-probe/1` section of the verify log, with the Challenge built outside
  the sealed log. Both are marked as not implemented in this release
  (proposal 0003).
- Proposal 0009 accepted (#357): declaration-level extraction with a
  rename map and an extraction ledger, accepted 2026-10-26 as written,
  with the recommended answers; implementation in stages S1 to S5 (#329).
- Conditional claims, close-out (#368; #320, proposal 0003): the
  "planned" and "not implemented yet" sentences are replaced by what
  lean-pkg does. docs/comparator.md states the statements-module rule as a
  convention lean-pkg reads but neither declares nor enforces (no key names
  the module; `palomar check` does not read Challenge imports);
  docs/faq.md, docs/motivation.md and docs/prior-art.md describe
  conditional claims, discharge and their outputs; docs/trust-model.md gains
  a row for the hypotheses section of the verify log and the threats it
  covers and leaves (what a hypothesis says; an unlisted assumption);
  docs/formalization.md says conditional claims add no Palomar field.
  Proposal 0003 names its stage pull requests (status `accepted` until the
  release), and plan row 9c is implemented.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23719839](https://doi.org/10.5281/zenodo.23719839)

## [0.21.0] - 2026-10-26

### Added

- Receipt `producer` key (#297): `sources_sha256` covers the sources only (it
  leaves out `__pycache__/` and every `.pyc`), not the bytecode Python
  executes. The key now also records, at the run start, the interpreter's
  own caches: `bytecode_tag` (`sys.implementation.cache_tag`),
  `bytecode_files` and `bytecode_sha256` (`__pycache__/*.<tag>.pyc` and
  `*.<tag>.opt-N.pyc`, hashed like the sources; null without a cache tag),
  and `other_bytecode_files`, a count of every other `.pyc`/`.pyo` in the
  package (another interpreter's caches, a sourceless file: what a whole-tree
  pin of an install trips over). The `- Producer:` README line names the
  bytecode digest. Additive: gate and `receipt check` ignore the key, and
  bytecode is never compared during a run (a writable install gains its own
  caches as modules load).
- `producer` in `receipt slurm` and `receipt comparator` receipts (#300; a
  field report): both now record the lean-pkg that wrote the receipt, as the
  additive key `producer`, with the shape `receipt systemd --run` seals
  (version, install kind, checkout commit and dirtiness, `sources_sha256`,
  Python, bytecode). For `receipt slurm` that is the collector, not the
  lean-pkg inside the job, and it is always recorded; `receipt slurm --json`
  gains `producer`. Gate, `gate --check`, `receipt check` and
  `validate_comparator` ignore the key, and receipts without it keep
  validating ([receipts](docs/receipts.md#which-lean-pkg-wrote-a-receipt-producer-skew)).
- Producer skew in `status NAME` and the new `doctor --package NAME` (#300): for
  the package's gate receipts (lower tier and comparator), the lean-pkg that
  wrote each against the running one. A WARN names the breaking upgrade-record
  entries that touch receipts, gate or claims between an older producer and
  the running lean-pkg, with `lean-pkg doctor --upgrade-from vPRODUCER
  --source DIR`, and always flags a producer newer than the running lean-pkg
  (an older checker ignores evidence it does not know); an older producer with
  no such entry, the same version or no `producer` is info only. Never a
  refusal or an exit 1. `status --json` gains `producer_skew`, `doctor --json`
  gains it with `--package`. The breaking entries ship as
  `src/lean_pkg/data/upgrade-breaking.yaml`, generated from
  `docs/upgrades/*.yaml` by `scripts/upgrade-breaking.py` (also `make docs`
  and `release-version.py --rename`) and checked against the records by the
  suite ([receipts](docs/receipts.md#which-lean-pkg-wrote-a-receipt-producer-skew),
  RELEASING.md "The breaking-entries file").

### Changed

- Tests (#298): the suite no longer depends on the host. Two helpers named
  `setup` (in `tests/test_claims_mark.py` and `tests/test_claims_rebase.py`)
  were taken by pytest 7 and 8 for nose-style module setup and called with the
  module, so 23 tests errored there (`setup() missing 1 required positional
  argument`); they are now `claims_mark_setup` and `rebase_setup`, and the
  suite passes on pytest 7.4, 8.0 and 9.1 alike (`pytest>=7` stays). The
  committed-mode tests (`tests/test_commit.py`) ignore the host's global and
  system git config, and their bare origin sets its own `core.hooksPath`, so a
  global `core.hooksPath` can no longer hide the fake remotes' `pre-receive`
  hooks (7 tests passed pushes that were meant to fail) or run the host's own
  hooks on test pushes.
- scripts/bootstrap-collaborator.sh (#303): registers the package with
  `register --url`, the spelling `--help` gives since 0.11.0, and falls back
  to `--repo`, its old spelling, when the installed lean-pkg is older than
  0.11.0 or its `--version` line cannot be read (the script's
  `pipx upgrade` may fail and leave an older install in place).
- scripts/bootstrap-collaborator.sh (#304): its 11 `A && ok || bad` checks
  are `if A; then ok; else bad; fi`, so ShellCheck (0.11.0) reports nothing
  at any severity. Before, a check whose `ok` line could not be written (a
  closed stdout) would also print `[FAIL]` and count as a failure (SC2015).
- ShellCheck (#305): `scripts/*.sh`, `verify-comparator.sh` and
  `tests/fixtures/lake-stub.sh` report nothing at any severity. Two
  `# shellcheck disable` comments mark findings that are intended:
  SC2016 file-wide in `verify-comparator.sh` (the shared `lake_shadow_check`
  block's single-quoted backticks are literal, and the block must stay
  identical in every copy; recorded as its vendored local change (5)), and
  SC2086 in `lake-stub.sh` (the module list is split on purpose). The
  vendored `comparator-check.sh` is unchanged.
- `make shellcheck` (#306), part of `make check`: ShellCheck at every
  severity on `scripts/*.sh`, `verify-comparator.sh` and
  `tests/fixtures/*.sh`; the vendored `comparator-check.sh` is left as
  upstream wrote it. Skipped, not passed, when ShellCheck is absent, like
  `make reuse`. CI's `private-boundary` job installs a pinned ShellCheck
  (`shellcheck-py==0.11.0.1`) and runs it on every pull request and push to
  main.
- Tests in parallel (#309): the `test` extra adds `pytest-xdist`. `make test`
  runs the suite with `-n auto` when xdist is importable and serially
  otherwise (`make test TEST_JOBS=` forces serial, `TEST_JOBS=4` four
  workers), and CI's test job runs `pytest -n auto`. On a 16-core host the
  suite took 2m33s to 2m37s in three runs, against 13m51s to 14m07s
  serially. Two tests faked a Ctrl-C by replacing the process-wide
  `time.sleep`, so under xdist the worker's own calls hit the fake and a
  `KeyboardInterrupt` took the whole session down; the new
  `patch_rs_sleep` replaces it for `receipt_systemd` only.

### Fixed

- Claim axioms (#299, a field report): a claim whose `#print axioms` output
  names FEWER axioms than the environment walk is no longer refused. Under the
  Lean module system `#print axioms` on a structure type can print `does not
  depend on any axioms` while the walk (`ClaimAxioms.lean`, every body
  visited) gives `Classical.choice, Quot.sound, propext`; `receipt slurm`
  refused the whole receipt. The walk is the verdict, so the narrower print is
  a check line naming both lists. A `#print axioms` output that names an axiom
  the walk did not find is still refused. This is the rule proposal 0005 states
  ("a `#print axioms` result for the same name that names other axioms
  refuses"); the check was stricter than that. `docs/receipts.md`,
  "Per-claim axioms".

- Upgrade records (#296): one entry per pull request, unless the pull
  request made several separate changes and each of its entries says so
  with `split: true`. `doctor --upgrade-from` (`record_problems[]`) and the
  record tests refuse several entries not all marked, a lone entry marked
  `split: true`, and a pull request under both `changes` and
  `no_author_change`. This replaces the narrower rule of #290 (same kind and
  heading with different `breaking`), which let one change entered twice
  pass when both copies agreed on `breaking` or sat under different
  headings. The multi-entry pull requests of 0.11.0, 0.12.0 and 0.20.0 are
  marked.

- `--repo` spelling (#301): `index check` and `search --record` name their
  local-clone flag `--repo` in their messages, help and the agent contract,
  as `--help` does since the 1.0 command tree (`--repo-dir` is still the old
  spelling, kept working). The `index check` static-check note and its usage
  error, the `search` usage errors and `--record` help, and the `index add`
  line of `lean-pkg llms`, which now names `--url URL` (its `--repo` is the
  old spelling of `--url`; `index add --repo-dir` is unchanged).

- `--url` spelling (#302): `register` and `update` name their URL flag
  `--url` in their messages, the agent contract and the docs, as `--help`
  does since 0.11.0 (`--repo` is still its old spelling, kept working). The
  `register` usage error ("register needs --url URL"), the `--like`
  refusal, the empty-value refusals of both commands (an empty `--repo` is
  now reported as `--url must not be empty`), and the `update NAME --url`
  hints of `reservoir check` and `palomar check`. Docs: every `register`
  example (README.md, docs/index.md, how-to, getting-started,
  paper-companion, existing-package-comparator, the `lean-pkg-agent`
  skill), the `index add` example and `index check` / `search --record`
  mentions in docs/index-catalog.md and docs/prior-art.md, and the
  `register`, `update`, `index add` and `search` reference pages.
  scripts/bootstrap-collaborator.sh keeps `--repo`, which works with any
  installed lean-pkg.

### Documentation

- Command reference (#301): every runnable command has an example in
  docs/_commands/examples.yaml (26 added, for `registry board`, `registry
  migrate`, `registry wiki`, `record`, `repo move`, `llms`, `report`,
  `search`, the `index`, `claims`, `formalization` and `palomar`
  subcommands, `reservoir check`, `lean-exercise batch` and
  `lean-pkg-extract plan`), so `python3 scripts/command_docs.py --missing`
  lists none. Each example parses with the real parser; sample output is
  from a run on a throwaway fixture, and commands that need the network, a
  Lean build or an e-print show no output.
- Old flag spellings (#307): the docs and skills show the canonical flags.
  `receipt slurm|systemd --receipt-commit` (14 examples said `--commit`,
  mostly in docs/receipts.md), `register --url` (two multi-line examples
  #302 missed) and `comparator config --repo` (one said `--checkout`). The
  new tests/test_docs_old_spellings.py keeps it so: every `lean-pkg ...`
  command in the user-facing docs, the skills and
  docs/_commands/examples.yaml goes through the CLI's own rewrite
  (`command_tree.rewrite_argv`, `flag_hits`), and an old spelling from
  `FLAG_ALIASES` fails it. History (CHANGELOG, docs/upgrades, proposals,
  design, decisions) is not checked.
- Old command spellings (#308): the docs and skills show the canonical
  commands. `formalization render NAME` (14 said `formalization NAME`),
  `comparator check NAME --receipt R` (9 said `comparator NAME --check`),
  `registry migrate` (5), `lease claim` (4, and the README's lease row and
  docs/how-to.md's lease paragraph name `lease renew`, `lease release`,
  `lease list` and `registry audit --write`), `receipt systemd` (1, said
  `receipt local`) and `registry init` (the second `registry init` example in
  docs/_commands/examples.yaml). tests/test_docs_old_spellings.py now also
  fails on an old command spelling (`COMMAND_ALIASES`, `IMPLIED_VERBS`,
  `MODE_ALIASES`, all through `rewrite_argv`), and a test runs every alias in
  those tables through it.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23666591](https://doi.org/10.5281/zenodo.23666591)

## [0.20.0] - 2026-10-20

### Added

- `lean-pkg claims ledger`: an internal claim the comparator judged now
  counts as verified (#292). An `internal` theorem or lemma is judged
  (new JSON field `judged_internal`) when the comparator tier is clean for
  the package (a valid, passing comparator receipt bound to the gate-bound
  commit) and a configuration at that commit names its declaration by the
  rule that credits a reusable claim; it then gets the reusable claim's
  diagnostics and is `verified` on the same evidence, but is never
  required, so no package status changes. Every other internal claim stays
  `out-of-scope`, as before. The text output tags a judged claim
  `[internal, judged by the comparator]`; `counts` and `ledger_digest`
  change for a package with one. `lean-pkg page` adds an **Internal.**
  line to a result block naming an internal claim and `(internal)` to its
  status in `coverage.md`, so such a package's page must be re-rendered
  (`page NAME --write`). See docs/lifecycle.md ("Claims ledger").
- `lean-pkg-signoff.json` (`lean-pkg-signoff/1`) accepts an optional
  `configs[<path>].smoke {reason}`: the configuration is a smoke check, a
  sanity theorem that tests the comparator set-up and states no result of
  the package (found next to real configurations in an audit of public Lean
  repositories). It is still judged, listed in the receipt and must pass,
  but its theorems credit no claim, by the naming rule or a `judged_as`
  (claims ledger, `comparator config --coverage`, `receipt check`,
  `status`); `coverage check` (R11) asks no row for them and refuses the
  mark when one is the declaration of a claim a row names; `page` names
  them on a "Smoke checks (not results)" line and leaves them out of the
  statements shown as proved; `formalization` leaves them out of
  `status.main_results`, refuses a smoke headline configuration and lets
  no smoke configuration cover a headline name; `index add` and `index
  check --clone` judge no index headline by a smoke theorem; `comparator
  config --from-claims` counts no smoke theorem as configured and refuses
  to scaffold into a smoke configuration; `claims mark --from-comparator
  --status reusable` refuses a smoke configuration. The mark is read at the comparator receipt's commit and at
  `HEAD`. Format: no schema bump and no migration; a sidecar without the
  key is unchanged and recorded receipts stay valid (their `signoff` copy
  holds the definitions only); lean-pkg 0.19.0 and older refuse a sidecar
  that uses the key ([smoke checks](docs/comparator.md#smoke-checks))
  (#293).
- `receipt slurm --seal-sacct [--user NAME]` (#294, a field report): an
  optional sacct seal for a lower-tier receipt, the one `receipt comparator
  --seal-sacct` gives a comparator receipt. Besides `COMPLETED` `0:0`, the
  job's `Start`..`End` (with a zone) must contain the verify log's
  `generated-at:` line and the account must be this one (live `sacct`) or
  `--user`; the normalized record `<c12>-slurm-<J>-sacct.txt` is written
  beside the receipt and bound by the additive `slurm_sacct` block (schema
  `slurm-sacct-seal/1`), a `- Seal:` README line and a `sealed[]` entry
  (role `sacct.txt`). `gate`, `gate --check`, `receipt check` and every other
  validator of a lower-tier receipt refuse a receipt whose sealed record is
  missing, uncommitted at HEAD, re-hashed or edited
  (`receipt.sacct_seal_problem`, shared with the comparator seal). A receipt
  without the block is judged as before.
- `page --check --repo DIR --strict-preview` (#291): makes the
  differences of a preview (DIR's HEAD is a commit the recorded receipts
  do not bind) from the receipt-bound README block and `--site`/`--html`
  files fail the check (exit 1). Without it they are warnings naming both
  commits and the check exits 0; real problems (a missing block, markers,
  the lean-pkg credit, an unbacked site acknowledgment, a missing file, a
  private-string hit, a receipt that binds HEAD but does not validate)
  exit 1 either way. Refused (exit 2) without `--check` and `--repo`.
  `page --json` gains `preview`; under a preview `current` is `null`.

### Changed

- Release tooling (#287): `scripts/release-version.py --curated [--pr N]`
  refuses unless the in-progress upgrade record names every pull request
  squash-merged since the last release (a `changes` entry or
  `no_author_change`). `make changelog` (part of `make check`) runs it, and
  CI adds the pull request under test (`--pr N`), whose squash commit does
  not exist yet. A pull request merged without a record entry used to pass
  CI and surface only as `uncurated[]` when the release was cut (#285).

### Fixed

- Release tooling (#295): `scripts/release-version.py --curated` during
  `make cut-release` (the version files already name the release being cut,
  not tagged yet) read the whole history against the next record and
  refused every cut; it now reads the record of the release being cut, from
  the newest earlier release tag.
- `--registry DIR` and `LEAN_PKG_REGISTRY=DIR` (#286): a directory holding
  `lean-packages.yaml` is that registry, as the user-level default
  `~/.lean-pkg/registry` already was. An explicit directory was refused as
  `registry not found ... (resolved from flag)` even when it held the file;
  the lock and the event log now sit beside the resolved file. A directory
  without it is refused naming `DIR/lean-packages.yaml`.
- `receipt slurm` and `receipt systemd` (#289): the `--check` help, the
  llms text, the missing-flag refusal and the recovery command `receipt
  systemd` prints named the old `--commit` spelling; they now name
  `--receipt-commit`. The old spelling keeps working, with a note.
- Upgrade records (#290): `doctor --upgrade-from` (`record_problems[]`)
  and the record tests refuse a pull request listed under both `changes`
  and `no_author_change`, and two entries of one pull request with the same
  `kind` and `changelog` heading that disagree on `breaking` (one change
  entered twice, as #285 shipped in the 0.19.0 record). Several entries for
  one pull request, one per change, stay valid.
- `page --repo DIR` (a field report): the links to the Lean files and the
  Lean statements are read at DIR's committed HEAD whenever the recorded
  gate receipt does not bind it (HEAD or an evidence-only descendant, as
  `gate` and `formalization render --repo` decide). They were read at the
  receipt's bound commit, so a result added since the last gate linked to
  a commit where its file did not exist. The page then shows no receipt
  fact (axioms, `sorry` count, statement comparison, the receipt used),
  verifies no row, and a *Preview of commit* note names the commit it
  reads and the commit the build check binds; JSON `repo_override` gains
  `head`, `anchor_commit`, `source` and `receipt_facts`. Uncommitted
  changes in DIR are never read (a warning says so). When the receipt
  validates at HEAD, and without `--repo`, the page is unchanged. A
  receipt that binds HEAD but does not validate (axioms, `sorry` count,
  toolchain or Mathlib mismatch) is a failed check, not a preview: the
  page says *The recorded build check does not validate* with the reason,
  and `page --check --repo` fails on it. Between gate runs
  `page --check --repo` keeps passing: the preview's differences from the
  receipt-bound files are warnings naming both commits, not a failed gate
  (#291).

### Documentation

- docs/receipts.md, docs-only descendants (#288): the rule compares bytes,
  not Lake semantics, so a lakefile edit that changes only metadata
  (`license`, `description`, `keywords`, `version`) still changes a build
  input; relicensing a gated package needs a new receipt at HEAD, as does a
  `LICENSE`, `NOTICE`, `CITATION.cff` or `formalization.yaml` edit that the
  record's `build_inputs` matches (a field report).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23500725](https://doi.org/10.5281/zenodo.23500725)

## [0.19.0] - 2026-10-19

### Added

- `lean-pkg comparator check NAME --contracts-only` (#280, #283): a
  read-only diagnostic of the compare step of every comparator
  configuration of the checkout at once (`comparator*.json`,
  `comparator/config*.json`, or each `--config PATH`), with no kernel and
  no receipt. Each module is exported once with the toolchain's
  `leanexport` (in bwrap unless `--no-sandbox`; `--export MODULE=FILE`
  reads an existing export), then Lake's own `Lake.Check.compareAt` and
  `Lake.Check.checkAxioms` judge each configuration as `lake comparator`'s
  compare step does. A differing configuration gets Lake's message, the
  breadcrumb from the target to the refused constant, the first differing
  ConstantInfo field (compared with Expr `BEq`, as Lake does) and the first
  differing subterm, plus a display-only hint for private and generated
  names. It writes no receipt, event or file in the checkout; the JSON
  (schema `lean-pkg-comparator-contracts/1`) always carries
  `acceptance: false`. Lean v4.35.0 or later. Verdicts checked against
  `lake comparator` on the private-helper fixtures of docs/comparator.md
  ("A contracts-only diagnostic").

### Fixed

- `receipt slurm --preflight-deps --fill-plan DONOR` (#284, a field
  report): `donor-source-edits` now also refuses a donor checkout with an
  index entry marked assume-unchanged or skip-worktree (git status skips
  it, so an edit under it passed as clean), and one with an untracked or
  ignored `*.lean`, `lakefile.*`, `lean-toolchain` or `lake-manifest.json`
  outside `.lake/` (`--untracked-files=no` never looked). The probe turns
  off the checkout's own `core.fsmonitor` and untracked cache. A donor
  that passed before can now be refused; clear the flag
  (`git update-index --no-assume-unchanged`, `--no-skip-worktree`) or move
  the stray file away.

- `--json`: stdout is the JSON document alone (a field report from a
  two-library release campaign). `comparator-receipt --estimate --json`
  (also `lean-pkg receipt comparator --estimate --json`) printed the stage
  lines, the per-slot progress and the streamed judge output on stdout
  before the JSON, so `json.loads(stdout)` failed although every slot
  passed; while the run works, both Python's stdout and file descriptor 1
  now point at stderr, so child processes that inherit it follow. The
  global `lean-pkg --json receipt comparator` was ignored (text on stdout):
  it now selects the runner's `--json` for `--estimate`, `--verify-oleans`,
  `--attempts` and `--seal-sacct`, and refuses a run or `--prepare` (exit 2,
  one JSON error). `receipt slurm --template --json` printed the raw
  script; it now prints `{ok, template}` (#281).
- `public-safety`: a long line in gzip content no longer exhausts memory
  (#282). A field report had a scan killed at a 2 GiB limit on a gzip file
  holding one 333,681,168-byte JSON line with four-byte UTF-8 characters:
  the gzip path held the whole unfinished line, decoded it in one piece and
  split it again (UTF-16/32 gzip content was held and decoded whole).
  Decoded text now streams through an incremental decoder and a line
  scanner that scans a long line in the same overlapping chunks as it
  arrives, with the same line numbers and hits; peak memory is bounded by
  the chunk sizes (about 8 MiB on a 64 MiB line, from about 540 MiB).
  Limits, guards and what is scanned are unchanged
  ([public-safety](docs/commands/public-safety.md)).

### Documentation

- docs/comparator.md: "Seeding the Mathlib archive cache", a supported
  pattern for a `--prepare` whose `cache-get` downloads keep failing: copy
  Mathlib's public `*.ltar` archives from a verified real copy into
  `MATHLIB_CACHE_DIR`, check every hash and size against a recorded
  manifest, distinct inodes (no hard links or symlinks), and before and
  after that `cache get` downloaded nothing and the build compiled nothing
  it should not; never proof objects or build outputs; recovering from
  curl error 18. "Estimate first" names
  `comparator-stages/04-comparator.estimate.json` as the machine-readable
  source and says stdout under `--json` is JSON only (#281).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23488202](https://doi.org/10.5281/zenodo.23488202)

## [0.18.1] - 2026-10-19

### Changed

- Releases: the version follows RELEASING.md "When to tag", checked at
  cut time. `make release-version` prints the version the next release
  must carry, derived from the in-progress upgrade record (an entry of
  kind `command`, `format` or `requirement`, or one under `Added`,
  `Deprecated` or `Removed`, makes a minor; anything else a patch)
  cross-checked with the `## [Unreleased]` headings; `make cut-release
  VERSION=X.Y.Z` refuses any other X.Y.Z before it writes a file, naming
  the required version and the entries that decide it (it used to warn
  only for a patch). `### Documentation` is now the defined heading for
  docs-only entries (RELEASING.md, "CHANGELOG headings"), and `make changelog` (and CI) refuses an entry of a
  `no_author_change` pull request under `### Added`. The record's name is
  provisional until the cut: cut-release renames
  `docs/upgrades/<next>.yaml` and `.md` to the version it cuts (step 2b),
  and `doctor --upgrade-from` lists a misnamed or stale unreleased record
  under `record_problems[]`. RELEASING.md gains a version history: 0.17.0
  should have been 0.16.1 (#278).

### Documentation

- docs/receipts.md: "Recovering an interrupted campaign (read-only)" and
  "Will my old receipts still pass? (upgrade impact)" (lab field report):
  a read-only composition of existing commands across an explicit list
  of candidate checkouts and collected job directories. `git log` and
  `git merge-base --is-ancestor` link each frozen candidate to its
  evidence-only descendants; `receipt check --json` validates each link;
  `receipt slurm --check --json`, `squeue` and `sacct` report each job's
  files and live state; a classifier script on the page reads only the
  saved JSON and prints *passes now* (only when `receipt check` said
  `ok`), *restore* (which file) or *new run* per receipt, and *collect*,
  *pending* or *new run* per job. A table maps every failing
  `receipt check` id and reason to one of the three classes; a test runs
  the page's loops and script on fixtures and checks the table against
  the check ids and refusal texts in the code. Nothing resubmits,
  deletes, or writes the registry or a checkout. A packaged
  `receipt audit` helper is left as a follow-up.
- docs/comparator.md, "Threads inside Lake's sandbox" (lab field
  report): `COMPARATOR_RECEIPT_LEAN_THREADS` sets `LEAN_NUM_THREADS` for
  the runner's direct children only. In Lean v4.35.0 the steps that
  `lake comparator` runs in its sandbox (`lake env`, the Challenge and
  Solution builds, the exporter, the kernels) start from
  `bwrap --clearenv` and get back only their `envPass` lists, which omit
  `LEAN_NUM_THREADS`; checked with a Challenge that prints the variable
  (`none` sandboxed, `some "1"` with `--inadvisably-no-sandbox`). The
  section lists what still bounds those steps.
- docs/receipts.md, "Before opting in: inventory every file the checker
  reads" (lab field report): before `--accept-docs-descendants`, list
  every file `verify.sh` and its hooks execute or read at run time
  (runtime-compiled Lean outside the Lake targets, controls, owner lists,
  `coverage.yaml` used as claim configuration), record globs for them,
  and run the documented read-only preflight, which feeds the tracked
  files through the docs rule's own classifier (`docs_build_input`) and
  prints each one's reason or `NOT A BUILD INPUT`. A test runs the
  page's command on fixtures.
- docs/comparator.md, "Private helpers and copied references" (lab field
  report): why a copied reference library whose public definition calls
  a `private` helper can never match under another module name (the
  private name embeds the module; Lake compares non-target declarations
  exactly), why inlining the helper does not help (Lean reuses the
  helper's generated `_proof_N` auxiliaries, which are module-owned too),
  the supported patterns (one definitions module both sides import, the
  only one that holds whatever the proofs do; or a public helper, which
  works only when no generated auxiliary stays private), when a definition hole with a human
  sign-off is the honest alternative, and a read-only closure-digest
  check across every configuration that finds such a mismatch without
  exports or kernels (Lake v4.35.0 has no compare-only mode). Each claim
  was checked with `lake comparator` on Lean v4.35.0 fixtures. A
  `comparator check --compare-only` flag is left as a follow-up.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23478621](https://doi.org/10.5281/zenodo.23478621)

## [0.18.0] - 2026-10-18

### Added

- `receipt slurm --preflight-deps --fill-plan DONOR [--plan-out FILE]
  [--base-list FILE]` (field report #5): steps 1-4 of the donor-fill
  recipe in docs/receipts.md, read-only. It runs the dependency preflight
  on the base cache and keeps every missing module (the 500 cap of
  `missing[]` is for display only); checks the donor (`lean-toolchain`
  byte for byte, every manifest rev through the preflight's pin check, no
  source edits by `git status` without optional locks, the first 80 bytes
  of each candidate `.olean` equal to the base's); lists every file the
  donor holds under each missing module's path (all artifact families)
  with size and SHA-256; and refuses any addition that is a base member,
  under one, under the package's own `.lake/build` or in its root
  namespaces. Each refusal has its own code (`refusals[].code`), exit 1.
  With `--plan-out FILE`, only when the plan is sound, it writes the
  additions list and `FILE.provenance.json`, collector provenance, never
  a job seal. It writes no archive and never touches the base, the donor
  or `.lake/build`: the user still writes the archive, and the official
  preflight rerun on it confirms the fill.

### Fixed

- `--json` and control characters (field report: `status NAME --json`
  refused by strict `json.loads` with "Invalid control character"). The
  payload lean-pkg prints was valid; the report's copy had gone through
  zsh's `echo`, which decodes the `\n` and `\u2014` escapes of a notes
  string into raw characters. Escaping every control character (U+0000 to
  U+001F) is now a documented guarantee (`help formatting`, ESCAPING, with
  `printf '%s\n' "$out"` instead of `echo`), and a test runs every
  command of the `--json` contract table on a registry whose notes and
  history hold every C0 control, DEL, U+2028 and U+2029, with strict
  `json.loads` and a round-trip check of the strings.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23463197](https://doi.org/10.5281/zenodo.23463197)

## [0.17.0] - 2026-10-18

### Added

- docs/receipts.md, "Cheap checks first: gate order" (field report): run
  the project's source policy, the `sorry` and placeholder scans, the
  structural inventory and the run-tools, host and dependency preflights
  before the build, hashing, job or full replay, with a project-owned
  `verify/pre-checks.sh` as the hook and a note on when a policy belongs
  in the sealed log. A full replay that fails a project's own token
  policy at the end wastes the hour; lean-pkg adds no universal token
  ban. Linked from the transport checklist in docs/extract.md.
- docs/receipts.md, "Filling missing dependency artifacts from a pinned
  donor" (field report): when `receipt slurm --preflight-deps` names
  missing modules and another cache built from the same toolchain and
  manifest revs holds them, the plan from `--json`, the donor checks (the
  toolchain, every manifest rev via `--preflight-deps --deps-dir`, no
  source edits, the `.olean` header), every artifact family the donor has
  per module, additions only (never overwriting a base member), a new
  archive verified member by member, provenance kept beside it (collector
  hashes, never job seals) and the official preflight rerun (#272).
- docs/extract.md, "Checklist after a namespace or import transport"
  (field report): audit every declaration form (anonymous, `local` and
  `scoped` instances, `abbrev`, `opaque`, `axiom`, `structure`,
  `class`, `inductive`, modifiers and attributes), keep their intended
  namespaces, cross-check against the constants each module owns, build
  one combined import and run `dup_constants` on it before expensive
  gates, and resolve import winners by Lean's package-root rule, with an
  example of a sparse output tree shadowing accepted modules (#272).

### Fixed

- The Lean statement the verification page shows beside a result
  (`lean_scan.statement`, also through an umbrella Challenge's import
  closure) stopped at the first `:=` outside brackets, so a statement with a
  top-level `let`, `letI`, `have` or `haveI` (`theorem t : let n : Nat := 1;
  n = 1`) lost its bound value and its conclusion (lab field report). Each
  such opener now owns one later `:=` (its value) and the proof starts at
  the next free one. Where the scanner cannot be sure (a `by`, `calc` or
  `do` outside brackets before the proof, a `| pattern =>` line with no
  `match` or `fun` before it) the statement is refused and the page links
  the file instead of showing a prefix; rerun `page NAME --write` for a
  package with such statements (#273).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23462172](https://doi.org/10.5281/zenodo.23462172)

## [0.16.0] - 2026-10-18

### Added

- `lean-pkg formalization render NAME --repo DIR` (field request): render
  `formalization.yaml` from another checkout of the package for one call,
  read-only, with the checkout rules and stderr note of `page --repo` (a git
  work tree whose remotes, if any, include the package's repo; never saved).
  Claims, comparator configurations, the kept keys and the receipts are read
  at DIR's committed HEAD (a private shared clone, never the working tree);
  the registry's gate receipt feeds `status.sorry_count`, `status.axioms`
  and `status.evidence` only when it validates at that HEAD, else they are
  omitted with a warning. Refused with `--write` (exit 2) and on `anchor`.
  `--json` gains `repo_override` (`path`, `registered_path`, `remote_match`,
  `head`, `source`, `receipt_facts`), `null` without the flag (#271).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23456132](https://doi.org/10.5281/zenodo.23456132)

## [0.15.0] - 2026-10-18

### Added

- LTS stacks, stage 1 of proposal 0004 (accepted 2026-10-17). `lean-pkg new
  --stack NAME|current|none` pins `lean-toolchain` and the Mathlib require to
  a declared stack and writes `stack: NAME` into `coverage.yaml`; `current` is
  the newest declared stack whose window covers today, and an undeclared name
  exits 2 listing the declared ones. `coverage.yaml` (coverage/1, both kinds)
  accepts the optional key `stack`; lean-pkg 0.14.0 and older refuse it.
  `doctor` takes an optional `NAME` and, like `verify`, checks the package's
  committed `lean-toolchain`, the Mathlib commit of `lake-manifest.json` and
  the comparator receipt's tool digests against the stack: `on stack NAME
  (supported until DATE)`, or a warning for each difference, for a stack past
  its window and for one this lean-pkg does not declare. Neither refuses
  (the proposal: they "never refuse"). Both gain the `--json` key `stack`.
  The page says "Built on lean-pkg stack NAME" under *How this was checked*
  when the pins match. The stack files ship in the wheel
  (`lean_pkg/data/stacks/`, a byte-identical copy of `docs/stacks/`); how to
  opt in: [docs/stacks/README.md](docs/stacks/README.md) (#264).
- Index credits, proposal 0007 (draft): an `index-entry/2` accepts the
  optional key `built_on`, a list of credits for the third-party Lean code
  the package depends on or adapts: `name`, `url` (public https) and
  `authors` (a non-empty list) required; `license`, `pin` (40 hex),
  `relation` (`depends-on` or `adapted-from`) and `note` optional. Closed
  keys, validated by `index check`; an entry without the key is unchanged,
  and lean-pkg 0.14.0 and older refuse it. `index render` adds a *Built on*
  column (name linked, authors) and a *Built on* section (relation, license,
  pin, note) to `index/README.md`. `index add --built-on-file FILE` sets the
  credits; the new `index add --replace` re-pins an existing entry and carries
  its `built_on` over (an existing entry without `--replace` is still
  refused); `--json` gains `replaced` and `built_on`. `index check --clone`
  warns, never fails, when a `depends-on` credit's `pin` differs from
  `lake-manifest.json` at the entry's pin. Mathlib and its dependencies stay
  implicit. `markovprocess-pilot` now credits Scott Armstrong's MarkovProcess
  and `gromov-filling-lean` the four libraries it depends on or vendors
  (EPFL LARA's JordanCurveTheorem, classification-of-surfaces, the
  Jordan-Schönflies development of lean-proofs, jordan_pick) (#267).
- Proposal 0007 accepted (2026-10-18, after its implementation #267 had
  merged). As its open question 2 was decided, `index check --clone` (or
  `--repo-dir`) now warns on each `lake-manifest.json` package at the entry's
  pin that is not Mathlib, one of Mathlib's own dependencies or Lean core and
  that no `built_on` credit names (by URL, with or without `.git`, or by
  name): one `warning: Lake dependency NAME (URL) ... has no built_on credit`
  note each. The exit status and `ok` are unchanged; `--json` gains the
  per-entry key `uncredited_dependencies` (`name`, `url`). Implicit means a
  listed name or URL (mathlib, batteries, std, aesop, Qq, proofwidgets,
  importGraph, LeanSearchClient, plausible, Cli, Lean core) or an
  `inherited` package from the leanprover-community or leanprover GitHub
  organizations; the rule is in docs/index-catalog.md. The three index
  entries raise no warning (#269).

### Changed

- `lean-pkg new --kind paper` now defaults to the current LTS stack
  (`lts-2026.10`: Lean `v4.35.0`, Mathlib `v4.35.0`) instead of
  `v4.35.0-rc2`; `--kind library` keeps the newest pins, and `--stack none`
  gives the previous ones (proposal 0004, open question 7). The scaffold's
  `lakefile.toml` names its library in `defaultTargets`, so a bare `lake
  build` builds it (on Lean v4.35.0 it built nothing, the stage 0 finding);
  the getting-started template gains the same line (#264).
- Index: `total-coloring-lean` re-pinned at `3f364b51d2c7` and
  `markovprocess-pilot` at `1548828e63c8`. Each package now gives every
  reusable claim a `judged_as` in `claims.yaml` (proposal 0006) and a
  comparator configuration that judges it (six new Mathlib-only Challenges in
  total-coloring-lean, one in markovprocess-pilot), and was re-gated with
  lean-pkg 0.14.0: lower tier `receipt systemd --run`, comparator receipt at
  the same commit. Entries replaced with `index add --from-registry`
  (headlines with their Challenge names); `index check --clone` passes for
  both.
- Index: `total-coloring-lean` re-pinned at `c025d20a1826`, its 0.2.0
  release (tag `v0.2.0`), a commit that changes only the version metadata
  (`lakefile.toml` and `CITATION.cff`). Re-gated with lean-pkg 0.14.0 at that
  commit: lower tier `receipt systemd --run` of `verify.sh`, comparator receipt
  (legacy mechanism, all 8 configurations pass). Entry replaced with `index add
  --from-registry` (headlines, field tags, consent and notes unchanged; the pin
  now names its tag) (#266).
- Index: Zenodo DOIs for `markovprocess-pilot` (v0.1.1,
  `10.5281/zenodo.23452512`, concept `10.5281/zenodo.23452511`) and
  `total-coloring-lean` (v0.2.0, `10.5281/zenodo.23452514`, concept
  `10.5281/zenodo.23452513`), recorded with `record doi-minted --doi-track
  doi-only`; entries replaced with `index add --from-registry` (only `doi` and
  `added.at` change), and `index render` links each DOI (#268).

### Fixed

- The page no longer says "the statement comparison" passed for a result
  the comparator never checked. The comparator tier is required only for
  `reusable` claims, so the claims ledger calls an experimental or internal
  claim verified on the build alone, and every verified row said "every
  check of this result passed (the build, and the statement comparison)".
  A row now says that only when a passing configuration of the recorded
  comparator receipt, at the gate-bound commit, judged every claim it names;
  otherwise "every check that applies to this result passed (the build; its
  statement was not compared by a second checker)". When not every verified
  result was compared, the summary line adds "(for N of them a second
  checker also compared the statement)". Same text in `--site` and
  `--html`. A page with such a row is stale under `page --check` until it is
  rendered again (#270).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23455207](https://doi.org/10.5281/zenodo.23455207)

## [0.14.0] - 2026-10-17

### Added

- `lean-pkg blueprint check NAME [--decls PATH]`, the blueprint cross-check
  (two-tracks gap #17), read-only. On a clean checkout it runs `lake build`,
  then `lake exe checkdecls blueprint/lean_decls`, and reports every
  declaration of the blueprint's `\lean{...}` tags that checkdecls finds
  missing. It then checks that each claim in `claims.yaml` whose `decl` the
  blueprint names is a declaration checkdecls accepts. A package without a
  blueprint is skipped. checkdecls (by Patrick Massot, Apache-2.0) is a Lake
  dependency the package adds, pinned in docs/page.md; lean-pkg never edits
  the lakefile and includes none of its code (#260).
- Per-claim axioms read from the built environment (proposal 0005, accepted 2026-10-18): after the build, the
  verify scripts (`receipt slurm --template`, the `verify.sh` of `lean-pkg new`) run a small core-Lean
  program, `ClaimAxioms.lean`, that imports the package's modules and runs `collectAxioms` on every
  claim in `claims.yaml`, printing `claim-axioms:` / `claim-missing:` lines and a final
  `claim-axioms-done: N` into the sealed log. `receipt slurm|systemd` then write the additive receipt
  key `claim_axioms` {checked, nonstandard, missing}, and refuse a claim missing from the environment,
  one on `sorryAx`, a claim without a line, an incomplete probe, or a `#print axioms` result that
  disagrees. `gate` refuses a missing claim or an axiom outside `gate.axioms_allowed`, `receipt check`
  re-derives the key from the sealed log, and the page says the axioms of every claim were read. The
  check covers every claim, not only the printed theorems; a receipt without the key is valid as
  before. `python3 -m lean_pkg.claim_axioms --project .` runs it locally ([receipts](docs/receipts.md#per-claim-axioms-claim_axioms)).
- `claims.yaml` (claims/1) accepts an optional `judged_as` on a theorem or
  lemma claim: the full name of the comparator theorem that judges it when
  the Challenge theorem is not named after the claim's `decl` (a Mathlib-only
  restatement in an `Audit` namespace). For that claim it replaces the naming
  rule in every check that credits a comparator name: `receipt check`'s
  claimed theorems, the claims ledger (`promote`, `publish`), `comparator
  config --coverage` and `--from-claims`, `claims mark --from-comparator`,
  `coverage check` R11, `page` and `status`. A mapped name credits no other
  claim. The schema refuses it on other kinds, a malformed name and the same
  name on two claims; `receipt check` fails a `judged_as` that names no
  configured theorem or whose `decl` is not declared in its file, whatever the
  claim's status; `--coverage --json` gains `judged_as_problems`. This lets a
  referee check, from the repository alone, a package whose mapping was only
  in its index entry. Proposal 0006 (accepted 2026-10-18); no schema bump (#261).

- Try lean-pkg in a Codespace: `.devcontainer/tutorial/` (a Dockerfile,
  `devcontainer.json` and a creation script) opens the π-λ tutorial with
  Lean v4.35.0, lean-pkg 0.12.0 from its tag, `bwrap`, systemd as PID 1 (for
  the lower-tier receipt's user unit), `reuse`, the Lean 4 extension, and the
  tutorial package scaffolded with Mathlib v4.35.0's prebuilt files
  (`lake exe cache get`; nothing of Mathlib is compiled), plus the tutorial's
  finished files. An "Open in GitHub Codespaces" badge heads the tutorial and
  the README's getting-started paragraph; the tutorial's new *Try it in
  your browser* section gives what you get, the measured time to ready and
  disk, the cost on a personal account (at least 4 cores and 16 GB) and what
  a Codespace cannot do. No Codespaces prebuilds are configured (#257).

### Changed

- docs/stacks/lts-2026.10: the stage 0 matrix, run on one host. The two
  `new` scaffolds and the π-λ tutorial move with no source change and pass
  `verify`, `page --write` and `receipt check`. markovprocess-pilot (a
  lakefile change) and total-coloring-lean (33 one-line edits) reach both
  receipts, and their comparator toolchain digests match the stack file.
  gromov-filling-lean is blocked by a third-party dependency that does not
  build on Mathlib `v4.35.0`, so the stack stays undeclared. The page
  records timings, peak memory, receipt SHA-256s and migration notes, and
  the proposal's Costs line the measured cost. The stack file's `tested`
  results gain `blocked` (#258).
- Stack lts-2026.10 is declared (`published: 2026-10-18`, proposal 0004)
  over the five stage 0 matrix entries that reach receipts.
  gromov-filling-lean is recorded as a migration case outside the declared
  matrix, under the stack file's new `migration_cases` key, with the reason
  (its JordanCurveTheorem dependency is still on Lean v4.29.0 and fails on
  v4.35.0) and what moving it would take. The two pre-existing
  claims-to-comparator mapping failures (markovprocess-pilot,
  total-coloring-lean) are noted as known and not caused by the stack.
  RELEASING.md step 3a now applies to this stack (#259).

### Fixed

- The legacy comparator mechanism builds its tools under their own
  toolchains again. Since #41 the runner exports `ELAN_TOOLCHAIN` (the
  project's `lean-toolchain`) to every child, and `comparator-check.sh` then
  built the pinned comparator (`lean-toolchain` `v4.34.0-rc1`) under the
  project's Lean: on a project below v4.34 the build failed with
  `Main.lean:221 ... Lean.Kernel.Environment.replay` does not exist. The
  script now unsets `ELAN_TOOLCHAIN` for the comparator and lean4export
  builds only and prints each tool's toolchain on an `== <tool> toolchain:`
  line; the project's own steps and what the receipt records about the
  project toolchain are unchanged. The `COMPARATOR_LAKE` workaround is no
  longer needed (#263).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23445755](https://doi.org/10.5281/zenodo.23445755)

## [0.13.0] - 2026-10-17

### Added

- `receipt systemd --run --require-tools A,B,...` (repeatable) checks a
  project's own run tools before the unit is created: each name must
  resolve like `type -P` in the unit's `PATH` (this process's, or the last
  `--setenv PATH=`), else the run is refused and nothing is started. The
  resolved path, real path and SHA-256 of each go to stderr and to `--json`
  `run_tools`; none goes into the receipt. docs/receipts.md, "Run tools",
  gives the recipe for `--run`, the Slurm template's `RUN_TOOLS` and a custom
  gate: a committed, per-version tools list checked with `type -P` in the
  job's own `PATH`, logged with paths and hashes before the work.
- `receipt systemd` exports `RemainAfterExit` (the mode `--run` sets, which
  keeps the finished unit loaded for capture) as an optional, recorded
  property: it is captured, copied into `<c12>-<slug>-unit.properties` and
  shown as `--json` `unit.remain_after_exit`, and never required, so a
  capture without it stays valid. The exact exported property set, what
  each means at terminal capture and which ones are required, is now
  documented (docs/receipts.md, the module docstring). `MainPID` is not
  exported: it is 0 once the main process has exited.

- LTS stacks, stage 0 of proposal 0004 (accepted 2026-10-17; open
  question 6 stays open): `docs/stacks/` with the first stack,
  `lts-2026.10` (Lean `v4.35.0`, Mathlib tag `v4.35.0` at
  `56a005855ea1`, lean-pkg `>=0.12.0,<1.0`, supported until 2028-04-30),
  as `lts-2026.10.yaml` (schema `lean-pkg-stack/1`, closed keys, validated
  by `tests/test_stacks.py`) and its page. The stack pins the comparator
  tools of the toolchain mechanism as `v4.35.0` ships them (NanoDa
  `3a2407216ee8`, con-ron `dd8d8218892c`, and the SHA-256 of each bundled
  binary). The page records the stage 0 matrix as far as it ran (the
  `new --kind paper` scaffold moves with no source change and builds; the
  other five entries are pending) and a read-only survey of the lab's
  packages. RELEASING.md gains step 3a, "the supported stacks' matrix
  passes", for declared stacks. No CLI change (#249).

- Receipts record the container image a job ran in (#236), as the additive
  key `container` {`engine`, `image_sha256` (the SIF file) or `oci_digest`,
  `ref` (a home directory shown as `~`)}; no schema bump, `gate` ignores
  it and a receipt without it is unchanged. `receipt slurm --template`
  takes the SIF's sha256 (or the podman / docker image digest) before the
  build when `CONTAINER_IMAGE` is set or `RUN` names a `.sif`, and writes
  it to the log and the stdout; `receipt slurm` / `systemd` and `--check`
  require the two to agree. `comparator-receipt` records the SIF named by
  `  APPTAINER_CONTAINER` when it is readable inside the container.
  `receipt check` shows the key (a malformed one fails) and the page's
  "How this was checked" names the engine and digest. A site-profile key
  naming the expected digest is a documented follow-up (docs/sites.md).

- `lean-pkg-extract plan` warns about disabled Lean sources: every file
  under a root whose name is `*.lean.<suffix>` (`Foo.lean.disabled`,
  `.lean.off`, `.lean.skip`) that the plan excludes or refuses as
  unclassified is named in one `warnings[]` entry, since the module
  inventory and the import check read `*.lean` only and a stale `open` or
  `import` in such a negative fixture went unreported after a namespace or
  import transport. The entry points at docs/extract.md ("Disabled negative
  fixtures after a namespace or import transport") and `lean_diag`'s
  expected-reason check. `ok` and the exit code do not change; `*.lean`,
  `*.olean` and `*.ilean` are not matched (#239).
- Toolchain advisories (#237): lean-pkg ships a dated list of Lean
  releases with a known kernel or runtime soundness bug,
  `src/lean_pkg/data/toolchain-advisories.yaml` (schema
  `lean-pkg-toolchain-advisories/1`, validated strictly when loaded), each
  entry citing the Lean release notes and the lean4 issue or pull request,
  with the fixed release. Four entries, fixed in v4.32.1, v4.32.2, v4.33.1
  and v4.34.1. `gate`, `gate --check`, `receipt check` and `palomar check`
  print one `WARN: toolchain advisory ID: ...` line per entry that names the
  receipt's `lean_toolchain` (for `palomar check`, `lean-toolchain` at the
  commit), naming the fixed release and linking the release notes, and
  their `--json` gains `toolchain_advisories[]` (`[]` when none). Never a
  refusal: no verdict or exit code changes. `page --write` adds a line
  under *How this was checked*; `page --check` leaves advisory lines out
  of its comparison, so a page written earlier stays current, and prints a
  non-failing NOTE line per advisory the page does not show yet (page
  `--json` gains `toolchain_advisories[]`). docs/receipts.md, docs/trust-model.md
  (the trust chain), CONTRIBUTING.md ("Toolchain advisories": how to add an
  entry).

- Receipts record the container image a job ran in (#236), as the additive
  key `container` {`engine`, `image_sha256` (the SIF file) or `oci_digest`,
  `ref` (a home directory shown as `~`)}; no schema bump, `gate` ignores
  it and a receipt without it is unchanged. `receipt slurm --template`
  takes the SIF's sha256 (or the podman / docker image digest) before the
  build when `CONTAINER_IMAGE` is set or `RUN` names a `.sif`, and writes
  it to the log and the stdout; `receipt slurm` / `systemd` and `--check`
  require the two to agree. `comparator-receipt` records the SIF named by
  `APPTAINER_CONTAINER` when it is readable inside the container.
  `receipt check` shows the key (a malformed one fails) and the page's
  "How this was checked" names the engine and digest. A site-profile key
  naming the expected digest is a documented follow-up (docs/sites.md).

### Changed

- docs/receipts.md, "Checking a compressed log yourself": the three bindings of
  a `--compress-log` receipt in one table (`report_compressed.sha256` hashes
  the `.gz`; `report_sha256` hashes the decoded bytes; `report_compressed.bytes`
  is the decoded length, not the `.gz` size), the supported check
  (`gate NAME --check`, `receipt check`) and a stand-alone stdlib snippet with
  a bounded read, run in a test. The `report_compressed` field text in the
  receipt docs and in `receipt slurm|systemd --compress-log --help` now says
  "decoded length". No behaviour change.
- FAQ: "What does lean-pkg add now that Lean has `lake check --paranoid`?"
  Lean v4.35.0 already ships `lake check`, `lake comparator` and the
  bundled kernels behind `--paranoid`; the entry separates that from what
  the Lean FRO roadmap still announces, says what lean-pkg adds (commit-bound
  receipts, statement fidelity, the page, `receipt check`, the route to
  publication), what it already consumes (`lake comparator`), what it will
  consume (`lake check`, once its result can be bound to a commit) and what
  it will then stop doing. A second entry compares lean-pkg's role with AI
  provers (Aristotle, AxiomProver, AXLE), from their own public pages. The
  trust model gains *Positioning against Lean's own checks*, linked from
  the two-tracks design.
- An upgrade record may start with `changes: []` when `no_author_change`
  lists the PRs read (docs/design/upgrade-preflight.md), so a docs-only
  pull request can open a release's record (#247).

### Fixed

- docs/upgrades/0.13.0.md lists #250 (`--require-tools`, the documented
  systemd property set), which its record entry already had; the
  committed-records test requires every entry on the page (#253).

- `lean_pkg.dup_constants` resolves a project's dependencies from
  lake-manifest.json as Lake lays them out: a `path` package at its `dir`
  (relative to the manifest's directory, e.g. `vendor/NAME`) and a `git`
  package at `<packagesDir>/<name>/<subDir>` when it has a `subDir`. Before,
  every package was looked up at `<packagesDir>/<name>`, so a project with
  vendored path dependencies was refused before the duplicate audit. A
  `dir`, `subDir` or `packagesDir` that is absolute, leaves its base or
  goes through a symlink is refused; no lakefile is run.

- Docs: the large-artifact recipe's `pack-artifacts.sh` (docs/receipts.md)
  refuses, before it creates `OUT`, an `OUT` that is `RAW` or lies inside
  it (field report: `RAW=raw OUT=raw/sealed` wrote the manifest and the
  archive into the tree being archived) and a `RAW` inside `OUT`, both
  compared after `realpath -m`. It also refuses two paths in `RAW` that are
  hardlinks of one file, naming them: tar stored the second as a link
  member, so the pack succeeded and `unpack-verify.py` refused it later.
  Refused rather than dereferenced, which would store the data once per
  path and outgrow the measured size; copy `RAW` without links first. A
  file whose other link is outside `RAW` still packs as a file.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23444006](https://doi.org/10.5281/zenodo.23444006)

## [0.12.0] - 2026-10-17

### Added

- `python3 -m lean_pkg.dup_constants --project DIR MOD [MOD ...]`
  (library: `lean_pkg.dup_constants.duplicate_constants`): every constant
  name found in the constant table of more than one module of an
  environment, with its owners, the `env.find?` winner (the module whose
  copy won) and the module `env.getModuleIdxFor?` records. Lean's import
  merges such duplicates without comparing proofs; this check compares
  each owner's copy with the winner exactly (kind, type, value or proof,
  universe parameters, `all`, safety, hints, inductive shape) and fails
  closed: an unequal copy, a third owner not pinned with
  `--allow-owners NAME=M1,M2,M3`, an unknown owner, an unbuilt module or
  an import Lean refuses exits 1. No name is whitelisted; `--scope
  project|packages|all` selects which owners' duplicates are judged (the
  toolchain's own are listed, not judged, by default). A shipped Lean
  probe, `scripts/DupConstants.lean`, run with the project's toolchain in
  the bwrap sandbox, with `loadExts := false` and without `lake env`.
  JSON schema `lean-pkg-dup-constants/1`; docs/duplicate-constants.md.
- `lean-pkg doctor --upgrade-from OLD [--to NEW] [--source DIR] [--json]`:
  the upgrade preflight. What changed for a package author between two
  lean-pkg versions or commits (also when the version string is the same),
  read from a lean-pkg git checkout's objects and never by running the old
  code: `requires-python`, dependencies and executables (pyproject.toml),
  format markers (every `family/N` constant, the registry version, the
  formalization.yaml version), the on-disk key lists (registry package and
  lease, lower-tier and comparator receipts, formalization.yaml's derived
  keys), command paths and options from the help goldens (a command or
  flag renamed with a kept alias reads as renamed, not removed), the
  `--json` key sets, the alias tables and the packaged data files. The
  behaviour changes no diff shows come from a curated record per release,
  `docs/upgrades/<version>.yaml` (schema `lean-pkg-upgrade-record/1`): an
  entry applies when its pull request lies in OLD..NEW, and the range's
  pull requests no record names are listed as `uncurated`. JSON schema
  `lean-pkg-upgrade/1`; read-only, no registry, no network. The first
  record, docs/upgrades/0.11.0.yaml with its page docs/upgrades/0.11.0.md,
  covers the sealed-log refusal (#202), the sacct seal for Slurm claims
  (#202), the page rewrite (#205), the producer fingerprint (#207), host
  labels (#208), the command tree's aliases and the bare `lean-pkg` (#201),
  the node-label seal (#210), `paper.statement` (#211) and `receipt check`'s
  formalization.yaml exemption (#213), `new --kind` (#215), the kept view
  (#216) and adopted-file licenses (#218). Design:
  docs/design/upgrade-preflight.md; RELEASING.md step 0 now completes the
  record before a release (field request).
- `doctor --upgrade-from`: an option of a mode that became its own command
  (`command_tree.MODE_ALIASES`: `release --fresh-repo` is `repo export`,
  `comparator --check` is `comparator check`, ...) is reported as `moved`
  to that command, not removed; docs/upgrades/0.12.0.yaml and .md record
  the changes merged after 0.11.0 so far (#219 to #225, stage 2 of the
  command tree among them); ARGV_TABLE rows pin `doctor --upgrade-from` as
  read-only.
- The 1.0 command tree, stage 2 (docs/design/1.0-command-tree.md, accepted
  2026-10-17). Every old argv keeps parsing to the same namespace (an
  ARGV_TABLE row and a namespace-equality pair each, new mode aliases
  included); text mode prints the one `note:` line.
  - `lean-pkg verify NAME`: the newcomer's one step to verified-private on a
    workstation. It runs, at the checkout's HEAD and in this order, the
    comparator receipt (`receipt comparator --project CHECKOUT`), the
    lower-tier receipt (`receipt systemd --run -- bash verify.sh LOG`, the log
    and unit output in a work directory outside the checkout), and the gate
    (`gate NAME --receipt LOWER --comparator COMPARATOR`; `--regate` for a
    gated package), each printed first and run as its own invocation with its
    own checks, lock and committed mode. An `active` package is first moved to
    `gate-pending` by `update --status gate-pending`, the move the by-hand path
    makes. Nothing is committed between the receipts, so both bind one commit
    (the comparator runs first: it refuses any untracked file, the lower tier
    allows `.lean-receipts/`); verify writes only what those commands write and
    commits nothing in the checkout. Refused before any step: a checkout that
    is not a clean commit, no committed verify script, no comparator
    configuration, status scratch/archived/upstreamed, `--registry-snapshot`.
    A receipt of the same commit is reused; HEAD already gated (or an
    evidence-only descendant of the gated commit) runs nothing. A `verify.sh`
    declaring `mathlib-rev: none` with no Mathlib in the manifest runs the
    comparator with `COMPARATOR_RECEIPT_NO_MATHLIB=1`. `--dry-run` prints the
    steps; `--work-dir`, `--unit`, `--script`, `--judges`, `--agent`,
    `--reason`; `--json`.
  - `repo export NAME DIR` and `repo adopt NAME DIR`: the repository modes of
    `release` as commands of their own. `release NAME --fresh-repo DIR` and
    `--adopt-repo DIR` (and `lease release ...`) are permanent aliases, rewritten
    by the new mode-alias table (`command_tree.MODE_ALIASES`); `lease release`
    shows only the lease flags.
  - `publish NAME --yes` publishes (the promotion checklist, then the
    repository goes public); `--yes --dry-run` runs that checklist only.
    `promote NAME --yes` is `publish NAME --yes` and `promote NAME` is
    `publish NAME --yes --dry-run` (permanent aliases, same output and JSON).
    `publish NAME` without a flag is the read-only checklist (`--dry-run` still
    accepted).
  - `comparator check NAME --receipt R` (was `comparator NAME --receipt R
    --check`), `comparator coverage NAME` and `comparator migrate-signoff
    PATH` (were `comparator config --coverage` / `--migrate-signoff`), each a
    real subparser with only its flags; the old spellings are mode aliases.
  - `receipt comparator`: the `comparator-receipt` program as a lean-pkg
    command (the same code and flags; the program stays); the printed resume
    command repeats the command it was given.
  - `verify-receipts`: an alias of `receipt check`.
  - `register --license-spdx SPDX`: the license at registration (an SPDX
    identifier or expression, validated like `update --license-spdx`; event
    field `license_spdx`).
  - Tiered root `--help` and `lean-pkg help`: the commands in three groups,
    newcomer (new, verify, status, page, publish, doctor, help), package author
    and coordination, from tier data on each top-level parser
    (`command_tree.TIERS`, stored as `parser.tier` by `apply_tiers`; a
    top-level command without a tier fails at startup).
  - The command reference (`scripts/command_docs.py`) has one page per
    canonical parser node (`docs/commands/lease-claim.md`,
    `comparator-coverage.md`, `verify.md`, ...) and an index grouped by the
    parser's tiers; an alias gets no page (`promote.md` and
    `comparator-receipt.md` are gone: `publish.md`, `receipt-comparator.md`),
    and `aliases.md` lists the split modes and the `comparator-receipt`
    program.
- Docs: docs/receipts.md, "Custom wrappers: read a unit only while it is
  loaded". A garbage-collected unit reports `LoadState=not-found` with
  default terminal fields that read as success; a wrapper of one's own
  should reuse the retained-unit lifecycle (`RemainAfterExit=yes`, capture
  before `stop`/`reset-failed`), check `LoadState`, `Id` and `InvocationID`
  before any terminal field, and record a unit gone before capture as
  incomplete evidence, not a pass.

- `lean_pkg.lean_diag`, a strict parser of Lean and Lake diagnostics for
  negative tests (field report): `parse(text)` reads every form Lean 4 and
  Lake print (`FILE:L:C: error:` and coded `error(lean.code):`, Lake's
  `error: FILE:L:C:` without the code, `lean --json`), multi-line messages,
  colours and progress lines, and tells Lake's build-failure summaries apart
  from real errors; `expect(text, code=, message=, file=, line=)` checks that
  the log holds exactly one error, the expected one (verdicts `expected`,
  `no-error`, `wrong-reason`, `extra-errors`). Command line:
  `python3 -m lean_pkg.lean_diag LOG [--error-code CODE] [--error-message
  TEXT] [--file F] [--line N] [--json]`, exit 0/1/2. docs/negative-tests.md
  lists the traps (coded vs uncoded errors, Lake dropping codes, warnings vs
  errors, `sorry`, multi-line messages, wrong-reason failures).

- Docs: slogans. docs/design/slogans.md lists thirty-six candidate one-liners,
  each with what it claims and whether the trust model bears it out, ranked.
  The chosen ones are placed one per page: the README and site tagline
  (*Lean checks the proofs. You check the statements. lean-pkg checks the
  receipts.*, replacing *Prove it. Then prove you proved it.*, which called
  a receipt a proof), the docs index, the trust model, the two-tracks
  design, the README research loop (which now names the AI assistant's
  place: it may draft, Lean checks the proof, the mathematician reads the
  statement) and GOVERNANCE.md's AI operations agent.

- `make changelog` (part of `make check` and CI): each released
  `## [X.Y.Z]` section of CHANGELOG.md must read as it did at tag `vX.Y.Z`
  (`scripts/check-changelog-releases.py`; only the `Zenodo version DOI:` line
  record-doi adds after tagging is exempt). An entry a rebase carries into a
  released section fails with the version, a unified diff and the fix (move it
  under `## [Unreleased]`); three such entries were caught by hand on
  2026-10-17. No network: a section without a local tag is skipped (the newest
  one is the release `make cut-release` is cutting), and CI passes
  `--require-tags` so a clone without tags cannot pass by checking nothing.
  Three old sections that already differed are allow-listed, each pinned to
  its current text: 0.7.41 (the hand-written "no DOI" note) and 0.7.3 and
  0.7.11, which each list an entry that first shipped in the next release.

- The pull request template asks for the upgrade record: a checkbox that
  docs/upgrades/<next>.yaml has an entry for the pull request, or lists it
  under `no_author_change` with a reason (RELEASING.md step 0).
- Docs: docs/receipts.md, "Large artifacts: size first, then package
  inside the job" (field request: a gate timed out reconciling 22.7 GB of
  raw artifacts). A sizing preflight (total bytes, largest file, file
  count, measured hash throughput), the I/O the seal and the collector
  cost (`3S` read and `S` written inside the job; one rehash per
  `receipt slurm --artifacts` run, so run the write once instead of
  `--check` then write) with throughput measured on a desktop SSD, and
  when to narrow, package, compress or split. A job-side packaging
  example: the job writes an inner `<path> <size> <sha256>` manifest and a
  deterministic POSIX tar compressed with zstd as ordinary `ARTIFACTS_DIR`
  files, bound by the existing outer seal; a collector checks the outer
  seal first, then unpacks the stream refusing absolute paths, `..`,
  symlinks, hardlinks, devices and duplicates, and checks every inner hash.
  No new receipt format; collector hashes are never job seals. Both
  scripts are run from the page by tests/test_large_artifacts_recipe.py.

- Docs: docs/extract.md, "Disabled negative fixtures after a namespace or
  import transport" (field report). Controls kept out of the build as
  `*.lean.disabled` are missed by `*.lean` inventories, and once excluded
  the extract plan's import check does not read them; after a namespace or
  import transport, list them (`git ls-files '*.lean.disabled'`) and run
  each one's `lean_diag` expected-reason check before native or cluster
  gates. docs/negative-tests.md links to it.

### Changed

- docs/upgrades/0.12.0: the upgrade record covers #230 (`lean_pkg.dup_constants`).

- `page --write` on a gated package whose record says nothing about the
  docs-only exception now turns it on itself, through `lean-pkg update NAME
  --accept-docs-descendants --reason "page --write: ..."` (its own invocation,
  lock, committed mode and `updated` event), and says what that records:
  `docs_descendants: true`, so a later commit that changes only non-build
  files, such as the README, keeps the receipts bound to the gated commit,
  while a changed build input still needs new receipts. A record that says
  `true` or `false` already is left alone; `--json` gains `docs_descendants`
  {turned_on, command, rc} when it runs.
- The comparator host policy has a workstation default: with
  `COMPARATOR_RECEIPT_ALLOWED_HOSTS` unset (set at all, even empty, the
  allow-list decides), `COMPARATOR_RECEIPT_WORKSTATION_DEFAULT` not `0`, and no
  Slurm on the machine (no `sbatch`, `srun`, `slurmd` or `slurmctld` on PATH,
  no `slurm.conf`, no `SLURM_CONF`), the machine running the command may
  produce comparator receipts. The receipt's `host_policy` names it by its
  label only: `host h-...: the machine running the command (workstation
  default: ...)`. A Slurm login node is refused as before; an operator who
  wants the old behaviour everywhere sets
  `COMPARATOR_RECEIPT_WORKSTATION_DEFAULT=0`.
- Stage logs and comparator receipts redact lean-pkg's own install directory
  to `<lean-pkg>` and elan's home (`ELAN_HOME`, else `~/.elan`) to `<elan>`,
  wherever they are, so neither a private directory layout nor an install
  outside `HOME` reaches a log or the receipt's `toolchain_resolution.lake`,
  and the public-safety scan has no install path to warn about.
- Docs, `llms.txt`, the shipped skills and the tool's own hints use the 1.0
  spellings (`lease claim`, `registry init`, `repo export`, `comparator attach`,
  `comparator coverage`, `publish --yes`, `receipt comparator`); the
  quickstart and the π-λ tutorial use `verify`, `register --license-spdx`,
  `page --write` and `publish`, with fewer steps.

- Index: `markovprocess-pilot` refreshed with the package's re-run comparator
  receipt at the same pin `05d99d75df82` (same verdicts and configuration
  hashes; the host is now a hashed label). The entry was replaced with
  `index add --from-registry`; only `added.at` changed in `entry.yaml`, and
  `index check --clone` passes for all three entries.

- docs/upgrades/0.12.0.yaml and its page cover every pull request merged
  after 0.11.0: a new entry for the umbrella-Challenge statements of `page`
  (#226; a package with an umbrella Challenge re-renders its page once),
  and #227 and #228 listed under `no_author_change` with their reasons, so
  `doctor --upgrade-from v0.11.0` reports nothing uncurated.

- Skills: `lean-elaboration-boundaries` repeats a result-type instance in a
  tactic body with `let`, not `letI`, since Mathlib's default-on
  `linter.style.haveILetI` warns on a `letI`/`haveI` tactic whose goal is a
  proposition, and says why a data instance needs `let` rather than `have`.
  `lean-upstreaming` gains a nine-bucket pre-PR review checklist for the
  Mathlib leaf lane (style, naming, documentation, placement and imports,
  assumptions, `simp`, instances, generated files, metadata and AI
  disclosure), each bucket tied to the Mathlib page that states it; the
  buckets follow Cameron Freer's lean4-skills (MIT), credited in the skill.
  docs/design/two-tracks.md points to it from the Track L readiness gap.

### Fixed

- Re-running the comparator receipt at the same commit after `verify.sh`
  (which starts with `rm -rf .lake/build`) no longer refuses on its own
  resume state. When compiled modules were only removed since the setup was
  prepared (none of those that remain changed), the setup stages run again
  and the comparison judges the oleans that build records; a changed olean,
  or a setup named with `--from-prepared`, is still refused.
- `lean-pkg page` shows the Lean statement of a theorem compared through an
  umbrella Challenge module (one holding only `import` lines). 0.11.0 looked
  for the theorem in the Challenge file alone, so every result of such a
  package said its statement "could not be read reliably" and linked the
  umbrella. The page now follows the Challenge's imports through the
  package's own files committed at the gate-bound commit (Lake's module to
  file convention, never outside the package, each file once, at most 32
  levels and 1000 files), copies the statement from the one file that
  declares the fully qualified name, and links that file at the
  declaration's line. A name declared in no file or in more than one, a cut
  walk or a module name that could leave the package keeps the fallback.
  Comments inside binders (`(x : ℝ /- [definition] -/ )`) are kept verbatim,
  as before. Pages written by 0.11.0 for a package with an umbrella
  Challenge are stale: re-render them once (`lean-pkg page NAME --write`,
  then commit the README). Other pages do not change.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23442872](https://doi.org/10.5281/zenodo.23442872)

## [0.11.0] - 2026-10-17

### Added

- `lean-pkg-extract plan` checks the licenses of adopted (vendored) files.
  A new manifest key `adopted` declares files taken from another project
  (`paths`, `upstream`, `upstream_commit`, `upstream_license_file`,
  `license`, optional `license_file` and `provenance`); the plan lists them
  under `adopted[]` and warns when the upstream license is not carried into
  the target (naming the files, the upstream license file and the commit,
  and the scoped `LICENSES/LicenseRef-<Upstream>-<SPDX>.txt` to copy it to),
  when the license or provenance file is excluded or missing, when the
  provenance list misses a file, and when a `LICENSES/` file name is not a
  REUSE license id. Without a declaration it warns when the nearest
  `LICENSE`/`COPYING` above an included file is left behind. These are
  warnings (`warnings[]`, `totals.warnings`, `N warning(s)` in the verdict):
  the verdict and the exit code do not change, and only a malformed
  `adopted` entry is refused. docs/extract.md, "Licenses of adopted files",
  documents the scoped, REUSE-compatible pattern (field report).
- `lean-pkg new NAME --kind paper|library`, paper by default (the 1.0 command
  tree). `--kind paper` writes a `coverage.yaml` of `kind: paper` that is
  incomplete on purpose: `manuscript.version: unposted` and `FILL-ME`
  markers for the title, the summary and the rows, which `coverage check`
  (and so `page`) refuses until the author names the paper; the printed next
  steps and the README name `formalization anchor NAME --arxiv <id>v<N> ...
  --write` to bind the posted version. No manuscript is invented. `--kind
  library` is the previous scaffold. `help start` no longer marks `new
  --kind` as coming. `--json` gains `kind`, `author`, `author_source`,
  `coverage_complete` and `warnings[]`.
- `lean-pkg new` writes `REUSE.toml` (every file, including the receipts and
  logs the workflow adds later, under the chosen license and the author's
  copyright) and `LICENSES/<SPDX>.txt`, so `reuse lint`, which `publish
  --dry-run` runs, passes on a fresh package.
- `lean-pkg new` warns when the CITATION.cff author (`--author`, else `git
  config user.name`) has no space and so looks like a handle, and prints
  which source it used.
- `lean-pkg formalization kept [--repo DIR] [--file REL] [--at REV]
  [--against REV2] [--json]`: the canonical kept view of
  `formalization.yaml` (every key `formalization render` derives removed,
  `formalization.DERIVED_PATHS` and the renderer's acknowledgements lines)
  and the SHA-256 of its canonical JSON bytes, so a package's own
  release-input audit can pin what a person wrote without tripping over a
  derived-key refresh after a new receipt. `--against REV2` lists the
  changed kept keys (the evidence-only rule's `changed_kept_keys`) and
  exits 1 when any changed. Read-only, no registry; JSON schema
  `formalization-kept/1`. The recipe (YAML 1.1 safe schema with timestamps
  kept as strings, JSON `sort_keys`, separators `,` `:`, UTF-8, no
  trailing newline) is documented in docs/formalization.md, "The kept
  view", precisely enough to reproduce without lean-pkg; a test pins it
  byte for byte and against `jq -cjS` (field request).
- `comparator-receipt --seal-sacct RECEIPT [--sacct-file F] [--user NAME]
  [--json]`: after a Slurm job finished, corroborate a comparator receipt's
  Slurm claim with the job's sacct record (main line `COMPLETED`, exit
  `0:0`, a zoned Start..End containing the receipt's `generated_at`, the
  sealing account and the receipt's node where known) and seal it: the
  normalized record (no user or node names) as
  `.lean-receipts/<c12>-comparator-sacct.txt` and an additive
  `slurm_sacct` block with its SHA-256 in the receipt. Reuses `receipt
  slurm`'s sacct parser, which now also reads `Start`, `End`, `User` and
  `NodeList` when a header names them. See docs/comparator.md, "Seal the
  Slurm claim with sacct".
- Docs: a first worked-example tutorial, docs/tutorial-pi-lambda.md:
  Dynkin's π-λ theorem and the uniqueness of probability measures, from the
  textbook statement to a verified page on one workstation (`lean-pkg new`,
  the Challenge read against the book line by line with its traps, the
  comparator, both receipts, the gate, `coverage.yaml`, `page --write`,
  `publish --dry-run`), with measured times and a short section on the paper
  track. Linked from README.md, docs/index.md and docs/quickstart.md.
- `coverage.yaml` (coverage/1): an optional `paper.statement` on a paper row
  and `statement` on a library row, the result in TeX (at most 2000
  characters, several lines). `lean-pkg page` shows it as source in a `latex`
  code block beside the Lean statement (a library row: *In words*). An older
  lean-pkg refuses a file that uses the key; a statement may not contain the
  README block's markers. Proposal 0001, accepted 2026-10-17. The π-λ
  tutorial's `coverage.yaml` and page excerpt now carry the statements.
- `receipt systemd --run` (alias `receipt local --run`) fingerprints the
  running lean-pkg before it starts the unit: the SHA-256 of every file of
  its package directory (sources, shipped scripts, schemas, templates), its
  dist-info, the Python interpreter and the entry point. It checks again
  about once a minute while it waits (a `WARN` naming the changed files) and
  at final collection, where any change refuses before anything is written,
  naming the files. A shared editable checkout that is pulled during a long
  run no longer yields a receipt written by mixed code, and the failure is
  lean-pkg's own, not only a user's guard (field report). A passing run
  seals the additive receipt key `producer` (version, install kind, the
  editable checkout's commit and dirtiness as of the start, `sources_sha256`,
  file count, Python version; no path), which `gate` and `receipt check`
  ignore, so no schema change, plus a `- Producer:` README line and a
  `producer` object in `--json`. Receipts without `--run` are unchanged.
- Docs: docs/receipts.md "Long runs: freeze the producer": install from a
  release tag (pipx or a venv) rather than a shared editable checkout, how
  to check with `--version` and `doctor`, how to recompute
  `sources_sha256`, and why a guard manifest over a git checkout must use
  `git --no-optional-locks status`.
- Docs: decision 0007 (docs/decisions) records the design recommendations
  the maintainer accepted on 2026-10-17: the 1.0 command tree and its
  stage 2 scope, the newcomer path (`new --kind`, default paper, license
  Apache-2.0, `mathlib-rev: none`), site profiles and CI receipts,
  `receipt check` staying strict, the two-track decisions and the
  verification page. docs/design/sites-and-ci-receipts.md and
  docs/design/two-tracks.md mark their decisions as decided.
- Docs: README.md shows the two-track workflow diagram under the quickstart
  link, linked to the sample workflow.

### Changed

- `mathlib_rev: none` is an explicit value for a package without Mathlib (a
  readable `lake-manifest.json` that lists no `mathlib` package), not a
  string that passed because nothing was checked: `receipt slurm`/`systemd`
  derive it from the manifest (no log line needed; a log `mathlib-rev:`
  other than `none` beside such a manifest is refused), `gate --check`
  prints `✓ mathlib_rev none: ...`, `none` beside a manifest that pins
  Mathlib is refused, and the gate records a null `mathlib_pin` instead of
  printing "pins kept". Receipts written earlier with another value there are
  still read (`· mathlib_rev X not checked`).
- Docs: the quickstart, the π-λ tutorial, the README and getting-started use
  `new --kind library` for their example and explain the paper default;
  docs/design/two-tracks.md shows today's paths for both kinds.
- Docs: the workflow diagram's arrows are smaller and lighter: arrowheads
  about half their former size (11 by 9 units, not 20 by 20), connector lines
  2 units in a lighter grey, and every shaft ends at its head's base with the
  tip on the box edge. Boxes and colours are unchanged; the start box now
  reads `--kind paper|library · paper is the default`, since `new --kind`
  has shipped (the sample workflow page says so too).
- Soundness: a comparator receipt's Slurm claim (`job_id` J, `host_policy`
  `Slurm job J ...`, both from `SLURM_JOB_ID`, which any shell can set) no
  longer backs a `coverage.yaml` `compute` job, and so the Easley sentence,
  on its own: only a claim sealed with `comparator-receipt --seal-sacct`
  does, and `page`, `coverage check`, `receipt check` and the publish
  checklist rehash and reparse the sealed record at HEAD (another job, a
  window that does not contain the run, or an edited record backs
  nothing; the refusal names the receipt and why). Receipt format: the
  `slurm_sacct` block is additive, the schema stays `comparator-receipt/2`,
  and old receipts keep their meaning and stay valid comparator receipts;
  the one change is that an unsealed Slurm claim no longer backs compute.
  Migration: run `comparator-receipt --seal-sacct R` where sacct sees the
  job (or with `--sacct-file`), commit the receipt and the record, and
  re-record it with `lean-pkg comparator NAME --receipt R --replace`.

- `comparator config`, `comparator host-check` and `formalization anchor`
  are real subcommands, each with only its own flags (they were values of a
  positional); every old argv parses as before, and a flag of another form
  is now an argparse usage error (exit 2, as before). `lean-pkg comparator`
  and `lean-pkg formalization` alone print their subcommands.
- `lean-pkg` with no command prints the newcomer page when stdout is not a
  terminal or no registry exists; on a terminal with a registry it opens the
  board as before, and `lean-pkg --json` still prints the board's JSON
  (decision 5 of the 1.0 command tree). `lean-pkg registry board` (alias
  `board`) is unchanged.
- RELEASING.md: renamed commands and flags are permanent aliases, never
  deprecated; a deprecation removes behavior only, and lasts at least two
  minor releases and 60 days, whichever is longer.

### Fixed

- `receipt check` passes a tag on an evidence commit that refreshed
  `formalization.yaml`. Such a commit must refresh it (the file cites the
  receipt, so it cannot be in the bound commit), and the strict rule failed
  it ("differs outside .lean-receipts/: [formalization.yaml]"), so no
  published commit carrying receipts could pass without
  `--docs-descendants`. The check now applies `gate`'s own exemption
  (derived keys only, compared as YAML data) with no registry, to
  `formalization.yaml` at the package root, which must be tracked at the
  bound commit; a change to a kept key, to any other non-receipt file or to
  a build input still fails. The `binding` line, an `exemption:` line and
  the JSON `exemptions` list say when it was applied.
- `receipt check` no longer fails a comparator runner record named for the
  commit (`<c12>-comparator-stages.json` with `schema: comparator-stages/1`,
  and the runner's other record schemas): it is a `skip` line, and is listed
  in JSON `skipped_records`. Only an exact record `schema` on a file that is
  not receipt-shaped is skipped; any other non-receipt JSON named for the
  commit still fails, and the message now gives the naming rule
  (docs/receipts.md, "Naming rule for `.lean-receipts/`").
- `receipt check` names files by their package-relative path: the
  missing-log refusal (and any other message naming a file of the private
  clone) printed the clone's temporary directory, which is gone when the
  command ends.
- `comparator-receipt --seal-sacct` compares the node again: since host
  labels, every receipt carries `host_label`, so the seal had skipped the
  node check. A receipt's `h-` host label is now compared with the label of
  the sacct `NodeList` entry (or of its first DNS label), and a mismatch
  refuses; an operator's `--host-label` and a node range are still not
  compared, and an older receipt's host name is compared by name.
  docs/trust-model.md no longer lists the `coverage.yaml` row twice.
- Soundness: a lower-tier receipt whose sealed verify log
  (`<c12>-<job>-verify.redacted.log`, or its `.gz`) is missing or
  unreadable is now refused instead of accepted with `· report_sha256 not
  checked`: by `gate` and `gate --check`, and by every consumer of a
  recorded receipt, which used to skip the log entirely: the claims ledger
  (new code `report-log-missing`, class unknown, so `promote` refuses),
  the promote checklist (which also needs the log committed),
  `publish`'s evidence list, `next` (blocker `invalid-receipt`),
  `comparator` and `comparator --check`, `palomar prepare`, and `index add`
  / `index check` (the log must be committed at the pin or an
  evidence-only descendant). The refusal names where it looked and the
  path to restore the log to (docs/receipts.md, "Restoring preserved
  evidence"); there is no bypass flag. A package gated with such a receipt
  stays recorded, but its ledger is no longer `ready` until the log is
  restored byte-exact (or a new run is gated).
- `lean-pkg --version` and `doctor` probe an editable checkout with `git
  --no-optional-locks status`, so they no longer rewrite its `.git/index`
  (a stat refresh) and change a file a caller may have hashed.

- Docs: the workflow diagram (`docs/assets/workflow.svg`) covers both
  product tracks. `new` forks into Track P (anchor the paper, a row per
  numbered result, *Not formalized*) and Track L (`kind: library`, *Main
  results*, no manuscript); both rejoin the seven shared steps of the sample
  workflow, drawn once, with the verification page before the promotion dry
  run; after `--yes` the path forks again (Reservoir, Palomar, Zenodo and the
  citation in the paper; or a version tag, a Reservoir listing and Mathlib
  PRs). 1.0 names are noted where they differ (`new --kind` and `verify` not
  yet shipped, `publish --yes`). A vertical layout, legible at phone width;
  shown on the sample workflow page and in docs/design/two-tracks.md.

- The 1.0 command tree, stage 1 (docs/design/1.0-command-tree.md, accepted
  2026-10-17). New canonical spellings: `lease claim|renew|release|list`,
  `registry init|migrate|validate|audit|board|wiki`, `repo move NAME PATH`
  (the same as `update NAME --path PATH`), `comparator attach NAME`,
  `formalization render NAME`; flags `--doi-track` (`record`, `update`),
  `--receipt-commit` (`receipt slurm|systemd`), `--url` (`register`,
  `update`, `index add`), `--repo` (`index check`, `search`,
  `comparator config`), `--target-repo` (`report`) and
  `registry audit --write`. Every old spelling is a permanent alias: it
  parses to the same namespace, with the same output and exit code, and in
  text mode prints one stderr note after the command's own messages
  (`note: 'lean-pkg claim' is now 'lean-pkg lease claim' (the old spelling keeps working)`);
  `LEAN_PKG_NO_ALIAS_NOTE=1` silences it and `--json` never prints it. The
  alias table is `lean_pkg.command_tree`; `lean-pkg help aliases` lists it.
- `lean-pkg help start`: the newcomer page, the five verbs (`new`,
  `verify`, `status`, `page`, `publish`) with one line each and the paper
  and Lean-package tracks as two columns; a verb or flag not in this release
  is marked and named with what to run until then.

- The `status` command page documents `scope.product` (added in 0.10.0;
  the entry was lost when the command reference was split into pages), and
  docs/design/two-tracks.md shows each track's path with the commands of
  0.10.0, where `new` scaffolds a library only.
- Privacy: `comparator-receipt` no longer writes the machine's host name into
  the receipt, which is committed into the package repository and goes public
  with it. `host`, the host in `job_id` (`local-<host>-<pid>-<stamp>`) and in
  `host_policy` (`Slurm job J on <host>`, `host <host> listed in ...`), this
  host's name in `COMPARATOR_RECEIPT_BUILD_SOURCE`, and the runner's output
  now name the host by its label: `h-` and 12 hex digits of the SHA-256 of
  the lower-cased host name, the label `receipt systemd` already publishes
  for the same host, or the operator's `--host-label`. `host_label` is now
  always written (before, only with `--host-label`). The schema stays
  `comparator-receipt/2`: no validator reads these fields' values, and
  receipts that name the host still validate. `COMPARATOR_RECEIPT_ALLOWED_HOSTS`
  accepts a host's name (any case) or its label; a refusal names the label.
- `public-safety` reports a committed comparator receipt that names its host
  (written by lean-pkg 0.10.0 or earlier without `--host-label`), in the tree
  or the history, as the blocking `receipt-raw-host` hit, read from the
  receipt's own `host` field. Before, such a receipt was caught only when the
  host name was also a registry-derived user or workspace name. An `allow:`
  line matching the name exempts it. docs/comparator.md ("Host policy") says
  what owners of already-committed receipts can do.

### Changed

- `lean-pkg page`: the verification page is written for mathematicians,
  after Palomar's entry pages (docs/design/page-for-mathematicians.md). It
  opens with one line telling the reader which statements to compare by eye
  ("Lean has checked every step ...; that comparison is yours"), then gives one
  block per result: verified or not, the paper's result, the Lean statement
  copied from the source at the gate-bound commit (the Challenge module when
  the comparator compared it; a link when the statement cannot be read
  reliably), the hypotheses in words, the definitions a person signed off, the
  axioms. *What the checks establish* says in plain words what Lean and the
  comparator checked and what no tool checks; the receipts, hashes, commits and
  reproduce commands move to a final *How this was checked*. lean-pkg's
  internal words ("lower-tier", "evidence-only descendant", rule numbers, stage
  names) no longer appear on any output. The HTML file takes a serif face and a
  narrower measure; it still carries no script and no external asset. Every
  published page is stale under this version: run `lean-pkg page NAME --write`
  (and `--site`/`--html` if you ship them) once, and commit the result.
  `receipt check` reads the page in both wordings, so a page published
  with 0.10.0 or earlier is still checked.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23441261](https://doi.org/10.5281/zenodo.23441261)

## [0.10.0] - 2026-10-17

### Added

- `lean-pkg receipt check --repo DIR --commit X [--at REF] [--docs-descendants] [--json]`:
  a registry-free receipt verifier for an outside referee. On a private clone
  of DIR it runs `gate`'s and `comparator`'s own validators on the receipts
  under `.lean-receipts/` that bind X, with no registry, no network and no
  Lean run: the binding of the published ref (evidence-only descendants;
  docs-only ones with `--docs-descendants`, the referee's choice, printed),
  the pins against `lean-toolchain` and `lake-manifest.json` at X, every
  SHA-256 (configurations, comparator logs, the redacted verify log, the
  additive evidence keys, the olean manifest record), the claims at X, the
  comparator configurations naming every reusable theorem claim,
  `coverage.yaml` (R11) and the README page block against the receipts. One
  verdict per check (`--json`: all of them); exit 0 only when none fails.
  docs/trust-model.md "Re-verify a page yourself" now uses it in place of a
  scratch `index add`; docs/receipts.md has the table of checks.
- Docs: open governance. GOVERNANCE.md (roles, including what the AI
  operations agent may and may not do, how decisions are made, how a second
  maintainer is added); a design-proposal process for schema, command-removal
  and trust-model changes (docs/proposals/README.md and its template);
  CONTRIBUTING.md now covers the `make` targets, tests, goldens, public
  safety, CHANGELOG entries, bug reports and how a field report becomes pull
  requests; SECURITY.md routes reports, a false "verified" first among them,
  through the repository's private security advisories; issue templates for
  field reports and proposals, and a pull-request checklist that mirrors
  CONTRIBUTING.md. The bug and field-report templates ask which track the
  reporter is on: a paper, or a Lean package (a Mathlib contribution or a
  public GitHub repository with no manuscript).
- docs: `docs/trust-model.md`, the published trust model. One table says what
  each artifact certifies and does not (lower-tier, Slurm, systemd and
  comparator receipts, the olean manifest, the definition-hole sign-off,
  `coverage.yaml` and R11, the page, the index entry, Palomar, publication
  holds) and whom it trusts; then the trust chain, the threats covered and the
  ones where lean-pkg relies on honesty (validation never re-runs Lean; a
  `slurm-<J>` job id cannot be corroborated from outside the cluster), and
  "Re-verify a page yourself": clone, check the pins, check the receipt
  hashes with `index check` through a scratch index, rebuild, and re-run the
  comparator, tested end to end on a small package with no registry. Linked
  from the index, receipts, page and index docs.
- `lean-pkg new NAME`: scaffold a minimal Lean 4 package in a new (or empty)
  directory and `git init` it. It writes the getting-started template
  (`lean-toolchain`, `.gitignore`, `lakefile.toml`, `MOD/Challenge.lean`,
  `MOD/Solution.lean`, `comparator.json`; byte-identical for `my-proof`, held
  together by a test) plus `MOD/Axioms.lean`, `claims.yaml`, `coverage.yaml`
  (`kind: library`), `CITATION.cff`, `LICENSE` (`--license Apache-2.0|MIT`), a
  `README.md` with the lean-pkg credit, and `verify.sh`, a lower-tier check
  whose log `receipt systemd --run` accepts. `--module`, `--dir`, `--author`,
  `--no-mathlib` (core Lean; `verify.sh` logs `mathlib-rev: none`). Nothing is
  committed, fetched or built, and no registry is read or written. A
  non-empty target and a bad name are refused before anything is written.
- docs/quickstart.md: from `pip install` to a verified page on one's own
  machine with no lab account, for a new package and for an existing one,
  with expected output; lab-only steps are marked optional. Linked from
  README.md and docs/index.md.

- `status`: the `scope:` block names the product the page certifies,
  `product: library` or `product: paper`, read from `kind` in `coverage.yaml`
  committed at HEAD (paper when the key is absent); `--json` adds
  `scope.product` {kind, source, note}. With no committed or readable file it
  says `not declared` and why, and never refuses. It is not the record's DOI
  `track`, and nothing is stored in the record.
- docs/design/two-tracks.md: the two product tracks, a formally verified
  paper (Track P) and a reusable Lean library (Track L). Maps every module to
  the shared core or to one track, gives each track's end-to-end path and
  success gate, and a prioritized, sized gap list (Mathlib readiness,
  per-declaration upstreaming, API diffs and versions for libraries; version
  of record, submission bundle and referee re-verification for papers). The
  site index gains a "Choose your track" section.

- `lean-exercise` for course use (docs/exercise.md, "Course use").
  `--project DIR` allows `import Mathlib...` when `DIR` is a Lake project
  whose `lean-toolchain` and `lake-manifest.json` pin Mathlib and whose
  Mathlib is already built: the throwaway project requires the same pinned
  dependencies and links to the project's packages, which a
  `COMPARATOR_BWRAP` wrapper binds read-only into every `lake comparator`
  sandbox; the wrapper also drops the sandbox's network, so judging never
  downloads. Without `--project` an `import Mathlib` is still refused.
  `--forbid PREFIX` and `--forbid-exact NAME` (repeatable) reject an accepted
  theorem whose proof depends on a named constant, with the new verdict
  `forbidden_constant` (`constant`, `constants`): computed on a sandboxed
  `leanexport` of the built Solution, following the Solution's own
  declarations (helpers, private lemmas, auxiliaries) so a helper cannot
  launder a dependency (`--forbid-scope all` follows library constants too);
  constants of the statement are never reported, and a failed check is a
  `tool_error`. `lean-exercise batch --solutions DIR --csv FILE --logs DIR`
  judges every `*.lean` file of a directory into one CSV row per file
  (identified by its file name only) and one log per file, JSON schema
  `exercise-batch/1`; `--no-sandbox` is refused in batch mode.
- Compute site profiles (`site-profile/1`, docs/sites.md): a site a page may
  credit is now a YAML file naming the site, its verbatim acknowledgment and
  link, a README pattern and its scheduler. A package can commit its own
  under `lean-pkg-sites/<name>.yaml` (read at HEAD, so every machine renders
  the same page) and name it in `coverage.yaml` `compute`; the rule is the
  Easley rule for every profile: the sentence only with every listed job
  backed by a committed receipt of the site's scheduler, and `page --check`
  fails on an unbacked mention. A package profile may not reuse a built-in
  name; a malformed one refuses `coverage check` and `page`; `x-NAME`
  extension keys are tolerated and never read. `page --json`
  gains `sites: {NAME: {backed, jobs}}` (the `easley` key is kept). Design
  note, with the lab-coupling audit and the GitHub Actions compute receipt
  design (not implemented): docs/design/sites-and-ci-receipts.md.

- A command reference on the docs site, `docs/commands/`: one page per
  top-level `lean-pkg` command (subcommands as sections) and one each for
  `comparator-receipt`, `lean-exercise` and `lean-pkg-extract`, with an index
  grouped by purpose and a newcomer path. Each page has the purpose, a usage
  line, every argument and flag with its default and choices, the exit codes
  of `lean-pkg help exit-codes`, the `--json` keys of the golden contract, the
  per-command notes and examples. The pages are generated from the argparse
  parsers by `scripts/command_docs.py` (`make docs` runs it), so they follow
  any change to the command tree; the hand-written parts live in
  `docs/_commands/` (`examples.yaml`, `groups.yaml`, `intro/`). Examples cover
  the newcomer path and the most-used commands (init, register, claim,
  release, status, next, receipt slurm and systemd, gate, comparator,
  comparator-receipt, coverage check, page, publish, promote).
  `tests/test_command_docs.py` fails when a committed page differs from the
  generator's output, when an example no longer parses with the real parser
  or runs another command than the one it is filed under, and when a link or
  heading anchor from the reference does not resolve; a command without an
  example is a warning. `docs/cli.md` is now the overview of the global
  flags, committed mode, leases, the package record and the exit codes; its
  per-command rows moved, unchanged, into the command pages.

### Changed

- Refactor, no behavior change for existing packages: the Easley
  acknowledgment, link and README pattern moved from code to the built-in
  profile `site_profiles/easley.yaml`, and the page and coverage code read
  every profile alike; no source module names a site. Every rendered byte,
  refusal and check result of an existing package is unchanged (the existing
  tests pass unmodified).
- `page`: the public page no longer prints the line `lean-pkg registry
  status: ...`. The registry status is mutable (promote changes it) while
  the page is committed at one commit, so the line went stale on promote and
  forced a re-render; it stays in `lean-pkg status` and the JSON outputs.
  Re-render a page made by 0.9.0 or earlier (`lean-pkg page NAME --write`):
  `page --check` reports the old block as stale.

### Fixed

- `lean-pkg llms` (and llms.txt) printed the `status` line twice since the
  merge of `lean-pkg new`; the command reference's `new` page now carries the
  full form table, both examples and the quickstart link from the index.
- `page` and `coverage`: a `comparator-receipt/2` receipt, what
  `comparator-receipt` writes, is now listed in the page's Evidence table, and
  one run inside a Slurm job (its `host_policy` names the job) backs that job
  for the Easley acknowledgment. Both used to recognise only schema 1, so a
  current comparator receipt was missing from the table.

- `claims mark --from-comparator`: when theorem names match no claim (or
  only some), the output now states the matching rule. A name covers a claim
  only when it ends in the claim's whole fully qualified `decl`: the decl
  itself, or `<Prefix>.<decl>`. A name that differs from exactly one claim's
  decl only in its leading namespace component gets a hint naming that decl
  and the covering name. For example `ChemoAudit.Hopf.thm` for the decl
  `Chemo.Hopf.thm`, the root replaced by the prefix, should be
  `ChemoAudit.Chemo.Hopf.thm`. Before, 83 such names reported `0 claim(s)
  covered` and nothing said why. When every hint has the same shape, one
  line says so. The `claims ledger` detail of a `no-comparator-config`
  claim, `comparator config --coverage` and the R11
  error of `coverage check` / `page --check` carry the same hint. A hint is
  never applied and credits nothing: the rule itself is unchanged, and every
  consumer still uses it. A name with a different suffix gets no hint. JSON:
  `claims mark` adds `rule` and `hints[]` {name, decl, shape, rename_to,
  hint}, and `--coverage` adds `hints[]`. docs/comparator.md, "How a theorem
  name maps to a claim"; docs/page.md R11.

- `page`, `kind: library`: lean-pkg's own wording on a library page no longer
  uses the word *manuscript* ("Library: each row below is a main result of
  the library ..." in the README block, verification.md and the HTML file;
  "Library: each row is a main result of the library." in coverage.md), so a
  package whose `.lean-pkg-private-patterns` blocks that word (or *private*)
  can write its page. A paper page keeps its wording.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23439415](https://doi.org/10.5281/zenodo.23439415)

## [0.9.0] - 2026-10-17

### Added

- coverage/1 `kind: library`: a reusable library with no manuscript of its
  own (an adopted standalone package, say) can now adopt the verification
  page. Its rows are the library's main results (`title`, `claims`, optional
  `note`), each named by its Lean declarations; `manuscript`,
  `nothing_excluded` and a row's `paper`, `class` or `inputs` are refused, so
  a library page never claims a paper. As for a paper, every theorem the
  recorded comparator receipt compares must be a claim some row names, and
  an Easley sentence still needs `compute` backed by a committed `slurm-<J>`
  receipt. The page shows a *Main results* table instead of the paper map and
  *Not formalized*, and names no manuscript in the capsule, the trust
  footnote or the citation. `formalization anchor` refuses to bind a library
  coverage to an e-print and `claims rebase` leaves it alone. The optional
  top-level `kind` defaults to `paper`, so every existing coverage/1 file is
  valid and validated as before (an `unposted` manuscript still needs
  `--allow-private-manuscript`); no migration is needed. An older lean-pkg
  refuses the new key, as it does `eprint_sha256`. JSON: `coverage check` and
  `page` carry `kind` (`paper` or `library`); for a library `manuscript` and
  `counts` are null. docs/page.md, "A library with no manuscript".

### Fixed

- `index check` / `index add`: the tag and the evidence commits are now bound
  by the same rule as `gate`, `ledger`, `promote`, `publish` and
  `comparator`. A package whose registry record opts in
  (`docs_descendants: true`) may have its release tag on a docs-only
  descendant of the pin, for example README.md or coverage.yaml committed
  after the receipts. `index check` refused that tag ("tag is neither the
  pin nor an evidence-only descendant") although `publish` accepted the same
  HEAD. The opt-in is read from the registry record with the entry's name
  and repository, never from the package repository. Without it nothing
  changes: the evidence-only rule binds, and the refusal now names the
  docs-only route when that rule would admit the tag. A build-input change
  (a `.lean` file, a lakefile, `lake-manifest.json`) is refused either way.
- `publish --dry-run`: the `page cannot be rendered` line now carries the
  reasons, not only the count line of a multi-line refusal (it showed
  `coverage.yaml at HEAD: 1 problem(s):` and nothing after it). JSON
  `page.problems` lists every reason.
- `page` / `coverage check` / `publish --dry-run`: an Easley `compute` job
  `slurm-<J>` with no Slurm receipt now names the committed receipt whose
  `job_id` is the bare number `<J>`, if one exists. It says that a bare
  number is not accepted as a Slurm job and points at `lean-pkg receipt slurm
  --job <J>`. A bare number still never backs the sentence. Only `slurm-<J>`
  does, or a comparator receipt whose `host_policy` names Slurm job `<J>`.
- `publish --dry-run`: for a package without a page whose README has an
  unbacked Easley sentence, the line names the docs-only opt-in
  (`update NAME --accept-docs-descendants`) when the package lacks it. That
  opt-in lets README.md and coverage.yaml be committed after the gated
  commit. The ✗ is unchanged. docs/page.md describes this route for
  adopted repositories.
- `gate` / `gate --check` / `comparator`: `comparator log missing: <rel>`
  now names the package checkout and the absolute path tried, says that
  comparator logs resolve relative to the checkout only (never beside the
  receipt, unlike the redacted verify log), and points at hash-checked
  restoration (field report #5). Same refusal, same exit code; no new
  lookup. docs/receipts.md "Restoring preserved evidence" contrasts the two
  lookup rules and gives a copy that restores each `configs[].log` from a
  preserved folder only when its bytes match `log_sha256`, never
  overwriting.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23437667](https://doi.org/10.5281/zenodo.23437667)

## [0.8.0] - 2026-10-17

### Added

- Headline comparator configuration (Palomar follow-up item 5): a
  configuration naming the paper's main results, declared by
  `lean-pkg formalization NAME --headline-config PATH` (`--write` records
  it), the registry field `headline_config` (`lean-pkg update NAME
  --headline-config PATH`, `''` clears) or the convention
  `comparator.headline.json`. Palomar's six keys only. `formalization.yaml`
  `status.main_results` then lists its theorems only, while the receipt and
  the gate keep binding the full comparison. Subset rule against the
  gate-bound comparator receipt validated at HEAD: every name covered (the
  `--coverage` rule) by a receipted configuration with the same Challenge and
  Solution modules, every definition hole signed in `lean-pkg-signoff.json`
  by such a configuration (the headline's own entry first; a main
  configuration's sign-off covers the same hole in the same modules); else
  refused, naming them. No receipt validating at HEAD: not applied, a
  warning, the old behaviour. `palomar check` runs the configuration checks
  on it and adds `comparator.headline_uncovered` (error) /
  `comparator.headline_unjudged` (warn), JSON `headline`; `palomar prepare`
  bundles it under `configs/` and README.txt names it for the main-results
  entry (Palomar: one configuration per submission). `formalization --json`
  gains `headline`. docs/comparator.md#headline-configuration-the-papers-main-results

- `comparator host-check --routes [--json]`: host and cluster planning
  before `sbatch` (field report #5). Per route (`judge`: `lake comparator`
  in `bwrap`; `prepare`: `comparator-receipt --prepare`; `transfer`: build
  here, check the copied oleans with `--verify-oleans`, judge on a host
  that passes `judge`), supported yes/no with the exact reason and the
  recommended command lines; executables resolved like
  `type -P` (the `receipt slurm --template` tool list read from the
  template), locale (a set locale that is not installed warns: the stderr
  warning a strict receipt refuses), `ulimit -n` and `/proc/sys/fs/file-nr`
  with the `LEAN_NUM_THREADS=3` advice when tight, CPU affinity count and
  the cgroup v1/v2 memory limit. Additive JSON keys (`routes_schema`
  `host-routes/1`); read-only, no network; never an unsandboxed route.
- `comparator-receipt` keeps earlier attempts. Before a run replaces an earlier
  run's stage files (it reruns the setup, or reruns the comparison after an
  earlier comparison, estimate or failure), it copies them to
  `comparator-stages/attempts/NNN/`: `stages.json`, the stage logs, the olean
  manifest, the partial report and the per-unit files. The copy gets an
  `attempt.json` (schema `comparator-attempt/1`: `n`, `reason`, `commit`,
  `started_at`, `finished_at`, `failed_stage`, `verdict`,
  `olean_manifest_sha256`, and the sha256 of each kept file) and is made
  read-only. Before this, a rerun overwrote `stages.json` and cleared the logs
  of the failed run. Numbers are zero-padded and never reused (`attempts/NEXT`
  survives a deleted attempt). lean-pkg never deletes an attempt or reads one
  back: resume, the slot cache and setup reuse read the current stage files,
  `--from-prepared` or `--evidence-dir` pointing into an attempt is refused,
  and receipts bind the current run only. A reused `--prepare` setup carries
  over without an attempt. `stages.json` gains `started_at`.
  `comparator-receipt --attempts [DIR] [--json]` lists the attempts read-only
  (exit 1 when a kept file changed or went missing). Nothing prunes attempts
  automatically; docs/comparator.md (Attempts) shows how to prune by hand.
- `palomar port-modules NAME [--dry-run | --write] [--agent A]`: the
  mechanical port of a package's tracked `.lean` files to Lean's module
  system, which Palomar requires. A dry run by default: from git objects at
  HEAD, a per-file report and a unified diff (`module` first, after ordinary
  comments; `import X` to `public import X`, `meta import` to
  `public meta import`, never `public import all`; the body in
  `public section` ... `end`, with no `end` when a scope stays open).
  Module-headed files are skipped, so a second run is a no-op; `prelude`
  files are refused with a reason. Flagged for review, never auto-fixed:
  definitions another file unfolds (`@[expose]`), `private` declarations,
  `#eval`/`native_decide`/`initialize` (`meta import`), imports of a
  non-module, unbalanced scopes. `--write` applies the plan to a clean
  working tree only, never commits and never writes the registry, then
  prints the follow-ups (`lake build`, `palomar check`, a new gate for a
  gated package). The rules were checked on Lean v4.35.0-rc2, and a test
  ports and builds a multi-file project on that toolchain when installed.
  `palomar check` names the command in the fix of `source.module_required`.

- `receipt slurm --template`: an exact-runtime preflight before any tool
  runs (field report #5). The wrapper sets `LC_ALL=C LANG=C PYTHONUTF8=1`
  (an `#SBATCH --export` line for the job's own shell and an `export`), so
  an inherited locale the node lacks no longer puts a warning on the job's
  stderr, and probes every executable it needs with `type -P` (host tools,
  the first word of each command run under `$RUN`, `lean` beside `lake`,
  plus `EXTRA_TOOLS` / `RUN_TOOLS`), failing the job before the work when
  one is missing. The log gets a `runtime-preflight: ok (...)` line. The
  receipt's stderr check is unchanged: nothing is filtered or waived.
- `gate` / `gate --check` / `comparator`: a relative `--receipt` or
  `--comparator` path that does not exist from the cwd but exists under the
  package checkout (or `--check --repo DIR`) is resolved there, announced on
  stderr, as a check line and in the additive JSON `resolved_paths[]`
  (field report #5). A path that exists as given is used as given, and
  another matching receipt is never picked. A path found nowhere is refused
  naming the caller's cwd, the checkout, both paths tried and how to pass
  it; `gate --check --agent` explains that `--check` takes no lease.
- docs/receipts.md, "Recollecting a finished job": the collection barrier
  (collect, atomic terminal marker, each expected role exactly once, full
  hash, byte and source/job readback, then validate), composed from
  `--artifacts`, `--compress-log` and `receipt slurm --check`.
- `update NAME --withdraw-publication --reason TEXT` (#5 field report)
  records an owner's privacy withdrawal of a promoted package: refused while
  `gh` still reports the repository public (lean-pkg never changes visibility
  itself); status `public -> verified-private` (`active` when never gated),
  `visibility: private`, and a new optional record field `publication_hold`
  {reason, at, by}. The promotion history is kept (`promoted_at`,
  `promoted_commit`, the `promoted` event) and one `publication-withdrawn`
  event is added. `promote` and the promote checklist of `publish` fail while
  the hold is set, `gate`/`--regate` keep it, `next` recommends nothing to
  publish, and `audit --fix` never flips a held record public (and names the
  withdrawal when a `public` record's repository went private).
  `update NAME --release-publication-hold --reason TEXT` lifts it. `validate`
  refuses a hold on a public record. docs/lifecycle.md, "Withdrawing
  publication".
- `status NAME` adds a `scope:` block (text) and `scope` (--json, additive):
  the gated source commit, the recorded privacy and publication hold, the
  exact declarations the recorded comparator receipt compared and how many
  claimed theorem/lemma declarations they cover (never read as a whole-package
  comparison), and the claims' counts by status (counts, not percentages).
- `.lean-pkg-public-allow` (#6 field report): a committed file of `allow:`
  lines that are public on purpose; `public-safety` reads it beside the
  untracked patterns file. Inside it every allow line applies whatever its
  path scope, a line a private block pattern matches is the blocking hit
  `public-allow-private` (tree and history), and any other line is ignored
  with a warning. `release --fresh-repo` carries the patterns file's `allow:`
  lines (only those) into it, so the new repository's own scan no longer
  reports the benign hits the export allowed; an allow line holding a private
  string refuses the export (JSON `public_allow`).
- `claims mark NAME --from-comparator CONFIG.json --status reusable
  [--write]` (#6) sets the status of exactly the claims a comparator
  configuration's `theorem_names` cover (the `--coverage` rule), in the
  working copy only with `--write`, never committed, and lists the names that
  cover no claim. `claims sync` and `claims check` warn (`warnings[]`) when a
  gated package has claims and none is `reusable`, and the ledger's `unknown`
  reason for that case now names the fix.

- `comparator-receipt` olean manifest: the setup stages end by hashing the
  package's own compiled modules under `.lake/build/lib` (`*.olean`,
  `*.olean.server`, `*.olean.private`; dependencies under `.lake/packages/`
  excluded) into `comparator-stages/03-build.oleans.sha256` (sorted
  `<path> <size> <sha256>` lines) and record its digest, the `lean-toolchain`
  and the `lake-manifest.json` digest as `stages.json` and receipt
  `olean_manifest` (additive, schema `olean-manifest/1`, not validated;
  `comparator --check` and `gate --check` print it). A reused or
  `--from-prepared` setup is refused, before anything is written, when the
  oleans no longer match (a file changed, missing or new, named in the
  error), and the comparator stage rehashes before the first judge and after
  the last: any difference fails the stage, nothing written. A changed olean
  with an unchanged `HEAD`, toolchain and configuration was judged and
  receipted before. The digest also keys the per-slot cache, so a slot
  accepted against other oleans is judged again. A prepared state from an
  older version is captured at reuse (`captured` says so). A symlink among
  the compiled modules is refused. `comparator-receipt --verify-oleans [DIR]
  [--json]` is the read-only check (for example after copying `.lake/build`
  from a cluster job, against that job's evidence directory): exit 0 same,
  1 different, not recorded, or recorded for another commit.
- `page NAME --site DIR` writes `DIR/verification.md` (the full verification
  page: status, the paper-to-Lean map with every row, Not formalized, trust
  boundary, reproduce, evidence, citation, license, acknowledgments) and
  `DIR/coverage.md` (every row of `coverage.yaml` with its claims,
  declarations, each claim's ledger status, inputs and notes) for MkDocs.
  `--html PATH` writes one static HTML file holding both, with no script and
  no external asset. All outputs come from one render, carry the same bytes
  wherever they are written, pass the public-safety scan together (a blocking
  hit in any of them writes none), and follow the credits rule (the Easley
  sentence only with backing Slurm receipts). With `--check`, the files are
  compared instead and a missing or stale one exits 1 (JSON `site_files[]`).
  Never a registry write.
- `page --repo DIR` reads another checkout for one call (CI), as `next` and
  `palomar check` do. docs/page.md ships a GitHub Actions job and a Makefile
  target that run `page --check` (with `--site`); `release --fresh-repo` adds
  no generated files, so the job is copied in by hand.
- `coverage check` (and so every `page` render) enforces the rules of the
  lab's `lean-scope-page` lint that apply to a rendered page: no placeholder
  text (`FILL-ME`, `TODO`, `TBD`, `FIXME`, `XXX`), every named claim's `file`
  committed at `HEAD`, every theorem of the recorded comparator receipt the
  declaration of a claim some row names, and `judged_as.reviewer` on every
  configuration with definition holes. The trust boundary now names who
  judged each hole's body. docs/page.md maps each lean-scope-page rule to its
  lean-pkg check.
- `claims rebase NAME --from-tex OLD.tex --to-tex NEW.tex --to-aux NEW.aux`
  (#6): moves `claims.yaml` and `coverage.yaml` to a new manuscript version.
  For every label the package refers to (coverage rows, manuscript finding
  locations, labels in a citation; `--from-aux` resolves references written
  as numbers) it compares the enclosing statement or equation environment
  after a fixed, listed normalization (comments, colour macros,
  `--unwrap-macro`, `~`, whitespace, trailing punctuation) and classifies it
  `unchanged` (carried, number/page/line re-keyed from NEW.aux), `changed`,
  `missing`, `moved-into-proof`, `not-in-old`, `unsupported` or `unnumbered`.
  It never writes in place, never changes a claim status and never sets
  `fixed_in`: `--out-dir` (new or empty) gets the proposed files, a JSON and
  Markdown report with old/new excerpts, the excerpts and diffs, and a
  `MANIFEST.sha256`; deterministic. Refused: OLD.tex's SHA-256 not the
  manuscript sha256 coverage.yaml records, nor a `.tex` hash of the
  source-baseline record of its arXiv version (none recorded:
  `--from-sha256`),
  TeX that is not UTF-8 or has unbalanced environments, and a referenced
  label defined twice. Docs: prior-art.md, "Move to a new manuscript
  version", and the paper-companion guide.

- `formalization anchor NAME --arxiv <id>v<N> (--from-file E-PRINT | --fetch) [--compare-tex LOCAL.tex
  [--accept-diff REASON]] [--main-tex PATH] [--write] [--agent A] [--json]` (feature request #6): bind a
  companion to one posted arXiv version. The version is required (an unversioned id exits 2). The e-print
  comes from a downloaded file (offline) or, only with `--fetch`, from the arXiv e-print URL over HTTPS
  (60 s timeout, 64 MiB cap; the arXiv API entry of that version adds `published`/`updated`, never an
  announce date). It is read in memory, never unpacked to disk: gzip'd tar, gzip'd single `.tex` or tar;
  a PDF-only submission is refused; an absolute, `..`, link or device member, more than 5000 members or
  256 MiB unpacked refuse the archive. The record `data/source-baselines/arXiv-<id>v<N>.json`
  (`source-baseline/1`, deterministic JSON) holds the e-print SHA-256 and that of each
  `.tex`/`.bib`/`.bbl`/`.sty`, the main `.tex` (`\documentclass`), the normalised comparison with
  `--compare-tex` (differing lines are printed) and the accepted-diff reason. `--write` refuses an anchor
  nothing ties to the manuscript `coverage.yaml` is bound to (that version already, a bound `sha256` equal
  to an e-print file, or `--compare-tex` identical, or differing with `--accept-diff`), then writes the
  record, `coverage.yaml` `manuscript.version` (other lines and comments kept) and the `formalization.yaml`
  source `id`; it never writes the registry (it prints the `update --source-paper-arxiv` to run) and never
  commits. A move from another version prints the `claims rebase` command (`rebase_command`). `anchor` is
  now a reserved package name. Docs: docs/paper-companion.md, "Anchoring to an arXiv version".
- `coverage.yaml` (coverage/1, additive): optional `manuscript.eprint_sha256` beside an `arXiv:<id>v<N>`
  version; `coverage check` refuses a value that differs from the committed source-baseline record and
  warns when none is committed. An older lean-pkg refuses the key.

- `public-safety` decodes gzip content (#8): a file or history blob whose
  bytes start with 1f 8b, whatever its name, is stream-decoded and its
  decoded text scanned in place of the compressed bytes, whose printable
  runs produced chance matches (false positives) while the archive's content
  was never read. Hits carry `encoding: gzip-decoded` (location
  `path (decoded):LINE`, line numbers of the decoded text) or `gzip-header`
  (the original file name and comment). `--gzip-limit BYTES` (env
  `LEAN_PKG_GZIP_LIMIT`, default 512M, `0` turns decoding off) bounds the
  decoded bytes per file, and a 500:1 ratio guard past 16 MiB refuses a
  decompression bomb; a corrupt, truncated, over-limit or refused decode
  keeps the hits found so far, scans the compressed bytes as before and is a
  blocking `unscanned` entry of `skipped[]` unless allowed. A binary decoded
  content (a `.tar.gz`; the tar is not unpacked) is scanned through its
  printable runs and listed as `binary (gzip-decoded)`. New JSON keys
  `decoded[]` and `gzip_limit`. A `receipt --compress-log` sealed log is
  decoded and scanned like any other gzip file.
- `audit` reports Palomar readiness gaps as the warning `palomar-not-ready`
  (the `error`-gap count, codes and `lean-pkg palomar check NAME`; JSON
  `palomar {errors, codes, commit, command}`), only for packages aiming at
  Palomar (`upstream_target: palomar` or a recorded `palomar` entry; not
  `scratch`, `archived` or `upstreamed`). Other packages, and packages with
  `warn` gaps only, stay quiet.
- `comparator config --migrate-signoff PATH [--write]` moves a
  configuration's deprecated inline `judged_as` and `lean_pkg_scaffold` keys
  into `lean-pkg-signoff.json` (dry run by default; no registry). It never
  changes the Palomar keys or their values, refuses an inline sign-off that
  fails the rule or a conflicting sidecar entry, and says that the file's
  bytes change, so a gated package needs a new comparator receipt.

### Changed

- `palomar prepare` refuses (exit 1, nothing written, `--dry-run` too) when
  `palomar check` finds any `error` gap at HEAD, listing each with its fix;
  `warn` gaps print as warnings and never block. JSON adds
  `palomar_check {ready, commit, errors, warns, codes, command}`.
- Comparator configurations now hold only Palomar's six keys. The
  definition-hole sign-off and the scaffold's TODO markers live in a sidecar,
  `lean-pkg-signoff.json` at the package root (schema `lean-pkg-signoff/1`,
  strict; keyed by configuration path and definition name; each sign-off has
  `reviewer`, `date` and a `judged_as` text, and `config_sha256` binds it to
  the configuration's bytes, so a changed configuration invalidates it). The
  receipt runner, `comparator-check.sh`, the receipt validators,
  `formalization`, `coverage check` (R12), `page`, `comparator config
  --coverage`, `--from-claims`, the claims ledger and `palomar check` read it.
  The runner records the sign-off in the receipt as `signoff`, which
  validators require to equal the sidecar. Configurations that still carry
  `judged_as` or `lean_pkg_scaffold` keep working for lean-pkg's own checks,
  with a deprecation warning naming the migration command; `palomar check`
  still refuses them, now with that command as the fix. `--from-claims`
  refuses to write to such a configuration until it is migrated.

### Changed

- `page`: text from data (titles, notes, inputs, the summary, authors) is
  written inert in the README block too: `&`, `<` and `>` as entities and the
  Markdown markup characters backslash-escaped, so a note can no longer open
  a tag or a link. A README block rendered by 0.7.54 from such text reads as
  stale once; render it again with `page NAME --write`.

- The project template in docs/getting-started.md ("Start from scratch") and
  the smallest Challenge/Solution pair in docs/comparator.md are written in
  Lean's module system, which Palomar requires of every tracked `.lean` file:
  `module` first, `public import Mathlib`, the theorems inside
  `public section` ... `end` (`lake comparator` cannot export a private
  theorem of a module), and `@[expose]` for a shared definition a proof
  unfolds. The template builds and passes `lake comparator` on Lean
  v4.35.0-rc2, and `palomar check` finds no source gap in it; a new section,
  "The module header", explains each line and the form for older
  toolchains. `lean-pkg init` writes only the registry and its event log and
  lean-pkg scaffolds no `.lean` file, so the FAQ no longer plans
  "module-headed files from `lean-pkg init`".

- Versioning policy (RELEASING.md, "When to tag"): while 0.x, a release
  with any `### Added` entry, an on-disk format change (always with a
  migration, named under `### Changed`) or a roadmap milestone is a minor;
  a patch holds only `### Fixed` entries and docs. The next release is
  0.8.0. The section also states the criteria for 1.0.0 (a final command
  tree, versioned formats with migrations, the golden CLI contract as the
  public API, a written deprecation policy, use in practice) and SemVer
  proper after it. `make cut-release` step 0 warns, without refusing, when a
  patch version is requested while `## [Unreleased]` has an `### Added` or
  `### Changed` section, and prints the suggested minor version.

### Fixed

- `lean-exercise` reads module-headed files: the import rules now cover
  `public import`, `meta import` and `import all` (only a line starting with
  `import` was read, so `public import Mathlib` or `meta import Challenge`
  passed the checks and `import all Init` was refused as a module named
  `all`), and a `public def` (or `public structure`,
  `public instance`, ...) in the Challenge is refused like any definition
  (it was judged, and accepted). A private theorem of a `module` Challenge
  is a `tool_error` ("the Challenge does not export this theorem"), not the
  learner's `missing`, and a `missing` in a `module` Solution names the
  private default (`public section` or `public theorem`).
- The Lean declaration scanner behind `search`'s declaration fallback,
  `comparator config --from-claims` (qualified names) and `lean-exercise`
  reads the module-system modifiers `public` and `meta`: a `public theorem`
  or `public meta def` was not seen as a declaration.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23433385](https://doi.org/10.5281/zenodo.23433385)

## [0.7.54] - 2026-10-16

### Added

- `claims/1` accepts two optional claim keys for what a formalization finds in
  the manuscript without any statement being wrong (#6): `manuscript_findings`
  (each finding exactly `id`, `kind` `misprint`|`proof-gap`, `location`
  {`label`, `tex_line`, `page`}, `summary`, `lean_evidence`, `fixed_in`
  null|`arXiv:<id>v<N>`; ids unique in the package) and `statement_basis`
  (`corrected` is required on a claim with a misprint, and refused without
  one). `claims check`, `claims sync` and `gate` validate them and look up
  every `lean_evidence` declaration like `decl`; the ledger reports a missing
  one as `finding-evidence-missing`. `claims ledger` lists the findings per
  claim and sums up what the formalization found (open vs fixed);
  `publish --dry-run` and `palomar prepare` print that summary in one line
  and carry it as JSON `manuscript_findings`. No status changes. A claims
  file without the keys normalizes, caches and digests exactly as before; an
  older lean-pkg refuses a file that uses them (unknown keys).
- `palomar check NAME [--rev REV] [--config PATH] [--rules FILE] [--repo DIR] [--json]` (feature request #6):
  read-only, offline Palomar readiness at one commit (default the gate-bound commit, else HEAD; git objects, never
  the working tree). Lists every gap as `{code, severity, paths, detail, fix}` against Palomar's mechanical rules,
  pinned at PalomarSubmission `d4e41c1d5b0d` (committed 2026-10-05, read 2026-10-16; `--rules FILE` takes a newer
  `browser-preflight-policy.json`): a `module` header in every tracked `.lean` file of the repository, with the
  exact list of files without one; the 10,000-line cap; no `.lean` symlinks; the toolchain floor v4.35.0-rc2; a Lake
  configuration and no submodules; comparator configurations with only Palomar's six keys (so `judged_as` and
  `lean_pkg_scaffold` are gaps), standard axioms, tracked module sources and a Challenge within 1,000 lines and
  100 KiB; `formalization.yaml` tracked, v0.4-valid, without placeholders and with Palomar's metadata minimum; one
  root licence file matching `license_spdx`; a public GitHub repository with the commit pushed (warnings). Exit 0
  ready, 1 error gaps, 2 usage. Rules, source and date: docs/faq.md, "Palomar readiness".
- `gate --check` and `publish --dry-run` print a `palomar:` warning with the error-gap count and the
  `palomar check` command when the check finds gaps (stderr for `gate --check`, a `WARN` checklist item for
  `publish`); additive JSON `palomar_check` {ready, commit, errors, warns, codes, command}. Never a refusal.

- `receipt slurm --preflight-deps --deps-tar T` (or `--deps-dir D`) `[--commit SHA] [--entries GLOB]...`: before
  submitting a job, check that the staged dependency cache holds every external module the verifier's own entry
  files import, not only the build target's cone (field report #5: a DEPS_TAR built for the library passed
  `lake build`, then the audit file's `import Mathlib` failed on the missing `Mathlib.olean`). The import closure of
  the entry files committed at SHA is followed through the package's modules and the dependencies' sources in the
  cache; every external module needs its `.olean` and `.ilean` there, and every manifest git package must be at
  its pinned rev. Fail-closed, read-only (the tarball is read in one pass, never extracted), exit 0/1, `--json`.
  The template's comment on DEPS_TAR names it; every check inside the job is unchanged.

- `lean-pkg coverage check NAME [--file PATH] [--allow-private-manuscript]`: the paper-centric coverage file
  `coverage.yaml` (schema `coverage/1`, in the package directory): a citable manuscript version (`arXiv:IDvN` or
  `{repo, commit, sha256}`; `unposted` only with the flag, which marks the output), a one-line summary, one row per
  paper result with its class (`same-assumptions`, `inputs-supplied` with named inputs, `outside`) and the claim ids
  of `claims.yaml` at `HEAD`, a non-empty `outside` set or `nothing_excluded: {reason}`, and an optional `compute`
  declaration whose jobs must be Slurm receipts committed under `.lean-receipts/`. Strict: exact key sets, closed
  enums, duplicate keys refused. Read-only; exit 0/1 (docs/page.md).
- `lean-pkg page NAME [--write | --check | --out PATH]`: the README verification section, rendered between
  `<!-- lean-pkg:page:begin -->` and `<!-- lean-pkg:page:end -->` from `coverage.yaml`, `claims.yaml`, the claims
  ledger (a row says *verified* only when the ledger closes every claim it names), the receipts committed under
  `.lean-receipts/` (allow-listed fields only: never hosts, paths or user names), `lean-toolchain`,
  `lake-manifest.json`, `CITATION.cff` (authors required) and the registry: status capsule, paper-to-Lean map, Not
  formalized, trust boundary, reproduce, evidence, citation, license and acknowledgments. The acknowledgments always
  carry the lean-pkg credit with the concept DOI, and carry the Easley sentence only when `coverage.yaml` declares
  `compute: [{cluster: easley, jobs: [...]}]` and every job is a committed Slurm receipt (receipts record no cluster
  identity). Deterministic; the public-safety scanner and the package's `.lean-pkg-private-patterns` run over the
  block, and a blocking hit refuses. `--write` replaces only the marked block (hand prose outside it is untouched),
  never commits and never writes the registry. `--check` exits 1 when the block is missing or stale, the lean-pkg
  credit is missing, or the README mentions the Easley Cluster without a backing receipt (docs/page.md).
- `publish NAME --dry-run`: one checklist line for `page --check` (a WARN while the package has neither
  `coverage.yaml` nor a page block, a failure for an unbacked Easley sentence); additive JSON key `page {status,
  adopted, problems}`.

### Changed

- docs/paper-companion.md: the coverage map is `coverage.yaml` rendered by `lean-pkg page`, no longer a hand-written
  `COVERAGE.md` table.

### Fixed

- Docs-only and evidence-only descendant rules: a committed Lake build cache or compiled artifact is now refused
  (field report #5). With `docs_descendants` on, a descendant that force-added `.lake/build/lib/lean/X.olean`, a
  `.trace` or `.hash` under `.lake/`, `.lake/packages/...`, a nested package's `.lake/`, or a top-level `Foo.olean`
  was admitted as docs; under `.lean-receipts/` such a file was admitted as evidence by both rules. Any path with a
  `.lake` component at any depth, or a file with a Lake 4.35 artifact suffix (`.olean`, `.olean.server`,
  `.olean.private`, `.ilean`, `.ir`, `.ir.sig`, `.trace`, `.hash`, `.c`, `.c.o.export`, `.c.o.noexport`, `.bc`,
  `.bc.o`, `.o`, `.ltar`, `.so`, `.dylib`, `.dll`, `.a`, `.lib`, `.exe`; case-insensitive), is now a build input
  before any `build_inputs` or evidence admission; the refusal names the path and says `build cache/artifact`.
  Ordinary docs and `.lean-receipts/` evidence are still admitted (docs/receipts.md).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23429440](https://doi.org/10.5281/zenodo.23429440)

## [0.7.53] - 2026-10-16

### Fixed

- `comparator config --challenge-from-type` / `--emit-script`: fewer printed statements fail the round trip
  (field report #5, LO-20261016-35: 25 failures and 6 only-defeq results among 339 declarations of a Mathlib
  package). The type is printed with `pp.funBinderTypes` as well (`fun (n : ℕ) => ...`, `{n : ℕ | ...}`,
  `∃ (q : T → ℕ), ...`); a second text printed with `pp.coercions.types` as well (`(↑v : E)`,
  `(↑S.domain : Set E)`) is checked only when the first is not exact, since globally it regresses `•` statements;
  when Lean cannot synthesize a `Decidable` instance both texts are checked again under `open scoped Classical`,
  and the pre-filled Challenge and Solution then start with `open scoped Classical in`; and the `#guard_expr`
  text starts on its own line (a `have` spanning lines no longer fails to parse there). The best attempt wins;
  additive JSON: `round_trip_variant`, `round_trip_open`, `summary.round_trip_variant`; progress lines say
  `ok (with ...)`. On 35 Mathlib toys (the 19 of #153 plus 16 reproducing the report's classes): 20 exact, 3
  defeq, 12 failed before; 32 exact, 3 defeq, 0 failed now, the 19 all still exact. Still flagged, documented in
  docs/comparator.md: an `Lp` element applied as a function (a proof argument differs) and an instance found by
  unification in a `have` type.
- `test_cut_release_runs_every_step_in_order` no longer fails when a run crosses midnight: `scripts/cut-release.py`
  stamps `LEAN_PKG_RELEASE_DATE` (YYYY-MM-DD, set only by the tests) when set, so the test and the script share one date.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23428870](https://doi.org/10.5281/zenodo.23428870)

## [0.7.52] - 2026-10-16

### Added

- `lean-pkg-extract plan --repo SRC --commit COMMIT --manifest PATH [--json] [--report PATH]`: a new console script
  that plans a standalone public Lean-verification repository from a mixed TeX+Lean working repository (P1: dry run
  only; `write` comes next). It reads git objects at COMMIT only (never the working tree, a registry or the network),
  takes a strict-JSON manifest (schema `lean-pkg-extract/1`: roots, pins, exclude, allow_private), classifies every
  file under the roots with default deny (reviews, prompts, transcripts, `*.jsonl`, correspondence, private markers,
  `.tex`/`.bib`/`.pdf`, `.lean-receipts/` and the patterns file are left out unless `allow_private` names them, with
  the reason disclosed), and refuses unclassified files, path traversal, overlapping targets, escaping symlinks,
  gitlinks, missing or floating pins, dependencies not pinned to a full SHA, invalid claims files, claims whose file is
  not included and unresolved imports. Prints the included inventory (sha256, blob, mode), the private excluded
  inventory, module and claim maps and pins; `--json` schema `lean-pkg-extract-plan/1`; exit 0/1/2. See
  docs/extract.md.

- README: concise overview mentions, each linking to its docs page, of `lean-exercise check` and `--no-sandbox`, `lean-pkg help`
  and its topics, `receipt slurm`/`systemd` with `--compress-log` and the Slurm template's `SRC_MODE=clone` and `DEPS_TAR`,
  comparator configuration and readiness checks, `search` flags, the pre-freeze check and the consolidation recipe; Requirements
  states `lean-exercise`'s host needs.
- `receipt slurm --template`: an optional artifact seal (`ARTIFACTS_DIR=<dir>`, relative to the job's package tree,
  or to the work directory with `ARTIFACTS_BASE=work`). After the audit the job lists every regular file under it in
  `artifacts.sha256` (sorted `<relative path> <size> <sha256>` lines), copies the directory and the manifest to
  `ARTIFACTS_OUT` (default `$OUT_DIR/artifacts-<J>`, never overwritten), rehashes the copy against the manifest, and
  prints `artifacts-manifest-sha256 <hex>` on stdout beside the seal lines; a symlink, a special file or a newline in
  a file name fails the job. Without `ARTIFACTS_DIR` the template behaves as before (field report).
- `receipt slurm --artifacts DIR [--artifacts-manifest NAME]` (and `--check`; needs `--stdout`): the manifest's
  SHA-256 must equal the job stdout's `artifacts-manifest-sha256` line (the stdout is bound by the stdout seal and
  sacct), and every file under `DIR` is rehashed in 1 MiB chunks against it; missing, extra or changed files,
  symlinks, special files, path-traversal, duplicate or unsorted entries refuse. The receipt gains the additive key
  `artifacts_manifest_sha256` (`gate` ignores it), the manifest is written beside the receipt as
  `<c12>-slurm-<J>-artifacts.sha256` (`sealed[]` role `artifacts.sha256`), and `--json` gains `artifacts`. Without
  `--artifacts` nothing changes. docs/receipts.md "Recollecting a finished job": `--check`, then the receipt, on
  recollected files; previously copied files are adopted only by this rehash against the job's own manifest
  (field report).
- `docs/paper-companion.md`: "Credits", a README line crediting lean-pkg with its repository link and concept DOI
  (exact version DOI from `CITATION.cff` or the README's Citation section); `docs/how-to.md` points to it before a
  fresh-history release goes public.
- `docs/paper-companion.md`: "Acknowledge the compute", the official Easley acknowledgment as Markdown with the cluster
  name linked to its documentation, for a companion whose receipts show the gates ran on Easley. `docs/receipts.md`,
  `docs/comparator.md` and the README's own acknowledgment carry the same link.

### Changed

- `receipt slurm` (and `--check`) and `receipt systemd`: when no `lean-toolchain` is committed at `--commit` at the
  `--repo` path, the refusal also names that path inside the git repository and the paths at which the commit does
  hold a `lean-toolchain` (a copy of a subdirectory package placed elsewhere in the same repository, or the
  repository root given for a subdirectory package, was refused with no hint). Still refused; tests now cover
  subdirectory packages for both forms and `gate --check` on the result (field report).

### Fixed

- Docs-only descendants: the record's `build_inputs` globs no longer match paths under `.lean-receipts/`. An
  extension-wide glob (`*.json`, `**/*.json`) or an "everything but README" glob turned a receipt JSON, redacted
  log, `.log.gz` or unit-properties file committed after the receipt commit into a build input, so `gate`,
  `gate --check`, `comparator`, `next`, `audit` and the claims ledger refused a HEAD that added evidence beside a
  docs change. `.lean-receipts/` is never a build input whatever `build_inputs` says; a matching file outside it
  still refuses, and symlinks, `claims.yaml`, the attribute files, the checker's files and the `formalization.yaml`
  derived-keys rule are unchanged (field report #5).
- `receipt systemd --run` interrupted (SIGINT, SIGTERM, SIGHUP) while waiting for the unit deleted the unit's
  temporary `LAKE_CACHE_DIR` while the unit could still be running and using it (and SIGTERM was not handled at
  all). The cache is now kept while the unit is running or its state cannot be read (removed when the unit is gone
  or finished), the unit is left alone, nothing is written, the exit status is 128 + the signal, and the recovery
  command (`lean-pkg receipt systemd --unit U ...` without `--run`) is printed with a WARN that recovery skips the
  "source tree unchanged during the run" check; documented in docs/receipts.md.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23428307](https://doi.org/10.5281/zenodo.23428307)

## [0.7.51] - 2026-10-16

### Added

- `public-safety NAME`: with no hit and no blocking line in `.lean-pkg-private-patterns` (none, or only `warn:`
  and `allow:` lines), a `note: no project-specific patterns: built-ins only` line before the verdict (also under
  `--quiet`): 0 hits then means none of the generic patterns matched, not that nothing private is there. JSON:
  additive `builtins_only` (true when the patterns file supplies no blocking line) (field report).
- docs/receipts.md "Before freezing a public candidate": project-specific `block:` patterns (citation-key
  prefixes, internal review and note files, reviewer and agent handles, private repository names; placeholders,
  never the strings), `public-safety --history --strict` with `skipped[]` read, a history sample check before
  trusting 0 hits, `release --fresh-repo` (or `--from-tree`) when the history holds private material and a
  re-scan of the fresh repository with the patterns file copied in, and the patterns file kept untracked (field report).
- docs/paper-companion.md "Consolidate several checkpoint packages into one": a recipe for merging several
  verified-private packages into one new package under a new name, with existing commands only: a
  relocation-only consolidation commit (no renames), a committed source and claim hash map (sha256 per relocated
  file, old claim id to new claim id, old receipts cited as provenance only), a collision audit before the first
  gate (owned names, claim ids, negative controls and witnesses, comparator configuration), `register --like`,
  fresh gate and comparator receipts, and two environment pitfalls (file modes under `umask 002`, hashing elan's
  `lake` proxy instead of the toolchain binary) (field report).
- `comparator config --challenge-from-type` / `--emit-script` driver: progress lines on stderr
  (`lean-pkg types: [k/N] DECL ok|fail (...)`) and a checkpoint, `OUT.json.checkpoint.jsonl`, appended as each
  declaration finishes; a rerun with the same OUT.json (same package, commit, Lake directory and Lean snippets)
  reuses its settled results and runs only the rest (extraction and resource failures run again). Removed after
  a run with no extraction failure; `LEAN_PKG_TYPES_RESUME=0` starts afresh. Additive JSON: `summary.resumed`
  (field report #5).
- The round-trip check also asks for syntactic equality: `#guard_expr (T) =ₛ type_of% @_root_.D.{u..}` after the
  `example`. Per result `round_trip_exact` (and `round_trip_exact_error` when false), `summary.round_trip_inexact`.
  A type that is only definitionally equal is still pre-filled but marked `needs_restatement` (field report #5).

### Fixed

- `comparator config --challenge-from-type` / `--emit-script`: printed types lost the types of numerals, so the
  Challenge did not elaborate to the original statement (`x ^ (3 / 2)` for a real power, `1 ^ 1` read as `Nat`,
  an ambiguous `↑1`, an `ENNReal` scalar `2 • μ`, `∃ M, M = 1` for a `Matrix`). The driver now prints with
  `pp.numericTypes true` as well (`x ^ (3 / 2 : ℝ)`, `↑(1 : ℕ)`, `(2 : ENNReal) • μ`); `pp.coercions.types` stays
  off, since it makes some statements re-elaborate to another term (field report #5).

### Fixed

- docs/receipts.md "Paper-incubated packages": a code fence closed on a line that also held prose, so the rest
  of the page rendered as code.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23427009](https://doi.org/10.5281/zenodo.23427009)

## [0.7.50] - 2026-10-16

### Added

- `comparator NAME --check --receipt R --repo DIR`: pre-check a comparator receipt made in a worktree or on a
  feature branch against that checkout instead of the registered `local_path`, with the rules of
  `gate --check --repo` (this call only, never saved; stderr note; remote matching; JSON `repo_override`, `null`
  without it). Attaching refuses `--repo` (exit 2) (#13).
- `comparator config --from-claims NAME --claims-file PATH` (all modes, `--challenge-from-type` included): read
  the claims from a working-copy `claims.yaml` instead of the synced registry cache, so a worker without registry
  rights needs no `claims sync`. Checked like `claims check --file PATH NAME`; never written to the registry; the
  configuration equals the registry route's for the same claims. The output names the source (`claims source:`
  line, JSON `claims_source` with the file's sha256, also on the registry route) (#13).
- `receipt slurm --template`: `SRC_MODE=clone` (default `archive`) builds from a new repository holding only
  `COMMIT` (file transport only, its own object store, no untracked or ignored files), refuses unless HEAD is
  `COMMIT` and `git status` is empty, and logs `src-mode:` / `src-head:`; `receipt slurm` and `--check` refuse a
  `src-head:` that is not `--commit`. `DEPS_TAR=PATH` restores `.lake/packages` from a tarball before the
  fresh-build check, refusing a restore that changed the tree outside `.lake/packages` or brings the package's
  root namespace, and logs `deps-restore: tar <sha256>`; the package still compiles fresh (field reports).

### Fixed

- Docs-only rule: a `.lean` file is a build input only when a `lean_lib` or `lean_exe` of the package owns it
  (roots, globs and `srcDir`, read from `lakefile.toml` at the bound commit and at HEAD), the receipt's checker
  names it, or `build_inputs` matches it; `input_file`/`input_dir` targets and `require` path dependencies make
  their paths build inputs. A `#check`/`#print axioms` generator outside every library no longer forces a re-gate.
  A `lakefile.lean` (or an unreadable `lakefile.toml`) keeps every `*.lean` as a build input, and the refusal
  says why (field report).
- A `claims.yaml` changed after the receipt commit, alone, is still refused (gate binds the claims), now with
  `claims.yaml changed after the receipt commit ...: commit claims.yaml before the verify run, or re-gate`;
  docs/lifecycle.md "Commit the claims before the gate" (field report).
- HEAD binding of a package with another registered package nested inside it (`lean/contrib` in `lean/`):
  changes under the nested root are no longer drift for the outer package (gate, `gate --check`, comparator,
  `next`, `audit`, the claims ledger, promote), unless the outer package reads it: a `path` package in its
  `lake-manifest.json`, a `lakefile.toml` require/target there, a `lakefile.lean` naming it, or a symlink into it
  keeps it a build input, and the refusal names the reason. Unregistered nested directories count as before
  (field report).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23426107](https://doi.org/10.5281/zenodo.23426107)

## [0.7.49] - 2026-10-16

### Added

- `comparator-receipt` Lake target readiness: at the end of the `checkout` stage (dependencies present, before
  `cache-get` and `build`), `lake --no-build build M` per configured challenge/solution module; Lake's `unknown
  target` fails the stage naming the module and the `[[lean_lib]]` fix, exit 3 (needs rebuild) passes; each probe is
  a `lake-target:` line in the checkout log (field report).
- `comparator-receipt` (and `--prepare`) refuses, before any stage, a `.lake`, `.lake/packages` or
  `.lake/packages/*` symlink resolving outside the project, naming it: the `lake comparator` sandbox cannot read it
  and failed with `EEXIST` after the setup passed. Copy the dependencies inside the project (field report).
- docs/comparator.md "Challenge types mention only trusted constants": lifted `_proof_N` constants and project proofs
  inside statement types, two rewrite recipes, and a tested `Expr.getUsedConstants` listing (field report).
- docs/receipts.md "Sealed logs and whitespace checks": never normalize sealed logs; exclude `.lean-receipts/` from
  `git diff --check`; lean-pkg writes no `.gitattributes` (a gate build input) (field report).
- `lean-pkg help [TOPIC|COMMAND]`, in the manner of `gh help`: `help exit-codes` (0/1/2, what 1 means for each
  command that answers yes or no, and the codes of comparator-receipt, lean-exercise and the types driver),
  `help environment` (every environment variable lean-pkg, comparator-receipt, lean-exercise and the scripts
  read, with its default; `--json` adds `variables[]`), `help formatting` (`--json`, stdout vs stderr, the
  named schemas, filtering with jq). `help` alone lists the commands and topics; `help COMMAND` prints exactly
  `COMMAND --help`. Reads no registry. A test fails when the source reads an environment variable the
  environment topic does not list.

### Fixed

- A `lake comparator` that fails while resolving the workspace in its sandbox (after `Resolving dependencies`, before
  `Building`) or exits 2 (could not start) is reported as a tool/environment error before judging, not as "did not
  accept the solution" (field report).
### Changed

- Tests: a golden CLI contract (CONTRIBUTING.md, "The golden CLI contract"). It pins the `--help` text of every
  command, the top-level keys of 30 `--json` payloads, an argv table of which invocations write and lock the
  registry (checked against `is_write_invocation` and `locks_registry`), a scrubbed corpus of 97 quoted
  invocations that must keep parsing, the reserved verbs no package may be named, and the options that share the
  `--registry` abbreviation prefix. `make goldens` re-records the help and JSON goldens after an intended change.
  No behaviour change.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23425404](https://doi.org/10.5281/zenodo.23425404)

## [0.7.48] - 2026-10-16

### Added

- `search --loogle-query PATTERN`: Loogle gets PATTERN (a Lean name, term or pattern) instead of the term, whatever
  the route, and every other source still gets the term (`--json` `loogle_query`). A Loogle parse error ("Unknown
  identifier exponential", "expected end of input") now says that Loogle takes Lean syntax, not prose, and names the
  option; the natural-language skip reason names it too (field report).
- `search --require-complete`: exit 1 when the search is incomplete (`complete: false`), after printing the full
  output; `--json` gets `ok: false` and `error` naming the skipped and truncated sources. Default unchanged (field
  report).
- `search` discloses cache writes: an online search refreshes the Palomar snapshot and the Reservoir index under
  `$XDG_CACHE_HOME/lean-pkg` even without `--record`; each block's `cache_writes[]`, `--json` `cache` {`root`,
  `writes[]`} (relative paths) and a `cache: wrote ...` line say so. `--cache-dir DIR` keeps one search's cache in
  DIR (field report).
- `search` `coverage.not_searched_reasons[].detail`: a `scan-error` package names git grep's exit status and a
  fixed cause (`object missing or unreadable`, `pack file unreadable`, `repository owned by another user`, `too many
  open files`, `out of memory`, a signal, ...), never git's stderr; the coverage line shows it. docs/prior-art.md
  explains why coverage can differ between runs (checkouts and git grep outcomes; no shared cache) (field report).
- docs/prior-art.md: "When a public library is not found": what the index, Reservoir and GitHub sources each
  cover, and why a construction inside a third-party library is found by the library's own words (field report).
- `lean-exercise check --challenge FILE --solution FILE`: a new console script (beside `comparator-receipt`) that
  judges a learner's Solution against a Challenge with the toolchain's `lake comparator`, one run per `sorry`'d
  theorem, with a verdict each: `accepted`, `statement_mismatch`, `illegal_axiom` (axiom named, `sorry` for
  `sorryAx`), `kernel_rejected`, `build_error`, `missing`, `timeout`, `tool_error`; exit 0/1/2; `--json` schema
  `exercise-check/1`. Registry-free: it writes only a temporary Lake project (removed unless `--keep DIR`). The
  learner's code is built only inside `lake comparator`'s `bwrap` sandbox; a host that cannot sandbox is refused
  (exit 2) before anything is written. `--no-sandbox` is a labelled self-check (`"trust": "self-check-only"`).
  Refused: a Challenge that declares definitions (shared ones go in `--defs FILE`), axioms outside the standard
  three, Mathlib imports (v1 is Mathlib-free). See docs/exercise.md.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23424170](https://doi.org/10.5281/zenodo.23424170)

## [0.7.47] - 2026-10-16

### Added

- docs/comparator.md: "A cluster without unprivileged user namespaces". Both comparator sandboxes are kernel
  features (a user namespace or setuid `bwrap` for `toolchain`, Landlock for `legacy`), so no Singularity or
  Apptainer recipe supplies them and none is supported; the section names the in-image `host-check` to run on
  a compute node, the supported split (build or `--prepare` on the cluster, copy `.lake/build`, judge on a host
  that passes `host-check` with `COMPARATOR_RECEIPT_BUILD_SOURCE`), and never bypassing the sandbox (field report).

### Fixed

- Soundness: the promote claims ledger (#80), `comparator config --coverage`, `next` and `comparator config
  --from-claims` credited a claim to any comparator `theorem_names` entry with the same last name component, so
  `RMTFoundations.TracyWidom.monotone_TW1R` passed as verified because comparator.json compared
  `RMTFoundations.TWOneMonotone.monotone_TW1R`, a different declaration (field report). A name now covers a claim
  only as its `decl` or `<Prefix>.<decl>` (the scaffold's `<Package>Audit.<decl>`), and only when `decl` is the
  fully qualified name of a declaration its file declares at the gate-bound commit; a bare or partial `decl`
  is credited to no name, and its `no-comparator-config` detail says why. This is a behaviour change: a ledger
  that was `ready` can turn `open`, and packages whose hand-written Challenge names are `<Ns>Audit.<short>`
  for `<ProjectNs>.<short>` lose that credit until the entries name the full declaration (rename to
  `<Ns>Audit.<full decl>` or re-scaffold). docs/lifecycle.md and docs/comparator.md state the rule.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23423420](https://doi.org/10.5281/zenodo.23423420)

## [0.7.46] - 2026-10-16

### Fixed

- docs/comparator.md recommended a whole node (`--exclusive`) for type extraction on a shared cluster, against
  the shipped lean-shared-cluster-verification skill; it now says lower threads and workers, log
  `/proc/sys/fs/file-nr`, and size the allocation from a pilot's `sacct` (field report).
- `--repo DIR` naming the registered local_path no longer prints the note "using --repo P instead of the
  registered local_path P" with the same path twice; JSON `repo_override` is unchanged (field report).
- `receipt slurm` / `receipt systemd` refused a fresh-build log with no `lean-pkg-build:` markers as "Lake
  restored root-package module(s)" when later `lake lean FILE` steps re-printed the warnings of just-built
  modules as `Replayed`. A Reused/Replayed/Unpacked line now counts as a restore only when no earlier `Built`
  line names the same module; a module only ever restored, or shown restored before its `Built`, is still
  refused. The `--template` shell check and comparator `build_provenance.cache_reused` use the same order
  rule (field report).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23422277](https://doi.org/10.5281/zenodo.23422277)

## [0.7.45] - 2026-10-16

### Fixed

- `gate --check --repo DIR` and `next --repo DIR` refused a checkout whose remote is the scp-style
  `Host:/path/repo.git` when the registry's `repo` is that bare repo's local path `/path/repo.git` (field
  report: same repository, reached from another host). A local-path repo now matches `Host:/p`,
  `ssh://[user@]Host[:port]/p` and `file:///p` with the same absolute path; two remotes that both name a host
  still compare exactly, and a relative or `~` path never matches. `--repo` naming the registered local_path
  itself no longer needs a matching remote.
- `comparator-receipt --estimate` found no olean weight in Lake's real layout: Lake writes the package's oleans
  under `.lake/build/lib/lean/`, and the module names were read as `lean.Pkg.Mod`, so every sampled row had
  `weight_bytes: 0`, no slot was heavy and the heaviest-first part of the sample silently did nothing (a field run
  sampled 5 of 16 slots, one of them 19,403 s, all at weight 0). The `lean/` layout component is dropped now
  (`.lake/build/lib/` is still read). A slot's module is also found by a syntactic scan of the package's sources
  for the declaration (following `namespace`/`section`/`mutual`/`end`), so a theorem whose namespace is not its
  module path is weighed; the namespace-prefix rule is the fallback (field report).
- `gate --receipt PATH` checked the sealed log beside `PATH` but copied only the receipt JSON to
  `.lean-receipts/<c12>-<job>.json`, so the stored copy lost its log. The log (plain or `.gz`) now follows it when
  `.lean-receipts/` holds no copy (`sealed log copied to ...`; JSON `report_log.copy[]`; `--check`:
  `· gate would also copy ...`); a symlink at either log name there refuses, nothing written.
- Lake's local artifact cache could defeat a "fresh build": a module restored from it is reported `Reused`
  without its ``declaration uses `sorry` `` warning, so a sorry count scraped from the verify log could read 0
  (checked against the Lake source of v4.35.0-rc2: the cache is read unless switched off, a package lakefile's
  `enableArtifactCache = true` wins over `LAKE_ARTIFACT_CACHE=false`, `LAKE_CACHE_DIR=""` does not disable it).
  `receipt slurm --template` builds with `LAKE_CACHE_DIR` a fresh empty job-local directory and
  `LAKE_ARTIFACT_CACHE=false` (path-free `lake-cache-dir:` / `lake-artifact-cache:` log lines), refuses a committed
  `.lake/build`, brackets the build with `lean-pkg-build:` markers and fails the job when it shows a root-package
  module `Reused`, `Replayed` or `Unpacked`. `receipt systemd --run` gives the unit the same isolation unless
  `--setenv` names the variables (`LAKE_CACHE_DIR=` and `LAKE_ARTIFACT_CACHE=true` are usage errors).
  `receipt slurm` / `receipt systemd` (and `--check`) refuse a log showing a root-package module restored, naming
  it. `comparator-receipt`'s `build_provenance` counts only Lake's `Built` lines as compiled; an olean written
  without one is `restored`, and `Reused` / `Replayed` / `Unpacked` targets are `cache_reused` (additive keys,
  present when non-zero).
- A dependency's build directory could shadow the package's own modules for `lake env lean`: Lake lists the root
  package's lib directory last on `LEAN_PATH` and Lean loads `<R>/` from the first entry holding it. The template's
  default `AXIOMS_CMD` is `lake lean Verify/Axioms.lean` (explicit module paths); the template, `comparator-receipt`
  (after its build stage), `verify-comparator.sh` and `comparator-check.sh` refuse when a `LEAN_PATH` entry other
  than the package's own `.lake/build/lib/lean` holds one of its root namespaces, naming the path (new module
  `lake_hygiene`; one shell function, `lake_shadow_check`, carried verbatim by the template and both scripts). The
  `lean-receipt-discipline` and `lean-axiom-audit` skills use `lake lean` and show the preflight.

### Added

- docs/comparator.md: plan comparator slots from the kernel's classification, not source keywords (a
  Prop-valued `instance` is a theorem constant), with a tested snippet listing a module's theorem constants
  (field report).
- The estimate (still schema `comparator-estimate/2`; additive fields) records `weights_found`, `olean_modules`
  and `weighted_slots`; when no slot has a weight the runner warns on stderr that the heaviest-first part was
  skipped and the text output says `weights_found false`. It also records `remaining_estimate_seconds` with
  `unsampled_slots`, `remaining_per_slot_seconds` and `remaining_estimate_model`: the unsampled slots at the mean
  of the timed non-heavy sampled slots, divided by the judges (the sampled slots are cached for the real run), and
  prints it. `--help` and docs/comparator.md name the schema and what `/1` to `/2` changed (field report).
- `receipt slurm|systemd --compress-log` (field report: a 481-declaration audit made a 740 MiB redacted log, over
  GitHub's 100 MiB file limit): the sealed log is written as deterministic gzip
  `<c12>-<job slug>-verify.redacted.log.gz` (level 9, mtime 0, no file name) instead of the plain `.log`.
  `report_sha256` stays the SHA-256 of the uncompressed log; the receipt gains the additive
  `report_compressed` {format: gzip, sha256 of the .gz, bytes uncompressed}, `sealed[]` lists the `.gz` with its
  own hash (role `redacted-log.gz`), the README entry names the restore command
  (`gzip -dc X.log.gz > X.log`, then `sha256sum`). Without the flag nothing changes but a stderr WARN naming it
  when the redacted log is over 90 MiB. Old receipts are unchanged.
- `gate` and `gate --check` check `X.log.gz` wherever they look for `X.log`: stream-decompressed, the
  uncompressed bytes must hash to `report_sha256` (the `.gz` hash never stands in for it), and with
  `report_compressed` the `.gz` must hash to its `sha256` and decompress to exactly `bytes`; output past that
  length refuses without expanding further (4 GiB without `report_compressed`); not gzip refuses.

### Changed

- `receipt slurm` and `receipt systemd` write `log_commit_bound` into the receipt JSON too (`true` when the verify
  log's `commit:` line names `--commit`, `false` when the log has none and `--stdout` binds it only through
  `lake-manifest.json`); a `false` also adds a `- WARN:` line to the README entry, printed and appended. A
  consumer keeping only the sealed files used to lose the limitation, which only the `--json` response and a
  stderr WARN stated (field report). The key is additive and informational: `gate` never reads it, so a receipt
  claiming `true` is judged exactly like one without it, and receipts written before it existed still pass. A
  re-run over a receipt written by 0.7.44 differs by this key and is refused as a differing file, as before.
- `receipt slurm --check --json` reports `log_commit_bound` as well: `true`/`false` against `--commit`, `null`
  without `--commit` (field report).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23420751](https://doi.org/10.5281/zenodo.23420751)

## [0.7.44] - 2026-10-16

### Fixed

- `claim`/`renew --ttl` is bounded at 8760 hours (one year); a larger value is a usage error (exit 2) with nothing
  written. `--ttl 100000000` used to save the lease and its event, then fail on the expiry computation
  (`OverflowError`, an internal error) and, in committed mode, leave the registry files uncommitted, blocking every
  later committed writer. The board's TTL prompt has the same bound. `audit` and `audit --fix` report a lease whose
  expiry overflows as `lease-invalid` instead of crashing (review finding).
- A write checks that its event log can be appended to before the registry file is replaced: a read-only log or
  an `--events` path that is a directory refuses (exit 1, nothing written). The YAML change used to persist while
  the event line was lost; a failed event-log write now also keeps the queued lines (review finding).
- Committed mode with a registry path that git quotes (a space or a non-ASCII character in a directory name)
  failed with `pathspec ... did not match any files`; the modified files are read from `git status --porcelain -z`
  now (review finding).
- Push recovery rebases with `--autostash`: an unrelated modified file in the registry clone (allowed by the
  preflight) made the rebase refuse with `You have unstaged changes`. After a rejected push the printed recovery is
  `git pull --rebase origin <branch>, then git push origin <branch>` (a bare `git push` would be rejected again).
  The rebased registry is validated before the push: a schema error that neither side had refuses the push and
  resets the clone to the local commit (review finding).
- Tests: the conftest's autouse isolation fixtures have public names (`no_user_default_registry`,
  `home_outside_tmp_path`, `no_real_io_in_search_adapters`), so a scratch `from tests.conftest import *` keeps
  them; with underscore names it silently dropped them and could write to the caller's real registry (review
  finding).
- `search`'s declaration fallback reads Lean with a small scanner (`lean_pkg.lean_scan`) instead of a line regex:
  a theorem inside a `/- ... -/` block comment (nested ones too), a line comment or a string is no longer
  reported; `/-- doc -/ theorem x` on one line, `class inductive`, `instance (priority := n) name`, `axiom`,
  `opaque`, `irreducible_def`, `local`/`scoped instance` and `theorem «my theorem»` are found; an attribute with a
  string or nested brackets (`@[to_additive "See [Foo.add]"]`) and a multi-line attribute keep the declaration and
  its docstring. Declarations carry their fully qualified name (`namespace`/`section`/`mutual` ... `end` tracked),
  so `search DemoA.heatFlowMass_le` finds the namespaced theorem; a plain query still matches the name as written
  (review finding).
- `search` folds accents on both sides: the `git grep` prefilter accepts accented forms of every query letter
  (precomposed or decomposed), so `ito` finds `Itô` and `Gödel` finds `Godel`; file names with non-ASCII
  characters are no longer dropped (`core.quotePath=false`, NUL-separated output); a candidate file that cannot
  be read is counted (`declaration_files_capped[].unreadable`) and makes the search incomplete instead of being
  skipped silently. Palomar and Reservoir `matches()` now fold the text as well as the term, and search and the
  adapters share one `fold` (review finding).
- A local source that did not read everything is reported as incomplete, never as "not found": the registry
  (declaration file cap or unreadable files) and the index (an entry that is not valid YAML or not UTF-8, which
  used to crash the search) set the block's `incomplete`, join `truncated_sources` and make `complete: false`; the
  `--record` page marks them `incomplete:` in its Sources table, leaves them out of `Not found in ...`, names
  them in a `Not fully searched` sentence and counts the capped packages in the coverage sentence (review finding).
- Palomar (30 listed), Reservoir (30) and Loogle (20) report when they found more matches than they list:
  `capped: ["results"]` with `cap_limit` and `total`, so the search is incomplete (`incomplete: palomar: 50
  matches found, first 30 listed`) as GitHub's 30-result cap already was. Loogle's old `N found, first 20 kept`
  note is replaced by this (review finding).
- `search --record --package P --repo-dir DIR` into a folder that is not P's own checkout no longer lists a
  private P's own claims there: they are withheld like any other private package's unless P is public, and the
  `private-claims:` header stays truthful (review finding).
- `claims sync` / `claims check` refuse a claim still carrying a `claims migrate` placeholder (`decl: TODO`, or a
  `summary` starting with `TODO`), naming the claim; before, a `-- TODO` comment in the file let `decl: TODO`
  pass the declaration lookup. A `decl` with «quoted» components (`Demo.«foo bar»`, `Demo.«a.b»`) is accepted
  and split respecting the guillemets (also for `index` headline checks) (review finding).
- `scrub_paths` (search reasons, excerpts, package repos) also redacts cluster and system roots where a path
  starts: `/scratch/<x>`, `/work/<x>`, `/gpfs/<x>`, `/srv/<x>`, `/mnt/<x>`, `/tmp/<x>`, `/lustre/<x>`; URLs and
  relative paths are left alone (review finding).
- Trust boundary of receipts and `gate` (review findings):
  - A committed symlink that resolves into `.lean-receipts/` (or to the recorded `formalization_yaml`) let a later
    commit change a source file as an "evidence-only" edit. `gate`, `comparator` and `receipt slurm|systemd`
    refuse such a symlink at the bound commit, naming it (chains and directory symlinks followed); the
    evidence-only and docs-only rules refuse a changed path that a symlink at the bound commit points to.
  - The plain evidence-only rule accepted, for a package in a subdirectory, a changed `.gitattributes`,
    `.gitmodules` or `.lfsconfig` at the repository root or in a directory between it and the package. It now
    refuses it, naming the file, as the docs-only rule already did (tightening for every package).
  - `receipt` parsed `sorry-count`, the sorry warnings and the axioms after `--redact`, so a broad redaction could
    delete a sorry warning. Every field but `checker` is read from the raw log now, and a redaction that removes or
    alters a line the parser reads refuses.
  - `receipt systemd --run` checked only tracked files, so an untracked file imported by committed code built a
    tree that was not the commit. Untracked files under the package directory refuse now, before and after the
    run (`.lean-receipts/`, `.lake/` and the run's own output files excepted; ignored files are not bound).
  - The receipt public-safety scan did not know this machine's user and host names and missed a home directory
    without a trailing slash. It blocks the local user name and host name (full and short, at a word boundary;
    names under 3 characters and common ones such as `root`, `runner`, `localhost` excepted) and
    `/home/<x>`, `/Users/<x>` with or without the slash.
  - `gate` never checked `report_sha256` against a file. When the redacted verify log
    `<c12>-<job slug>-verify.redacted.log` is beside the receipt, in `.lean-receipts/` or tracked there at HEAD,
    every copy must hash to `report_sha256`; when none is found `gate` says
    `· report_sha256 not checked (no redacted log beside the receipt)`. JSON `report_log` {checked, log, where}.
  - `gate --comparator` copied the lower-tier receipt into `.lean-receipts/` before a comparator refusal. Every
    check on both copies runs first now, so a refusal writes nothing.
  - `receipt slurm|systemd --append-readme` crashed on a non-UTF-8 `README.md` after writing the receipt. The README
    is decoded in the pre-write checks and refuses before anything is written; a symlinked `.lean-receipts/` refuses
    too.
  - `gate` and `comparator` wrote through a planted (even dangling) symlink at the destination in
    `.lean-receipts/`, outside the repository. A symlinked destination or `.lean-receipts` is refused.

- `comparator-receipt` no longer writes an `--evidence-dir` outside the checkout into a committed log. When the
  toolchain judge runs a partial unit (`--unit-size`, `--judges` above 1, a resumed run) it is handed a
  configuration copy under `<evidence>/comparator-stages/04-units/`, and that absolute path reached the receipt log
  unredacted when the evidence directory was not under the checkout, `HOME` or `TMPDIR`. It is now written as
  `<evidence>/...` in every log and receipt field; an evidence directory inside the checkout keeps `<checkout>/...`
  (review finding).
- `comparator-receipt` refuses two configurations whose receipt logs would share a name: `comparator_config_a.json`
  and `comparator/config_a.json` both map to `comparator_config_a.log`, so one configuration's log overwrote the
  other's. The refusal (exit 1, nothing written) names both files; `comparator config --out` refuses to create
  such a pair. Log names of non-colliding configurations are unchanged (review finding).
- `make cut-release` runs `make check` on the release tree before the release commit. It used to push
  `release: X.Y.Z` to `main` before the gate ran (inside `scripts/release.sh`), so a failing gate left
  `origin/main` at X.Y.Z with no tag and a re-run refused (`X.Y.Z is not above the current version`). A failing
  check now restores the version files and pushes nothing. A re-run also resumes, instead of refusing, when the
  version files already say X.Y.Z and `release: X.Y.Z` is anywhere in `HEAD`'s history (a fix pushed on top after a
  failed step 5 is tagged with the release), and refuses when origin already has the tag at another commit
  (review finding).
- `make record-doi` retries a failed push on transient errors (as `scripts/release.sh` does, same
  `LEAN_PKG_RELEASE_RETRIES` / `LEAN_PKG_RELEASE_RETRY_DELAY`) and, when it still fails, says the commit is local
  instead of a traceback. A re-run of `make record-doi` or `make cut-release` recognises the unpushed
  `citation: Zenodo version DOI for X.Y.Z` commit as its own and pushes it; both refused before (`main differs from
  origin/main`, `more than this release's own commits`). `make cut-release` retries its own push the same way
  (review finding).
- `promote` (and `public-safety`, the promote/publish checklist) scans the whole repository when the package is a
  subdirectory of it: the flip makes the whole GitHub repository public, but the scan covered only the package
  directory (its tree, the blobs under it, the commits touching it). The report says "scanned the repository root";
  `public-safety --package-only` keeps the old scope (what `release --fresh-repo` exports). Path-scoped pattern
  lines stay package-relative and never apply outside the package (review finding).
- public-safety scans a tracked symbolic link's target string (what git stores and publishes) in the tree and the
  history; links were skipped, and their blobs with them (review finding).
- public-safety scans every commit's author and committer identity, every annotated tag (name, tagger identity,
  message) and every branch and tag name. A host-like commit or tag address, one without a dotted domain
  (`user@hostname`) or under a local TLD (`lan`, `local`, `localdomain`, `localhost`, `home`, `internal`,
  `intranet`, `corp`, `private`, `test`, `invalid`, `example`), is an `identity-email` hit and is no longer declared
  by being used (it was published and allowed, in content too); an ordinary dotted address is still declared by use,
  and `consent[]` entries and `allow:` lines still declare any address. `release --fresh-repo` checks the identity
  its export commit will carry the same way (review finding).
- public-safety no longer reports a partial scan as clean: UTF-8/16/32 text with a byte-order mark and BOM-less
  UTF-16 are decoded (they read as binary and were skipped); lines over 20000 characters are scanned whole in
  overlapping chunks (they were cut); a binary file is scanned through its printable runs; files are read up to
  64 MB (was 5 MB, silently). Everything not scanned in full is listed in `skipped[]` {where, path, reason} and
  counted on the summary line; bytes past the cap are a blocking `unscanned` hit unless an
  `allow: GLOB: ^unscanned$` line covers the file (review finding).
- `promote --yes` first runs `git fetch --prune --tags origin` (branches, tags and GitHub's `refs/pull/*/head`
  into `refs/remotes/origin/pr/*`, 120 s timeout), so the scan covers what the remote holds, not only what was last
  fetched; a failed fetch is a `✗` and refuses. The dry run stays offline (review finding).
- `scripts/private-boundary-check.sh`: the re-check after the public-URL exceptions is case-insensitive like the
  first match (`grep -qiF`, and the exceptions are removed case-insensitively), so a case variant of a forbidden
  string no longer escapes; binary files and blobs are scanned through their printable runs instead of skipped;
  tracked symbolic links by their target; `--history` also scans author and committer identities and annotated tag
  objects. `PRIVATE_BOUNDARY_EXTRA=FILE` adds forbidden strings (for tests) (review finding).

### Changed

- `gate` refuses a receipt whose `mathlib_rev` is not prefix-equal to the `mathlib` rev in `lake-manifest.json`
  committed at its commit, like `lean_toolchain` (review finding). With no readable `mathlib` entry it is not
  checked and the recorded pin is kept, so `pins_kept` for `mathlib_pin` is now only that case.
- The verify log's own binding to the commit (review finding): a `commit:` line must equal `--commit` as before;
  without one, `receipt` refuses in the in-log fallback mode (no `--stdout`), and with `--stdout` prints
  `WARN the verify log has no commit: line; it is bound to the commit only through lake-manifest.json`. `--json`
  gains `log_commit_bound` (true, false; null when no commit resolved). The `--template` prints `commit:` already.
- `receipt systemd` publishes the host as a label, never its name: `job_id` is
  `systemd-user:<U>:<InvocationID>@h-<12 hex>`, the first 12 hex digits of the SHA-256 of the lower-cased host
  name, and the stored `unit.properties` carries the label in `Hostname=` (the receipt scan now blocks this host's
  name, review finding). Receipts already written keep their names.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23413293](https://doi.org/10.5281/zenodo.23413293)

## [0.7.43] - 2026-10-16

### Fixed

- public-safety: Lean's own build artifacts (`X.olean.private`, `X.ilean.private`, written by the module system) are
  no longer reported as references to a private file (`private-file-ref`); a docs line explaining open-file counts
  blocked a release. Any other `*.private` name still hits.

- `receipt slurm|systemd` counts Lean's real sorry warning. Lean 4 prints ``declaration uses `sorry` `` with
  backticks (every toolchain checked, v4.29 to v4.35-rc2); only `declaration uses 'sorry'` was matched, so a log
  with a real sorry warning was counted as 0, a declared `sorry-count: 0` could hide it (#108's check never fired on
  real output), and `receipt slurm --template` wrote `sorry-count: 0`. Both quote styles are counted now. An audit
  of the 39 receipt logs in the lab registry found sorry warnings only in comparator Challenge modules (which
  contain `sorry` by design), none in a lower-tier verify log (review finding).

### Added

- Skill `lean-shared-cluster-verification`: using a shared cluster (Slurm or similar) for Lean gates without
  wasted allocations. Iterate locally and submit only compiled trees; preflight the job's container and `PATH` on
  the login node with `type -P` (`command -v time` passes on the shell keyword); run a trial job through
  `receipt slurm --check`; read `Too many open files in system` as the job's own thread count, never a bad node;
  size CPUs and memory from a pilot's `sacct`. Listed in the router, `skills/README.md` and `docs/skills.md`
  (field report).
- Docs-only descendants, opt-in per package (field reports: a docs-only commit after the source commit forced a
  rerun of a long cluster job or a hand rebind). `lean-pkg update NAME --accept-docs-descendants --reason TEXT`
  sets the new optional record field `docs_descendants: true` (`--no-accept-docs-descendants` clears it; both
  need `--reason`, record an `updated` event and accept `--dry-run`); `--build-inputs GLOB,GLOB --reason TEXT`
  sets the optional `build_inputs` list. Under the opt-in, a receipt bound to commit X is also accepted at a
  descendant H of X where no build input under the package directory changed: `*.lean`, `lakefile.*`,
  `lake-manifest.json`, `lean-toolchain` at any depth, the `build_inputs` globs and the files the receipt's
  `checker` names; a symlink or gitlink change, `.gitattributes`, `.gitmodules`, `.lfsconfig` and `claims.yaml`
  are always refused (for a package in a subdirectory also those three files at the repository root and in
  every directory between it and the package), deletions and renames count, and `formalization.yaml` keeps its derived-keys rule. The gated commit
  stays X. `gate`, `gate --regate` and `comparator` print `✓ HEAD <c12> is a docs-only descendant of <c12>
  (N non-build file(s): ...; opted in)` and their events and `--json` (also `--check`, which writes nothing)
  carry `descendant_of` and `docs_paths` (up to 50). The same rule applies to `promote`, `audit`, `next`,
  `palomar prepare`, `update --path` and the claims-synced checks. Without the opt-in the behaviour is unchanged,
  except that a refusal the docs-only rule would have admitted ends with a hint naming the flag. `validate`
  checks both fields. See docs/receipts.md (Docs-only descendants).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23411091](https://doi.org/10.5281/zenodo.23411091)

## [0.7.42] - 2026-10-16

### Added

- `next --repo DIR` and `gate --check --repo DIR`: evaluate another checkout than the registered `local_path` for
  one call, as on a host whose registered path holds another branch. Never written to the registry; a stderr note
  names both paths and `--json` carries `repo_override` {path, registered_path, remote_match} (`null` without
  it). `DIR` must be a git work tree, and when it has remotes one must be the package's repository. A writing
  `gate` refuses `--repo` (exit 2): a gate binds the registered checkout, which `update --path` moves (field
  report).
- `receipt slurm --template` prints a minimal sbatch wrapper whose `.out`, empty `.err` and verify log carry every
  line `receipt slurm` reads: one `pre-manifest-sha256`, `post-manifest-sha256` and `verify-log-sha256` line in
  stdout, and `checker:`, `sorry-count:`, `axioms:` (derived from Lean's own output in the log), `lean-toolchain:`,
  `commit:`, `job-id:` and `generated-at:` in the log. The package's commands are placeholders; the work directory is
  node-local, `LEAN_NUM_THREADS` defaults to 3 and `/proc/sys/fs/file-nr` is logged. It needs no registry (field
  report).
- `receipt slurm --check` preflights the files of a finished job, such as a short trial run before the long one:
  the seal, stderr, log-line, field and public-safety checks of the receipt, every problem named at once, nothing
  written, exit 0/1, `--json` `problems[]`. sacct is not run (a saved `--sacct-file` with `--job` is checked);
  the commit-side checks run only with `--commit` (field report).
- `gate` and `gate --regate` record the receipt's `lean_toolchain` and `mathlib_rev` (first 10 characters) into
  the package's `lean_toolchain` and `mathlib_pin`, which are receipt-bound facts at the gated commit; after a
  deliberate pin bump `list` showed the old Mathlib pin. Each is adopted only when it agrees with the file
  committed at the receipt's commit (`lean-toolchain`; the mathlib rev in `lake-manifest.json`, prefix-equal);
  otherwise the recorded value is kept, the gate still passes, and `NAME: pins kept: receipt mathlib_rev X does
  not match lake-manifest.json at <c12> (Y)` is printed (JSON `pins_kept` {field: {receipt, manifest}}). When either changes, one line `NAME: pins updated from
  the receipt: ...` is printed and the `gate-passed`/`regated` event gains `pins` {field: {from, to}} (JSON
  `pins`, `{}` when unchanged). A recorded pin that is a prefix of the receipt's rev, or the reverse, is
  unchanged; an identical re-gate stays a no-op; `gate --check` reports `· pins: gate would record ...` and
  `· pins kept: ...` and writes nothing (field report).

### Changed

- `next` blocks a comparator step (`comparator-receipt`, `comparator config`) when the package's `lean-toolchain`
  at HEAD is below the comparator floor `audit` checks, instead of recommending it: `command` is null, the
  blocker kind is `below-toolchain-floor` {lean_toolchain, floor, deferred_command}, and the reason says to bump
  the toolchain, commit and re-gate first (field report).
- The `results-ledger:` line after `gate` and `promote --yes` names what to run and where the term is defined:
  `lean-pkg status NAME`, `lean-pkg claims ledger NAME`, and the new "Results ledger" section of
  docs/lifecycle.md (lean-pkg keeps no results ledger; it is the project's own record). `--json` adds the line
  as `rl_hint` (field report).
- The stderr `WARN` for a private-looking local path in a receipt field now says what happened to the receipt:
  `WARN: receipt field F contains a private local path (kept: ...; --refuse-private refuses such a receipt)`.
  It read `nothing copied (refused; reason below)` under `gate --check` (and after `comparator --replace`)
  although the receipt was accepted; `nothing copied: refused for another reason, below` is now printed only
  when the gate refused. The `--refuse-private` refusal text is unchanged (field report).

### Fixed

- `search`: a GitHub sub-search that returns exactly its result limit (`--limit 30`) is reported as truncated.
  The source block gains `capped[]` (the parts at the cap, e.g. `["code"]`) and `cap_limit`, distinct from
  `partial[]` (a part failed); the source is added to `truncated_sources` (`complete: false`), the `incomplete:`
  line reads `github: code search returned its 30-result limit`, `consulted:` says `github (capped, 30 hits)`,
  and the `--record` page marks it `capped: ...` in its Sources table with an `Incomplete: ... more matches may
  exist than the ones listed.` sentence. A query that returned 30 code hits read as complete (field report).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23408819](https://doi.org/10.5281/zenodo.23408819)

## [0.7.41] - 2026-10-15

### Fixed

- `search`: a registered package whose checkout lies inside another's (a `contrib/` package inside a companion's
  `lean/`) is no longer scanned as part of the outer package, so its declarations are attributed to it alone
  (field report).
- `claims sync` / `claims check`: a length error names the limit and the cause. A single-line citation of 301
  characters was refused with only `citation must be null or one line`; it now reads `... one line of at most 300
  characters; it is 301 characters, over the 300-character limit`, a multi-line value says `it spans N lines`, and
  `summary` and each `aliases[j]` (120) name theirs the same way (field report).

### Changed

- `claims sync` warns when the commit it pins is on no remote-tracking branch of the checkout (as of its last
  fetch): readers of the registered repository cannot inspect such claims. The sync still succeeds; `--json`
  carries `pin_published` (`true`, `false`, `null` without a remote) (field report).
- `search --record` prints the MkDocs nav note only when the repository has an `mkdocs.yml`; otherwise `nav_hint`
  is `null` and `record.mkdocs` is `false` (field report: noise in plain Lean repositories).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: none. Zenodo's GitHub archive was unreachable when this release was published, so no
version record exists; cite 0.7.42 or the concept DOI [10.5281/zenodo.23272098](https://doi.org/10.5281/zenodo.23272098).

## [0.7.40] - 2026-10-15

### Added

- `lease` is accepted as the name of `claim` (the registry's own word for what it takes); it is a write in every
  respect, including committed mode and the registry lock (field report).
- A lease that lapses mid-workflow is said out loud (field report: a release lease lapsed overnight while its
  holder waited on a decision). `status NAME` ends with `lease: EXPIRED <age> ago (<agent>); renew no longer works:
  lean-pkg claim ...` for a lapsed lease and `lease: expires in <time> (<agent>); keep it: lean-pkg renew ...` for
  one lapsing within 2 h, and `--json` carries `lease_state` {state, seconds_left}. Any other command naming that
  package prints the same as a stderr `WARN`, so the holder hears it on its next command.

### Changed

- A write that runs without committed mode no longer leaves a shared registry clone dirty in silence. When the
  registry sits in a git work tree and the write leaves its file or event log modified, stderr ends with
  `NOT COMMITTED: <files> modified in <clone>; every --commit/--push write to this registry refuses until they are
  committed: git -C <clone> commit ...`, and a `--json` payload gains `registry_uncommitted`. A regate run that
  way was reported done while other agents' committed writes were refused for about four hours (field report).
- The committed-mode refusal over modified registry files names who left them: the last uncommitted event
  (event, package, agent, time, `+N more`), the package's lease holder and whether that lease is live, and the
  `git commit` that clears it, so the blocked writer need not read `git diff`.

### Fixed

- `search` no longer reports a complete search when GitHub answered only in part. When `gh search code` failed
  (for example HTTP 403, rate limit) and `gh search repos` worked, the github source read `ok, 0 hits` with the
  failure only in its note, and `--json` said `complete: true` (field report). Every source block now carries
  `partial[]` (`["code"]` or `["repository"]` for GitHub, empty otherwise); a source with a failed part is added to
  `truncated_sources`, makes `complete` false, and is named on the `incomplete:` line
  (`incomplete: github: code search failed; a zero here is not a negative result`); the `consulted:` line reads
  `github (partial, 0 hits)`. A `--record` page shows `partial: code search failed` in its Sources table and no
  longer writes `Not found in github at live` as if the code had been searched.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23406651](https://doi.org/10.5281/zenodo.23406651)

## [0.7.39] - 2026-10-15

### Changed

- docs/prior-art.md: "While the paper is being written", a synthetic co-development example of the discover, pin,
  check-compatibility, decide (require, reuse, vendor, contribute, build) and look-again cycle, including how to
  tell a bounded search from an absence (`complete`, `truncated_sources`, `not_searched_reasons`) and that Loogle
  and LeanSearch answer for Mathlib master, not your pin. The co-development page links to it.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23401596](https://doi.org/10.5281/zenodo.23401596)

## [0.7.38] - 2026-10-15

### Added

- `search` says why a package was not searched by declaration: `--json` `coverage.not_searched_reasons[]`
  {package, code, remedy} with codes `no-path` (no local_path recorded), `no-checkout` (not a directory on this
  host), `no-git-head` (no commit, or not a git work tree) and `scan-error` (git grep failed). The remedy names only
  read-only commands keyed by the package name, never a host path or git's stderr. `coverage.not_searched` stays
  the list of names. The coverage line groups by reason when several apply (`no checkout: a, b; no git HEAD: c`),
  and a `--record` page counts them (`no checkout: 1, no git HEAD: 1`) (field report).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23400407](https://doi.org/10.5281/zenodo.23400407)

## [0.7.37] - 2026-10-15

### Fixed

- `search` no longer misses a declaration silently when a package has many candidate files. The declaration search
  read only the first 200 files that matched the `git grep` prefilter and reported nothing about the rest, so a
  theorem in the 201st file returned zero hits (field report with a synthetic 201-file fixture). Files are now read
  through one `git cat-file --batch`, the cap is 2000, and a package past it is reported: `--json`
  `coverage.declaration_files_capped[]` {package, candidates, inspected}, `truncated_sources: ["registry"]` and
  `complete: false`; the coverage line names the package and the `incomplete:` line says a file cap was hit. The
  10-per-package display cap is separate and still counted as `declaration_hits_omitted`.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23398491](https://doi.org/10.5281/zenodo.23398491)

## [0.7.36] - 2026-10-15

### Added

- Documentation: [Develop a paper with its Lean companion](docs/paper-companion.md), a workflow guide with a synthetic
  example for checking intermediate results while a paper evolves (layout, exact statements, checkpoints, reuse
  and its limits, a coverage map, the final deliverable). It separates what Lean, `lean-pkg` and an external
  manuscript workflow each do, and states that a certificate covers its exact formal statements, not the paper.
  README gains the use case; the llms rules gain one sentence.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23396606](https://doi.org/10.5281/zenodo.23396606)

## [0.7.35] - 2026-10-15

### Changed

- `receipt slurm|systemd` refuses a verify log whose `axioms:` line omits an axiom that the log's own
  `#print axioms` output reports, the axioms counterpart of #108's `sorry-count:` check. Axiom names are compared
  without a universe suffix (`Classical.choice.{u}` is `Classical.choice`), also in the list derived when the log
  has no `axioms:` line. None of the 20 committed verify logs checked is affected, including five whose output
  prints universe suffixes.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23393868](https://doi.org/10.5281/zenodo.23393868)

## [0.7.34] - 2026-10-15

### Changed

- `receipt slurm|systemd` refuses a verify log whose `sorry-count:` line declares fewer than the log's own
  `declaration uses 'sorry'` warnings. A script's count often comes from an inventory of declarations; one that
  lists only `theorem`s printed `sorry-count: 0` while Lean warned about a `sorry` in a `lemma` (field report, G7).
  None of the 20 committed verify logs checked (every registered package with a checkout on the maintainer's
  host) has such a warning.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23384932](https://doi.org/10.5281/zenodo.23384932)

## [0.7.33] - 2026-10-15

### Added

- `search` says when it was incomplete: `--json` gains `complete` (no source skipped), `searched` and
  `skipped_sources[]`, and the text output adds `incomplete: searched N of M sources; skipped: ...; a zero here is
  not a negative result` before the `consulted:` line. A LeanSearch outage left only `skipped: HTTP 500` on one
  source line, and a copied record said "0 hits" (field report).

### Fixed

- `receipt --append-readme --readme-heading` no longer prints the commit twice: a heading that already starts with
  this receipt's commit (`4095a30: ...`, backquoted or not) has that prefix dropped, since the entry adds it
  itself; any other SHA is kept (field report).
- `gate` and `gate --check` on an `active` package now print the exact move it needs first,
  `lean-pkg update NAME --status gate-pending --reason "receipt for <c12> ready"`. The receipt's `next:` hint led
  to a refusal that did not say how to reach gate-pending (field report).
- `test_make_test_removes_its_bytecode_cache_on_sigint` gives its `make test` child the default SIGINT disposition.
  A suite started as `( make test ) &` from a script, or under nohup, runs with SIGINT ignored, which is inherited;
  the recipe's trap then never ran and the test failed with "make test still running 15 s after SIGINT". A new
  test runs it in a pytest that starts with SIGINT ignored.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23384445](https://doi.org/10.5281/zenodo.23384445)

## [0.7.32] - 2026-10-14

### Added

- `receipt slurm|systemd --json` gains `sealed[]` {role, path, sha256, receipt_key}: every file the run wrote and
  bound (the receipt, the redacted log with `report_sha256`, and for `receipt systemd` the normalised unit
  properties with `unit_properties_sha256`), empty on a refusal. A caller takes a sidecar from it instead of
  guessing by file name; `receipt systemd`'s `properties` key stays the raw, unsealed capture, whose bytes can
  differ in order from the sealed file (field report, SWE round 3). Additive; no receipt bytes change.

### Changed

- Documented the layout for workflows that edit progress files after every replay: those files live outside
  the package directory (docs/receipts.md, "Progress files live outside the package directory"), and the
  evidence-only rule is unchanged. The opt-in `evidence_paths` of #101 is reverted before any release.
- CI's private-boundary job also runs `scripts/private-boundary-check.sh --history` on a full-depth checkout, so
  a private string in a commit message (or in any blob of the pull request's history) fails the pull request
  before it reaches `main`. The tree scan alone let one through in #94's commit messages.
- `search`: a LeanSearch answer of 500-599 is now skipped as `HTTP <status>: service error at leansearch.net;
  retry later`, and a 404 as `HTTP 404: API moved (https://leansearch.net/search not found); the leansearch adapter
  needs updating`, instead of a bare `HTTP <status>` (other statuses unchanged). On 2026-10-14 every query
  answered 500 while the request matched the site's own page, and the bare status left open which side was at fault.
- docs/how-to.md: `public-safety` blocks a lease holder's name recorded in a progress file, because it derives
  that name from the package record. Write the lease line in its redacted form, pointing at
  `lean-pkg status NAME --fields lease`, or keep the name and exempt that one file with a scoped
  `allow: PROGRESS.md: ^<agent-name>$` (#99; behaviour unchanged).

### Fixed

- `claims check FILE`, with FILE an existing `.yaml`, `.yml` or `.json` file, is a usage error naming
  `claims check --file FILE` (exit 2) instead of "unknown package" (field report from a lean-dev wave).
- `receipt slurm --sacct-file` saved with other columns was read by position, so `JobID|JobName|Partition|...`
  reported the job name as the State and the partition as the ExitCode ("not a clean finish"). A header line
  naming `JobID`, `State` and `ExitCode` (sacct `-P` without `-n`) now locates them in any order; without one, a
  second column that is not a Slurm state or a third that is not `N:N` is refused as `unexpected sacct format`.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23383032](https://doi.org/10.5281/zenodo.23383032)

## [0.7.31] - 2026-10-14

### Added

- `register NAME --path DIR --like OTHER`: register a sibling of a registered package (for example `lean-r2/`
  beside `lean/` in one manuscript repository). `repo`, `owner_project`, `upstream_target` and `automation` come
  from OTHER unless given; visibility is never copied. Copying OTHER's repo is refused when the two checkouts are
  in different git repositories. A note says whether the toolchain and Mathlib pin match OTHER's; `--json` gains
  `like`, the `registered` event `like`. `--repo` is now optional when `--like` gives it.
- `register` warns when the checkout is inside, or contains, another registered package's directory, and when its
  `lake-manifest.json` has a path dependency outside the package directory.

### Changed

- `gate` (and every reader that re-validates a receipt: `gate --check`, `--regate`, `claims ledger`, `next`,
  `palomar`, `index check`) refuses a receipt whose `lake-manifest.json` at the bound commit has a `path` package
  whose `dir` is absolute or leaves the package directory: the receipt does not bind those sources, so an edit to
  them was never drift. Judged on the bound commit's tree, a path dependency is also refused when it is, or passes
  through, a symlink, a submodule or an untracked directory (`.lake/`), or contains a submodule; and any committed
  symlink whose target is absolute or has a `..` component is refused, path dependency or not. A tracked
  directory inside the package is accepted; a manifest that is not valid JSON is refused. `gate --check` adds
  `✓ lake-manifest.json` and `✓ no symlink` lines. The tree read fails closed: a `git ls-tree` or `git cat-file`
  error, or a record it cannot parse, is a refusal, never an empty or a safe tree.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23379162](https://doi.org/10.5281/zenodo.23379162)

## [0.7.30] - 2026-10-14

### Changed

- `promote` now refuses unless `claims ledger NAME` at the promote stage is `ready`: every `reusable` claim
  verified, each theorem and lemma among the declarations the comparator PASS compared. A comparator PASS
  alone no longer suffices, and a package without claims, or with none `reusable`, is refused as `unknown`.
  `publish --dry-run` shows the same checklist line; `promote --json` and `publish --json` gain
  `claims_ledger`. `next` recommends `publish --dry-run` only once the ledger is ready, otherwise the
  ledger's first fix (`comparator config --from-claims` for an uncompared claim, else `claims ledger NAME`);
  its `--json` state gains `claims_ledger` (#80).

### Added

- `lean-pkg receipt systemd` (alias `receipt local`): the lower-tier receipt from a finished systemd `--user`
  service unit, for light checks run locally in a capped unit, through the same seal, field, redaction and
  public-safety pipeline as `receipt slurm` (now shared, `receipt.produce`). `--run -- CMD ...` starts the command
  bounded (`systemd-run --user`, `MemoryMax=8G`, `MemorySwapMax=0`, `CPUQuota=400%`, `RuntimeMaxSec=4h` by default,
  `OOMPolicy=stop`) with `RemainAfterExit=yes`, so the finished unit is not collected before its properties are
  captured to `<log>.unit.properties`; then it is stopped and reset. The checkout must be at `--commit` with no
  tracked change under the package directory before and after the run (edits elsewhere in a manuscript
  repository that holds the package in a subdirectory do not count). `--properties-file` reads saved `systemctl --user show` output plus a
  `Hostname=` line; without either the unit is read live. Refused: a unit not found, not terminal, `Result` other
  than `success` (`oom-kill`, `timeout`, `signal` named), a non-zero exit or a signal, restarts, a stdout
  `invocation-id` from another run, and every `receipt slurm` refusal. `job_id` is
  `systemd-user:<unit>:<InvocationID>@<host>`, the host taken from the running system; the normalised properties
  are written beside the receipt (additive key `unit_properties_sha256`). The checkout's path, `$HOME` and
  `/run/user/N/` are redacted to `<repo>`, `<HOME>`, `/run/user/<UID>/` before the scan.
- `lean-pkg claims ledger NAME [--stage gate|promote]`: per claim, named diagnostics from the recorded
  receipts, re-checked with `gate`'s and `promote`'s validators; a claim is `verified` only with zero
  diagnostics. The package status fails closed (`unknown` with no claims or no `reusable` claim; `failed` when
  evidence contradicts a required claim; `ready` only when every required claim is verified), and at the
  promote stage a lower-tier receipt alone never closes a reusable theorem or lemma. Read-only; exit 0 only
  when ready; `--json` carries a `ledger_digest`. Codes in `docs/lifecycle.md` (#80).

### Changed

- `llms.txt` is now generated whole: `make docs` writes it and `docs/llms.txt` from `LLMS_TXT_HEADER` plus the
  `lean-pkg llms` text, and re-renders `index/README.md`. The test now requires byte equality (it only checked
  that the contract appeared somewhere in the file), and CI runs `make docs` then `git diff --exit-code`, so a
  stale generated file fails CI (#81).
- The pull request template asks for evidence as well as checkboxes: the commands that actually ran with
  their observed results (a gate that could not run is listed as not run, with the reason), regression
  evidence for a fix, and a new "Remaining proof gaps" section. An unknown effect is written "unknown", never
  "no" or "none". `CONTRIBUTING.md` points to them (#83).

### Fixed

- Committed mode no longer overwrites a `--json` payload's own `"commit"`. `gate`, `comparator` and other
  writes report the certified source commit under `"commit"`; committed mode replaced it with the registry
  transaction object, so the key was a string without the mode and an object with it, and the source commit
  was lost. The transaction is now always under `"registry_commit"` {sha, pushed, error, push_error,
  push_attempts, rebased}, and still also under `"commit"` when the payload has no `"commit"` of its own.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23377856](https://doi.org/10.5281/zenodo.23377856)

## [0.7.29] - 2026-10-14

### Changed

- `make cut-release` now waits up to 300 s (was 900 s) for the Zenodo version DOI by default; Zenodo listed
  0.7.28 about a minute after its tag. `DOI_WAIT=seconds` still overrides it, and a timeout still only warns, so
  `make record-doi VERSION=X.Y.Z` can finish step 7 later.

### Fixed

- `receipt slurm` no longer reads a log without a `sorry-count:` line as `sorry_count 0` unless the log shows
  the build finished (Lake's `Build completed successfully`, or a line starting `lake build: ok`). A cut-short or
  wrong log is now refused as "the sorry count is unknown", matching how a log without axioms output is refused
  (#82).
- `receipt slurm` re-run for the same job and log is no longer refused once the clock has moved: when the log
  has no `generated-at:` line and the receipt already written matches in every other field, its `generated_at` is
  kept and the re-run is an identical no-op. Any other difference is still refused. This also fixes the flaky
  `test_append_readme_writes_the_block_once`, whose clock is now frozen (#85).

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23366554](https://doi.org/10.5281/zenodo.23366554)

## [0.7.28] - 2026-10-13

### Added

- `make cut-release VERSION=X.Y.Z` (`scripts/cut-release.py`) runs the RELEASING.md checklist end to end:
  citation bump, public-safety scan, version files, release commit and push, `scripts/release.sh`, and the
  Zenodo version DOI. Re-running after a failure resumes where it stopped. `make record-doi VERSION=X.Y.Z`
  (`scripts/record-doi.py`) is step 7 on its own: it follows every page of Zenodo's search (anonymous pages
  hold 25 records, oldest first), checks the record's concept and tag, and is idempotent.
- `LEAN_PKG_COMMIT_TRAILER` adds `Key: value` trailers (one per line, e.g. `Co-Authored-By: Name <email>`) to every
  commit `make cut-release` and `make record-doi` make; a malformed value is refused before anything is written.

### Changed

- RELEASING.md gains checklist step 2a: point the BibTeX examples in `README.md` and `docs/index.md` at the new
  version in their own `citation:` commit before the release commit. Existing step numbers are unchanged.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23344843](https://doi.org/10.5281/zenodo.23344843)

## [0.7.27] - 2026-10-12

### Changed

- `scripts/release.sh` (`make release`) retries the tag push, the GitHub release and the Pages build request on
  transient network errors (10, 20, 40 s; tune with `LEAN_PKG_RELEASE_RETRIES` and `LEAN_PKG_RELEASE_RETRY_DELAY`)
  and stops at once on a permanent refusal. Re-running after a partial failure completes only the missing steps;
  a tag at another commit or object is refused, never forced. It now requests the Pages build itself. (#73)

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23320040](https://doi.org/10.5281/zenodo.23320040)

## [0.7.26] - 2026-10-11

### Changed

- `receipt slurm --stdout` now persists the seal evidence it checked: the receipt gains the additive keys
  `job_stdout_sha256` (the job stdout file) and `manifest_sha256` (`lake-manifest.json` at the commit), which
  `validate_receipt` and `gate` ignore, the README block a `- Seal:` line naming both, and `--json` a `seal` object
  (null without `--stdout`). `--log` help now says `--checker TEXT` is required when the log has no `checker:` line;
  `--redact` help says the built-in prefixes become `<USER>` while `--redact` matches become `<redacted>`. (#72)

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23290206](https://doi.org/10.5281/zenodo.23290206)

## [0.7.25] - 2026-10-11

### Fixed

- Committed mode now treats a push that lost a concurrent ref update as a rejection (origin moved on), so #68's
  fetch, rebase and retry run: GitHub's `! [remote rejected] main -> main (cannot lock ref 'refs/heads/main': is at
  <sha> but expected <sha>)` and the `--force-with-lease` form `(stale info)` were classified as permanent failures.
  A `[remote rejected]` with any other reason (`pre-receive hook declined`, a protected branch) stays permanent and is
  not retried. (#71)

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23289837](https://doi.org/10.5281/zenodo.23289837)

## [0.7.24] - 2026-10-10

### Added

- `gate NAME --receipt R --regate [--reason TEXT]` re-gates a `verified-private` (or `public`) package in one step:
  the same validations as `gate`, status unchanged, one `regated` event {previous_commit, commit, job_id, reason},
  so one registry commit and push in committed mode instead of two. The receipt's commit must descend from the gated
  commit unless `--reason` is given (recorded as `non_descendant: true`); `gate --check --regate` validates without
  writing. Plain `gate` on a `verified-private` package is still refused, and the message now names `--regate`;
  `next` recommends `gate --regate` where it recommended `update --status gate-pending` for a moved HEAD. (#67)
- Committed mode retries a failed push (#68): a transient transport error (connection reset,
  `kex_exchange_identification`, `Could not read from remote`, timeout, HTTP 5xx) is retried with backoff (env
  `LEAN_PKG_PUSH_RETRIES`, default 4; `LEAN_PKG_PUSH_RETRY_DELAY`, default 5 s, doubled: 5/10/20/40 s), each retry
  reported on stderr. The `--json` `commit` object gains `push_attempts` and `rebased`.

### Changed

- A push rejected as non-fast-forward fetches and rebases the registry commit as often as the retry budget allows
  (was: once). A conflict only in the event log is resolved as a union of both sides' lines in timestamp order (was:
  a `merge=union` attribute, which kept file order); any other conflict aborts the rebase, leaves the clone as it
  was (commit kept, ahead) and the #54 failure line ends `; rebase conflict in <files>`. (#68)
- `update --append-note` prints only the line it appended (`appended note: YYYY-MM-DD (A): TEXT`) instead of the
  whole notes field before and after, which buried the result for a long-lived package. The `updated` event's
  `notes_from` and the `--json` `changes.notes` {from, to} are unchanged. (#69)
- `lean-pkg receipt slurm --job J --log PATH --commit SHA [--repo DIR] [--redact REGEX ...] [--sacct-file F]
  [--out PATH] [--json]` writes a lower-tier receipt from a finished Slurm job: the main `sacct` line must say
  `COMPLETED` and `0:0` (`--sacct-file` reads saved output on a host without Slurm); the verify log's single
  `verify-log-sha256:` line must equal the SHA-256 of the log without that line; `lean-toolchain:`, `mathlib-rev:`,
  `checker:`, `sorry-count:` (0) and `axioms:` are read from it, and the toolchain must match the one committed at
  `--commit`; per-job `/tmp/<name>-job<N>/` and `/scratch/<user>/` prefixes and `--redact` matches are redacted, and
  any public-safety blocking hit left in the log or the receipt refuses. Every refusal writes nothing. On success it
  writes `<c12>-<job>.verify.log` (redacted; its SHA-256 is `report_sha256`) and `<c12>-<job>.json` under
  `.lean-receipts/`, and prints the README line and the `gate NAME --check --receipt` command. docs/receipts.md
  documents the log lines and the seal rule. (#70)
- `lean-pkg receipt slurm --job J --log PATH --commit SHA [--stdout PATH] [--stderr PATH] [--checker TEXT]
  [--repo DIR] [--redact REGEX ...] [--sacct-file F] [--out PATH] [--append-readme] [--json]` writes a lower-tier
  receipt from a finished Slurm job. The main `sacct` line must say `COMPLETED` and `0:0` (`--sacct-file` reads saved
  output on a host without Slurm). The job stdout's `verify-log-sha256` must equal the raw verify log's SHA-256, its
  `pre-manifest-sha256` and `post-manifest-sha256` must be equal and equal the committed `lake-manifest.json`'s, and
  `--stderr` must be empty; without `--stdout` the log must carry its own `verify-log-sha256:` seal. `lean_toolchain`
  and `mathlib_rev` come from the commit (a disagreeing log line refuses); sorry count and axioms come from the log
  (`sorry-count:`/`axioms:` lines, else its `declaration uses 'sorry'` warnings and `#print axioms` output); `checker`
  from `--checker` or the log. The per-job `/tmp/<account>-job` prefix, `/scratch/<user>/` and `--redact` matches
  are redacted, and any public-safety blocking hit left in the log, the receipt or the README entry refuses. Every
  refusal writes nothing. On success it writes `<c12>-slurm-<J>.json` (`job_id` `slurm-<J>`) and
  `<c12>-slurm-<J>-verify.redacted.log` (its SHA-256 is `report_sha256`) under `.lean-receipts/`, prints the README
  entry (`--append-readme` appends it to `.lean-receipts/README.md`: state, exit, elapsed, TotalCPU, log name and
  hashes) and the `gate NAME --check --receipt` command. docs/receipts.md documents the seals and the log lines.
  (#70)

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23289295](https://doi.org/10.5281/zenodo.23289295)

## [0.7.23] - 2026-10-10

### Added

- `comparator-receipt --unit-size K` (env `LEAN_PKG_COMPARATOR_UNIT_SIZE`) decouples the judge unit size from
  concurrency: each configuration's pending slots are cut into contiguous units of at most K names, and `--judges N`
  is then only how many units run at once (default 1). `--unit-size 1 --judges 1` judges each name alone, one at a
  time, with every accepted slot cached at once, so a capped run resumes exactly where it stopped. Without
  `--unit-size`, `--judges N` behaves as before. The runner prints `units: M of at most K names, width N` once; the
  receipt and `stages.json` gain the additive `unit_size` (`K` or `null`) beside `judges`; a value that is not a
  positive integer exits 2, and the legacy mechanism refuses the flag. (#60)
### Changed

- `comparator-receipt --estimate`: the sample has a floor of `max(5, ceil(0.25 * slots))` (capped at the slot
  count), which is also the default `--sample`; a smaller `--sample` or `--slots` subset is refused (exit 2,
  nothing written) unless `--force-sample`. `recommended_cap` uses the per-slot max model
  (`per_slot_max_seconds * slots / judges`) instead of the mean when the sample covers less than half the slots.
  The estimate JSON is schema `comparator-estimate/2`. A field run had capped a 16-slot configuration at 3000 s from
  a sample of 2; the unsampled 14-name unit outran it. (#59)

### Added

- `comparator-receipt --estimate` samples the heaviest slots first: each slot is weighted by the size of the olean
  of the module its name's longest namespace prefix names (0 when none matches), and the `max(1, ceil(0.2 * K))`
  heaviest are taken before the namespace-stratified fill. The estimate gains `estimated_seconds_max`, `cap_model`
  (`max` or `mean`), `sample_floor`, `sample_forced`, per-row `weight_bytes`, `weight_module` and `heavy`, and a
  `whole_unit_warning` (a unit's export pays its names' union closure, which isolated timings do not bound; per-name
  units with `--unit-size` keep the model valid and the run resumable). `--force-sample` accepts a sample below the
  floor with a warning. docs/comparator.md documents the floor, the weight rule, both cap models and the warning.
  (#59)
### Fixed

- `comparator --check` (and `gate --comparator`, `index add`/`index check`, which share the validation) no longer
  refuses a receipt the runner wrote from a configuration that omits `definition_names`: a list field missing (or
  `null`) in the committed configuration now means `[]` on the check side too, as the runner records it, so the
  `receipt definition_names differs from the config ([] vs None)` refusal is gone; a real difference (`["a"]` vs
  `[]`) is still refused. The runner names a missing `permitted_axioms` up front instead of calling it "not a list
  of strings". docs/comparator.md says which list fields may be omitted. (#61)
- `comparator-receipt` (toolchain mechanism) on a project without Mathlib no longer fails as
  `lake comparator did not accept the solution`: the vendored `verify-comparator.sh` ran `lake exe cache get`,
  which fails there with `unknown executable cache`. The runner refuses such a project before any stage with
  `the toolchain mechanism needs a Mathlib dependency (lake-manifest.json has none); add it and run lake update`.
  `COMPARATOR_RECEIPT_NO_MATHLIB=1` declares a project that knowingly has none; the runner then sets
  `VERIFY_COMPARATOR_SKIP_CACHE_GET=1`, which the vendored script reads to skip its `lake exe cache get` (a local
  change recorded in its header; the slot cache, bound to the script's sha256, is invalidated once). A judge that
  exits non-zero before judging (no `== lake comparator` line from `verify-comparator.sh`, no rejection line from
  `comparator-check.sh`) is now reported as `the judge tool failed before judging`, with its last log line, not
  as a rejected proof. docs/getting-started.md and docs/comparator.md state the Mathlib requirement. (#62)

### Changed

- Documentation gaps from the first stranger test: getting-started step 1 builds a minimal Challenge/Solution
  project from scratch (module names are file paths; every `comparator.json` field, `definition_names: []`
  included); README marks the `register` placeholders and says `NAME` is the registered name and `--path` is
  `$HOME`-relative; the pre-public install text is gone; the worked example pins Lean v4.35.0-rc2 with
  toolchain-mechanism output; "about 25 minutes" is the legacy mechanism only; README lists `bwrap` and
  explains `COMPARATOR_RECEIPT_ALLOWED_HOSTS`; commands and expected output are separate blocks.
  Decision 0006 records the G1 transcript. (#63, #64, #65, #66)

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23287981](https://doi.org/10.5281/zenodo.23287981)

## [0.7.22] - 2026-10-10

### Added

- `comparator-receipt` records whether the `build` stage compiled anything: the receipt and `stages.json` gain the
  additive `build_provenance` `{compiled, modules_built, prebuilt, source}`, decided from the mtimes of the package's
  own oleans under `.lake/build/lib/` before and after the stage, with Lake's `[i/n] Built` lines as a second witness.
  `COMPARATOR_RECEIPT_BUILD_SOURCE` declares where a prebuilt `.lake/build` came from (free text, redacted). A reused
  or `--from-prepared` setup carries the provenance recorded when it was built. The runner, `comparator --check` and
  `gate --check` print `build: compiled N module(s)` or `build: prebuilt (source: ...)`; validators ignore the key.
  docs/comparator.md says when oleans built elsewhere are acceptable. (#56)
- `COMPARATOR_RECEIPT_LEAN_THREADS=N` sets `LEAN_NUM_THREADS=N` for the `lake`/`lean` children of the setup and
  comparator stages (the children `COMPARATOR_RECEIPT_STACK` reaches), so a memory-tight host serializes the build
  without a `COMPARATOR_LAKE` wrapper (Lake 5 has no `-j`; the wrapper stays documented as the fallback). The runner
  prints the applied value and the receipt records it as the additive `lean_threads` (`N` or `null`); a value that
  is not a positive integer exits 2. (#55)
- `report --body TEXT` and `report --from-log FILE[:N]`: describe friction that has no cheap re-run (a failure
  inside a long stage, a timeout). `--body` is free text and `--from-log` the last N lines (default 200) of a stage
  log under a `Log excerpt` line; both go first in What happened, before the `--command` re-run when that is given
  too, and are redacted like every captured text (the final redaction gate still refuses on a residual blocking
  hit). At least one of `--command`, `--body`, `--from-log` is now required (exit 2 otherwise); a missing log file
  or an `N` that is not a positive integer is a usage error. `--json` gains `log_excerpt` {path, lines} with
  `--from-log`. (#55)

### Changed

- `report` now requires one of `--command`, `--body` or `--from-log` (exit 2 otherwise); a bare
  `lean-pkg report` used to produce a host-only report. (#55)
### Changed

- The `make test` SIGINT test is deterministic: readiness wait, own `waitpid(WNOHANG)` deadline loop. (#57)

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23283225](https://doi.org/10.5281/zenodo.23283225)

## [0.7.21] - 2026-10-10

### Added

- `gate` and `gate --check` run the `claims/1` schema check (the one `claims sync` applies) on the package's claims
  file as tracked at the receipt's commit, never the working tree, then `claims sync`'s declaration check with each
  claim's file read at that same commit. `--check` prints
  `✓ claims.yaml at <commit12>: schema ok (N claims), declarations found`, or
  `✗ claims.yaml at <commit12>: <first problem> (+k more)` (schema errors first, then missing declarations in
  `claims sync`'s wording) and exits 1 (`ok: false`); `gate` refuses either kind before anything is copied or
  recorded, naming `claims check --file` (schema) or `claims sync` (declarations) and the new-receipt cost of the fix.
  No claims file tracked there: a neutral `·` line. Both add `claims_schema` {checked, commit, file, ok, claims,
  errors[], declarations {checked, ok, problems[]}} to `--json`. (#58)
- `claims check --file PATH`: schema-check a working-copy claims file before it is committed (schema only: no
  checkout, so declarations are not looked up), without the registry
  (`NAME` optional; if given it must be the file's `package`); exit 0/1, `--json` `{ok, path, claims, errors[]}`.
  (#58)

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23282388](https://doi.org/10.5281/zenodo.23282388)

## [0.7.20] - 2026-10-10

### Added

- DOI-only track for `record doi-minted`: an optional record field `track: palomar | doi-only` (absent = palomar),
  set by `update NAME --track doi-only|palomar --reason R`, checked by `validate`, readable with `--fields track`.
  On the DOI-only track (the record's `track`, or `record ... doi-minted --track doi-only`) a public package records
  its DOI without a `palomar-*` event (rule doi-in-palomar skipped); a non-public package is refused (rule
  doi-only-public). The `doi-minted` event carries `track`. (#51)
- `comparator-receipt` stack limit: before the `build` stage (and before the comparator stage of a reused or
  `--from-prepared` setup) it warns when the soft `RLIMIT_STACK` is 8 MiB or less, since a `lean` SIGSEGV (exit 139)
  in `lean::sharecommon_quick_fn::visit_ctor` on a large module is a stack overflow;
  `COMPARATOR_RECEIPT_STACK=unlimited|<kB>` raises the soft limit for the `lake`/`lean` children of the setup and
  comparator stages (never above the hard limit; an invalid value exits 2), and the receipt records it as the additive
  `stack_limit` `{soft_kb, hard_kb, source}`. docs/comparator.md adds serial builds on a memory-tight host
  (`COMPARATOR_LAKE` wrapper exporting `LEAN_NUM_THREADS=1`, since Lake 5 has no `-j`; `systemd-run --user --scope -p MemoryMax=...`; the estimate reports time, not
  memory) and hosts without user namespaces (EL7 compute nodes cannot run the toolchain mechanism; run
  `comparator host-check` on every candidate host first). (#52)
- `search`: a registered package without synced claims is searched by declaration in its checkout at HEAD
  (`git grep` over tracked `*.lean` files: declaration names and their docstrings), reported with
  `hit_kind: declaration (unclaimed)`, trust `none`, `PATH:LINE`, after the claim hits; a package without a git
  checkout is not searched. A `registry coverage:` line before `consulted:` names the blind sources, so a zero is
  not read as absence; `--json` gains `coverage` and the `--record` page states the counts. (#49)
- `search --record`: after writing the prior-art page it prints `note: <path> is new; a strict MkDocs build needs a
  nav entry (or a literate-nav glob) for it`, and `--json` carries `nav_hint` (`path`, `reason`). The consumer's
  `mkdocs.yml` is not edited. (#50)
- `audit`: informational finding `claims-coverage-none` (level `info`, also under `--promotion`; never fixed by
  `--fix`), one per package whose claims coverage is not `synced` (`none`, `empty` or `unsynced`), skipping
  `archived` and `upstreamed`, with detail ``claims: COVERAGE (search falls back to declarations; run `lean-pkg
  claims sync NAME`)``; `--json` findings carry `coverage`.
### Changed

- **Breaking for scripts that relied on silent replacement:** `update NAME --notes TEXT` over non-empty notes is
  refused (exit 2, nothing written, no event; `--json` `{"ok": false, "usage": true, ...}`) unless the new
  `--replace-notes` is given. The refusal names `--append-note` (the ordinary way to add a line),
  `--replace-notes`, and that replaced text stays recoverable from history (the `updated` event's `notes_from`).
  A replacement made with `--replace-notes` records `notes_replaced: true` on its `updated` event. `--notes` on
  empty notes, the same text again, and `--append-note` are unchanged; clearing non-empty notes (`--notes ''`)
  is a replacement and needs the flag. (#53)

### Fixed

- Committed mode: a push that fails now prints `push failed: origin/<branch>: <git error>` (git's reason, not the
  `To <url>` header a rejection prints first, and without a remote's trailing padding) and a second line naming
  the kept commit and `git push origin <branch>`; exit 1 as before; `--json` `commit` gains `push_error` (null
  unless the push failed). A `--push` write now refuses while the clone is ahead of `origin/<branch>` (an
  unpushed commit, from a failed push or a commit made outside lean-pkg), naming the commit and the `git push`;
  before, the unpushed commit was carried silently into the next write. `--commit` without push is unchanged.
  (#54)

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23281638](https://doi.org/10.5281/zenodo.23281638)

## [0.7.19] - 2026-10-10

### Added

- `public-safety --quiet` and `audit --quiet`: only the summary and verdict lines with their counts, no per-hit or
  per-finding line; exit codes and `--json` unchanged. (#44)

### Changed

- AGENTS.md and docs/agents.md state that `import lean_pkg` is not a supported interface: the CLI and its `--json`
  outputs are; internal function signatures may change in any release, and a change gets a CHANGELOG line. (#46)
- `--fields` (`status`, `list`, `board`) accepts every table column as an alias, beside 0.7.15's `pin` and
  `lease.expires`: `vis` (= `visibility`), `reaudit` (= `reaudit_after`), `expires` (= `lease.expires_at`, the
  `EXPIRES` column of `list`/`board`) and `lease.claimed` (= `lease.claimed_at`, the `CLAIMED` column of `leases`);
  output and the `fields` list carry the record key. `tests/test_columns.py` reads the headers of `list`, `board`,
  `leases` and the labels of the text `status` record from the rendered output and fails when a column has no
  `--fields` key or `--json` does not emit it (`leases`' derived `STATE` column maps to `live`/`invalid`). (#45)
- Verdict first (#44), now an AGENTS.md rule tested by `tests/test_verdict_first.py`: `audit` prints its count line
  "N finding(s): W warn, I info" before the findings as well as last; `index check` prints "N entries checked: all
  pass|FAILED" before the per-entry lines as well as last; `validate` prints `INVALID (N error(s))` before the
  `FAIL` lines as well as last. The last line of each is unchanged. `public-safety` already led with its summary.
- For callers of the Python module (not a supported API): `public_safety.report_lines(name, result, quiet=False)`
  gains the keyword `quiet`; existing two-argument calls are unaffected.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23280169](https://doi.org/10.5281/zenodo.23280169)

## [0.7.18] - 2026-10-10

### Added

- `next`, `status`, `gate` and `comparator` say when the package checkout is not on its default branch
  (`refs/remotes/origin/HEAD`, else `main`/`master`; local refs only) or is on a detached HEAD: a `notes[]` entry and
  a `note:` line in `next` (`evaluating branch X, not the default D`), a `branch:` line and an always-present
  `"branch": {current, default, detached, is_default}` object in `status` (`--json`), and a stderr `WARN` beside the
  dirty-tree one in `gate`/`comparator`. Never a refusal: HEAD is still what is evaluated. (#48)

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23279442](https://doi.org/10.5281/zenodo.23279442)

## [0.7.17] - 2026-10-10

### Added

- `next NAME [--agent A]`: read-only and offline (no `gh`, nothing written), the single recommended next command for a
  package and a one-line reason, decided from the registry record and the checkout with the validators the writers
  use (`gate`'s receipt check, the comparator check) and the existing next-command producers (`comparator config
  --coverage`, `publish --dry-run`): `claim`, `update --status ...`, `gate --check` / `gate`, `comparator-receipt`,
  `comparator config --from-claims`, `comparator`, `publish --dry-run`, `reservoir check`, `palomar prepare`,
  `record ...`, or nothing for `upstreamed`/`archived`. Exit 1 when blocked: a live lease held by another agent
  (with `--agent`), an unparseable lease, a missing checkout, a dirty tree while evidence is produced, a receipt
  `gate` would refuse or a recorded receipt that cannot be read. `--json`: `{ok, name, command, reason, blockers[],
  notes[], state{}}`. (#42)
- `llms --short`: a compact agent contract of about 40 lines (the title, the first lines of `PURPOSE`, `STANDING
  RULES`, and the first line of each subcommand), cut from the full contract by its section headers so it cannot
  drift; every line is a line of the full text. `--json` adds `"short": true`; plain `llms --json` is unchanged.
  (#43)
- `lean-pkg report [--command "ARGS"] [--package NAME] [--title T] [--enhancement] [--repo OWNER/NAME]
  [--dry-run|--yes] [--json]` (#47): a bug report in the shape of `.github/ISSUE_TEMPLATE/bug_report.md`
  (version, doctor and host-check summaries, the command re-run with its exit code and output, the
  package record), every captured text redacted (`<registry>`/`<checkout>` placeholders, home `~`, the
  public-safety families, patterns files and record-derived names); a dry run unless `--yes`, which
  files it with `gh issue create`.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23278906](https://doi.org/10.5281/zenodo.23278906)

## [0.7.16] - 2026-10-10

### Added

- Optional `lease.contact`: the address of the holding session (free text, typically an amsg address
  such as `lab-desk/n14-paper` or `@lean-ops`), so a reader of `leases` can tell who is live behind a
  lease. `claim NAME --contact TEXT` stores it; `renew NAME --contact TEXT` sets or replaces it, and
  `renew` (or the holder's re-claim) without `--contact` keeps it; `release` drops it with the lease.
  One line of at most 200 characters (empty, a newline or another control character, or longer: exit 2,
  nothing written). `leases` gains a last `CONTACT` column (blank when unset) and `--json` rows a
  `contact` (null when unset); `status NAME` shows it in text and `--json`, and `status`/`list`/`board
  --fields lease.contact` select it (null for a lease without one, not a usage error). The events
  `claimed`, `claim-forced` and `claim-refreshed` carry `contact` when the lease has one. Additive:
  schema version unchanged, no `migrate` step; `validate` accepts leases with or without `contact` and
  rejects a non-string. `public-safety` derives patterns from the contact's tokens as it does from
  `agent` and `workspace`. The CLI reference's "Lease holders" section now points at `--contact`.
- `renew NAME --no-contact` clears the lease's contact while renewing (holder-only, like `renew`); the
  `claim-refreshed` event records `contact_cleared: true` when a contact was removed. With `--contact`
  it is a usage error (exit 2, nothing written). `claim` does not take it.

### Changed

- Note for callers of the Python module (not the CLI): `public_safety.report_lines(name, result)`
  dropped its `root` argument in 0.7.14 ("summary line names no path", `52142de`); the old
  three-argument call raises `TypeError`. The module is not a supported API, but the change was
  unannounced.
- Docs: a documentation gap pass for the features added since 0.5.0. README.md gains "What it does"
  (register, claim, gate, comparator, publish, index; the safety nets `public-safety`, `release
  --fresh-repo`/`--adopt-repo` and `comparator host-check`; `claims.yaml`, `formalization.yaml`,
  Reservoir, Palomar, Zenodo) and "For collaborators"; docs/index.md and docs/how-to.md gain the
  matching routes and recipes; both citation paragraphs name the concept DOI; RELEASING.md gains
  checklist step 0 (the gap pass) and AGENTS.md the rule; the index-entry issue template is on
  `index-entry/2` and the bug report asks for `lean-pkg --version`.
- Tests: `tests/test_docs.py` checks that every subcommand, nested ones included, read from the
  parser, has a docs/cli.md row, and that every top-level subcommand appears as `lean-pkg <cmd>` in
  README.md, docs/index.md or docs/how-to.md.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23273938](https://doi.org/10.5281/zenodo.23273938)

## [0.7.15] - 2026-10-10

### Changed

- `status NAME` (JSON, text and `--fields`) and `list`/`board --fields` in text mode show a lease's derived
  `expires_at` (`claimed_at` + `ttl_hours`, ISO 8601 UTC; null when the lease fields are unparseable;
  never stored), as `list`/`board --json` already did, so `status NAME --fields lease.expires_at` reads a
  lease's expiry instead of exiting 2 and leaving it to be computed by hand.
- `status`/`list`/`board --fields` accept the table names as aliases: `pin` (the `PIN` column) for
  `mathlib_pin` and `lease.expires` (the `EXPIRES` column) for `lease.expires_at`. The output and the
  `--json` `fields` list carry the record key; the record keys work as before, and an unknown field's
  usage error lists the aliases.
- Committed mode says when the environment turned it on: the stderr commit line ends `(committed mode:
  env LEAN_PKG_PUSH=1)` (or `LEAN_PKG_COMMIT=1`) when no `--commit`/`--push` flag was given, the push line
  carries the sha (`pushed origin/<branch> (<sha>)`), and every subcommand's `--commit`/`--push` help
  names its variable and adds `set now` when it is set. A wrapper that exports the variable no longer
  makes `renew` (or any write) commit and push without a word about why.
- `public-safety`: with hits, the human report prints the verdict line right after the summary and
  patterns lines as well as last, lists blocking hits before warn-only ones, and puts the warn-only hits
  under a `warn-only hit(s): N (families); they do not block` line, so dozens of `latex-label` `WARN`
  lines no longer push the verdict out of a truncated view. `--json` is unchanged.
- Docs: CLI reference section "Lease holders": a lease stores no session address; find your own leases
  with `leases --agent A` (the `--agent` you claimed with) and one package's holder with `status NAME
  --fields lease.agent,lease.workspace,lease.reason,lease.expires_at`.

public-safety (make public-safety, --strict, history): 0 hit(s) (0 tree, 0 history); 0 blocking, 0 warning(s)

Zenodo version DOI: [10.5281/zenodo.23273258](https://doi.org/10.5281/zenodo.23273258)

## [0.7.14] - 2026-10-10

### Added

- `public-safety`: path-scoped pattern lines. `allow: GLOB: REGEX` exempts a match only in files whose
  package-relative path matches GLOB, and `block: GLOB: REGEX` / `warn: GLOB: REGEX` report only there
  (`*`, `?` within a segment, `**` across directories; no `/` matches the file name at any depth; a
  trailing `/` matches everything under the directory). Scoped lines never apply to commit messages.
  A line keeps its old global meaning unless the text before its first `: ` looks like a path (no
  space, colon, backslash or parenthesis; one of `/ * ? .`). `patterns_source` gains `allow_scoped`
  and `scoped_patterns`; the summary's patterns line counts the path-scoped lines. (#38)
- `comparator NAME --receipt NEW --replace`: when `.lean-receipts/` already holds a different comparator
  receipt for the same commit, the older file is kept as `<commit12>-comparator.replaced-<UTC
  stamp>.json` (never overwritten), the new one is attached, and the event is `comparator-replaced`
  with `replaced` (the kept path) in history, the event log and `--json`. Without `--replace` the
  refusal now names the flag instead of asking for a hand move. (#21.1)
- `--agent A` on `gate` (no longer only with `--refresh-formalization`), `comparator`, `record`,
  `promote --yes`, `claims sync` and `search --record`: another agent's live lease refuses (exit 1,
  nothing written) and `A` is recorded as `actor` on the history entry and the event line (additive).
  Without `--agent` nothing new is refused; a live lease prints a warning naming the holder. (#21.3)
- Authorship (option A, schema-conformant): optional registry fields `source_paper` {title, authors[],
  arxiv, doi} and `ai_assistance` {tools[], roles[]} (validated by `validate`, listed in the package
  record), set with `update NAME --source-paper-title T --source-paper-author A... --source-paper-arxiv
  ID --source-paper-doi DOI --ai-tool T... --ai-role R...`. `formalization` renders them into the v0.4
  `acknowledgements` string only, as `Formalizes results of TITLE by AUTHORS (arXiv:ID / doi:DOI).` and
  `AI assistance: TOOLS for ROLES.` lines after any hand-written text, refreshed on every run and never
  duplicated; they count as derived for the evidence-only rule. `project.authors` stays the formalizers
  (consent[] owners/authors), so a paper coauthor is credited without a consent row. (#22.6)
- `lean-pkg palomar prepare NAME [--out DIR] [--dry-run] [--json]`: builds a Palomar submission bundle,
  bundle only, with no network request: `formalization.yaml` (rendered, schema-valid), every comparator
  configuration tracked at HEAD, the gate and comparator receipts validated against HEAD, a
  `README.txt` with the manual submission steps and the Palomar URL, and `MANIFEST.sha256`. Default
  directory `<checkout>/.lean-receipts/palomar-<HEAD12>/`, never overwritten. Refused (nothing
  written) without receipts bound to HEAD or an evidence-only ancestor, without consent, when the
  render fails the schema, or on blocking public-safety hits in the bundle. Records the additive
  event `palomar-prepared` {commit, bundle, bundle_sha256}; `--dry-run` prints the plan. (#22.3)

### Changed

- `public-safety`: the human summary line names no path (`public-safety for NAME: N hit(s) ...`), so it
  can be pasted into release notes verbatim; it used to carry the scanned checkout's absolute path in
  parentheses. RELEASING step 3 no longer asks to strip it. (#38)
- `public-safety`: a registry-derived user or host token is judged inside its surrounding non-space run.
  An `allow:` line exempts an occurrence only when one of its matches in that run covers the token, so
  `allow: https://host\.example/~user/` exempts that URL and nothing else; before, the allow line saw
  only the bare token, and the only way to allow the URL was to exempt the token everywhere. An
  anchored bare-token allow (`allow: ^user$`) now exempts only a standalone occurrence. The reported
  span and the redaction are still the token itself. (#38)

### Fixed

- A package in a subdirectory of its git repository had a comparator configuration (and every other
  file read through the same helper: claims.yaml, formalization.yaml, index sources) read from the
  repository root when the path was bare: git resolves `<rev>:<path>` from the root. Every such read
  is now relative to the package directory (`<rev>:./<path>`), as the toolchain and config-list reads
  already were. (#21.2)
- `register --status public` without `--reason` exited 2 (usage error, no JSON) while every other missing
  `--reason` has been a refusal since #17; it is now one too: exit 1, and `{ok: false, error}` under
  `--json`. (#21.6)
- The TUI claim prompt turned a blank TTL into 24 h, so a holder's re-claim from the TUI shortened a
  longer lease. A blank TTL now means what no `--ttl` means on the CLI: 24 h for a new claim, the
  lease's own TTL for the holder's re-claim; the prompt and the confirmation say so. (#21.5)
- Rows stored before #17 with a literal `~/x` `local_path` still resolved to `$HOME/~/x`. `migrate` now
  rewrites each through the `--path` normaliser to its `$HOME`-relative form and lists it as a change
  (`--dry-run` shows it first); `~user/...` is left alone. (#21.4)
- `audit`'s "gh query failed" detail and the promote/publish "reuse lint failed" line cut the tool's
  message at 120 characters; both now keep its whole first line, as promote's gh visibility line has
  since #19. (#21.7)
- Under `--json`, an argparse-level error (unknown flag, invalid choice, missing argument) printed only
  argparse's usage text on stderr. It now also prints the usage-refusal JSON `{ok: false, error,
  usage: true}` on stdout, like every other usage error; the exit status stays 2. (#21.7)
- `gate`/`comparator` (and every caller of the comparator validator) read a comparator log from the
  working tree even when it was already committed, so a log edited after its commit passed until
  `promote` refused it. Once a log is tracked at HEAD, a working copy that differs from the committed
  bytes is refused, naming the file and `git checkout -- PATH`. An uncommitted log is read as
  before: it is written after the bound commit, so it cannot be read at that commit. (#21.2)

Zenodo version DOI: [10.5281/zenodo.23272910](https://doi.org/10.5281/zenodo.23272910)

## [0.7.13] - 2026-10-10

### Fixed

- Git-ignored evidence is reported before promote time. A default `.gitignore` with `*.log` silently hid the
  comparator logs (and `comparator-stages/` files) that `promote` requires committed, and owners found out only
  when promote refused them as untracked. `publish --dry-run`, the `promote` checklist, and `gate`/`comparator`
  after attaching evidence now run `git check-ignore -v` on each evidence file on disk and print a `WARN` naming
  every ignored path, its rule (`.gitignore:3:*.log`) and the remedy (`!.lean-receipts/` and
  `!**/.lean-receipts/**`, or `git add -f`); promote still refuses, but its `✗` names the rule. `--json` gains
  `ignored_evidence[]` {path, rule}. (#40)

### Added

- `comparator-receipt` stage 04 progress: `slot i/N <name> started` / `done in Ss` / `failed` lines,
  a `heartbeat:` line every 60 s of judge silence, `04-comparator.partial.json` (slots done, pending,
  failed; rewritten after every unit) and `stages.json` `progress {done, total, failed,
  partial_report}`; on TERM/INT/HUP the stage is `partial` and the runner exits 128+signal with the
  resume command. (#39)
- `comparator-receipt` resume: accepted slots are cached under `comparator-stages/04-slots/`, keyed
  by commit, config hash, toolchain, mechanism, judge digest, config and slot; a rerun judges only the
  rest. `--no-resume` judges everything again. (#39)
- `comparator-receipt --judges N` (env `LEAN_PKG_COMPARATOR_JOBS`): contiguous shards of each
  configuration's slots judged in parallel on partial configurations; exact merge; the receipt
  records `judges` and per config `units[]`. Toolchain mechanism only. (#39)
- `comparator-receipt --slots SPEC` (names, `<config>:<name>`, `i-j`, `sample:K`): a subset run
  writes a receipt marked `partial: true` into the stage directory; every validator refuses it as
  evidence. (#39)
- `comparator-receipt --estimate [--sample K] [--json]`: times a stratified sample of slots, each
  judged alone, and reports `per_slot_seconds`, `slots`, `estimated_seconds`,
  `lower_bound_seconds` and `recommended_cap`; no receipt. docs/comparator.md gains a Runtime
  section. (#39)

### Fixed

- `comparator-receipt` evidence no longer names the host: absolute paths under the checkout,
  `HOME` and `TMPDIR` become `<checkout>/`, `<home>/`, `<tmp>/` in every stage log, unit log,
  receipt log and receipt field; `--host-label LABEL` (or `COMPARATOR_RECEIPT_HOST_LABEL`) replaces
  the host name and is recorded as `host_label`. The setup stages now stream through the same
  runner as the judge (stdin `/dev/null`, heartbeats, killed with the runner). (#41)
- `comparator-receipt` resolves `lake`/`lean` through elan per the checkout's `lean-toolchain`
  (elan's `bin/` first on `PATH`, `ELAN_TOOLCHAIN` set) for every stage, probe and judge, instead of
  a bare PATH lookup that could pick a system `lake` of another Lean; without elan, a `PATH` lake
  whose version differs from `lean-toolchain` is refused. `stages.json` and the receipt record
  `toolchain_resolution`; `comparator host-check` warns (`lake-path`) when `PATH`'s lake is not
  elan's. (#41)
- `comparator-receipt`: the stage-04 judge's output is streamed to `04-comparator.log` as it
  arrives (stdin `/dev/null`, one merged pipe drained by a thread, `stdbuf -oL -eL`,
  `PYTHONUNBUFFERED=1`, own process group killed on TERM). It was captured in memory and written
  only when the judge exited, so a run killed by an external timeout left an empty log. (#39)

Zenodo version DOI: [10.5281/zenodo.23272332](https://doi.org/10.5281/zenodo.23272332)

## [0.7.12] - 2026-10-09

### Changed

- The repository is public. Decision 0006 (public flip) is accepted: G5, G7 and G8 signed,
  G1 waived and G2 accepted with its documented residue by the maintainer; `MAINTAINERS.md`
  names a deputy (operations, releases). No code change since 0.7.11; this is the release
  that matches the public documentation.

Zenodo version DOI: [10.5281/zenodo.23272099](https://doi.org/10.5281/zenodo.23272099)

## [0.7.11] - 2026-10-09

### Added

- `make public-safety`: lean-pkg's own `public-safety --strict` scan of this repository, history
  included, over a fresh clone registered in a throwaway registry; needs the untracked
  `.lean-pkg-private-patterns` (now in `.gitignore`). A release checklist step (RELEASING.md) and
  gate G8 of decision 0006.
- `release NAME --fresh-repo DIR --from-tree SRCDIR`: export a hand-cleaned working tree (not a commit
  of the source repository) with the same exclusions, public-safety scan and single commit; in a git
  checkout the source's `.gitignore` applies. The message records `source commit: none (hand-cleaned
  tree)` and the gate-bound commit for provenance. (#37)
- `release NAME --adopt-repo DIR [--remote URL] [--allow-history] [--dry-run]`: adopt an existing
  repository that already is the intended public history (exactly one commit unless
  `--allow-history`; public-safety on its tree and full history; no export, no new commit), then the
  same relocation as `--fresh-repo` with a dated note naming the adopted commit. (#37)

### Changed

- `public-safety`: the `latex-label` family is calibrated for Lean sources. A key is never matched
  inside a longer name (`foo_eq_bar`, `eq_comm`, `Nat.eq:`); `eq`, `def` and `ex` match only with
  `:`; a `key-` form needs a digit, a capital or an inner `.` in the label, so all-lowercase hyphen
  prose (`eq-of-foo`, `def-eq`) is silent; a built-in allow list covers `def-eq`, `defeq`, `eq-of`,
  `eq-iff`, `ex-falso`. The human summary says how many hits came from `latex-label`; JSON gains
  `latex_label_hits` and `patterns_source.latex_label_allow`. (#37)

## [0.7.10] - 2026-10-09

### Added

- `public-safety`: a warn-only built-in family `latex-label` for references to a LaTeX manuscript
  (cross-reference keys such as `lem:`/`thm:`/`eq:`/`sec:`, `main.tex`, `\ref{`/`\cite{`/`\label{`
  fragments, Overleaf, arXiv ids), which leak an unposted paper with no path in them. Every hit gains
  `severity` (`block` or `warn`); warn hits print as `WARN` lines, keep the exit status 0 and do not
  block `promote` or `release --fresh-repo` on their own (promote shows a `WARN` checklist line).
  `.lean-pkg-private-patterns` accepts `block: REGEX` (as a bare line) and `warn: REGEX`;
  `--strict` makes warn hits blocking. JSON gains `block_hits`, `warn_hits`, `strict` (and
  `block_hits`/`warn_hits` in promote's and publish's `public_safety`); `hits` keeps every hit. (#36)

## [0.7.9] - 2026-10-09

### Added

- `lean-pkg public-safety NAME [--history|--no-history] [--json]`: read-only scan of the package's
  tree (what git would ship) and, by default, every blob and commit message reachable from any ref
  under the package directory, for private patterns: the package's `.lean-pkg-private-patterns`
  (regexes, `#` comments, `allow: REGEX` exemptions; the file itself is a hit when tracked), built-in
  defaults (absolute home paths, `~/Dropbox/`, `approvals/`, `notes/`, `*.private`, `TODO-private`,
  undeclared email addresses), user and host names derived at scan time from the record's
  `local_path`/`agent`/`workspace`, and internal files by path (`approvals/`, `notes/`, `drafts/`,
  `scratch/`, `*.priv`). Each hit names its location (path and line; history adds the commit), a
  pattern label and a redacted excerpt (every match replaced by `[…]`; raw private strings are never
  printed). Exit 1 on hits; `--json` `{ok, hits, tree_hits, history_hits, patterns_source, ...}`.
  `promote` runs it and refuses while hits remain (`--skip-public-safety` turns it into a `WARN`);
  `publish NAME --public-safety` adds it to the publish checklist. (#35)
- `lean-pkg release NAME --fresh-repo DIR [--remote URL] [--keep-receipts] [--source-commit SHA]
  [--dry-run]`: export the gate-bound commit's tree (package directory only; the patterns file,
  internal paths and `.lean-receipts/` dropped and listed) into a new single-commit repository at
  DIR, after a public-safety scan of the exported tree (any hit refuses, nothing written). The commit
  message records the source commit and the export date. The registry entry is then relocated with
  the `update --path` machinery: gate and comparator evidence cleared, `verified-private` becomes
  `gate-pending`, and a dated note keeps the old receipt paths and the source commit. `--dry-run`
  prints the plan and the next commands (gate, `comparator-receipt --prepare`, publish) and writes
  nothing. docs/receipts.md gains "Publishing a package incubated beside private work". (#35)

## [0.7.8] - 2026-10-09

### Added

- `--registry-snapshot COMMIT` global option (env `LEAN_PKG_REGISTRY_SNAPSHOT`): run a read-only
  command against the registry file and event log as of `COMMIT` of the git repository holding
  them (read with `git show` into a temporary copy). Every write is refused with exit 2
  (`read-only: --registry-snapshot`); `--json` objects gain `registry_snapshot`. Replaces pointing
  `LEAN_PKG_REGISTRY` at a hand-made historical copy, for instance to run
  `comparator config --checkout DIR --dry-run` on a copy at an earlier claims-synced commit. (#34)

### Changed

- The `comparator config --emit-script` driver now runs `export LEAN_NUM_THREADS="${LEAN_NUM_THREADS:-1}"`
  near its top: one Lean thread per process on a cluster node unless the job script sets a value,
  which is kept. The one-shot `--challenge-from-type` run is unchanged. docs/comparator.md gains
  "On shared cluster nodes": the file table is per node, so request a whole node or one job per
  node, set `LEAN_NUM_THREADS`, and keep `LEAN_PKG_TYPES_JOBS` at 2 or less. (#34)

## [0.7.7] - 2026-10-09

### Fixed

- `audit` human output led with the check code even for `info` findings (an archived package with a
  vanished upstream printed `warn    NAME: archived; ... [info]`). Each line is now `LEVEL  CHECK
  NAME: DETAIL`: the level (`warn`/`info`) first, the check code aligned after it; the trailing
  ` [info]` suffix is dropped (the column carries it, TTY or not). A last line counts the findings
  by level ("N finding(s): W warn, I info"), and `audit --json` gains top-level `counts`
  `{warn, info}`. (#33)
- `audit`: a failed gh query reported the check as the literal `warn`, which was never a documented
  check value. Its `check` is now `gh-missing`, `gh-not-authenticated`, `gh-no-access`,
  `gh-not-found` or `gh-error` (also for "gh returned non-JSON", which now carries `gh: error`); the
  `gh` key is unchanged. (#33)

## [0.7.6] - 2026-10-09

### Added

- `comparator config --from-claims NAME --checkout DIR`: use another checkout of the package
  (for instance the clone that ran the type driver) instead of the registry's `local_path`;
  refused, with both commits and the differing paths, unless its HEAD is the claims-synced commit
  or an evidence-only descendant, and, with a types flag, unless it has the lakefile. (#31)
- `comparator config --from-claims NAME --from-output F --no-registry --out FILE` (also with
  `--challenge-from-type`): scratch mode for a package under another agent's lease; writes the
  checkout's `comparator.json` merged with the new entries to FILE outside the checkout, never
  consults the lease, and lists what it did not do (JSON `no_registry`, `not_done[]`). (#31)

### Fixed

- `update --notes TEXT` silently replaced the notes. It now prints the replaced value and "use
  --append-note to keep the previous note" (JSON `hint`); new `update NAME --append-note TEXT --agent A`
  appends `YYYY-MM-DD (A): TEXT` (UTC), creating `notes` if absent; it cannot be combined with
  `--notes`. (#32)
- docs/comparator.md "Host policy" gains "Which hosts can produce receipts": run `lean-pkg comparator
  host-check` on the candidate host; one that fails `mechanism toolchain` cannot produce `toolchain`
  receipts. `doctor`'s `tool comparator` line says to run `host-check` when `bwrap` is missing. (#32)
- `audit` `duplicate-namespace` had no way to record an intended collision (a comparator
  `Challenge`/`Solution` layout, say). New `lean-pkg update NAME --namespace-note TEXT [--namespace NS]`
  stores `namespace_notes: {NS: TEXT}` (optional, additive; `validate` checks its shape); the finding is
  `info` with the note once every package sharing the namespace has one, else `warn` naming the
  command. (#32)
- `audit` `missing-path`: the detail gives the recorded path and the fix (`lean-pkg update NAME --path
  DIR --reason "checkout moved" --dry-run`, then without `--dry-run`), and says "found at DIR" when a
  directory next to the recorded one has a lakefile and the package's git remote. (#32)
- `audit`: a failed gh query says why. The `warn` finding gains `gh` (`gh-missing`,
  `not-authenticated`, `no-access`, `not-found`, `error`) and a detail naming the remedy ("token lacks
  access to OWNER/REPO: re-run `gh auth login` with a token that can read it" vs "repository not
  found"). A GraphQL "Could not resolve to a Repository" is checked against `gh auth status` and the
  checkout's own git remote, since GitHub reports a repository the token cannot read as not found.
  An `archived` package whose upstream is gone is `info`. New `audit --no-gh` skips the gh checks
  (`gh-skipped`, info). (#32)
- `audit`: the toolchain floor is the comparator/promotion requirement, so `below-toolchain-floor` is a
  `warn` only for `public`/`upstreamed` packages, packages with comparator evidence, or under the new
  `audit --promotion`; elsewhere it is `info` ("toolchain below the comparator floor FLOOR (matters only
  for promote/comparator)"). Every `audit --json` finding gains `level` (`warn` | `info`); human output
  marks info lines `[info]`. (#32)
- `comparator config --challenge-from-type` / `--emit-script` driver: a `lake env lean` process that
  exits non-zero (or times out) is an extraction failure, not a per-declaration type error. Each
  result records `rc`, `failure` (`declaration` or `extraction`) and `output_tail`; the output gains
  a `summary` `{ok, total, filled, errors, declaration_errors, jobs}`; the driver exits 1 when any
  extraction failed and 2 when nothing was filled (it exited 0 after 224 of 225 extractions failed).
  `--from-output` and `--challenge-from-type` refuse such a run (exit 1, counts named, nothing
  written) unless `--allow-partial`, which uses the filled entries and keeps the rest as TODO with
  `restatement_reason: extraction_failed`. (#30)
- The type driver no longer runs more Lean processes than the CPUs it may use (default
  `min(2, CPUs)`, decided on the host that runs it, Slurm allocation included), and when a
  declaration fails with "too many open files" (ENFILE/EMFILE, typical on Lustre/NFS) it halves
  the workers and retries those declarations, at least two rounds down to one worker, recording
  the rounds in `summary.backoff`. `LEAN_PKG_TYPES_BACKOFF_SECONDS` sets the pause. (#30)
- `comparator config --challenge-from-type`: a pretty-printed type is no longer trusted as is.
  The driver re-elaborates each printed type in the declaration's module context
  (`example : (T) := @_root_.<decl>`, `autoImplicit false`) and only an exit status of 0 makes the
  result `ok`; on a real package 5 of 24 entries marked ready had lost a coercion target, an
  integral domain or a `Matrix` type. A failure keeps the TODO lines with `needs_restatement: true`,
  `restatement_reason: round_trip_failed`, the error in `type_error` and the text in
  `printed_type`; `summary.round_trip_failed` and the JSON `types.round_trip_failed` count them.
  Output without the check is pre-filled but always `needs_restatement`. (#31)

## [0.7.5] - 2026-10-09

### Added

- `list` and `board` accept `--fields a,b,c` (JSON and text), the same validation and dotted
  paths as `status --fields` (one implementation): each package record is cut to those keys,
  `--json` keeps the dump's shape and adds a `fields` list, text prints YAML; `board --fields`
  never opens the TUI. `--only` stays a pure package filter (full records). `list --json --only
  NAME --fields status` used to exit 2. (#29)
- `--no-claims` on `status`, `list` and `board`: drops the bulk cached arrays (the package-record
  keys tagged `[bulk]` in `status --help` and docs/cli.md; today `claims`, which can be hundreds
  of KB) from each record, every other key and the output shape unchanged; `--json` adds an
  `omitted` list. The `--help` of the three commands and docs/cli.md now say precisely that
  `--only` filters packages and `--fields` trims fields. (#29)

### Changed

- `lean-pkg --version` says which build runs: `lean-pkg X.Y.Z (<short-sha>[+dirty], editable
  <checkout>)` for an editable install, `(installed <package dir>)` for a wheel or pipx install,
  `(unknown build, <package dir>)` without git. The same local detection as `doctor`'s `install`
  line (which now also marks a dirty checkout `+dirty`); no network. `--version --json` prints
  `{"ok": true, "version", "commit", "dirty", "install", "path"}`. (#29)

## [0.7.4] - 2026-10-09

### Added

- `status NAME --fields a,b,c` (JSON and text): only those keys of the package record; dotted
  paths reach into mappings (`gate.receipt`, `lease.agent`). `--json` keeps the nesting and adds
  a `fields` list; text prints YAML. An unknown field exits 2 listing the valid keys.
  `list --json --only NAME[,NAME]` and `board --json --only NAME` restrict the registry dump to
  those packages with the shape unchanged (also the static table; `board --only` never opens the
  TUI); an unknown name exits 1. (#28)
- `lean-pkg status --help` lists every top-level key of the package record with a one-line
  meaning, and docs/cli.md gains a "Package record" section. Both come from one table in the
  code (`PACKAGE_FIELDS`), which also defines the keys `validate` requires. (#28)

### Changed

- `doctor`: an optional tool's `n/a ... not on PATH` line says what the tool is for and when it
  is needed (`comparator`, `nanoda`, `bwrap`, `go`, `cargo`, `jq`: only to produce comparator
  receipts on this host; `reuse`: release gate only; `gh`: promote, audit, reservoir check), so a
  clean doctor on a read-only host no longer reads as a partial failure. Levels are unchanged. (#28)

## [0.7.3] - 2026-10-09

### Added

- `comparator-receipt` runs in stages (`checkout`, `cache-get`, `build`, `comparator`,
  `receipt`), each logged to `<evidence-dir>/comparator-stages/<NN>-<stage>.log` with a
  `stages.json` (status, exit, wall time). Both are kept on failure, and the error names the
  failed stage and its log. `--evidence-dir DIR` defaults to `.lake/comparator-receipt`.
  `--prepare` runs only the setup stages and is idempotent. A later run whose commit,
  toolchain and config hash match a completed setup skips straight to the comparison.
  `--from-prepared DIR` reuses another directory's setup and refuses a mismatch. The receipt
  gains an additive `stages` summary. (#26.1)
- `lean-pkg gate NAME --receipt R [--comparator C] --check`: read-only validation against HEAD
  (binding, the derived-only `formalization.yaml` rule, toolchain at the bound commit, sorry
  count, axioms; with `--comparator` both tiers). It prints `✓` lines or the refusal `gate`
  would print, writes nothing, records no event and works at any status (exit 0/1).
  `comparator --check` now prints the same binding `✓` lines and adds `checks[]` and `head` to
  its JSON. (#26.2)
- `update NAME --path NEW [--dry-run]` (relocate) ends with a `binding at the new path` block
  that groups the binding diagnostics with the next command(s). The block covers each
  recorded receipt's commit against the new HEAD with the evidence-only verdict, the
  `formalization.yaml` exception (pointer, changed, derived-only) and any other changes since
  the receipt commit. The next commands are `gate NAME --receipt R [--refresh-formalization]`,
  `update NAME --formalization-yaml REL` when a missing pointer is the only reason a
  derived-only regeneration is cleared, `comparator-receipt` + `comparator`, `claims sync`, or
  "nothing to re-gate". JSON gains `binding` and `next_commands[]`. (#26.3)
- `lean-pkg comparator config --coverage NAME`: a read-only explainer. At the gate-bound commit
  it reports how many theorem/lemma claims the comparator configuration tracked there covers,
  does not cover, or lists only as TODO. It names configurations changed since then and keeps
  the candidate's counts apart, never substituted. It says plainly that a changed or
  uncommitted config cannot certify the bound tree, so a new gate at a commit that tracks the
  config is required, and it prints the exact next commands. (#26.5)

### Fixed

- A launcher that leaked `GIT_INDEX_FILE` (or `GIT_DIR`, `GIT_WORK_TREE`,
  `GIT_OBJECT_DIRECTORY`, `GIT_ALTERNATE_OBJECT_DIRECTORIES`, `GIT_COMMON_DIR`,
  `GIT_NAMESPACE`) made `comparator-receipt`'s dependency checkout use the wrong index. The
  runner now removes these from every `lake`, `git` and judge it runs and lists them in
  `stages.json` (`git_env_scrubbed`); `lean-pkg` does the same for its `git` calls in a
  package checkout (not in the registry repository). `comparator host-check` warns
  (`git-env`; additive `env_warnings[]` in `--json`), and so does the `doctor` `host` line,
  when any is set. (#27)
- `gate NAME --receipt R --refresh-formalization` refused at an evidence-only descendant
  whose `formalization.yaml` had only derived keys regenerated when no `formalization_yaml`
  pointer was recorded yet, because the derived-only exception follows the pointer. The
  refresh owns that path and records the pointer right after the gate, so it now judges the
  exception for that path. A kept-key change still refuses. A new end-to-end test covers a
  clean checkout: refresh, commit as an evidence-only descendant, then `gate --check` and
  `comparator --check` pass; it also checks that kept keys are byte-equal across the
  refresh. (#26.4)

## [0.7.2] - 2026-10-09

### Added

- `lean-pkg comparator config --from-claims NAME --challenge-from-type [--lake-env DIR] [--jobs N]
  [--timeout S]`: pre-fills each scaffolded Challenge with the declaration's elaborated type
  (pretty-printed by `lake env lean` on the build host) and its Solution with
  `exact @_root_.<decl>`; `needs_restatement: true` marks types that use project definitions,
  and a declaration that fails keeps its `TODO:` lines with `type_error`. `--emit-script F`
  and `--from-output F` split it across hosts (driver on a Slurm node, JSON
  `comparator-types/1` checked against HEAD). (#25)
- `lean-pkg claims migrate NAME --from PATH [--out claims.yaml] [--dry-run]`:
  turns a legacy claims JSON into a `claims/1` skeleton in the checkout,
  copying the fields it can map and marking the rest `TODO`
  (`file: TODO.lean`, which `claims sync` refuses). It never overwrites, never writes
  the registry, and grants nothing: commit the file, then `claims sync`. (#24.1)

### Changed

- `reservoir check` before promote: when every ✗ is pending promote, the closing line reads
  "not eligible yet (pre-promote): promote --yes will satisfy the ✗ items above" instead of
  "not eligible: fix every ✗ above"; exit codes and JSON are unchanged.

### Fixed

- `lean-pkg search` no longer sends natural-language terms to Loogle, which
  parses only declaration and type patterns. The term is routed by shape: a
  Lean pattern (arrows, binders, `:`, `(`, `?`, `_`, `⊢`, math operators, a
  `Nat.`-style dotted name) goes to Loogle; prose skips Loogle with a one-line
  reason and an example pattern, and every other source still runs.
  `--loogle` forces Loogle. `--json` gains `route` (`signature` or
  `natural-language`) at the top and on every source. (#24.3)
- `claims check NAME` no longer passes a package with no claims coverage. No
  cached claims and no `claims.yaml` at HEAD (`coverage: none`), or a
  committed but unsynced `claims.yaml` (`coverage: unsynced`), now exits 1
  with a next-step hint naming any legacy `*claims.json` in the checkout;
  `claims list NAME` states the same coverage. `--json` gains `coverage`,
  `cached_claims`, `claims_yaml`, `legacy_claims` and `hint`. (#24.1)

## [0.7.1] - 2026-10-09

### Added

- `lean-pkg comparator config --from-claims NAME [--out comparator.json]
  [--dry-run]`: adds one `theorem_names` entry (`<Package>Audit.<decl>`)
  per synced `theorem`/`lemma` claim that no tracked comparator
  configuration covers, with `TODO:` Challenge and Solution lines under
  `lean_pkg_scaffold.todo`. It never removes or reorders existing entries,
  prints already-configured/added/skipped counts, and refuses when
  `claims.yaml` is not tracked or not synced at HEAD. Names still marked TODO
  are left out of `formalization.yaml`'s `status.main_results`. (#23.6)

### Fixed

- Consent re-recorded with the same `who`, `role` and `pointer` is now a
  no-op (`already recorded`, exit 0, `"already_recorded": true`), like a
  repeated `palomar-preflight-pass`; a changed pointer is still a new record.
  `publish --dry-run` and the human `status` view show each (who, role)
  once (`status --json` keeps every record), and `audit` gains the
  informational finding `consent-duplicate`. (#23.1)
- The `publish --dry-run` tag hint no longer assumes `origin` is GitHub: it
  names the checkout's GitHub remote, found by URL among `git remote -v`
  (preferring the one that names the package's `repo`), adds "after
  promote" while the package is not public, and says so when no remote
  points at GitHub. (#23.2)
- `reservoir check` before promote: while the package is not `public` or
  `upstreamed`, the GitHub-dependent items `promote --yes` will satisfy are
  labelled `pending promote: ...` (still failing, exit 1) and a closing
  `pre-promote:` line says what promote will fix; `--json` gains
  `pre_promote` and `pending_promote[]`. A new `WARN` flags a
  `lean-toolchain` that is a release candidate or nightly. (#23.3)
- `comparator host-check` judges each mechanism against its own
  requirements and prints a `mechanism toolchain|legacy: ok|fail` line
  for each, naming what fails. The verdict names only the usable mechanisms
  and says that Palomar runs only `toolchain`: a host where `bwrap` cannot
  create a user namespace can still produce `legacy` receipts (landrun does
  not use bwrap), and the verdict now says why `toolchain` fails there and
  that `legacy` receipts do not predict Palomar. `toolchain` now also needs
  `python3`, which `verify-comparator.sh` requires. The Landlock thresholds
  are unchanged and now cite their source: the pinned comparator calls
  landrun with `--best-effort`, so any ABI from 1 runs (ABI 9 is landrun's
  strict default, not a requirement), and below ABI 4 the sandbox has no
  network rules. `--json` gains `mechanism_detail` and `palomar`;
  docs/comparator.md has a per-mechanism requirements table. (#23.4)
- Evidence circularity: the evidence-only descendant rule now also admits
  the package's recorded `formalization.yaml` when it was tracked at the
  bound commit and only the keys the renderer derives changed (compared as
  YAML data). Committing a receipt together with the regenerated file that
  cites it no longer breaks gate, comparator, promote, relocate, audit and
  the publish claims check. A changed kept key or any other path still
  refuses, naming it; `claims.yaml` is never exempt. (#23.5)

## [0.7.0] - 2026-10-09

### Added

- Committed mode: a `--push` rejected as non-fast-forward is retried once:
  fetch, rebase the one new commit onto `origin/<branch>` (the event log
  merges as a union of appended lines), push again. Skipped when other local
  commits are unpushed; a rebase conflict is aborted and the local commit is
  kept, reported as before. (#22.9)
- `formalization NAME --write --no-registry` writes the file (lease checked,
  same refusals) without touching the registry: no pointer update, no event,
  no lock, `--commit` ignored; `--json` gains `"registry_skipped": true`. The
  docs now say plainly that `--write` alone is a registry write. (#22.8)
- `register` notes (stderr, and `notes` in `--json`) when another registered
  package's checkout uses the same Lean root namespace (each `lean_lib` in
  the lakefile, else the top-level `*.lean` files); a warning, never a
  refusal. `audit` gains the informational finding `duplicate-namespace`.
  (#22.7)
- `lean-pkg comparator host-check`: a read-only check (no registry needed)
  of kernel, Landlock ABI, bwrap user namespaces and go/cargo/jq/git/lean/lake,
  with a verdict naming the usable mechanisms (exit 0 can, 1 cannot).
  `comparator-receipt` prints the verdict on stderr when it starts, and
  `doctor` gains a `host` line. `comparator NAME` without `--receipt` is now
  a usage error raised by lean-pkg rather than by argparse (exit 2 either
  way). (#22.5)
- Paper-coupled packages: an optional registry field `paper: {arxiv, status}`
  (status `unpublished`, `preprint` or `published`; additive, no migration),
  set with `update NAME --paper-arxiv ID` (status becomes `preprint`) and
  `--paper-status S`. `promote` gains a `✗` line while the paper is
  unpublished and no arXiv id is recorded; `validate` checks the field. (#22.10)
- `gate NAME --receipt R --refresh-formalization [--agent A]` gates and then
  regenerates `formalization.yaml` (with `--write --force` semantics: kept
  keys survive) and its registry pointer in one step. Another agent's live
  lease and a kept key failing the schema refuse before the gate; an
  identical re-gate whose file is current is refused with nothing written.
  `--json` gains `"formalization"`. (#22.4)
- `lean-pkg publish NAME --dry-run`: one read-only checklist from
  verified-private to listed (the promote checklist, consent, license_spdx
  against the LICENSE text, formalization.yaml current and valid, claims
  synced, lakefile package name, tag at HEAD) followed by the exact next
  `promote`/`git tag`/`record` commands; exit 0 ready, 1 not. Named `publish`
  because `release` already releases a lease; without `--dry-run` it is
  refused in this version. (#22.1)
- `lean-pkg reservoir check NAME [--offline]`: read-only checks of the
  documented Reservoir listing criteria (public, not a fork, 2 stars,
  root manifest and toolchain tracked, license, lakefile package without
  `reservoir := false`, display metadata, tag) and of Reservoir's package
  API, printing the `record ... reservoir-listed` command once listed. No
  automatic poller or recording. (#22.2)

## [0.6.0] - 2026-10-09

### Added

- `record` validates evidence fields before any effect, each refusal naming
  its rule: a `doi`/`concept` must look like a DOI (doi-format), a
  `mathlib-pr-*` `url` must be an `https://github.com/...` URL
  (mathlib-pr-url), `palomar-registered` needs status `public` or
  `upstreamed` (palomar-registered-public) and a `comparator_config` tracked
  at the package's HEAD (palomar-config-tracked), and a non-integer
  `version` is refused cleanly while `palomar-withdrawn version=01` matches
  version 1 (palomar-version). A `reservoir-listed` url naming neither the
  package nor its repository warns (stderr and `notes`); an identical
  `palomar-preflight-pass` is an exit-0 no-op (`"already_recorded": true`);
  a field holding a local absolute path warns and is listed in
  `private_strings`. (#20)
- `search` scores the registry's packages themselves (name exact 3; notes,
  owner_project and repo by token), so `search NAME --offline` finds a
  registered package with no cached claims; package hits print as
  `package: NAME (status) — repo`, and every local hit gains `hit_kind`
  (`package` or `claim`) and `repo` in `--json`. (#20)
- `doctor` gains a `gh auth` line (the github.com account; `warn` when gh is
  not logged in, `n/a` without gh) and says "no origin remote" when the
  registry repository (or an editable install) has none. (#20)
- `audit` gains two informational findings: `receipt-untracked` (a recorded
  gate or comparator receipt file is present but not tracked at the
  reference branch tip) and `duplicate-path` (two packages resolve to the
  same checkout). (#20)
- `lean-pkg update NAME --path NEW --reason TEXT [--agent A] [--redetect]
  [--dry-run]` relocates a package to another checkout without losing its
  name, history or claims cache (event `relocated` with `old_path`,
  `new_path`, `reason`, `cleared`). It refuses the current path, another
  package's path and a foreign live lease (no `--force`), never touches the
  file system, and clears gate receipts and cached claims not bound to the
  new checkout's HEAD; a `verified-private` package then returns to
  `gate-pending` (event `status-changed`). (#13)
- Committed mode for a registry kept in git: global `--commit` (env
  `LEAN_PKG_COMMIT=1`) makes every write command fetch `origin` and
  `pull --ff-only` first (refusing a diverged clone or registry files that
  are already modified), then commit `lean-packages.yaml` and
  `lean-package-events.jsonl` together as `lean-pkg: <event> <name>`;
  `--push` (env `LEAN_PKG_PUSH=1`) also pushes, exiting 1 with the manual
  `git push` command when that fails. `--no-commit` overrides both. Reports
  go to stderr; stdout and `--json` payloads are unchanged. (#7)
- Registry resolution gains a user-level default between the environment
  and the current directory: `--registry`, then `LEAN_PKG_REGISTRY`, then
  `~/.lean-pkg/registry` (base directory overridable with `LEAN_PKG_HOME`; a
  directory or symlink to one holding `lean-packages.yaml`, or the registry
  file itself), then `./lean-packages.yaml`. Non-interactive shells no longer
  need a wrapper to find the registry. `doctor`'s `registry` line ends with
  `[source: flag|env|user-default|cwd]`, `doctor --json` adds `"source"` to
  that check, and a new `user-default` line shows what the default points at
  (`n/a` when not set up). Set it up with
  `mkdir -p ~/.lean-pkg && ln -s /path/to/registry-repo ~/.lean-pkg/registry`. (#12)
- `lean-pkg renew NAME --agent A [--ttl H]`: holder-only restart of a live
  lease (event `claim-refreshed`); refuses when there is no lease, another
  agent holds it, or it has already lapsed, instead of silently recording a
  fresh claim. `lean-pkg leases [--agent A] [--expiring H]` lists held leases
  soonest-expiry first. `doctor` adds a `leases` line that warns about leases
  lapsing within 2 h and expired-but-unswept ones. (#10)
- `lean-pkg doctor` reports `registry-repo`: the git work tree holding the
  registry, its branch, behind/ahead counts against `origin/<branch>` and
  uncommitted tracked files, naming `lean-packages.yaml` and
  `lean-package-events.jsonl` when they are among them; `warn` means do not
  write from this clone yet (pull, push, or commit first). `doctor --fetch`
  fetches `origin` in both the tool checkout and the registry repo before
  comparing. (#11)
- `board`/`list` have an `EXPIRES` column (`in 2h13m` while a lease is live,
  `3h ago` once it lapsed and `audit --fix` has not swept it yet); their
  `--json` output adds `expires_at` to every lease. (#8)

### Changed

- `lean-pkg audit` is read-only without `--fix`: an expired lease is reported
  (`lease-expired ... expired; \`audit --fix\` clears it`, `fixed: false`)
  instead of being cleared and logged. `audit --fix` sweeps as before and now
  says on stderr how many changes it wrote so the two registry files get
  committed together; `--json` carries a `fixed` count. The TUI's `a` is
  read-only. (#9)
- Advisory notes from `claim` and `index add` (missing prior-art search or
  record) go to stderr, so the last stdout line is the result and
  `lean-pkg claim ... | tail -1` scripts see it; `--json` keeps `notes`. (#6)
- Index: `gromov-filling-lean` re-pinned at `ba787a3eb26e` with a comparator
  receipt for Theorem 1.1 (legacy mechanism), whose Challenge copies the
  project's surface-area definitions into a Mathlib-only `Defs.lean`; trust is
  now `comparator`. All three index entries are at comparator trust.
- Index: `markovprocess-pilot` re-pinned at `05d99d75df82`, the commit that
  credits Scott Armstrong for the lemma adapted from MarkovProcess and cites
  MarkovProcess; fresh lower-tier and comparator receipts (toolchain
  mechanism).
- One time policy, documented in `lean-pkg llms` and DESIGN.md: every
  timestamp written is UTC ISO-8601 with an offset at second precision,
  every date written is the UTC date (the wiki's `updated:` used the local
  date), and same-second events keep file order. `leases --json` `now` is at
  second precision. `doctor` adds a `time` line that warns about naive
  (legacy) timestamps, which are still read as UTC and accepted by
  `validate`. (#19)
- Refusals name the fix: a missing registry says where the path came from
  (`resolved from flag|env|user-default|cwd`) and how to create one
  (`lean-pkg init`, `LEAN_PKG_REGISTRY`, `~/.lean-pkg/registry`); `gate` at
  `verified-private` points to `update NAME --status gate-pending --reason
  ...` then `gate`; a different comparator or lower-tier receipt already at
  the canonical `.lean-receipts/` path is named by its full path with the
  file to pass instead. (#19)
- Docs: `audit --fix` (not `audit`) clears expired leases; `renew` and
  `leases` are described in README, how-to, lifecycle, DESIGN, the agents
  page and the `lean-pkg-agent` skill (renew before the TTL lapses); the
  `cli.py` usage block lists every subcommand; `llms` states which events
  are log-only and the remaining `record` field rules. `register --ttl`
  help says it is accepted and ignored. (#19)

### Fixed

- `claims sync` without a `claims.yaml` says the file is missing in the
  checkout instead of "not committed at HEAD ... untracked files do not
  count", which stays for a file that exists but is not committed. (#19)
- `leases --expiring` refuses a negative window (exit 2). (#19)
- `audit` aligns check names to the longest one shown instead of a fixed 20
  columns; `board`/`list` rows carry no trailing spaces; the `promote` gh
  visibility WARN keeps the whole first line of gh's message instead of
  cutting it at 120 characters. (#19)

- `record` validates the would-be registry before writing: an evidence event
  that introduces a schema error is refused with the rule named (for example
  rule doi-in-palomar: a `doi-minted` commit must already be recorded by a
  `palomar-*` event), nothing is written, and `--json` prints
  `{"ok": false, ...}`. Before, such an event was saved and then blocked every
  later `update`/`register`. (#16)
- `update`, `register` and `record` no longer refuse because of schema errors
  already in the registry (another package's, say): those are reported on
  stderr as `pre-existing (not caused by this change): ...` and in `--json` as
  `preexisting_errors`; an error the change itself introduces still refuses.
  (#16)
- `record NAME retract --field event=E --field ts=T --reason TEXT` is the
  append-only correction path for a wrong evidence entry: the entry stays in
  `history[]`, an `evidence-retracted` entry names it, and `validate` and the
  upstreamed check ignore it. (#16)
- The documented transitions now exist: `update --status upstreamed` from
  `public` (needs a recorded `mathlib-pr-merged`, a new evidence event, or
  `palomar-registered`, or a `--reason` containing the URL) and
  `update --status archived` from any status, including `public` and
  `upstreamed`; public still never returns to a private status. A refused
  move lists the moves allowed from the current status. (#16)
- Every command except `doctor` refuses a registry whose schema version is
  newer than this lean-pkg supports (`registry schema version 9 is not
  supported (supported: 1, 2, 3)`, exit 1) instead of showing an empty table;
  `doctor` still reports it as a warning, and `migrate` of older versions is
  unchanged. (#16)
- Registry writes are safe across processes on one host. Every write command
  (and the TUI's claim/release/gate keys) holds an exclusive `flock` on
  `<registry>.lock`, a sibling file created on first use, from load through
  save, event append and the `--commit` step, so 8 parallel `claim`s have one
  winner and parallel `update`s lose nothing (`search --record` and
  `index add` lock only around their event append). `save_registry` writes a
  private temp file in the registry's directory, fsyncs it and replaces the
  registry atomically, keeping the old file's mode (no shared `.tmp`). An
  event line is appended only after the registry that records it is saved,
  in one write + fsync, so a failure in between leaves no orphan event.
  `audit --fix` reports an unparsable lease as `lease-invalid` instead of a
  traceback. An unexpected exception still lets `--commit` report (and not
  commit), then exits 1 with `lean-pkg: internal error: <type>: <msg>`
  (`{"ok": false, "error": ...}` under `--json`; traceback with
  `LEAN_PKG_DEBUG=1`). The TUI re-reads the registry under the lock before
  acting and refuses a TTL that is not a positive whole number instead of
  defaulting it to 24. Add `lean-packages.yaml.lock` to the registry
  repository's `.gitignore`. (#14)
- A hand-broken lease (`claimed_at: zzz`, `ttl_hours: 'x'`) no longer crashes
  `list`, `board`, `leases`, `claim`, `release`, `renew`, `update` or
  `doctor`: tables show `?` / `INVALID` in the lease cells, `leases` lists it
  as invalid (`--json`: `"invalid": true`, `expires_at` and
  `remaining_seconds` null), `doctor`'s `leases` line warns, and the writers
  refuse with `lease fields unparseable (claimed_at=..., ttl_hours=...)`;
  `release NAME --force --reason TEXT` clears it. (#18)
- `doctor` runs each check on its own: one that raises prints
  `warn <item>: internal error ...` and the rest still print. A missing
  binary is exit 127 from the subprocess helper (`promote` without `gh`
  reports `gh not on PATH`), `wiki --out` to an unwritable path fails with
  `cannot write <path>: <reason>`, and any other `OSError` is a one-line
  refusal (exit 1) rather than an internal error. (#18)
- Committed mode covers every write: `index add`, `formalization --write`,
  `claims sync`, `search --record` and the TUI's claim/release/gate keys
  (each committed after the write, inside the lock). One predicate,
  `is_write_invocation`, decides from the parsed arguments both the registry
  lock and committed mode, so dry runs (`register`/`update`/`migrate
  --dry-run`, `promote` without `--yes`, `audit` without `--fix`,
  `comparator --check`) never fetch or pull. `--commit`/`--push` on a
  read-only command print `ignored: read-only command` on stderr;
  `--no-commit` is accepted after the subcommand; a `--json` payload gains
  `"commit": {"sha", "pushed", "error"}` and says `"ok": false` when the
  commit or push failed; the fallback identity is reported on stderr. (#18)
- An explicit `--registry` uses its sibling event log even when
  `LEAN_PKG_EVENTS` is set (precedence: `--events`, the sibling of
  `--registry`, `LEAN_PKG_EVENTS`, the sibling of the resolved registry), so a
  scratch registry never writes into a shared log; `doctor`'s `events` line
  ends `[source: flag|registry-sibling|env|sibling]`. (#18)
- `formalization NAME --write` checks the lease and dry-runs the registry
  update before it writes `formalization.yaml`, so a refusal leaves the file
  untouched; `--force --reason TEXT` overrides another agent's live lease
  (`--force` alone still only overwrites a differing file). (#18)
- The index root is `--index`, else `LEAN_PKG_INDEX`, else `index/` beside
  the registry when it exists, else `./index`, so `doctor`'s `index` line
  (now ending `[source: ...]`) no longer changes with the working directory.
  `index check`, `render` and `migrate` exit 1 with `no index at <path>`
  when the root is missing (`render` creates it only for an explicit
  `--index` or `--out`), and `index migrate` on an empty index says so. (#18)

- `gate` and `comparator` compared a receipt's `lean_toolchain` with the
  working-tree `lean-toolchain`, so an uncommitted edit could make a receipt
  pass. Both now read `lean-toolchain` at the receipt's bound commit and the
  refusal names both values. Modified tracked files in the checkout print a
  stderr WARN (`dirty` in `--json`); the new `--refuse-dirty` flag refuses
  instead. (#15)
- The `promote` checklist passed with untracked or unpushed evidence. It now
  also requires the gate receipt, the comparator receipt and every comparator
  log it names to be committed at HEAD, unmodified, and HEAD to be contained
  in `origin/<branch>`, judged on local refs (nothing is fetched). Under
  `--yes`, a failed `gh` visibility query is a ✗, not a WARN. The comparator
  line now says what was checked (config and log bytes match the receipt,
  PASS line present) and no longer says "nanoda replay". (#15)
- A receipt's `generated_at`, and a comparator receipt's, must now parse as an
  ISO-8601 timestamp; being non-empty is not enough. The stored receipt name
  now drops leading dots and dashes from the job id, so `../../evil` is stored
  as `<c12>-evil.json`, and a job id left with no usable characters is
  refused. (#15)
- `register --status` only accepts `scratch`, `active` and `gate-pending`.
  `public` is accepted only together with `--visibility public` and a
  non-empty `--reason` (the reason is stored on the `registered` event);
  `verified-private` and `upstreamed` are refused. `validate` now refuses a
  `verified-private` package with no `gate.receipt`. A status/visibility
  mismatch (`verified-private` but not private, `public`/`upstreamed` but not
  public) is reported by `audit` as `status-visibility-mismatch` rather than
  refused by `validate`, because existing registries hold such rows. (#15)
- One `local_path` normaliser for `register`, `update --path` and
  relocation: a leading `~/` is expanded against `$HOME` (`~user` is
  refused), a relative path is taken relative to `$HOME`, and duplicates
  and collisions are found by comparing the resolved absolute paths, so
  `register --path $HOME/pkgs/alpha` no longer adds a second row on a
  checkout stored as `pkgs/alpha`. The stored form is `$HOME`-relative
  (absolute only outside `$HOME`), without a trailing slash. An empty or
  whitespace `--path`, or one resolving to `$HOME` itself, is refused
  instead of auto-detecting `$HOME/lean-toolchain`. (#17)
- Empty or whitespace values for `--repo` and `--owner-project` are refused
  by `register` and `update` (exit 1); `update --notes ''` still clears the
  notes. `update --license-spdx` accepts SPDX expressions (identifiers
  joined by `AND`/`OR`, `WITH` an exception, parentheses), such as
  `MIT OR Apache-2.0`. (#17)
- A missing `--reason` is always a refusal: `update --force` and
  `update --status` without one now exit 1 with `{"ok": false, "error": ...}`
  under `--json` (were usage errors, exit 2, no JSON). Usage errors print
  `{"ok": false, "error": ..., "usage": true}` under `--json` (exit stays 2).
  `release --force` requires `--reason` (the TUI asks for one) and records
  `released_by` as the acting `--agent` when given, else `force`, with the
  reason. `update --path` to the current checkout is a no-op ("already at
  <path>; nothing written", exit 0; was exit 1). `llms --json` prints
  `{"ok": true, "text": ...}`. (#17)
- A holder's re-`claim` without `--ttl` keeps the lease's TTL (it reset a
  72 h lease to 24 h), as `renew` does; a new claim still defaults to 24 h.
  `claim-refreshed` records the `reason` when one is given. (#17)
- `init` records only the registry file name and the schema version in the
  shared event log (it wrote this machine's absolute path), and
  `init --force` marks its `registry-created` event `"forced": true`
  (`--json` adds `forced`). (#17)

## [0.5.0] - 2026-10-08

### Added

- `lean-pkg doctor` also reports `lean`, `go`, `cargo` and `jq`, and warns
  when the `lake` or `lean` on PATH is not elan's proxy (`$ELAN_HOME/bin`,
  default `~/.elan/bin`), since such a binary ignores `lean-toolchain`.
- Index: `markovprocess-pilot` re-pinned at `9bb873e7aa31` after its history
  was cleaned and the repository made public; fresh lower-tier and comparator
  receipts (toolchain mechanism). Every index entry is now public and passes
  `index check --clone`.
- Decision 0006 (proposed): the public-flip gates G1 to G7 with their
  evidence and what is still open.
- `docs/existing-package-comparator.md`: a section for packages that forbid
  `sorry`, set `warningAsError`, or run `mk_all --check` in CI: a scoped
  Challenge exception with a tested placeholder scan, the `Audit`
  `leanOptions` override, and `mk_all --check --lib`.
- Index: `total-coloring-lean` re-pinned at `533f9430cb45` with a comparator
  receipt for both headline theorems (legacy mechanism); trust is now
  `comparator`.
- `scripts/bootstrap-collaborator.sh OWNER/PACKAGE`: one-command collaborator
  setup (machine and GitHub access checks, pipx install, checkouts under
  `~/src`, a committed personal registry with the package registered, Codex
  skills, `doctor`), idempotent, ending READY or NOT READY; tested offline
  under a fake HOME. It is step 0 of the comparator guide, which also gains a
  note on starting the setup from Codex.
- `docs/existing-package-comparator.md`: step-by-step guide to adding the
  comparator tier to a package that already builds, for a collaborator who
  knows little Lean.
- `docs/comparator.md`: how to write the Challenge and the Solution, a
  checklist against weakened statements, and what a package below the
  toolchain floor gets.
- `docs/getting-started.md`: installing while the repository is private,
  Linux-only sandboxing and disk needs, and the `lean_lib` entries the
  Challenge and Solution modules need.
- `docs/stranger-test.md`: who may run the gate G1 stranger test, what counts
  as success, and the transcript template.
- `lean-pkg formalization NAME [--write] [--out PATH] [--force] [--author NAME]`:
  render the package's `formalization.yaml` (mathlib-initiative schema v0.4,
  the file Palomar reads) from the registry and the repository at HEAD.
  Derived keys are regenerated every run (`project.name`, `project.license`,
  `automation.notes`, `status.sorry_count`/`axioms`/`evidence` from the gate
  receipt, `status.main_results` from every tracked comparator configuration
  with `judged_as` carried for definition holes, `alignment` from
  `claims.yaml`); every other key is kept from the existing file, seeded on
  first render from registry data (authors from `consent[]` owners/authors,
  Mathlib `builds-on`) or with a marked `[PLACEHOLDER]` and a stderr warning.
  Nothing is invented: the registry holds no paper metadata, so `sources` is
  a placeholder until a human fills it. `--write` is idempotent, refuses a
  differing file without `--force`, and sets `formalization_yaml` through the
  `update` path. Validated against the vendored v0.4 JSON schema
  (`src/lean_pkg/schemas/`, upstream commit `99c678e5`, fetched 2026-10-07)
  with `jsonschema` when importable, else a structural check (docs/formalization.md).
- `lean-pkg audit`: `formalization-missing` and `formalization-drift`
  findings for packages whose `formalization_yaml` is set (the file no longer
  equals what the generator emits); `audit` never rewrites it.

- Definition holes need a human sign-off: a comparator configuration with a
  non-empty `definition_names` is refused unless it carries
  `judged_as {reviewer, date, definitions ⊇ definition_names, basis?}` naming
  a human (model/agent tokens refused). Enforced by `comparator-check.sh`, by
  `comparator-receipt` before anything is built (nothing written), and by
  every validator against the file at the bound commit. The runner copies
  `judged_as` into the receipt entry when present (optional field; old
  receipts still validate). Rationale: comparator compares holes by name and
  type only, never by body (`src/lean_pkg/holes.py`, docs/comparator.md).
- `comparator-check.sh --configs <glob>` (repeatable discovery override) and
  `--lint-configs` (configuration rules only, jq-only, no build).
- `comparator-check.sh`: `LEAN4EXPORT_ALLOW_TOOLCHAIN_MISMATCH=1` with
  `LEAN4EXPORT_COMMIT` builds lean4export under the project toolchain in a
  dedicated checkout and verifies the binary's reported Lean version, for
  point releases lean4export never tagged (v4.34.1); the deviation is printed
  on its own `== lean4export toolchain override:` line.

- `scripts/private-boundary-check.sh --history` and `make history`: scan every
  blob and commit message reachable from any ref (the public-flip prerequisite).
- REUSE 3.3 compliance: `REUSE.toml`, `LICENSES/Apache-2.0.txt`, `make reuse`
  (part of `make check`; skipped with a notice when the tool is absent).

- `lean-pkg gate` and `lean-pkg comparator` scan the receipt bytes for
  private local paths (the `index add` scan) before copying them into
  `.lean-receipts/`: each hit is a stderr `WARN` naming the field and the
  kind of string (never the value) and an entry of `"private_strings"` in the
  JSON payload. `--refuse-private` turns the warning into a refusal (exit 1,
  nothing copied). Mapping keys are scanned as well as values; a private key
  is labelled by position (`receipt.artifacts.<key#0>`), never by its text
  (also in the `index add` scan).

- `lean-pkg audit --toolchain-floor VERSION` (env `LEAN_PKG_TOOLCHAIN_FLOOR`,
  default `leanprover/lean4:v4.35.0-rc2`, Palomar's floor): a
  `below-toolchain-floor` finding for every package whose `lean_toolchain` is
  older, except `scratch` and `archived` ones. Versions compare as
  `vMAJOR.MINOR.PATCH[-rcN]` with an rc older than its release; nightly and
  other strings are reported as `toolchain-unparsed`, never compared.

- `lean-pkg --version` prints `lean-pkg <version>` and exits 0.
- `lean-pkg doctor [--json]`: one `ok`/`warn`/`n/a` line each for the
  version, the install (an editable checkout, one whose git index tracks the
  package, adds short HEAD, branch, and behind/ahead counts against `origin/<branch>` from local refs only, never
  fetched), the registry and its schema version, the event log, the index and
  its entry count, `lake`/`elan`/`git`/`gh`/`reuse`/`bwrap`/`comparator`/`nanoda`
  on PATH, and the Python version. Exit 1 when the registry is unreadable or
  its schema version is unsupported, else 0.

### Changed

- Copyright notice is now "Copyright (c) 2026 Le Chen and Auburn University",
  confirmed with Auburn IPX for release under Apache-2.0 (decision 0004);
  new `NOTICE` file.
- Until a deputy is named, succession is covered by the maintainer's GitHub
  account successor (decision 0005); `MAINTAINERS.md` points to it.
- Decision 0003 accepted (rewrite history once before the public flip);
  `scripts/rewrite-history.sh` performs and verifies the rewrite.
- The repository moved to the `lean-pkg` organization:
  <https://github.com/lean-pkg/lean-pkg>, documentation at
  <https://lean-pkg.github.io/lean-pkg/>. GitHub redirects the old repository
  URL; the old documentation URL does not redirect.
- The vendored `scripts/comparator-check.sh` now carries the lab additions
  above and is no longer byte-for-byte the Palomar verifier script; tool pins
  are unchanged.

### Fixed

- Packages whose `local_path` is a subdirectory of their git repository
  (`lean/`, `lean/contrib/`): the evidence-only-descendant rule compared
  repository-root paths with `.lean-receipts/`, so `lean/.lean-receipts/...`
  never matched and any later commit, even a paper edit outside the package,
  was drift for `gate`, `promote` and `audit`. Paths are now judged relative
  to the package directory: only changes under it count, and within it only
  `.lean-receipts/` is evidence (DESIGN.md).

- `make test` runs pytest with a private bytecode cache
  (`PYTHONPYCACHEPREFIX` in a fresh `mktemp -d` directory, removed
  afterwards by an EXIT trap, also on Ctrl-C; `-p no:cacheprovider` kept), so concurrent runs no longer share
  pytest's rewritten `.pyc` files (a segmentation fault inside
  `_pytest/assertion/rewrite.py` was observed with two sessions at once). The
  gate is safe to run concurrently (RELEASING.md).

- `lean-pkg audit` no longer prints one `warn` line per package whose `repo`
  is not a GitHub URL (the line echoed the repo path, which may be private).
  Each such package gets a `no-github-mirror` finding with the fixed detail
  "repo is not on GitHub; visibility not mirrored"; the human output collapses
  them into one line "N package(s) without a GitHub mirror (visibility not
  checked): a, b, c", and `--json` keeps one finding per package. `gh query
  failed` warnings are unchanged. Check names longer than the column (such as
  `below-toolchain-floor`) are now separated from the package name by a space.

- `lean-pkg audit` judges `receipt-drift` and `comparator-drift` against the
  package's reference branch (the remote default branch from
  `refs/remotes/origin/HEAD`, else `main`, else `master`, else HEAD; local refs
  only; when the local branch and `origin/<b>` both exist, the tip that contains
  the other, and origin with a note when they diverged), not
  the checkout's HEAD, so a checkout parked on a feature branch no longer
  reports false drift. The evidence-only-descendant rule is unchanged. When
  the checkout is on another branch, a `checkout-branch` finding says
  "checkout on X; judged against B" and drift details carry the same note.

- Prior-art record slugs longer than 60 characters get an 8-hex suffix of the
  full slug, so two long terms sharing a prefix no longer share a record file.

- `index migrate [--check]`: rewrite `index-entry/1` entries as `index-entry/2`
  with `claims` derived from the headline; the two first entries migrated.

## [0.4.1] - 2026-10-06

### Added
- `update --license-spdx SPDX` and `update --formalization-yaml REL` set the
  registry row's publication facts (previously only `register` could).
- Index: third entry `total-coloring-lean` (lower-tier at 55edc814; the
  example of an unfinished project: two proved headlines, goal and gaps in
  notes).
- Docs: how an unfinished project is listed honestly (headlines are what is
  proved, goals and gaps in `notes`, partial results as `experimental` claims,
  progress as a new pin), with `total-coloring-lean` as the example; FAQ entry.

## [0.4.0] - 2026-10-06

Claim-level prior-art search (issue #4): search before building, across the
group's own packages and the public sources, with a citable record.

### Added
- `claims.yaml` (schema `claims/1`) at a package repository root: named,
  reusable results with stable ids `<package>/<slug>`, kinds, statuses,
  aliases, keywords, supersession (acyclic) and dependencies.
- `lean-pkg claims sync NAME` reads the file at `HEAD`, checks every
  declaration occurs in its file, and caches the claims with the commit in
  the registry (event `claims-synced`); `claims list` and `claims check`.
- `lean-pkg search TERM`: registry claims, the public index, Loogle,
  LeanSearch, Reservoir (the index data, cached by commit, never the
  name-only site search), Palomar (results API, cached by revision) and
  GitHub, in that fixed order; every source `ok` or `skipped: <reason>`,
  never zero hits when unreachable; `--offline`, `--sources`, `--json`.
- `lean-pkg search --record` writes `docs/prior-art/<date>-<slug>.md` in the
  research repository (`decision: pending` for a human) and one
  `prior-art-searched` event; claims of other private packages are listed
  only in a private package's record, marked `private-claims: yes`.
- Index: `index-entry/2` adds `claims[]`, derived from the headline at
  `index add`; `index check` refuses claims that drift from the headline;
  `index render` lists them. `index-entry/1` entries stay valid.
- Advisory notes: `claim` when a package has no recent search and no claims,
  `index add` when no record at the pin names a headline.
- Docs page `docs/prior-art.md`.

### Changed
- Registry version 3: `claims_file`, `claims`, `claims_synced_commit`
  (additive; `lean-pkg migrate` moves v1 and v2 files forward; both stay
  readable).

### Fixed (fresh-model review of the branch)
- A record never says "Not found in registry" when registry hits were
  withheld for privacy; the Hits cell says `0 shown (+N withheld)`.
- Search terms are folded (accents stripped, any script's letters count):
  `Itô` matches `Ito`; `ε` and `黎曼` are valid terms.
- `--repo-dir` outside the package's own checkout is treated as an unknown
  target, so other private packages' claims are withheld.
- Skip reasons are scrubbed of local paths before they reach output or a record.
- The record is created atomically and never follows a symlink; a malformed
  registry entry makes the registry source `skipped: unreadable` instead of a traceback.

## [0.3.2] - 2026-10-06

### Added
- Index: `markovprocess-pilot` now at comparator trust; its headline theorem
  is judged through a Mathlib-only Challenge (`exit_mean`) by `lake comparator`.

### Fixed
- `COMPARATOR_RECEIPT_HOST_LABEL` now also replaces the host name in the
  receipt's `host_policy` sentence (a copied receipt leaked it).

## [0.3.1] - 2026-10-06

### Changed
- Index: `comparator` trust requires coverage. Each headline item may carry
  `judged_as`, the Challenge theorem name; comparator trust needs every
  headline judged by a configuration in the receipt, else the entry is
  lower-tier (with a lower-tier receipt) or refused.
- The comparator PASS predicate is the full line `Your solution is okay!`
  for both mechanisms, as observed in the first live `lake comparator` run
  (2026-10-06); the kernel acceptance phrase alone no longer counts.
- The sample workflow page says which steps were run and which are
  illustrative; it shows the live toolchain run.

## [0.3.0] - 2026-10-06

The index schema (milestone M1's catalog layer, pulled forward): a public,
forkable list of trust-graded packages whose every row can be re-derived
from bytes at its pin.

### Added
- `index/<name>/entry.yaml`, schema `index-entry/1` (keys in a fixed order;
  unknown keys refused; no local paths), with verbatim receipt copies under
  `index/<name>/receipts/`. The index root is `--index PATH`, env
  `LEAN_PKG_INDEX`, or `./index`.
- `lean-pkg index add NAME`: builds an entry from the registry row
  (`--from-registry`) or from flags, reads the receipts from a clone at the
  pin, validates them with the `gate` and `comparator` validators, computes
  the trust level (`lower-tier`, `comparator`, `palomar`), refuses a
  duplicate repository and commit, and appends `index-added` to the event log.
- `lean-pkg index check [NAME ...] [--clone | --repo-dir PATH]`: static
  checks, or a re-derivation from bytes at the pin (receipts, logs,
  toolchain, `lake-manifest.json`, license, tag, headline files) with trust
  recomputed; Palomar ids and Reservoir listings are verified by API when
  reachable and reported as skipped otherwise. Exit 0, 1 or 2; `--json`.
- `lean-pkg index render [--out PATH] [--check]`: the Markdown table
  `index/README.md`, with a do-not-hand-edit banner; a test keeps it current.
- Docs: [The index](docs/index-catalog.md); CONTRIBUTING, the pull-request
  template and the index-entry issue template use the schema's field names.
- First index entry: `gromov-filling-lean` (lower-tier; Lean v4.29.0; pin
  1c4ccb9c; receipt produced on the Auburn University Easley Cluster).
- Safety of the index (from the fresh-model review): evidence files are
  written with symlinks refused at the pin and on disk; a rename into
  `.lean-receipts/` is no longer evidence-only (`gate` benefits too); a
  Palomar id grades an entry only at its registered commit and `check`
  compares the Palomar entry's source with the index entry; `index add`
  verifies that the pin and evidence are on a public branch unless
  `--allow-unpushed`; receipt copies with local-path strings are refused;
  `COMPARATOR_RECEIPT_HOST_LABEL` gives receipts a public-safe host; `render`
  fails cleanly on a malformed entry; one broken entry no longer blocks
  checking another; the private-boundary check is case-insensitive.

- `LEAN_PKG_EVENTS`: environment variable for the event-log path (after
  `--events`, before the registry's sibling file).

### Fixed
- `lean_pkg.__version__` now agrees with `pyproject.toml` (it still read 0.1.0).
- Documentation site: complete dark-mode palette (header, links, syntax
  colours, tables, footer, search, copy buttons) and light-mode contrast,
  measured to WCAG AA on every page; the workflow diagram is a light card in
  both themes.
- A comparator receipt produced under the test-only digest override now
  carries `test_only: true` and is refused by every validator.
- The toolchain probe requires the judging binaries to be executable, as the
  vendored script does.


## [0.2.0] - 2026-10-06

Milestone M0 of the charter: a tool the lab can consume instead of its own
copy. Checks were run locally with `make check` (hosted CI turns on at the
public flip).

### Added
- `lean-pkg init`: bootstrap an empty registry and its event log; refuses an
  existing registry unless `--force` and it holds no packages.
- Registry schema v2 and `lean-pkg migrate`: additive publication fields per
  package (`license_spdx`, `formalization_yaml`, `palomar[]`, `doi`,
  `reservoir`, `consent[]`); v1 registries stay readable by every command;
  `migrate` is idempotent and has `--dry-run`.
- `lean-pkg record NAME EVENT --field K=V`: evidence events with required
  fields and registry effects (`consent-recorded`, `palomar-preflight-pass`,
  `palomar-submitted`, `palomar-review`, `palomar-registered`,
  `palomar-withdrawn`, `doi-minted`, `reservoir-listed`, `mathlib-pr-opened`);
  `validate` refuses a DOI whose commit no Palomar entry names; `audit` finds
  `palomar-preflight-missing`.
- `comparator-receipt --mechanism auto|toolchain|legacy`: the toolchain
  mechanism runs `lake comparator` with the toolchain's bundled NanoDa and
  con-ron through the vendored PalomarTemplate `verify-comparator.sh`
  (Lean v4.35.0-rc2 or later, what Palomar runs); legacy keeps the pinned
  stack. Receipt schema `comparator-receipt/2` with `mechanism` and per-
  mechanism `tools`; schema 1 still validates.
- `gate` on an already-public package records the receipt and the
  `gate-passed` event without changing the status.
- `record NAME reservoir-listed` verifies the listing against Reservoir's
  package API (a 404 refuses; an unreachable network records `verified: false`).
- The toolchain mechanism checks that `bwrap` can create a user namespace
  before judging and names the Ubuntu 24.04 AppArmor fix when it cannot.
- Governance: `SECURITY.md`, issue and pull-request templates with a required
  AI-assistance line, `docs/decisions/` (0001 files and git only; 0002
  benevolent maintainer with deputies), deputy and succession lines in
  `MAINTAINERS.md`.
- Private-boundary check scans only files git would ship.
- Agent skill `search-before-building`: Loogle, Mathlib at the pin, the
  Reservoir index (not the name-only site search), Palomar, known authors and
  the GitHub long tail, with every query recorded and one decision per need;
  step 0 of `lean-paper-companion` and a row in the router.
- FAQ section on Reservoir: how it differs from lean-pkg and Palomar, why
  there is nothing to register (listing is automatic), and searching it
  before formalizing.

## [0.1.0] - 2026-10-05

First tagged release: the tool extracted from its private lab origin into its own
repository, with the comparator tier and the documentation site. The
repository is private at this version; checks were run locally (see
RELEASING.md).

### Added
- `lean-pkg` registry CLI: statuses `scratch → active → gate-pending →
  verified-private → public → upstreamed`, leases (`claim`/`release`),
  lower-tier receipts (`lake build`, sorry scan, `#print axioms`) bound to a
  commit, `gate`, `promote` with a dry-run checklist and a one-way `--yes`,
  `audit`, `llms` contract output.
- Comparator tier: `comparator-receipt` runner wrapping the vendored Palomar
  `comparator-check.sh`; all-or-nothing evidence write; host policy;
  `lean-pkg comparator --receipt [--check]`; `gate --comparator`;
  audit findings `comparator-drift` and `comparator-missing`.
- Evidence-only descendant rule: a receipt bound to commit X is accepted at
  HEAD H when H descends from X and only `.lean-receipts/` paths differ.
- Eighteen agent skills under `skills/` with an installer for Claude Code
  and Codex (`scripts/install_skills.py`).
- Documentation site (`docs/`, Jekyll Cayman): motivation, getting started,
  how-to, lifecycle, receipts, comparator, CLI, agents, newcomers, sample
  workflow with a seven-step diagram, FAQ, skills; client-side search and a
  dark/light toggle; `llms.txt`.
- Private-boundary check (`scripts/private-boundary-check.sh`) and a test
  suite of 240 tests.
- Secretary-bird logo and favicon; `CITATION.cff`.
