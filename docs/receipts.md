---
title: Receipts and trust
---

[&larr; lean-pkg documentation](index.md)

*Evidence you can re-derive, or it isn't evidence.*

## Two tiers

| Tier | Produced by | Validated by | Proves |
|---|---|---|---|
| **Lower** | any executor: `lake build`, sorry scan, `#print axioms`, frozen report | `gate --receipt`; from git alone, `receipt check` | the package builds at the pinned toolchain with `sorry_count = 0` and only the permitted axioms, at one commit |
| **Comparator** | `lean-pkg receipt comparator` running `comparator-check.sh` | `gate --comparator`, `comparator`, `promote`; from git alone, `receipt check` | each `Solution` theorem has exactly the statement of its trusted `Challenge` namesake, uses only the permitted axioms, and replays in the independent `nanoda` kernel |

The comparator tier is optional at `gate`, so exploratory packages do not pay
its cost. It is required at `promote`, so nothing becomes public without it.
Both tiers must bind to the same commit.

Either tier may run as a Slurm job (see [Host policy](comparator.md#host-policy)).
A package whose gates ran on a computing site that asks to be acknowledged
carries the site's sentence in its README, backed by those receipts:
[Site acknowledgments](page.md#site-acknowledgments).

## What a passing pair does and does not prove

The full account, with the trusted parties, the threats covered and not
covered, and how a third party re-verifies a page, is the
[Trust model](trust-model.md).

| Proves | Does not prove |
|---|---|
| the listed theorems compile, sorry-free, with `propext`, `Quot.sound`, `Classical.choice` only | that the Lean statement matches the paper's intent (human fidelity review) |
| statement equality between `Challenge` and `Solution` for every listed name | anything about theorems not listed in the comparator configuration |
| replay in a second, independent kernel | soundness of dependencies beyond the pinned Mathlib |
| evidence bytes on disk hash to what the receipt recorded | public availability, license, or documentation (separate checklist lines) |

## Lower-tier receipt schema

| Field | Rule |
|---|---|
| `schema` | `"lower-receipt/1"`, the first key of every receipt `receipt slurm` and `receipt systemd` write since 0.22.0. A receipt without it (every receipt written before) is version 0 and is judged exactly as before, forever: receipts are evidence and are never rewritten. A newer `lower-receipt/N` is refused, naming the upgrade (`... this lean-pkg is older than the receipt: upgrade lean-pkg`), and so is any other value. Every version of every format: [On-disk formats](formats.md) |
| `commit` | 40 lowercase hex; HEAD, or HEAD is an evidence-only descendant of it (or, for a package that opted in, a [docs-only descendant](#docs-only-descendants-opt-in)) |
| `lean_toolchain` | equals the `lean-toolchain` file committed at `commit`, stripped (an uncommitted edit never counts) |
| `mathlib_rev` | nonempty; prefix-equal to the `mathlib` rev in `lake-manifest.json` committed at `commit`. A package without Mathlib (that file is readable and lists no `mathlib` package) has the explicit value `none`: `receipt slurm`/`systemd` write it from the manifest (a log `mathlib-rev:` line other than `none` is refused), `gate --check` prints `✓ mathlib_rev none: ...`, `none` beside a manifest that pins Mathlib is refused, and the package's `mathlib_pin` is null. A receipt written earlier with another value there is still read (`· mathlib_rev X not checked: ...`). With no readable manifest the rev is not checked |
| `sorry_count` | integer, must be 0 |
| `axioms` | list of strings, subset of `gate.axioms_allowed` (default `propext`, `Quot.sound`, `Classical.choice`) |
| `report_sha256` | 64 hex characters: the frozen verification report; when the redacted verify log `<commit12>-<job slug>-verify.redacted.log` that `receipt slurm`/`systemd` writes is found (beside the receipt file, in the package's `.lean-receipts/`, or tracked there at HEAD), every copy must hash to it, else `gate` refuses; none found (or a copy that cannot be read) is refused too, as `report log missing: ...` naming where it looked and the path to restore it to (see [Restoring preserved evidence](#restoring-preserved-evidence)). The same rule holds wherever a recorded lower-tier receipt is judged: the claims ledger (and so `promote`), `next`, `comparator`, `palomar` and `index check`. A compressed copy `<...>-verify.redacted.log.gz` is checked the same way on its uncompressed bytes ([compressed sealed log](#a-compressed-sealed-log---compress-log)); report_sha256 is never the hash of the .gz, and `report_compressed.bytes` is the decoded length, not the .gz size ([checking it yourself](#checking-a-compressed-log-yourself)) |
| `job_id`, `checker`, `generated_at` | nonempty: the executor's terminal job identity, the exact checker mode, and an ISO-8601 time that must parse. The stored copy is named `<commit12>-<job_id>.json`, with characters outside `[A-Za-z0-9._-]` replaced by `-` and leading dots and dashes dropped |
| `claim_axioms` (optional, additive) | `{checked, nonstandard: [{decl, axioms}], missing: []}`: the axioms of **every** claim in `claims.yaml`, read from the built environment ([Per-claim axioms](#per-claim-axioms-claim_axioms)). When present, `missing` must be empty and every axiom under `nonstandard` must be in `gate.axioms_allowed` (`sorryAx` never is). A receipt without the key is valid, as before |
| `slurm_sacct` (optional, additive) | the job's sacct record sealed by [`receipt slurm --seal-sacct`](#sealing-the-sacct-record---seal-sacct): `{schema: slurm-sacct-seal/1, job, file, sha256, state, exit_code, start, end, elapsed, checks, source}`, the block a sealed comparator receipt carries. When present, `job_id` must be `slurm-<job>`, `file` (`.lean-receipts/<commit12>-slurm-<J>-sacct.txt`) must be committed at HEAD and hash to `sha256`, and the record must parse as job J `COMPLETED` `0:0` with a `Start`..`End` containing `generated_at` and equal to the block's (`receipt.sacct_seal_problem`). A receipt without the key is valid, as before |
| `ci` (optional, additive) | the GitHub Actions run the receipt came from ([The `ci` block](formats.md#the-ci-block); proposal 0008): `{provider, server_url, repository, repository_id, run_id, run_attempt, job, event, head_sha, workflow_ref, workflow_sha, workflow_file_sha256, job_workflow, runner, verify_log_sha256, attestation?}`. When present, every level-1 rule must hold, else the receipt is refused with each failing rule named: among them `job_id` is `gha-<run_id>-<run_attempt>`, `head_sha` is `commit`, `verify_log_sha256` is `report_sha256`, the event is `push` or `workflow_dispatch`, the runner is GitHub-hosted, and the workflow file at `workflow_sha` hashes to `workflow_file_sha256` when that commit is in the clone (a shown skip otherwise). Unknown keys inside it are ignored. Such a receipt backs a `github-actions` compute job ([Compute sites](sites.md#github-actions)); a `gha-` receipt without the block still validates and backs nothing. A receipt without the key is valid, as before |
| `producer` (optional, additive, not validated) | the lean-pkg that **wrote** this receipt: `{lean_pkg, install, commit, dirty, sources_sha256, source_files, python, bytecode_tag, bytecode_files, bytecode_sha256, other_bytecode_files}`, the shape [`receipt systemd --run`](#a-lower-tier-receipt-from-a-systemd-unit) seals. `receipt slurm` always writes it, built from the running lean-pkg when it writes the receipt: that is the collector, not the lean-pkg that ran inside the job. `receipt systemd` writes it only with `--run`. `gate`, `gate --check` and `receipt check` ignore it; a receipt without it (any receipt written before) is valid, as before. `status NAME` and `doctor --package NAME` compare it with the running lean-pkg ([Which lean-pkg wrote a receipt](#which-lean-pkg-wrote-a-receipt-producer-skew)) |

The frozen report named by `report_sha256` is expected to bind the candidate
commit or tree, the toolchain and dependency pins, complete checker
coverage, the terminal state, and executor identity. A pilot run, a partial
manifest, or a receipt for a previous candidate is not gate evidence.

### Per-claim axioms (`claim_axioms`)

The `axioms` field comes from `#print axioms` text in the verify log, so it covers only the
declarations the package's Axioms file prints. A claim nobody printed was never checked. The
`claim_axioms` key closes that gap: it covers **every claim in `claims.yaml`**, of every kind and
status, whether or not anyone printed it.

How it is made. After the build, the verify script (`receipt slurm --template`, and the `verify.sh`
that `lean-pkg new` writes) runs a small core-Lean program, `ClaimAxioms.lean`, with
`lean --run`, under the LEAN_PATH the script printed with `lake env printenv LEAN_PATH` (the template
checks that path for shadowing first; the program never runs under `lake env`). The program is written into the job's work directory from the script itself;
no package depends on a lean-pkg Lean library. It imports the modules the claims' `file`s name,
exactly as `import` does but data only (no extension state, so no axiom list cached in an `.olean`
is read: Lean walks every constant body), and runs core Lean's `collectAxioms` on each claim's
`decl`. It prints one line per claim into the verify log, then a final count:

```text
claim-axioms: Demo.main_theorem Classical.choice,Quot.sound,propext
claim-axioms: Demo.helper none
claim-missing: Demo.typo
claim-axioms-done: 3
```

The lines are written before the seal, so `verify-log-sha256` covers them: a line edited after the
job breaks the seal and the receipt is refused. The claim names are read from `claims.yaml` by a
small reader of block-style YAML (the form `lean-pkg new` and `claims migrate` write). The receipt
does not trust that reader: it reads `claims.yaml` committed at the receipt's commit itself and
refuses a claim without a line.

What refuses the receipt (nothing is written), with the lines present:

- a claim that is not in the built environment (`claim-missing`: a decl must be the fully qualified
  name of a declaration the build compiles);
- a claim that depends on `sorryAx`;
- a claim of `claims.yaml` at the commit with no line, or an incomplete probe (no final
  `claim-axioms-done: N`, a count that does not match, a name twice, a malformed line, a line after
  the count);
- a claim whose `#print axioms` output in the same log names an axiom its line does not (the
  environment walk missed something, or the log was altered);
- a redaction that alters one of the lines.

The environment walk is the verdict. A `#print axioms` output that names **fewer** axioms than the
walk is reported, not refused: under the Lean module system, `#print axioms` on a structure type can
read a narrower view (`'Pkg.Data' does not depend on any axioms`) than the walk, which visits every
body. The check line names both lists:

```text
✓ claim axioms: 1525 claim(s) read from the built environment (collectAxioms), every claim in claims.yaml; 1523 agree with their #print axioms output
  claim axioms: Pkg.Data: `#print axioms` names fewer axioms (none) than the environment walk (['Classical.choice', 'Quot.sound', 'propext']); the walk is the verdict (the module system can give `#print axioms` a narrower view)
```

A claim using an axiom beyond `propext`, `Quot.sound` and `Classical.choice` is recorded under
`nonstandard` (with a WARN), and `gate` refuses it unless the package's `gate.axioms_allowed` lists
that axiom: the same rule as for `axioms`. `gate --check` prints
`✓ claim_axioms: N claim(s) read from the built environment ...`; `receipt check` re-derives the key
from the sealed log and `claims.yaml` at X and fails when they differ; the page adds one line saying
the axioms of every claim were read from the built environment.

A verify log without claim-axioms lines (a script older than 0.14, or a package without
`claims.yaml`) gives a receipt without the key. Such a receipt stays valid: its axioms rest on the
`#print axioms` output, for the theorems that output covers. The `#print axioms` parsing is
unchanged, and is kept as the cross-check above. To run the same check yourself on a built
checkout: `python3 -m lean_pkg.claim_axioms --repo .` (sandboxed with `bwrap` when installed,
like the duplicate-constants check).

### Hypotheses section (`hyp-probe/1`)

Stage H1 of [proposal 0003](proposals/0003-conditional-claims-and-discharge.md) (conditional claims,
[#320](https://github.com/lean-pkg/lean-pkg/issues/320)). After the claim-axioms lines, the same verify
scripts run a second core-Lean program, `HypProbe.lean`, and append a section headed
`== lean-pkg hypotheses (hyp-probe/1) ==`: for every claim `decl`, the `Prop` binders of its type with
their head constants (`hyp-decl:`), and, only when `claims.yaml` uses `hypotheses`, `discharges` or
`witness`, facts about the Challenge theorems of the package's comparator configurations (a corollary
that drops hypotheses, a proof of a hypothesis, a witness). For that part the job builds each Challenge
module into a side log, `hyp-challenge-build.log` (in the job's work directory; beside the log for
`verify.sh`), **never into the sealed log**: the Challenge's `sorry` warnings do not reach `sorry_count`,
and only a `hyp-challenge-build:` status line enters the log. The line format is
[On-disk formats](formats.md#the-hypotheses-section-of-the-verify-log-hyp-probe1).

The receipt has **no new key**: `report_sha256` seals the section with the rest of the log. At write time
(`receipt slurm`, `receipt systemd` and `--check`) the section is checked for structure only, and the
receipt is refused for a section without its final `hyp-done:` line, counts that do not match it, a line
printed twice, a malformed line (not one JSON object with its tag's exact keys), a line after `hyp-done:`,
a `hyp-*:` line before the header, or a redaction that alters a section line. A `hyp-error:` line (a part
that could not run, say on a toolchain where the program does not compile) and a `hyp-skip:` line are
reported, never refused. A log without the section (a verify script older than this release) gives the
same receipt as before; when `claims.yaml` uses the keys, a `·` line says the section is missing.

The [claims ledger](lifecycle.md#conditional-claims) reads the facts from the sealed log the gate receipt
binds (stage H3), at the gate-bound commit, on every call; the receipt stays unchanged. Since stage H4,
`receipt check` ([its `hypotheses` check](#the-hypotheses-check-of-receipt-check)), `index add` and
`index check` judge them the same way, and the page renders the result. To see the section a
job would write, on a built checkout:
`python3 -m lean_pkg.hypotheses --repo .` (it builds the Challenge modules, as the job does).

## A lower-tier receipt from a Slurm job

`lean-pkg receipt slurm` writes the receipt above from a finished Slurm
verification job: its accounting, its raw verify log, and the stdout and
stderr files Slurm wrote for it. It reads and writes no registry.

```bash
lean-pkg receipt slurm --job 123 --commit "$(git rev-parse HEAD)" \
  --log verify.log --stdout job-123.out --stderr job-123.err \
  --checker "verify.sh (lake build; #print axioms; negative controls)" --append-readme
```

Every check runs before anything is written; all failures are listed
together and any one refuses (exit 1, nothing written).

**The job.** `sacct -j J --format=JobID,State,ExitCode,Elapsed,TotalCPU -P -n`
runs on this host; its main job line (JobID exactly `J`, not the `.batch`
or `.extern` step) must say `COMPLETED` and `0:0`. Elapsed and TotalCPU go
into the README entry. On a host without Slurm, save that command's output
on the cluster and pass it with `--sacct-file` (the first three columns
suffice; the entry then says `unknown`). Output saved with other columns
needs its header line (run `sacct` with `-P` but without `-n`): a line
naming `JobID`, `State` and `ExitCode` locates them in any order. Without a
header, a second column that is not a Slurm state or a third that is not an
`N:N` exit code is refused as `unexpected sacct format`, never misread as an
unclean finish. `--job` takes `123` or `slurm-123`.

**The seal, from the job's stdout (`--stdout`).** The verify job prints, in
its Slurm `.out` file, one line each of

| Stdout line | Must equal |
|---|---|
| `verify-log-sha256 <64 hex>` | SHA-256 of the raw verify log given with `--log`, every byte |
| `pre-manifest-sha256 <64 hex>` | `post-manifest-sha256`, and SHA-256 of `git show <commit>:lake-manifest.json` |
| `post-manifest-sha256 <64 hex>` | `pre-manifest-sha256` |

A line is `KEY VALUE` or `KEY: VALUE`, the key first on the line; a missing
or repeated key refuses. A log edited after the job, or a manifest that
changed during it or is not the committed one, is refused. The evidence is
kept: the receipt gains the additive keys `job_stdout_sha256` (SHA-256 of the
`.out` file) and `manifest_sha256` (of `lake-manifest.json` at the commit),
which `gate` ignores, and the README entry a `- Seal:` line naming both.

**Fallback seal, without `--stdout`.** The verify log itself must then hold
exactly one line `verify-log-sha256: <64 hex>`, equal to the SHA-256 of the
raw log with that one line and its newline removed, everything else byte
for byte. A script that writes its log and then runs

```bash
echo "verify-log-sha256: $(sha256sum < verify.log | cut -d' ' -f1)" >> verify.log
```

satisfies it. The manifest check is skipped, and the output says so.

**Stderr (`--stderr`).** The job's `.err` file must be empty. Without the
flag the check is skipped, and the output says so. Nothing on it is
filtered or waived: a locale warning
(`setlocale: LC_ALL: cannot change locale`) refuses the receipt like any other byte. Fix the job's runtime
instead; the `--template` wrapper below sets the C locale before any tool
runs.

The commit's files (`lean-toolchain`, `lake-manifest.json`, the lakefile, the tracked tree) are read at the path of
`--repo` inside its git repository, so a package in a subdirectory of a manuscript repository is read there. A copy
of the package placed at another path of the same repository (a frozen review packet, say) is not the committed
package and is refused; the refusal names the path that was read and where the commit holds a `lean-toolchain`.

**The fields.**

| Receipt field | Source |
|---|---|
| `commit` | `--commit`, resolved to 40 hex in `--repo` (default the current directory) |
| `lean_toolchain` | `lean-toolchain` committed at the commit |
| `mathlib_rev` | the `mathlib` package's `rev` in `lake-manifest.json` committed at the commit, else the log's `mathlib-rev:` line |
| `sorry_count` | the log's `sorry-count:` line (refused when the same log has more ``declaration uses `sorry` `` lines (Lean's backtick form; the older `'sorry'` counts too) than it declares: a script's count, often from an inventory of declarations, may not hide Lean's own warnings), else the number of `declaration uses 'sorry'` lines, counted only when the log shows the build finished (Lake's `Build completed successfully`, or a line starting `lake build: ok`); neither a count nor a completion line is refused, since a cut-short log would otherwise read as 0; anything but 0 is refused |
| `axioms` | the log's `axioms:` line (commas and/or spaces, brackets optional, `none` = `[]`), else the union of the log's `#print axioms` output (`... depends on axioms: [...]`, `... does not depend on any axioms`); neither present is refused; a declared `axioms:` line is refused when it omits an axiom the log's own `#print axioms` output reports; names are compared without a universe suffix (`Classical.choice.{u}` is `Classical.choice`) |
| `checker` | `--checker TEXT`, else the log's `checker:` line; neither is refused |
| `job_id` | `slurm-<J>` |
| `report_sha256` | SHA-256 of the redacted log as written (below) |
| `generated_at` | the log's `generated-at:` line when present (must parse), else the time of writing; a re-run whose receipt already exists and matches it in every other field (same keys, order and values) keeps the stored `generated_at`, so it is an identical no-op rather than a refusal |
| `claim_axioms` (additive) | the log's `claim-axioms:` / `claim-missing:` / `claim-axioms-done:` lines, judged against `claims.yaml` committed at the commit ([Per-claim axioms](#per-claim-axioms-claim_axioms)); no such line: no key |
| (no key) | the log's `hyp-probe/1` section, checked for structure and sealed by `report_sha256` ([Hypotheses section](#hypotheses-section-hyp-probe1)) |

Log key lines are `key: value` with the key at the start of the line, each
at most once. A log `lean-toolchain:` or `mathlib-rev:` line that disagrees
with the commit refuses, and so do optional `commit:` (at least 7 hex, a
prefix of `--commit`) and `job-id:` lines that disagree with the flags.
The receipt carries the nine schema fields, plus additive keys `gate`
ignores (`log_commit_bound`, `container`, and the seal and evidence hashes).

**The container image (`container`).** When the job's tools ran in a
container, the log records the image and `receipt slurm` seals it into the
additive key `container` (no schema bump: `gate` and older readers ignore it,
and a receipt without it is unchanged):

| Key | Value | From |
|---|---|---|
| `container.engine` | `apptainer`, `singularity`, `podman` or `docker` | the log's `container-engine:` line |
| `container.image_sha256` | 64 hex: the SHA-256 of the SIF file (Apptainer, Singularity) | the log's `container-image-sha256:` line, equal to the stdout's `container-image-sha256` line |
| `container.oci_digest` | `sha256:<64 hex>`: the OCI image digest (podman, docker); exactly one of the two digests | the log's `container-oci-digest:` line, equal to the stdout's `container-oci-digest` line |
| `container.ref` | the image path or name as given, a home directory shown as `~`, published redacted like `checker` | the log's `container-image:` line (optional) |

With `--stdout`, the stdout digest line must be there exactly once and equal
the log's; the log itself is sealed by `verify-log-sha256`, so an edited
digest on either side refuses, and so does a stdout digest line without the
log lines. Without `--stdout` the in-log seal carries it. A redaction may not
alter the engine or digest lines. `receipt check` shows the key (a malformed
one fails), and the page's *How this was checked* names the engine and the
digest, never `ref`. The digest is what the job measured before the build;
the image itself is not published, so a referee cannot re-derive it from git.

**The log's own binding to the commit.** A `commit:` line binds the log to
`--commit` (the `--template` prints one). Without it, the in-log fallback
seal binds the log to nothing, so it is refused there (no `--stdout`); with
`--stdout` the log is bound only through the `lake-manifest.json` hashes, and
the run prints a stderr WARN that the verify log has no `commit:` line and is
bound to the commit only through `lake-manifest.json` (JSON
`log_commit_bound: false`). The written receipt keeps that value
(`log_commit_bound`: `true` with a matching `commit:` line, `false`
without one), and a `false` adds a `- WARN:` line to the README entry, so
the limitation survives in the sealed files alone.
`receipt slurm --check --json` reports the same key (`null` without `--commit`). The key is
informational: `gate` never reads it, so a receipt claiming `true` is
judged exactly like one without the key (a receipt written before the key
existed is still accepted).

**Redaction and the public-safety check.** Every field but `checker` is
read from the raw log, so a redaction can never delete the evidence it is
read from; `checker` is published as redacted. A redaction that removes or
alters a line the parser reads (Lean's sorry warnings, `#print axioms`
output, a build-completion line, or any `key:` line but `checker:`) refuses:
narrow the pattern. The text published is the redacted one: the per-job temporary account prefix
(`/tmp/user-job-123/` or `/tmp/user-job123/`, regex
`/tmp/[^/\s<>]+?-job(?=[-\d])`) becomes `/tmp/<USER>-job...`,
`/scratch/user/` becomes `/scratch/<USER>/`, and every `--redact REGEX`
match becomes `<redacted>`. The public-safety scanner (the built-in
families, plus the checkout's `.lean-pkg-private-patterns` when it has one;
every e-mail address is a hit; this machine's user name (`getpass.getuser()`,
`$USER`, `$LOGNAME`) and host name (full and its first label), derived at
receipt time, at a word boundary, except names shorter than 3 characters and
common ones such as `root`, `runner`, `localhost`; a home directory
`/home/<x>` or `/Users/<x>` with or without a trailing slash) then runs over
the redacted log, the receipt JSON and the README entry. A blocking hit
refuses and names the families, never the string: add a `--redact` for it.

A committed symlink at the commit that resolves into `.lean-receipts/` is
refused (gate refuses it too: see [the rule](#evidence-binding-the-evidence-only-descendant-rule)).

**What is written.** The redacted log
`<commit12>-slurm-<J>-verify.redacted.log` and the receipt
`<commit12>-slurm-<J>.json`, the name `gate` stores a receipt with that
`job_id` under, go to `<repo>/.lean-receipts/` (or the receipt to
`--out PATH` and the log beside it). The raw log stays with the job; its
hash is in the entry. A differing file already at either path is refused;
an identical one is left alone. The command prints the README entry and
the next step, `lean-pkg gate NAME --check --receipt .lean-receipts/<commit12>-slurm-<J>.json`.

### Sealing the sacct record (`--seal-sacct`)

The job check above runs once, when the receipt is written, and nothing in
the receipt records what `sacct` said: on a host without Slurm the terminal
state rests on a `--sacct-file` any shell can write, and `gate` never sees
it. `--seal-sacct` (optional) keeps the record, exactly as
[`receipt comparator --seal-sacct`](comparator.md#seal-the-slurm-claim-with-sacct)
does for a comparator receipt: the same checks, the same normalized record
and the same `slurm_sacct` block (schema `slurm-sacct-seal/1`).

```bash
# on the cluster, where sacct sees the job: sacct is run with a header and zoned times
lean-pkg receipt slurm --job 123 --receipt-commit "$(git rev-parse HEAD)" \
  --log verify.log --stdout job-123.out --stderr job-123.err --seal-sacct

# on a host without Slurm: save the record on the cluster first
SLURM_TIME_FORMAT=%Y-%m-%dT%H:%M:%S%z sacct -j 123 \
  --format=JobID,State,ExitCode,Start,End,Elapsed,TotalCPU,User,NodeList -P > job-123.sacct
lean-pkg receipt slurm --job 123 --receipt-commit <sha> --log verify.log --stdout job-123.out \
  --stderr job-123.err --seal-sacct --sacct-file job-123.sacct --user <cluster account>
```

Besides `COMPLETED` and `0:0`, the seal refuses (exit 1, nothing written)
unless the main job line has a `Start` and an `End` with a zone that contain
the receipt's `generated_at`, taken from the verify log's `generated-at:`
line (the `--template` prints it inside the job; a log without it is refused,
since the time of writing lies after the job), and the job ran under this
account (live `sacct`) or the `--user` given (with `--sacct-file` and no
`--user`, not checked). A lower-tier receipt names no node, so the node is
`not checked`. The file needs its header line (`-P` without `-n`); the plain
five-column file of the job check has no `Start`/`End` and is refused as
`no zoned Start/End`. `--job` must be a job number (`J` or an array task
`J_T`), and `--out`, when given, must name a file in `<repo>/.lean-receipts/`.
`--user` goes only with `--seal-sacct`; `--check`, `--template` and
`--preflight-deps` do not combine with it.

It writes `<commit12>-slurm-<J>-sacct.txt` beside the receipt (the record
normalized to `JobID|State|ExitCode|Start|End|Elapsed`, UTC times, no user or
node names) and adds `slurm_sacct` {`schema`, `job`, `file`, `sha256`,
`state`, `exit_code`, `start`, `end`, `elapsed`, `checks` {`user`, `node`},
`source` (`sacct` or `sacct-file`)} to the receipt. The README entry gains a
line

```markdown
- Seal: sacct record `<commit12>-slurm-123-sacct.txt`, SHA-256 `<hex>` (= `slurm_sacct.sha256`, slurm-sacct-seal/1): job `123` COMPLETED, exit `0:0`, <start> .. <end> (UTC) containing `generated_at`; user matched, node not checked; from sacct.
```

`--json` lists the record in `sealed[]` (role `sacct.txt`, receipt key
`slurm_sacct.sha256`) and prints the block as `slurm_sacct`; its `sacct`
object then leaves out the user and node names. Commit the record with the
receipt: `gate`, `gate --check`, `receipt check` and every other place a
lower-tier receipt is judged (`gate.validate_receipt`) read it from git at
HEAD and refuse the receipt when it is missing or uncommitted, when it no
longer hashes to the block (`sacct seal record missing or changed: ...`:
restore the byte-exact file), or when the block names another job, a window
that does not contain the run, or fields the record does not say
(`sacct seal: ...`). An uncommitted edit of the file changes nothing; a
`slurm_sacct` key that is not a block is refused, never ignored. Without the
flag nothing changes, and a receipt without the block is judged as before.

### Before sbatch

On the login node, before submitting, check the job's own runtime: run
`lean-pkg comparator host-check --routes --json` inside the job's image
with the job's binds and `PATH` export:

```bash
singularity exec --bind "$WORK" "$IMAGE" bash -c \
  'export PATH=...; lean-pkg comparator host-check --routes --json'
```

It resolves every executable the template needs the way `type -P` does,
names a set locale the image does not have (the stderr warning the receipt
refuses), reports the open-file limits with the `LEAN_NUM_THREADS` advice,
the CPUs and the cgroup memory limit, and says which comparator routes
(judge, prepare, transfer) the host supports. See
[Planning routes before sbatch](comparator.md#planning-routes-before-sbatch).
Check a dependency tarball with `receipt slurm --preflight-deps` (below).
Run `receipt slurm --contracts-preflight` on a checkout where the
configured Challenge and Solution modules are built: it compares every
comparator configuration before the job is submitted
([Before receipt work](comparator.md#before-receipt-work)).

### Cheap checks first: gate order

A field report: a frozen full replay rebuilt every module (about an hour),
checked 1180 public declarations and passed 65 strict fixtures, and then
the package's own raw-token source policy refused one word, `opaque`, in a
doc comment. No receipt came out of that hour. The refusal was right; the
order was wrong. The project's policy is a text scan that takes seconds,
and it needs no build. (`opaque` is valid Lean: lean-pkg bans no token
for every project. Each project's policy is its own.)

Run the checks in order of cost, and stop at the first failure:

1. **The project's source policy**: token and forbidden-word scans, the
   scan of doc comments and strings, license and header rules.
2. **`sorry`, `admit` and placeholder scans** over the sources
   (`grep`, no Lean).
3. **The structural inventory**: the declaration list against its
   expected count or manifest, the disabled-fixture list, the
   [every-declaration-form audit](extract.md#checklist-after-a-namespace-or-import-transport-every-declaration-form-one-combined-import)
   after a transport.
4. **The preflights**: the [run tools](#run-tools-preflight-the-projects-own-executables)
   list, `comparator host-check --routes` ([Before sbatch](#before-sbatch)),
   `receipt slurm --preflight-deps` for the dependency artifacts, and the
   statement comparison of every comparator configuration
   (`comparator check NAME --contracts-only`, or `--contracts-preflight` on
   `receipt systemd --run` and `receipt slurm`;
   [Before receipt work](comparator.md#before-receipt-work)).
5. **Only then** the expensive steps: the build, the hashing, the unit or
   job, the full replay, the comparator.

Put steps 1 to 3 in one script the project owns, e.g.
`verify/pre-checks.sh`, exiting non-zero on the first failure, and run it
before the receipt command, on the machine you edit on, then again as the
first line of the job script:

```bash
bash verify/pre-checks.sh && lean-pkg receipt systemd ... --run -- bash verify.sh LOG
```

Keep it outside `verify.sh` unless the project wants the policy sealed
into the log: the lines `verify.sh` writes (see the template header) are
what the receipt reads, and a pre-check that prints into them changes that
contract. A policy that must be part of the evidence goes into the log
between the existing lines, with the script and its hash named in the
README entry. A policy that only saves time stays outside.

### Receipt order: the comparator receipt first

Produce the comparator receipt before the lower-tier receipt, at the same
commit. `comparator-receipt` refuses a checkout with any untracked file.
That includes the sidecars a lower-tier receipt leaves untracked under
`.lean-receipts/` (the receipt, its redacted log, `unit.properties`)
until they are committed. `receipt systemd`
and `receipt slurm` allow untracked files under `.lean-receipts/`. So the
comparator-first order needs no commit between the two receipts, and both
bind one commit, which the gate requires. `lean-pkg verify` runs them in
this order.

When the lower tier has already run (a native-first maintenance run, say),
do not delete or commit its sidecars to get past the refusal. Committing
them moves HEAD off the commit both receipts must bind. Make the comparator
receipt in a separate clean checkout of the same commit (`git worktree add`
or a fresh clone), then copy its receipt beside the others. The guard stays
as it is: every file the comparator reads is bound to the commit.

### A compressed sealed log (`--compress-log`)

GitHub refuses a file over 100 MiB, and a full declaration audit can make the
redacted log larger than that (a field report: 740 MiB, about 15 MB as gzip).
`receipt slurm --compress-log` (and `receipt systemd --compress-log`) writes
the redacted log as `<commit12>-<job slug>-verify.redacted.log.gz` instead of
the plain `.log`: deterministic gzip (level 9, header mtime 0, no file name,
so the same log gives the same bytes on every run with the same zlib). Without the flag
nothing changes, except that a redacted log over 90 MiB prints a stderr
`WARN` naming `--compress-log`; the output is never compressed silently.

- `report_sha256` stays the SHA-256 of the **uncompressed** redacted log.
- The receipt gains the additive key `report_compressed`:
  `{"format": "gzip", "sha256": "<SHA-256 of the .gz>", "bytes": <decoded length>}`.
  `bytes` is the length of the log after decoding (the uncompressed redacted
  log), never the size of the `.gz` file.
  Older receipts are unchanged and still verify.
- `--json` `log` names the `.gz`; `sealed[]` lists it with role
  `redacted-log.gz`, its own `sha256`, `receipt_key`
  `report_compressed.sha256` and `uncompressed_sha256` (= `report_sha256`);
  `report_compressed` is in the payload too. The README entry gains a
  `- Stored compressed:` line with the restore command.

`gate` (and `gate --check`) reads `X.log.gz` wherever it looks for `X.log`
(beside the receipt, in `.lean-receipts/`, tracked there at HEAD). It
stream-decompresses it and refuses unless the uncompressed bytes hash to
`report_sha256`; when `report_compressed` is present the `.gz` must also hash
to `report_compressed.sha256`, the output must be exactly
`report_compressed.bytes` long, and decompression stops and refuses as soon
as the output passes that length (a gzip bomb is never expanded). A `.gz`
for an older receipt without `report_compressed` (compressed by hand) is
checked against `report_sha256` under a fixed 4 GiB cap. A
`report_compressed.sha256` equal to `report_sha256`, or a `report_sha256`
that is the hash of the `.gz`, never passes. A plain `.log` and a `.gz`
side by side are both checked.

Restore the plain log and check it against the receipt:

```bash
gzip -dc <commit12>-slurm-<J>-verify.redacted.log.gz > <commit12>-slurm-<J>-verify.redacted.log
sha256sum <commit12>-slurm-<J>-verify.redacted.log   # must print report_sha256
```

### Checking a compressed log yourself

A compressed receipt binds the log three ways, and each one is about a
different set of bytes:

| Receipt key | What it is | Compare it with |
|---|---|---|
| `report_compressed.sha256` | SHA-256 of the **`.gz` file** bytes | the hash of the file as stored |
| `report_sha256` | SHA-256 of the **decoded** (uncompressed redacted log) bytes | the hash of what `gzip -dc` prints |
| `report_compressed.bytes` | the **decoded length**, NOT the `.gz` file size | the number of bytes `gzip -dc` prints |

The two lengths differ by design: in a field report the `.gz` was about
146 KB and the decoded log about 1.49 MB, and `report_compressed.bytes`
was 1.49 million. A collector that compares `bytes` with the `.gz` file's
`stat` size refuses a genuine receipt.

The supported check is lean-pkg's own, which verifies all three (and bounds
the decompression):

```bash
lean-pkg gate NAME --check --receipt .lean-receipts/<commit12>-slurm-<J>.json   # an author; writes nothing
lean-pkg receipt check --repo . --commit <X>                                   # a reader, from a clone; no registry
```

A wrapper that cannot call lean-pkg can run the same three comparisons with
the standard library. The read is bounded: it stops as soon as the output
passes `bytes`, so a gzip bomb is never expanded.

```python
import gzip
import hashlib
import json


def check_compressed_log(receipt_path, gz_path, chunk=1 << 20):
    """Raise AssertionError unless the .gz matches all three bindings of the receipt."""
    receipt = json.load(open(receipt_path))
    rc = receipt["report_compressed"]
    gz_hash = hashlib.sha256()
    with open(gz_path, "rb") as raw:                       # 1. the .gz bytes
        while block := raw.read(chunk):
            gz_hash.update(block)
    assert gz_hash.hexdigest() == rc["sha256"], "report_compressed.sha256 differs"
    decoded_hash, decoded_len = hashlib.sha256(), 0
    with gzip.open(gz_path, "rb") as f:                    # 2. and 3. the decoded bytes
        while block := f.read(min(chunk, rc["bytes"] + 1 - decoded_len)):
            decoded_len += len(block)
            assert decoded_len <= rc["bytes"], "decodes to more than report_compressed.bytes"
            decoded_hash.update(block)
    assert decoded_hash.hexdigest() == receipt["report_sha256"], "report_sha256 differs"
    assert decoded_len == rc["bytes"], "report_compressed.bytes is not the decoded length"
```

**The canonical copy keeps its log.** `gate --receipt PATH` stores the
receipt as `.lean-receipts/<commit12>-<job slug>.json`. When the sealed log
(plain or `.gz`) was found beside `PATH` and `.lean-receipts/` holds no copy
of it, `gate` copies it there too, so the stored receipt verifies on its own
(output `sealed log copied to ...`, JSON `report_log.copy[]`; `gate --check`
prints `· gate would also copy ...` and writes nothing). A symlink at either
log name in `.lean-receipts/` refuses, nothing copied or recorded.

**The README entry.** With `--append-readme` the entry is appended to
`README.md` beside the receipt (created with a `# Receipts` heading when
absent; an entry already naming the receipt is not repeated):

```markdown
## `abc1234`: lower-tier receipt, Slurm job 123

- Receipt: `abc1234def56-slurm-123.json`. Slurm job `123`: COMPLETED, exit `0:0`,
  elapsed 00:12:05, TotalCPU 01:10:22; tar SHA-256 `<hex>`.
- Checker: <checker>; sorry_count 0; axioms propext, Classical.choice, Quot.sound.
- Log: `abc1234def56-slurm-123-verify.redacted.log`, SHA-256 `<hex>` (= `report_sha256`);
  raw log SHA-256 `<hex>` (3 line(s) differ: per-job paths redacted).
```

`--readme-heading TEXT` replaces the heading after the short commit,
`--tar-sha256 HEX` adds the frozen source tarball's hash (the clause is
left out without it), and each `--readme-line TEXT` adds a line at the end.
A `README.md` that is a symlink or not UTF-8 text, or a `.lean-receipts/`
that is a symlink, refuses before anything is written.

**A job that meets the contract (`--template`).**
`lean-pkg receipt slurm --template` prints a minimal sbatch wrapper (bash)
whose files carry every line above; it needs no other flag and no registry:

```bash
lean-pkg receipt slurm --template > verify.sbatch   # edit VERIFY_CMD, AXIOMS_CMD, CHECKER and the #SBATCH lines
sbatch verify.sbatch
```

The wrapper copies the tree committed at `COMMIT` (default `HEAD` of the
submitting checkout) into a node-local work directory
(`${SLURM_TMPDIR:-/tmp/$USER-job-<J>}`), prints `pre-manifest-sha256` to
stdout, sends every tool's output into `verify-<J>.log` (so `--error` stays
empty), writes the `commit:`, `job-id:`, `lean-toolchain:` and `checker:`
lines, runs the package's build and `#print axioms` commands, derives
`sorry-count:` and `axioms:` from Lean's own output in the log, and only
then prints `post-manifest-sha256` and `verify-log-sha256` (nothing may
write to the log after that). It builds with `LAKE_CACHE_DIR` an empty
directory of its own in the work directory and `LAKE_ARTIFACT_CACHE=false`
(log lines `lake-cache-dir: fresh (empty, job-local)` and
`lake-artifact-cache: false`, no path), refuses a committed `.lake/build`,
brackets the build with `lean-pkg-build: begin` / `lean-pkg-build: end`
lines and fails the job when that section shows a root-package module
`Reused`, `Replayed` or `Unpacked`. Before the audit it runs
`LEAN_PATH_CMD` (default `lake env printenv LEAN_PATH`) and fails when an
entry other than the package's own `.lake/build/lib/lean` holds one of its
root namespaces (`lean-path-shadow:` lines; on success one line with the
entry count and the namespaces, no path); the check runs outside `RUN`, so a
container must bind the work directory at the same path. The default
`AXIOMS_CMD` is `lake lean Verify/Axioms.lean`, never `lake env lean`. `LEAN_NUM_THREADS` defaults to 3:
Mathlib-heavy packages can exhaust the node's file table (`fs.file-max`) at
higher values, and `/proc/sys/fs/file-nr` goes into the log before and
after the build. Comments say where to stage the Lean toolchain and
`MATHLIB_CACHE_DIR` node-local and how to run the tools inside the job's
container (`RUN=...`). A work directory outside `/tmp/<user>-job<J>` and
`/scratch/<user>/` that appears in the log needs a `--redact` at receipt
time.

**The container image.** With `CONTAINER_IMAGE` set (an Apptainer or
Singularity `.sif` file, or an OCI image name), or `RUN` holding a word that
ends in `.sif`, the job records the image before anything runs in it:
`CONTAINER_ENGINE` (default: the first word of `RUN`; `apptainer`,
`singularity`, `podman` or `docker`, anything else fails the job) decides how.
For a SIF the job takes `sha256sum` of the file (a missing file fails the
job); for an OCI image, `podman image inspect --format '{{.Digest}}'` or the
`sha256:` part of docker's first `RepoDigests` entry (no digest fails the
job). It prints `container-image-sha256 <hex>` (or
`container-oci-digest sha256:<hex>`) on stdout and writes `container-engine:`, `container-image:`
(the path with `$HOME` shown as `~`) and the digest line into the log;
`receipt slurm` seals them into the receipt's `container` key (above). The SIF
is hashed once, before the build (a multi-gigabyte image takes seconds); it
is not re-hashed at the end.

**Exact-runtime preflight.** Before any tool runs, the wrapper exports
`LC_ALL=C LANG=C PYTHONUTF8=1` (and unsets `LANGUAGE`); an
`#SBATCH --export=ALL,LC_ALL=C,LANG=C,PYTHONUTF8=1` line does the same for
the job's own shell, which otherwise starts under the submitting shell's
locale (a C.UTF-8 the node lacks made bash warn on stderr, and the strict
receipt rightly refused 70 bytes of it). An `sbatch --export=...` on the
command line replaces that line, so keep the three variables in it. Then,
before the work, every executable the wrapper needs must resolve with
`type -P` (an executable, never a shell keyword or function): the host tools
(`git`, `tar`, `sha256sum`, `find`, `sort`, `xargs`, `awk`, `sed`, `grep`,
`cut`, `tr`, `cp`, `mkdir`, `rm`, `ls`, `cat`, plus `EXTRA_TOOLS`), and,
under `$RUN`, the first word of `VERIFY_CMD`, `AXIOMS_CMD` and
`LEAN_PATH_CMD` (with `lean` beside a `lake` one, plus `RUN_TOOLS`, e.g.
`RUN_TOOLS=python3`). A missing one fails the job at once, named on stderr
(`error: runtime preflight: executable(s) not found: ...`), with nothing
built or logged. The log gets
`runtime-preflight: ok (LC_ALL=C LANG=C PYTHONUTF8=1; tools: ...)` (the probed command names, never a path). Stage
the toolchain on `PATH` (the comment above) before the probe if you move it.

Three optional settings (environment variables when submitting, or edits at
the top of the wrapper):

- **`SRC_MODE=clone`** (default `archive`). `archive` extracts
  `git archive COMMIT`, so the job's tree has no `.git` and a verify script
  that binds its evidence to `git rev-parse HEAD` fails. `clone` makes the
  work directory a new repository (`git init`, no template hooks) holding
  only `COMMIT` and its history, fetched over the file transport from the
  submitting checkout (`GIT_ALLOW_PROTOCOL=file`: never the network; its own
  object store, so nothing is shared with the checkout and no untracked or
  ignored file comes along), and checks it out detached at `COMMIT` (a short
  `COMMIT` is resolved to the full SHA first; a package in a subdirectory of
  its repository is built from that subdirectory, as with `archive`). The
  job fails unless `git rev-parse HEAD` is `COMMIT` and
  `git status --porcelain --untracked-files=all --ignored` is empty. The log
  gets `src-mode: clone` and `src-head: <sha>` (`src-mode: archive`
  otherwise); `receipt slurm` and `--check` refuse a `src-head:` line that
  is not `--commit`.
- **`DEPS_TAR=PATH`**: a tarball (any compression `tar` reads) holding
  `.lake/packages`, the dependencies' checkouts and builds, restored before
  the fresh-build check so the job need not fetch and build Mathlib again.
  It is extracted into a staging directory and only its `.lake/packages`
  directory is moved into the tree; anything else in it (a `.lake/build`,
  sources) is ignored. The job fails when the tree already has
  `.lake/packages`, when the tarball has none (a symlink is not one), when
  a listing and the content hashes of the tree outside `.lake/packages`
  differ before and after the restore, or when a dependency's
  `build/lib/lean` holds one of the package's root namespaces
  (`deps-restore-shadow: <relative path>` lines; the `LEAN_PATH` check
  before the audit still runs). The log gets `deps-restore: tar <sha256>`
  (never the path; `deps-restore: none` without it) and
  `deps-restore-check: ok (...)`. The package itself is still compiled
  fresh: the empty Lake cache, the `.lake/build` refusal and the
  `Reused`/`Replayed`/`Unpacked` check are unchanged. The sha256 identifies
  the tarball; it is not what makes the build trustworthy.

  The job restores the tarball and builds the package; it does not build
  what only the audit imports. A tarball holding the dependency builds of
  the library target's import cone passes `lake build` and then fails at
  the audit when an audit file imports more, such as the `Mathlib`
  umbrella (Lean reports that the object file `Mathlib.olean` of module
  `Mathlib` does not exist). Check the tarball before submitting, on the
  login node:

  ```bash
  lean-pkg receipt slurm --preflight-deps --deps-tar deps.tar.gz --receipt-commit SHA \
    --entries 'Verify/**/*.lean' --entries 'Audit/**/*.lean'
  ```

  The rule is fail-closed. The entry files are the committed `.lean` files
  at `SHA` matching `--entries` (the default list covers `Verify/`,
  `Audit/`, `OwnedAudit/` and the `AxiomCheck`, `TypeCheck` and `Examples`
  files). Their `import` lines are followed through the package's own
  committed modules and then through the dependencies' sources inside the
  tarball, so `import Mathlib` requires `Mathlib.olean` and the `.olean` of
  every module `Mathlib.lean` imports, transitively. Every external module
  in that closure must have its `.olean` and `.ilean` as regular files in
  exactly one package of `lake-manifest.json` (a symlink does not count),
  and its source must be there too, or its imports could not be followed.
  A module no package provides is a problem unless its root is a toolchain
  one (`Init`, `Std`, `Lean`, `Lake`). Every git package of the manifest
  must be in the tarball, checked out at the manifest's `rev`
  (`.git/HEAD`): a stripped checkout or another rev is a problem. Nothing
  is built, extracted or written; the exit code is 0 or 1 and every
  problem is listed (`--json` lists the missing modules, the first 500).
  `--deps-dir DIR` checks a directory holding `.lake/packages` instead.
  When it names missing modules and another cache built from the same
  pins has them, see
  [Filling missing dependency artifacts from a pinned donor](#filling-missing-dependency-artifacts-from-a-pinned-donor).
- **`ARTIFACTS_DIR=DIR`**: the artifact seal, for a job whose build or
  audit leaves files that matter beyond the log (native executables,
  generated certificates). `DIR` is relative to the job's package tree
  (relative to the node-local work directory with `ARTIFACTS_BASE=work`);
  an absolute path, a `..` component or a symlinked path component fails the
  job. After the audit, every regular file under `DIR` is listed in
  `artifacts.sha256`, one line per file sorted by path in the C locale:
  `<relative path> <size> <sha256>`. The directory and the manifest are
  copied to `ARTIFACTS_OUT` (default `$OUT_DIR/artifacts-<J>`, which must
  not exist yet: a job never overwrites artifacts), and the copy is rehashed
  against the manifest before the job may finish. A symlink or special file
  under `DIR`, a file name holding a newline, or a file already named
  `artifacts.sha256` at its top fails the job. The manifest's SHA-256 goes
  to stdout as `artifacts-manifest-sha256 <hex>`, before
  `post-manifest-sha256`, so the stdout seal (and through it sacct) binds
  it; the log gets `artifacts-manifest: N file(s) from src/DIR, sha256 <hex>`
  (never the work directory's path). Without `ARTIFACTS_DIR` nothing of
  this runs and no such line is printed.

### Filling missing dependency artifacts from a pinned donor

When `--preflight-deps` names missing modules, the remedy it prints is
the default: build them into the dependency and stage again. When another
local cache built from exactly the same pins already holds those modules,
copying them in is also sound, if it is done as below. A field report:
the preflight stopped a 126-module gate because 45 Mathlib modules of the
audit's closure had neither `.olean` nor `.ilean` in the staged cache.
The gap was filled from such a donor cache, with no rebuild and no
download: a new archive kept all 60,928 members of the base cache
unchanged and added 585 donor files for the 45 modules. The official
preflight then passed (3,271 external modules, 0 missing). No new receipt
format is involved. The job still restores one tarball (`DEPS_TAR`) and
logs its SHA-256.

The steps run in this order. Steps 1 to 4 are one read-only command,
`receipt slurm --preflight-deps --fill-plan DONOR`. Only step 5 writes
an archive, and it writes a new one: lean-pkg never writes the archive,
and never touches the base cache, the donor or the package's
`.lake/build`.

```bash
lean-pkg receipt slurm --preflight-deps --deps-tar base.tar.gz --receipt-commit SHA \
  --fill-plan "$DONOR" --plan-out add.list --json > plan.json
```

`DONOR` is another directory holding `.lake/packages` (a checkout's, or
an extracted cache) and its project's `lean-toolchain`. The command exits
0 when the plan is sound and 1 when it refuses; every refusal has a code
in `refusals[]` (the text output prints it in brackets). With
`--plan-out FILE`, and only when the plan is sound, it writes `FILE`, the
additions, one path per line relative to the directory holding `.lake`,
and `FILE.provenance.json` beside it. An existing file is never
overwritten, and neither file may be inside the donor, the base directory
or the package's `.lake`. `--deps-dir DIR` takes a base directory instead
of a tarball; `--base-list FILE` adds a saved `tar -tf` listing to the
names no addition may replace. `--entries` and `--commit` mean what they
mean for `--preflight-deps`.

1. **The plan: which modules.** The command runs the same preflight as
   `--preflight-deps` on the base and keeps every missing module.
   `missing[]` in the JSON is still capped at 500 for display, but
   `plan[]` lists every module, with its package, which of `.olean` and
   `.ilean` the base lacks, and the file that needs it. The other
   problems the preflight reports (a package at another rev, a stripped
   checkout, a module no package provides, a module whose source is not
   staged) are not gaps a donor can fill. They are listed in
   `not_fillable[]` and refuse the plan (`base-problem`). Fix the cache
   for those.

2. **The donor: exact pins, checked** (`donor_checks[]`). The donor
   qualifies only when every one of these holds:
   - its `lean-toolchain` is byte for byte `git show SHA:lean-toolchain`
     (`donor-toolchain`);
   - every git package of `lake-manifest.json` at `SHA` is checked out in
     the donor at the manifest's `rev`, not only the packages in the plan,
     because a Mathlib `.olean` was built against the Batteries, Aesop
     and other objects of its own build. This is the preflight's own pin
     check, run on the donor; the donor may lack other modules
     (`donor-manifest`);
   - the donor's checkouts carry no source edits: for each manifest
     package, `git status --porcelain --untracked-files=no` prints nothing
     (`donor-source-edits`). It runs with `GIT_OPTIONAL_LOCKS=0`, so git
     does not refresh the donor's index, and with the checkout's own
     `core.fsmonitor` and untracked cache off. Git status skips an index
     entry marked assume-unchanged or skip-worktree, so such an entry
     refuses, and so does an untracked or ignored `*.lean`, `lakefile.*`,
     `lean-toolchain` or `lake-manifest.json` outside `.lake/` (the one
     generated area, where the donor's own build lives). A package with no `.git`
     directory, or one git cannot read (a stripped checkout holding only
     `.git/HEAD`), refuses: an edit cannot be ruled out;
   - the objects come from the same Lean build (`olean-header`). In a
     Lean 4.35 `.olean`, the first 80 bytes hold the `olean` marker, the
     format version, the Lean version string and the Lean commit hash.
     The base's `.olean` files must share one such header, and every
     candidate `.olean` must have it (for the older format version 1,
     the first 46 bytes: the marker, the version and the commit). Lean refuses an object from another
     build when it imports it, but that happens inside the job, after the
     walltime has been spent.

3. **The artifact families: every file the donor has for the module.**
   Lake writes more than the two files the preflight checks, and the set
   changes between Lean versions, so the plan takes every regular file
   the donor's build holds under the module's path, rather than a fixed
   list: `<path>.<extension>` for any extension, in `lib/lean/`, `lib/`
   or `ir/` of the package's `.lake/build` (or `build/`). For the Lean
   4.35 Mathlib module `Mathlib.Logic.Basic` that is 13 files: under
   `lib/lean/Mathlib/Logic/`, `Basic.olean`, `Basic.olean.private`,
   `Basic.olean.server`, `Basic.ilean` and `Basic.ir`, each with a
   `.hash` file, and `Basic.trace`; under `ir/Mathlib/Logic/`, `Basic.c`
   and `Basic.c.hash` (the field report's 585 files are 45 modules times
   13). The private and server objects are read by the module system.
   Without its trace and hash files a module looks stale to Lake, which
   rebuilds it inside the job (the source is staged, so it can) and
   spends walltime the job was not sized for. Each file is listed with
   its size and SHA-256. A module whose `.olean` or `.ilean` the donor
   lacks too is not filled by anything else (`donor-lacks-module`): build
   it.

4. **Additions only.** No addition may be a member of the base, or sit
   under a base member that is not a directory (`base-overlap`). For a
   module the base holds in part, the plan therefore refuses rather than
   mix the base's files with the donor's. No addition may be under the
   package's own `.lake/build` or hold one of its root namespaces
   (`package-build`): the job refuses a dependency build holding one, as
   `deps-restore-shadow`.

The provenance stub (`lean-pkg-fill-provenance/1`) records the commit,
the toolchain, the manifest revs, the base's name and SHA-256 (of a
tarball), the donor's name, package heads and `.olean` header, the donor
checks, the plan, every addition's path, size and SHA-256, and
`created_utc`. Its `filled_archive` is empty until step 6. It is labelled
collector provenance: it is never a job seal.

For `verify-fill.py` below, write the additions' hashes in `sha256sum`
form from the stub:

```bash
python3 - add.list.provenance.json > additions.sha256 <<'PY'
import json, sys
for a in json.load(open(sys.argv[1]))["additions"]:
    print(f"{a['sha256']}  {a['path']}")
PY
```

5. **A new archive.** Never modify, re-extract or re-pack the base. Copy
   its members as they are and append the additions:

   ```bash
   gzip -dc base.tar.gz > filled.tar                     # the base's members, byte for byte
   tar -rf filled.tar -C "$DONOR" --no-recursion -T add.list
   gzip -n -9 filled.tar                                 # filled.tar.gz
   python3 -I verify-fill.py base.tar.gz filled.tar.gz additions.sha256
   ```

   `verify-fill.py` reads both archives in one streaming pass each, and
   refuses when a name appears twice, a base member is lost or changed in
   type or bytes, an addition is missing or differs from
   `additions.sha256`, or a member is neither:

   ```python
   """verify-fill.py BASE FILLED ADDITIONS: FILLED holds every member of BASE with the same bytes and
   type, plus exactly the files ADDITIONS lists (sha256sum output) with those hashes; no name twice."""
   import hashlib
   import sys
   import tarfile


   def members(path: str) -> dict:
       out = {}
       with tarfile.open(path) as t:  # gzip, bzip2, xz or plain
           for m in t:
               name = m.name.removeprefix("./").rstrip("/")
               if name in out:
                   raise ValueError(f"{path}: {name} appears twice")
               if m.isfile():
                   h, f = hashlib.sha256(), t.extractfile(m)
                   for chunk in iter(lambda: f.read(1 << 20), b""):
                       h.update(chunk)
                   out[name] = ("file", h.hexdigest())
               else:
                   out[name] = (m.type, m.linkname)
       return out


   def main(base_path: str, filled_path: str, additions_path: str) -> int:
       add = {}
       for line in open(additions_path, encoding="utf-8"):
           digest, name = line.rstrip("\n").split("  ", 1)
           add[name.removeprefix("./")] = ("file", digest)
       try:
           base, filled = members(base_path), members(filled_path)
       except (OSError, ValueError, tarfile.TarError) as e:
           print(f"refused: {e}")
           return 1
       problems = {"overwrite": sorted(set(add) & set(base)),
                   "base changed or lost": sorted(n for n in base if filled.get(n) != base[n]),
                   "addition missing or changed": sorted(n for n in add if filled.get(n) != add[n]),
                   "unlisted": sorted(set(filled) - set(base) - set(add))}
       for kind, names in problems.items():
           if names:
               print(f"refused: {len(names)} {kind}: {', '.join(names[:5])}")
       if any(problems.values()):
           return 1
       print(f"ok: {len(base)} base member(s) unchanged, {len(add)} addition(s) as listed")
       return 0


   if __name__ == "__main__":
       if len(sys.argv) != 4:
           sys.exit(__doc__)
       sys.exit(main(*sys.argv[1:]))
   ```

   For a `--deps-dir` cache, the same rule applies to a directory: make a
   new copy of the base directory, then copy the additions in with
   `cp --no-clobber`; the plan's additions-only check (step 4) ran on
   that base directory.

6. **Provenance.** Keep a provenance file beside the filled archive, not
   inside it (the job moves only `.lake/packages` into the tree). It
   records the commit, the toolchain, the manifest revs, the SHA-256 of
   the base and of the filled archive, the plan, the donor checks of
   step 2 and their results, and the additions' hashes. The stub
   `add.list.provenance.json` holds all of it except the filled
   archive's SHA-256: put that in its `filled_archive`. Commit it with the
   receipt, or keep it with the cache. These hashes are the collector's:
   they say which bytes were added and where they came from. They are
   provenance, not job seals, and never go into a receipt, an
   `artifacts.sha256` or a job's stdout as if a job had sealed them.

7. **Rerun the official preflight** on the filled archive, and submit only
   when it exits 0:

   ```bash
   lean-pkg receipt slurm --preflight-deps --deps-tar filled.tar.gz --receipt-commit SHA
   ```

   Then submit with `DEPS_TAR=filled.tar.gz`. The log's
   `deps-restore: tar <sha256>` names the filled archive, and the
   provenance file maps that SHA-256 to the base and the additions.

What a fill does not change: a gate takes dependency objects as given,
whether they came from the base cache or the donor. The package itself is
still compiled fresh, and the comparator's kernel replays
([Runtime](comparator.md#runtime)) are what recheck the environment. A
fill is sound only when the pins match. It is not a way to use objects
built from another Mathlib commit or another Lean, even for a module
whose source did not change between the two.

### Fresh builds and LEAN_PATH

Two Lake behaviours can make a verify log say less than it seems to (checked
against the Lake and Lean sources of v4.35.0-rc2):

- **The local artifact cache.** A package reads Lake's artifact cache unless
  it is switched off: its own `enableArtifactCache`, else the workspace's
  (`LAKE_ARTIFACT_CACHE`, then the root package's setting), else on; a
  package lakefile's `enableArtifactCache = true` wins over
  `LAKE_ARTIFACT_CACHE=false`. The cache lives in `LAKE_CACHE_DIR`, else
  under the toolchain, else `$XDG_CACHE_HOME/lake` or `~/.cache/lake`;
  `LAKE_CACHE_DIR=""` does not disable it (`.lake/cache` is used), and
  `--no-cache` / `LAKE_NO_CACHE` govern downloads only. A module restored
  from it is reported `Reused` and its ``declaration uses `sorry` `` warning
  is not printed: a cached module with a sorry builds with exit 0 and no
  warning, so a sorry count scraped from the log reads 0. Lake prints a
  `Reused` (or `Replayed`, `Unpacked`) job only when it has output or with
  `-v`, so the defence is a fresh tree and an empty cache directory of the
  job's own with `LAKE_ARTIFACT_CACHE=false`, which the `--template` and
  `receipt systemd --run` set. `receipt slurm` and `receipt systemd`
  (and `--check`) refuse a log showing a root-package module (its source
  tracked at the commit, or its first name component a `lean_lib` name,
  root or glob of the lakefile) `Reused`, `Replayed` or `Unpacked`, inside
  the `lean-pkg-build:` markers when the log has them (the audit's
  `lake lean` replays the modules it imports), and one whose
  `lake-artifact-cache:` line says anything but `false`. A cache line for a
  module that an EARLIER line of the judged section shows `Built` is not a
  restore: when a later step runs `lake lean FILE`, Lake re-prints the
  stored warnings of the just-built modules it imports as `Replayed`, so a
  verify script without the markers that builds and then audits passes. Only
  an earlier `Built` excuses it: a module only ever `Reused`, `Replayed` or
  `Unpacked`, or shown so before its `Built`, is still refused, and so is
  the template's own shell check. Emit the markers around the build anyway:
  then only the build is judged.
- **LEAN_PATH order.** Lake lists the root package's lib directory last on
  `LEAN_PATH`, and Lean loads a module whose first component is `R` from the
  first entry holding `R/` or `R.olean`. Under `lake env lean FILE` a
  dependency's build directory holding the package's namespace is loaded
  instead of the package's own build (a planted copy of a module answered
  `#print axioms` with its own axioms). `lake build` and `lake lean FILE`
  pass explicit module paths and are not affected; run the audit with
  `lake lean`. The template, `lean-pkg receipt comparator` (after its build stage)
  and both comparator scripts refuse when an entry other than the package's
  own `.lake/build/lib/lean` holds a root namespace, naming the path.

**Check the files first (`--check`).** A long job whose files miss a line
cannot be receipted and must be run again. `--check` runs every check
above that the job's own files decide, on the files of any finished job
(a short trial run is enough), and names every problem at once:

```bash
lean-pkg receipt slurm --check --receipt-commit "$(git rev-parse HEAD)" \
  --log verify-123.log --stdout verify-123.out --stderr verify-123.err
```

It checks the stdout seal (each key exactly once, 64 hex, `verify-log-sha256`
equal to the log's SHA-256, pre = post), the empty stderr, the log's key
lines and fields (`checker:` or `--checker`, `sorry-count:` or a completion
line, `axioms:` or `#print axioms` output, the declared-versus-printed
rules), and the public-safety scan of the redacted log. With `--commit` it
also compares the manifest hash, `lean-toolchain:`, `mathlib-rev:` and
`commit:` with the commit; without it those lines say `not checked`. sacct
is not run, so the job state is `not checked` unless `--sacct-file F` and
`--job J` are given. It writes nothing; exit 0 when the files are
acceptable, 1 otherwise; `--json` prints
`{ok, check, written: [], raw_log_sha256, checks[], problems[]}`.

**The artifact seal (`--artifacts DIR`).** For a job run with
`ARTIFACTS_DIR` (above), `--artifacts DIR` names the collected copy of its
`ARTIFACTS_OUT` (with `--check` too; it needs `--stdout`).
`--artifacts-manifest NAME` names the manifest inside `DIR` when it is not
`artifacts.sha256`. The manifest's SHA-256 must equal the job stdout's one
`artifacts-manifest-sha256` line, and every file under `DIR` is rehashed
in 1 MiB chunks, never following a symlink. A missing file (listed, not
present), an extra file (present, not listed), a changed file (size or
SHA-256), a symlink, a special file, a path-traversal entry (absolute, `..`,
`.` or empty components), a duplicate entry, unsorted lines or a manifest
without a final newline each refuse, every one named (the first five paths
per kind). The receipt gains the additive key `artifacts_manifest_sha256`
(`gate` ignores it, as it ignores `job_stdout_sha256`), the manifest is
written beside the receipt as `<c12>-slurm-<J>-artifacts.sha256` and listed
in `--json` `sealed[]` with role `artifacts.sha256`, the README entry gets a
`- Artifacts:` line with the file count and bytes, and `--json` gains
`artifacts` {ok, dir, files, bytes, manifest, manifest_sha256}. Without
`--artifacts`, nothing changes: the same checks, keys and files as before.

### Recollecting a finished job

A collection that stopped part-way (a dropped connection while copying a
job's artifacts back) leaves files whose only hashes are the collector's
own. Those hashes prove nothing about the job. Recollect from what the job
sealed:

1. Copy the job's `.log`, `.out`, `.err` and its `ARTIFACTS_OUT` directory
   again into a new attempt directory (`attempt-2/`, never over an earlier
   attempt), and keep the copy's exit status. Numbered no-overwrite attempts
   and that exit status belong to the project's harness, not to lean-pkg:
   lean-pkg only judges the files it is given.
2. Preflight the recollected files, which writes nothing:

   ```bash
   lean-pkg receipt slurm --check --receipt-commit "$(git rev-parse HEAD)" --log attempt-2/verify-123.log \
     --stdout attempt-2/verify-123.out --stderr attempt-2/verify-123.err --artifacts attempt-2/artifacts-123
   ```

3. Then write the receipt from the same files:

   ```bash
   lean-pkg receipt slurm --job 123 --receipt-commit "$(git rev-parse HEAD)" --log attempt-2/verify-123.log \
     --stdout attempt-2/verify-123.out --stderr attempt-2/verify-123.err --artifacts attempt-2/artifacts-123
   ```

Files an interrupted attempt already copied may be reused (moved or
hard-linked into the new attempt instead of copied again): `--artifacts`
rehashes every file against the job's own manifest, whose hash the job's
stdout carries, so a reused file is adopted only when it matches what the
job sealed. Never trust another attempt's hashes in its place. A job run
without the artifact seal (no `ARTIFACTS_DIR`, so no
`artifacts-manifest-sha256` line) can only cite its artifacts as
provenance: the receipt binds the log, not the files beside it.

**The collection barrier.** Compose the steps in this order, and stop at
the first one that fails; a partial, stale or corrupt collection is
refused, never repaired in place:

1. **Collect** into a fresh attempt directory (step 1 above), only after
   `sacct` reports the job terminal (`COMPLETED`, `0:0`): files copied from
   a running job are partial by construction.
2. **Write a terminal marker atomically** when the copy finished with exit
   status 0: write `attempt-2/COLLECTED.tmp`, then `mv` it to
   `attempt-2/COLLECTED` (a rename is atomic on one filesystem). An attempt
   directory without the marker is partial: never read from it, never
   reuse its hashes. The marker belongs to the harness; lean-pkg does not
   write or read it.
3. **Check the expected roles, each exactly once**: one `verify-<J>.log`,
   one `verify-<J>.out`, one `verify-<J>.err` and, for a sealed job, one
   `artifacts-<J>/` with its `artifacts.sha256`. A missing role or a
   duplicate (two logs, an `.out` of another job) refuses; never pick one
   of several candidates.
4. **Read back full hashes and byte counts, the source and the job.** These
   come from the job, never from the collector: the log's SHA-256 against
   the stdout's `verify-log-sha256` line, every artifact's size and SHA-256
   against the manifest whose hash the stdout carries (`--artifacts DIR`),
   the log's `commit:` and `job-id:` lines against `--commit` and `--job`,
   and `sacct` against the job (with `--sacct-file` on a host without
   Slurm). `receipt slurm --check ... --artifacts DIR` runs all of them and
   writes nothing; a stale attempt (another job's or another commit's
   files) fails here.
5. **Validate and write**: `receipt slurm --job J ... --artifacts DIR`
   (add `--compress-log` for a large log: the receipt still binds the
   uncompressed log's SHA-256), then 
   `lean-pkg gate NAME --check --receipt PATH` before `gate`.

Steps 1 to 3 are the harness's; steps 4 and 5 are lean-pkg's checks, which
judge only the files they are given.

### Large artifacts: size first, then package inside the job

The artifact seal reads every byte under `ARTIFACTS_DIR` several times, and
so does the collector. A field report: a 110-module gate finished compiling
but timed out in its final reconciliation step: 22.7 GB of raw artifacts
(the largest file 5.7 GB), hashed twice (about 45 GB of reads) with 68 s
of walltime left. The job had not been sized. Size the artifact set before
the run; when it holds many files or compresses well, package it inside
the job, and the existing seal then covers an archive and its inner
manifest, with no new receipt format.

**Size it.** On a previous run's output, or a pilot's:

```bash
D=path/to/artifacts                                     # what ARTIFACTS_DIR would name
du -sb "$D" | cut -f1                                   # S: total bytes
find "$D" -type f | wc -l                               # N: file count
find "$D" -type f -printf '%s %p\n' | sort -n | tail -1  # L: the largest file, bytes first
find "$D" ! -type f ! -type d                           # must print nothing (the seal refuses these)
time sha256sum "$(find "$D" -type f -printf '%s %p\n' | sort -n | tail -1 | cut -d' ' -f2-)"
```

The last line measures `H`, the hash throughput of that filesystem on that
node (bytes of the largest file over the elapsed time); run it on the
compute node's filesystem, not the login node's, and on a file not read in
the last minutes (a cached file reads faster than the job will).

**What the seal costs.** With `S` bytes under `ARTIFACTS_DIR`, the
template's seal reads `S` to write `artifacts.sha256`, copies it to
`ARTIFACTS_OUT` (read `S`, write `S`) and rehashes the copy (read `S`):
`3S` read and `S` written, inside the job's walltime, before the stdout
seal is printed. The collector then transfers `S`, and
`receipt slurm --artifacts` rehashes `S` once per run. Roughly, with `H` the hash
throughput and `W` the write throughput:

```text
job seal      T_seal    ~ 3S/H + S/W                  (inside the walltime)
collector     T_collect ~ S/transfer rate + k*S/H     (k = receipt slurm runs with --artifacts)
```

Hashing is one stream per file, so a single large file takes at least
`L/H` and cannot be spread over cores. Per file, the template's manifest
step starts a few processes, which adds up at hundreds of thousands of
small files. `receipt slurm` (writing) runs every check, the artifact
rehash included, before it writes anything, so for a large set run it
once instead of `--check` and then the write (`k = 1`); a refusal still
writes nothing.

Measured once on an 8-core desktop with a local NVMe SSD, 4 GiB of
incompressible data (one 3 GiB file and 256 files of 4 MiB):

| step | time | throughput |
| --- | --- | --- |
| `receipt slurm --artifacts`' rehash (Python, 1 MiB chunks), cold cache | 3.4 s | 1.3 GB/s |
| the same, warm cache | 2.8 s | 1.5 GB/s |
| `sha256sum` (the template's manifest), cold / warm | 3.1 s / 2.5 s | 1.4 / 1.7 GB/s |
| `cp -R` and `sync` (the template's copy), cold | 2.9 s | 1.5 GB/s |
| `tar` piped to `zstd -1 -T0` | 4.5 s | 1.0 GB/s |
| `tar` piped to `gzip -1` (one core) | 95 s | 45 MB/s |

The rehash of a 3 GiB file peaks at about 30 MB of process memory: memory
does not grow with file size, time grows linearly. A shared cluster filesystem is
usually much slower than a local SSD; use the `H` you measured. For the
field report's set at `H` = 1 GB/s, the seal alone is about 90 s
(68 GB read, 22.7 GB written); at 200 MB/s it is about 8 minutes.

**What packaging buys.** With `A` the archive's size: in the job, the
packing step reads `S` twice (the inner manifest, then `tar`; the second
read comes from the page cache when the node's memory holds `S`) and
writes `A`, and the seal then costs `3A/H + A/W`. The collector transfers
`A`, rehashes `A`, and unpacks in one streaming pass that writes and
hashes `S` (below). Packaging pays when the data compresses (`A` well
below `S`) or holds many files. For a few large files that do not
compress it adds a read of `S` inside the job: there, narrow
`ARTIFACTS_DIR` or request more walltime instead.

**Leave margin.** Request walltime for the compile, the audit and twice
the estimated `T_seal`, plus a fixed reserve (15 minutes is a reasonable
floor). A job that times out during the seal prints no stdout seal lines,
so it yields no receipt at all. A reconciliation step the harness runs in
a job of its own needs its own `T_collect` margin.

**Narrow, compress, package, split.** In this order:

- *Narrow* `ARTIFACTS_DIR` to the files the receipt has to bind (the
  executable, the certificate), never a whole build tree.
- *Package* many files into one archive (below): the seal and the
  collector then handle two files, the archive and its inner manifest,
  and the per-file cost is paid once, in the job.
- *Compress* when the data compresses (logs, text certificates).
  `zstd -T0` runs on every core; `gzip` runs on one and is about twenty times
  slower on data that does not compress. Already compressed or random
  data does not shrink: use `zstd -1` there, only to package.
- *Split* an archive larger than what the collector can copy in one go
  (a dropped connection restarts the file):
  `... | zstd -q -T0 | split -d -b 2G - "$OUT/raw.tar.zst.part-"`. Every
  part is an ordinary sealed file; the collector joins them in name order
  (`cat raw.tar.zst.part-* | zstd -dc | ...`).

**Package inside the job.** The job, not the collector, writes the inner
manifest: it is the only party that saw the raw files. A collector that
hashes what it received binds only its own copy, and those hashes must
never be promoted to job-side seals. Commit a script like this one with
the package (the job runs the committed tree, so the commit binds it) and
make it the last step of `AXIOMS_CMD` (or `VERIFY_CMD`, if the build is
what writes the raw data):

```bash
#!/usr/bin/env bash
# pack-artifacts.sh RAW OUT: run BY THE JOB, after RAW is complete. OUT becomes the job's ARTIFACTS_DIR and
# must not exist yet; RAW and OUT must not overlap (OUT inside RAW would pack its own output, RAW inside OUT
# would make the seal read the raw data again).
set -euo pipefail
raw=$1 out=$2
r=$(realpath -m -- "$raw") o=$(realpath -m -- "$out")
r=${r%/}/ o=${o%/}/
case $o in "$r"*) echo "pack: OUT $out is RAW $raw or inside it; put OUT next to RAW" >&2; exit 1;; esac
case $r in "$o"*) echo "pack: RAW $raw is inside OUT $out; put OUT next to RAW" >&2; exit 1;; esac
if [ -n "$(find "$raw" ! -type f ! -type d -print -quit)" ]; then
  echo "pack: $raw holds a symlink or special file" >&2; exit 1
fi
if [ -n "$(find "$raw" -name $'*[\n\r\\\\]*' -print -quit)" ]; then
  echo "pack: $raw holds a file name with a newline or backslash" >&2; exit 1
fi
# hardlinks: two paths in RAW for one file would become a tar link member, which unpack-verify.py refuses
links=$(find "$raw" -type f -links +1 -printf '%D:%i %P\n' | LC_ALL=C sort | awk '{k = $1; sub(/^[^ ]+ /, "")
  n[k]++; s[k] = s[k] (n[k] > 1 ? ", " : "") $0} END {for (k in n) if (n[k] > 1) print s[k]}' | LC_ALL=C sort)
if [ -n "$links" ]; then
  { echo "pack: $raw holds hardlinked files (tar would store links, which the collector refuses):"
    sed -n 1,5p <<<"$links"
    echo "pack: copy RAW without links first (cp -r --no-preserve=links RAW RAW.copy) and pack the copy"; } >&2
  exit 1
fi
mkdir "$out"
# 1. the inner manifest: `<path> <size> <sha256>` per logical file, sorted by path (C locale)
(cd "$raw" && find . -type f -print0 | LC_ALL=C sort -z | while IFS= read -r -d '' f; do
   printf '%s %s %s\n' "${f#./}" "$(stat -c %s "$f")" "$(sha256sum <"$f" | cut -d' ' -f1)"
 done) >"$out/logical.sha256"
# 2. a deterministic archive: sorted names, fixed mtime, owner and mode bits, POSIX format, no atime/ctime
tar -C "$raw" --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --mode=go-w --format=posix \
  --pax-option=exthdr.name=%d/PaxHeaders/%f,delete=atime,delete=ctime -cf - . \
  | zstd -q -3 -T0 -o "$out/raw.tar.zst"
echo "inner-manifest: $(wc -l <"$out/logical.sha256") file(s), $(du -sb "$raw" | cut -f1) bytes," \
  "sha256 $(sha256sum "$out/logical.sha256" | cut -d' ' -f1)"
```

The script refuses, before it creates `OUT`: an `OUT` that is `RAW` or
lies inside it (the manifest and the archive would be written into the
tree being inventoried and archived), a `RAW` inside `OUT`, a symlink or
special file, a file name the manifest cannot hold, and two paths in `RAW`
that are hardlinks of one file. Paths are compared after `realpath -m`,
so a symlinked or `..` spelling of the same directory is caught. A
hardlink is refused rather than stored with `tar --hard-dereference`:
that would silently store the data once per path, so the archive outgrows
the size you measured (`du` counts a linked file once), and a tar link
member is what the collector refuses. Copy `RAW` without links
(`cp -r --no-preserve=links`) and pack the copy, or narrow `RAW`. A file
whose other link lies outside `RAW` is packed as an ordinary file.

Submit with, for example,
`AXIOMS_CMD="lake lean Verify/Axioms.lean && bash scripts/pack-artifacts.sh raw sealed"`,
`ARTIFACTS_DIR=sealed` and `RUN_TOOLS=zstd` (the job checks that `zstd`
exists before it builds; with `RUN` set, inside the container). For
`gzip`, replace the `zstd` line with `gzip -n -6 >"$out/raw.tar.gz"`
(`-n`: no name or time in the header). The script's last line goes to the
verify log, which the stdout seal binds. The chain of seals is then:

- the job stdout's `artifacts-manifest-sha256` (bound by the stdout seal
  and `sacct`) is the SHA-256 of the outer `artifacts.sha256`;
- the outer manifest lists `logical.sha256` and `raw.tar.zst` with their
  sizes and SHA-256 (the template rehashes its own copy before the job may
  finish);
- `logical.sha256` lists every raw file with its size and SHA-256, as the
  job read it.

No extra stdout line and no new receipt key are needed: the inner manifest
is bound because it is an ordinary file of the sealed set. Determinism
(the same raw tree gives the same archive bytes with the same tar and
compressor versions, level and `-T` setting) makes reruns comparable; the
proof is the seal chain, not the determinism.

**Collect: the outer seal first, then unpack and check.**

1. Collect into a fresh attempt directory and keep to the
   [collection barrier](#recollecting-a-finished-job).
2. Check the outer seal and write the receipt in one run (it writes
   nothing when a check fails):

   ```bash
   lean-pkg receipt slurm --job 123 --receipt-commit "$(git rev-parse HEAD)" --log attempt-2/verify-123.log \
     --stdout attempt-2/verify-123.out --stderr attempt-2/verify-123.err --artifacts attempt-2/artifacts-123
   ```

3. Only then unpack, into a new directory, with the inner manifest from
   the directory that was just checked (never a copy from elsewhere):

   ```bash
   set -o pipefail
   zstd -dc attempt-2/artifacts-123/raw.tar.zst \
     | python3 -I unpack-verify.py attempt-2/artifacts-123/logical.sha256 attempt-2/raw-123
   ```

   `unpack-verify.py` is the collector's (keep it outside the attempt
   directory). It never runs a tar extraction: it reads the stream member
   by member, refuses an absolute path, a `..` component, a symlink, a
   hardlink, a device or FIFO and a duplicate name, writes each regular
   file with `O_EXCL` while hashing it, and exits 0 only when the unpacked
   files are exactly the inner manifest's, size and SHA-256:

   ```python
   #!/usr/bin/env python3
   """zstd -dc raw.tar.zst | python3 -I unpack-verify.py logical.sha256 DEST

   Unpack a job's archive into DEST (which must not exist) and check every file against the job's inner
   manifest. Only plain relative paths, regular files and directories are accepted: an absolute path, a `..`
   component, a symlink, a hardlink, a device, a FIFO or a duplicate name refuses. Exit 0 only when the
   unpacked files are exactly the manifest's."""
   import hashlib
   import os
   import re
   import sys
   import tarfile

   LINE = re.compile(rb"(.+) (0|[1-9][0-9]*) ([0-9a-f]{64})")


   def bad(name: str) -> bool:
       parts = name.split("/")
       return (not name or name.startswith("/") or "\\" in name or "\0" in name
               or any(p in ("", ".", "..") for p in parts))


   def read_manifest(path: str) -> dict[str, tuple[int, str]]:
       data = open(path, "rb").read()
       if data and not data.endswith(b"\n"):
           raise ValueError("the manifest has no final newline")
       want: dict[str, tuple[int, str]] = {}
       prev = None
       for raw in data.splitlines():
           m = LINE.fullmatch(raw)
           if not m or bad(m.group(1).decode()) or (prev is not None and m.group(1) <= prev):
               raise ValueError(f"manifest line {raw[:80]!r}: malformed, unsorted, duplicate or unsafe")
           prev = m.group(1)
           want[m.group(1).decode()] = (int(m.group(2)), m.group(3).decode())
       return want


   def unpack(stream, dest: str) -> dict[str, tuple[int, str]]:
       os.mkdir(dest)                                    # an existing DEST refuses
       got: dict[str, tuple[int, str]] = {}
       with tarfile.open(fileobj=stream, mode="r|") as tf:
           for member in tf:
               name = member.name[2:] if member.name.startswith("./") else member.name
               if member.isdir() and name in ("", "."):
                   continue
               if bad(name):
                   raise ValueError(f"unsafe member name {member.name!r}")
               path = os.path.join(dest, name)
               if member.isdir():
                   os.makedirs(path, exist_ok=True)
                   continue
               if not member.isfile():                   # symlink, hardlink, device, FIFO, ...
                   raise ValueError(f"{name}: not a regular file or directory (tar type {member.type!r})")
               os.makedirs(os.path.dirname(path), exist_ok=True)
               fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
               h, n, src = hashlib.sha256(), 0, tf.extractfile(member)
               with os.fdopen(fd, "wb") as f:
                   while chunk := src.read(1 << 20):
                       h.update(chunk)
                       n += len(chunk)
                       f.write(chunk)
               got[name] = (n, h.hexdigest())
       return got


   def main(manifest: str, dest: str) -> int:
       try:
           want = read_manifest(manifest)
           got = unpack(sys.stdin.buffer, dest)
       except (OSError, ValueError, tarfile.TarError) as e:
           print(f"refused: {e}")
           return 1
       problems = {"missing": sorted(set(want) - set(got)), "extra": sorted(set(got) - set(want)),
                   "changed": sorted(k for k in set(want) & set(got) if want[k] != got[k])}
       for kind, names in problems.items():
           if names:
               print(f"refused: {len(names)} {kind} file(s): {', '.join(names[:5])}")
       if any(problems.values()):
           return 1
       print(f"ok: {len(got)} file(s), {sum(n for n, _ in got.values())} bytes, as the job's manifest says")
       return 0


   if __name__ == "__main__":
       if len(sys.argv) != 3:
           sys.exit(__doc__)
       sys.exit(main(sys.argv[1], sys.argv[2]))
   ```

4. A refusal leaves a partial directory: delete it, never use or repair
   it, and unpack again from the sealed archive.

The hashes `unpack-verify.py` computes are the collector's: they are
compared with the job's inner manifest and then thrown away. Never write
them into an `artifacts.sha256`, a `logical.sha256` or a receipt as if the
job had sealed them. Artifacts of an older job that ran without
`ARTIFACTS_DIR` stay provenance only: no later hashing turns them into
sealed evidence (see [Recollecting a finished job](#recollecting-a-finished-job)).

**Two rehashes of one file that disagree** point at the host before the
file. On a host with faulty memory, a page of the file in the page cache
can hold a flipped bit: a cold read (from the disk) and a warm read (from
memory) then give different SHA-256 for a file nobody wrote to. Do not
rehash until the numbers agree; check the host (its kernel log for
segfaults and machine-check errors) and repeat on another one.

## A lower-tier receipt from a systemd unit

`lean-pkg receipt systemd` (alias `receipt local`) writes the same receipt
from a verify script run locally in a capped systemd `--user` service unit,
for the light checks that do not go to a cluster. Everything after the
unit's terminal state is the Slurm pipeline above: the seal, the fields,
redaction, the public-safety scan, what is written and the README entry.
It reads and writes no registry.

```bash
lean-pkg receipt systemd --unit audit-gate --commit "$(git rev-parse HEAD)" \
  --log /tmp/gate/verify.log --stdout /tmp/gate/unit.out --stderr /tmp/gate/unit.err \
  --checker "gate.sh (lake build; #print axioms)" --run -- bash gate.sh /tmp/gate/verify.log
```

**Running the unit (`--run`).** lean-pkg starts the command after `--`
itself, as the transient unit `audit-gate.service`:

```bash
systemd-run --user --unit=audit-gate.service -p RemainAfterExit=yes \
  -p WorkingDirectory=<repo> -p OOMPolicy=stop -p MemoryMax=8G -p MemorySwapMax=0 \
  -p CPUQuota=400% -p RuntimeMaxSec=4h \
  -p StandardOutput=truncate:<stdout> -p StandardError=truncate:<stderr> --setenv=PATH=... -- CMD ...
```

The caps are the defaults; `--memory-max`, `--memory-swap-max`,
`--cpu-quota` and `--runtime-max` change them, and each must be finite.
`--setenv NAME=VALUE` adds a variable (`PATH` is always passed).
`--require-tools A,B,...` (repeatable) names the executables the command
needs; each must resolve in the unit's `PATH` before the unit is created,
else nothing is run (see [Run tools](#run-tools-preflight-the-projects-own-executables)). Lake's
local artifact cache is isolated by default: unless `--setenv` names them,
the unit gets `LAKE_CACHE_DIR` set to a fresh, empty temporary directory
(removed after the run) and `LAKE_ARTIFACT_CACHE=false` (see
[Fresh builds and LEAN_PATH](#fresh-builds-and-lean_path)). An explicit
`--setenv LAKE_CACHE_DIR=DIR` is used as given (keep it empty);
`LAKE_CACHE_DIR=` (empty: Lake then uses `.lake/cache`, it does not disable
the cache) and a `LAKE_ARTIFACT_CACHE` other than `false`/`0` are usage
errors. The unit builds in the working tree, so start from a clean build
(`lake clean`): a log showing a root-package module `Replayed` is refused
like one showing it `Reused`. A unit
started with `--wait --collect` vanishes the moment it finishes, and its
exit status and resource accounting with it; `RemainAfterExit=yes` keeps
the finished unit loaded instead. lean-pkg polls `systemctl --user show`
until the unit is terminal, writes its properties and this host's name to
`--properties-out` (default `<log>.unit.properties`, kept even when the
receipt is refused, so the run's evidence is never lost), and only then
stops and resets the unit. `--log`, `--stdout`, `--stderr` and that file
must not exist before the run. A local run verifies the working tree, so
the checkout must be at `--commit` with no change to a tracked file and no
untracked file under the package directory (`--repo`) before the run (else
nothing is run) and still after it: an untracked file there can be imported
by committed code, so the build would not be the commit's. Untracked means
listed by `git ls-files --others --exclude-standard`, less `.lean-receipts/`,
`.lake/` (Lake's build state) and the run's own `--log`, `--stdout`,
`--stderr` and properties files. Files git ignores are not checked, so they
are not bound: keep sources out of ignored paths. For a package in a subdirectory of a manuscript repository,
edits elsewhere in that repository do not count, as for the evidence-only
rule below. Over ssh, when the
session lacks them, `XDG_RUNTIME_DIR=/run/user/$UID` and
`DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$UID/bus` are set for
`systemd-run` and `systemctl`.

**An interrupted `--run`.** Ctrl-C (SIGINT), SIGTERM or SIGHUP while
lean-pkg waits for the unit does not stop the unit: it keeps running under
the user manager. lean-pkg reads the unit's state, keeps the temporary
`LAKE_CACHE_DIR` while the unit is (or may be) still running, since the
build may still be using it, and prints where it is with the `rm -rf`
to run once the unit has finished; it removes the directory itself when the
unit is gone or already finished. It writes nothing to `.lean-receipts/`,
exits 128 + the signal number (130 for Ctrl-C) and prints the recovery
command, the same command without `--run` (add any other flags of the
first run, such as `--out` or `--append-readme`):

```bash
lean-pkg receipt systemd --unit audit-gate.service --log /tmp/gate/verify.log --commit <sha> \
  --repo <repo> --stdout /tmp/gate/unit.out --stderr /tmp/gate/unit.err --checker "gate.sh (lake build; #print axioms)"
```

Run it once `systemctl --user show audit-gate.service -p ActiveState,SubState`
says the unit finished (RemainAfterExit keeps it loaded until then), then
`systemctl --user stop` and `reset-failed` it. Recovery through `--unit`
reads the unit live and skips one `--run` check: that the source tree was
unchanged during the run (HEAD at `--commit`, no tracked change, no
untracked file); the interrupted run prints a WARN saying so. Check
`git status` yourself before relying on such a receipt.

**A unit that has already run.** `--properties-file F` reads saved
properties, captured before the unit was collected:

```bash
{ systemctl --user show audit-gate.service -p Id,LoadState,ActiveState,SubState,Result,InvocationID,\
ExecMainCode,ExecMainStatus,ExecMainStartTimestamp,ExecMainExitTimestamp,ExecMainStartTimestampMonotonic,\
ExecMainExitTimestampMonotonic,NRestarts,MemoryPeak,CPUUsageNSec,MemoryMax,MemorySwapMax,CPUQuotaPerSecUSec,\
RuntimeMaxUSec,OOMPolicy,RemainAfterExit; echo "Hostname=$(hostname)"; } > unit.properties
```

The `Hostname=` line names the host the unit ran on; its label is part of
`job_id`. Without either flag the unit is read now with
`systemctl --user show`, and the host is this system's name, never a
configured one.

**The unit.** Every failure is listed and any one refuses (exit 1,
nothing written to `.lean-receipts/`):

| Property | Must be |
|---|---|
| `LoadState` | `loaded`; `not-found` means the unit is gone (collected) |
| `Id` | `--unit`, with `.service` added when absent |
| `InvocationID` | 32 hex characters |
| `ActiveState`, `SubState` | terminal: `failed`, `inactive`, or `active` with `exited`; `activating`, `running`, `deactivating` refuse |
| `Result` | `success`; `oom-kill` (the memory cap), `timeout` (the runtime cap), `signal`, `core-dump`, `exit-code` are named |
| `ExecMainCode`, `ExecMainStatus` | exited (`1`) with status `0`; killed (`2`) or dumped (`3`) names the signal |
| `ExecMainExitTimestampMonotonic` | nonzero: the main process exited |
| `NRestarts` | `0`: the receipt binds one run |
| `Hostname` | a host name |

`MemoryPeak`, `CPUUsageNSec`, the runtime (exit minus start, monotonic)
and the caps `MemoryMax`, `MemorySwapMax`, `CPUQuotaPerSecUSec`,
`RuntimeMaxUSec` are recorded, not judged (the full list is below), with one
warning: when `MemoryPeak` exceeds 80% of `MemoryMax`, the output says so,
naming `--memory-max` and a cap of 1.5 times the peak rounded up to a whole
GiB (for a peak of 7.3 GiB under the 8G default: 91%, and
`--memory-max 11G`; `--json` `memory_warning`, null otherwise), because a slightly larger
build under the same cap is OOM-killed (`Result=oom-kill`, no receipt). The
receipt is written as usual. A unit that was OOM-killed is refused instead,
and that refusal names the peak and the cap and suggests a cap the same way
(1.5 times the larger of the two), so the warning is not printed for it.
`lean-pkg verify --memory-max BYTES` passes the cap to this step. The job's stdout may also carry
`invocation-id $INVOCATION_ID` (systemd sets the variable in the unit);
when present it must equal the unit's InvocationID, so a stdout from
another run is refused. A log `job-id:` line must name the job_id or the
InvocationID.

**The exported property set.** These are exactly the properties lean-pkg
asks `systemctl --user show` for (with `--run`, after the unit is terminal
and before it is stopped and reset), reads from a `--properties-file`, and
copies, in this order, into `<commit12>-<slug>-unit.properties`. Any other
line of a saved capture is ignored and never copied. Validation uses
exactly this set: the *required* ones must be present (else the receipt is
refused, naming them), the others are recorded when present and never
required, so a capture made with an older, shorter list stays valid.

| Property | At terminal capture | Use |
|---|---|---|
| `Id` | the unit's name, `U.service` | required; must be `--unit` |
| `LoadState` | `loaded` while the unit is retained | required; `not-found` refuses |
| `ActiveState`, `SubState` | `active`/`exited` with RemainAfterExit; `failed` or `inactive` | required; must be terminal |
| `Result` | how the unit ended: `success`, `oom-kill`, `timeout`, ... | required; must be `success` |
| `InvocationID` | 32 hex: this run of the unit | required; part of `job_id` |
| `ExecMainCode`, `ExecMainStatus` | how the main process ended: exited (`1`) with its exit status, or killed/dumped with the signal | required; exited `0` |
| `ExecMainExitTimestampMonotonic` | when the main process exited (µs since boot); 0 if it never did | required; nonzero |
| `ExecMainStartTimestampMonotonic` | when the main process started (µs since boot) | recorded: runtime = exit − start |
| `ExecMainStartTimestamp`, `ExecMainExitTimestamp` | the same instants, wall clock | recorded |
| `NRestarts` | how often systemd restarted the unit | `0` when present (a missing one counts as 0) |
| `MemoryPeak`, `CPUUsageNSec` | peak memory and CPU time of the unit's cgroup | recorded |
| `MemoryMax`, `MemorySwapMax`, `CPUQuotaPerSecUSec`, `RuntimeMaxUSec` | the caps the unit ran under | recorded (named when a cap stopped the run) |
| `OOMPolicy` | `stop` for a `--run` unit | recorded |
| `RemainAfterExit` | `yes` for a `--run` unit: the mode that kept the finished unit loaded for capture | recorded (from 0.13.0; `--json` `unit.remain_after_exit`) |
| `Hostname` | not a systemd property: the host the unit ran on, appended to the capture | required; written only as its label (`--host-label`, else the hashed one) |

`MainPID` is deliberately not exported: once the main process has exited,
systemd reports `MainPID=0`, and a process ID is host-local and recycled,
so it identifies nothing a reader can check; `InvocationID` identifies the
run. A wrapper that consumes `<log>.unit.properties` or the normalised file
should expect exactly this set and must not require any other property.

**Redaction.** A local run prints absolute paths. Before the scan the
checkout's absolute path becomes `<repo>`, `$HOME` becomes `<HOME>`,
`/run/user/N/` becomes `/run/user/<UID>/`, and every `--redact REGEX`
match `<redacted>`; a home path left over refuses until a `--redact`
clears it.

**What is written.** `job_id` is
`systemd-user:<unit>:<InvocationID>@<host label>`, the host label being
`h-` and the first 12 hex digits of the SHA-256 of the lower-cased host
name: distinct hosts stay distinct and anyone who knows the name can
recompute the label, but the name itself (often a user or site identifier,
which the scan blocks) is never written. The hashed label is the same in
every package, so it links a machine's receipts to each other;
`--host-label LABEL` replaces it
([below](#choosing-the-host-label---host-label)). The receipt, the redacted log
and `<commit12>-<slug>-unit.properties` (the recognised properties only,
in a fixed order, the host last, as its label) go to `.lean-receipts/`, where `<slug>`
is the job_id as `gate` names the stored file (`:` and `@` become `-`).
The receipt gains the additive key `unit_properties_sha256`, which `gate`
ignores, beside the seal keys. The README entry's first lines name the
unit, the invocation, the host, the result, the runtime, CPU time, memory
peak and the caps, and a `- Unit properties:` line names the file and its
SHA-256.

### Choosing the host label (`--host-label`)

For a package that becomes public, `--host-label LABEL` (for example
`workstation`) names the host LABEL in place of the hashed label: in
`job_id`, in the names of the receipt, the redacted log and the properties
file, in that file's `Hostname=` line, in the README entry and in the
output. LABEL is 1 to 64 letters, digits, `.`, `_` or `-`, starting and
ending with a letter or digit. One that holds the host's name (the full
name or its first DNS label, any case) is refused: with `--run` before the
unit is created, with `--properties-file` against the `Hostname=` line as
well. Without the option nothing changes. The raw capture
(`<log>.unit.properties`) keeps the real name, so do not commit it.
`lean-pkg receipt comparator` has the same option ([Host policy](comparator.md#host-policy));
`lean-pkg verify` passes it to neither step.

A receipt already written under the hashed label need not be built again if
the unit's files were kept: collect the same run again with the saved
properties, in a checkout that does not hold the old receipt.

```bash
lean-pkg receipt systemd --unit audit-gate --receipt-commit <sha> --log verify.log \
  --stdout unit.out --stderr unit.err --properties-file verify.log.unit.properties --host-label workstation
```

Such a receipt has no `producer` key: only the lean-pkg that started the
run (`--run`) can say that it stayed unchanged until collection.

**The producer (`--run`).** A `--run` lives as long as the verification,
hours for a large package, and writes the receipt only at the end. Before
it starts the unit, lean-pkg fingerprints itself: the SHA-256 of every file
of the imported `lean_pkg` package directory (its Python sources and the
scripts, schemas and templates it ships; `__pycache__/` and `*.pyc` are
skipped), of the installed distribution's `*.dist-info` files (`RECORD`,
`METADATA`, `direct_url.json`, `entry_points.txt`) when it is the one the
package was imported from, of the Python interpreter and of the entry-point
script. It checks the fingerprint again about once a minute while it waits
(the first change prints a `WARN` naming the files and saying the receipt
will be refused; the unit keeps running) and always at final collection,
before anything is written: any entry added, removed or changed refuses,
naming it:

```text
✗ lean-pkg itself changed during the run: 1 file(s) of the running lean-pkg differ from the run start:
  lean_pkg/receipt_check.py; the receipt would be written by other code than the one that started the run. ...
```

A change outside the package directory (the rest of an editable checkout:
README, tests, `.git/`) does not count. A passing run seals what produced
it into the receipt as the additive key `producer`, which `gate` and
`receipt check` ignore (an older lean-pkg reads such a receipt unchanged,
so this is no schema change):

```json
"producer": {"lean_pkg": "0.21.0", "install": "installed", "commit": null, "dirty": null,
             "sources_sha256": "<64 hex>", "source_files": 76, "python": "3.12.3",
             "bytecode_tag": "cpython-312", "bytecode_files": 74, "bytecode_sha256": "<64 hex>",
             "other_bytecode_files": 0}
```

`install` is what `lean-pkg --version` detects (`editable`, `installed` or
`unknown`); `commit` and `dirty` are the editable checkout's HEAD and
whether a tracked file differed, both as of the run start; no path is
written. The README entry gains a `- Producer:` line. `sources_sha256` can
be recomputed from any install of the same release:

```bash
cd "$(python3 -c 'import lean_pkg, os; print(os.path.dirname(lean_pkg.__file__))')" &&
  find . -type f ! -path '*/__pycache__/*' ! -name '*.pyc' | sed 's|^\./||' | LC_ALL=C sort |
  xargs -d '\n' sha256sum | sha256sum
```

`sources_sha256` covers the **sources only**: it leaves out `__pycache__/`
and every `.pyc`, but Python executes a module from its cached
`__pycache__/<name>.<cache_tag>.pyc` whenever that cache is valid for the
source. So it identifies which sources are installed, not which bytecode
ran. The bytecode is reported beside it, as found at the run start:
`bytecode_tag` is the interpreter's `sys.implementation.cache_tag`,
`bytecode_files` and `bytecode_sha256` cover its own caches
(`__pycache__/*.<tag>.pyc` and `*.<tag>.opt-N.pyc`, hashed like the
sources; `bytecode_sha256` is null for an interpreter without a cache tag),
and `other_bytecode_files` counts every other `.pyc`/`.pyo` in the package
(another interpreter's caches, or a sourceless file). A nonzero
`other_bytecode_files` is what a whole-tree pin of an install trips over:
another Python imported the package from it and left its own caches.
Neither the bytecode nor its count is compared during the run (a writable
install gains its own caches as modules are imported lazily, which is not a
producer change); a read-only install keeps them fixed. The own-tag listing
is recomputed with the interpreter that ran:

```bash
cd PKGDIR && TAG=$(PYTHON -c 'import sys; print(sys.implementation.cache_tag)') &&
  find . -type f -path '*/__pycache__/*' \( -name "*.$TAG.pyc" -o -name "*.$TAG.opt-*.pyc" \) |
  sed 's|^\./||' | LC_ALL=C sort | xargs -d '\n' sha256sum | sha256sum
```

The forms without `--run` (`receipt slurm`, `receipt systemd --unit` or
`--properties-file`) only post-process evidence lean-pkg did not run, in
seconds; nothing runs long enough to be compared. `receipt systemd` without
`--run` writes no `producer` key. `receipt slurm` and `receipt comparator`
record the same key, without the comparison: the lean-pkg that wrote the
receipt, fingerprinted when it writes it. For `receipt slurm` that is the
collector, not the lean-pkg inside the Slurm job.

### Long runs: freeze the producer

Run a long `receipt local --run` from a lean-pkg nobody else updates while
it runs. A shared editable checkout (`pip install -e` of a clone other
agents `git pull` in) moves under a running job: the field report that led
to the check above lost a capped full run when such a checkout went from
0.9.0 to 0.10.0 mid-run. Hashing only the version string or the
`lean-pkg` entry-point script would have missed it: the version changes only
at a release, and the entry point is a short wrapper that imports the package;
what moved was the package's internal sources.

- **Install from a tag, per run or per release.** Install with pipx or
  into a venv of its own, and call that install's `lean-pkg` by its full
  path in the job. Install a new tag next to the old one rather than
  upgrading in place under a running job:

  ```bash
  pipx install "git+https://github.com/lean-pkg/lean-pkg.git@vX.Y.Z"
  # or a venv per release
  python3 -m venv /opt/lean-pkg-X.Y.Z
  /opt/lean-pkg-X.Y.Z/bin/pip install "git+https://github.com/lean-pkg/lean-pkg.git@vX.Y.Z"
  ```

- **Never a shared editable checkout for a long run.** If you must run from
  a checkout, use a private `git worktree` at a tag that only this job uses.
- **Check before you start.** `lean-pkg --version` prints
  `lean-pkg X.Y.Z (installed <dir>)` for a frozen install and
  `lean-pkg X.Y.Z (<sha>[+dirty], editable <checkout>)` for an editable
  one; `lean-pkg doctor` shows the same and how far the checkout is behind.
- **Your own guard, if you keep one.** A manifest of the producer's files
  hashed before and after the run is a good second check; hash the package
  directory's files (as above), not only the version or the entry point.
  When the manifest covers a git checkout, inspect it with
  `git --no-optional-locks status` (or set `GIT_OPTIONAL_LOCKS=0`): a plain
  `git status` refreshes the stat cache in `.git/index` and rewrites the
  file (always so in a copied checkout, whose files' inodes and change
  times differ from those the index records), so an index hashed before it
  is changed by the check itself. Byte-compare such a file before and after
  a git command when in doubt. `lean-pkg --version`, `doctor` and the
  producer fingerprint probe an editable checkout with
  `--no-optional-locks`.

### Custom wrappers: read a unit only while it is loaded

A wrapper of your own around a discovery or pilot run can turn a vanished
unit into a pass. A unit that is gone (started with `--collect`, or
stopped and reset before its properties were read) still answers
`systemctl --user show`, with `LoadState=not-found` and default terminal
fields: `Result=success`, `ExecMainStatus=0`, `NRestarts=0`. Read on their
own, those look like a clean run. Two field reports lost a run this way.

- **Reuse the retained-unit lifecycle.** Start the unit with
  `systemd-run --user -p RemainAfterExit=yes`, read `systemctl --user show`
  once it is terminal, save the output, and only then `stop` and
  `reset-failed` it. `receipt systemd --run` does exactly this; prefer it,
  or pass the saved output with `--properties-file`, to writing your own.
- **Check the unit before any terminal field.** Require `LoadState=loaded`,
  `Id` equal to the unit you started and the `InvocationID` you recorded at
  start before you interpret `Result`, `ExecMainCode`, `ExecMainStatus` or
  `NRestarts`:

  ```bash
  props=$(systemctl --user show "$UNIT" -p LoadState,Id,InvocationID,Result,ExecMainCode,ExecMainStatus,NRestarts)
  grep -qx "LoadState=loaded" <<<"$props" && grep -qx "Id=$UNIT" <<<"$props" &&
    grep -qx "InvocationID=$INVOCATION" <<<"$props" || { echo "unit gone: run evidence incomplete"; exit 2; }
  ```

- **Expect exactly the exported set.** A wrapper reading a capture should
  require only the properties the
  [exported set](#a-lower-tier-receipt-from-a-systemd-unit) marks
  required; `MainPID` is never exported, and `RemainAfterExit` only by
  lean-pkg 0.13.0 and later.
- **A unit gone before capture is not a success.** Record that run's
  execution evidence as qualified or incomplete, never as passed. Checks
  that do not depend on the unit (the compile log, the binding of the
  source to the commit) still stand and can be kept.

### Contracts preflight (`--contracts-preflight`)

`receipt systemd --run --contracts-preflight` runs the contracts-only
diagnostic (`comparator check NAME --contracts-only`) on every comparator
configuration of the checkout before the unit is created. The run is
refused when a configuration differs, when a configured module is not
built (the refusal names the `lake build` to run), or when the diagnostic
cannot run. Then nothing is run and nothing is written. When every
configuration matches, it prints
`✓ contracts preflight: N comparator configuration(s) match` and the run
starts as usual. Nothing about the preflight goes into the receipt, and a
match is never acceptance. `--json` carries `contracts_preflight`
{ok, report}. `receipt slurm --contracts-preflight [--repo DIR]` is the same
check as a mode of its own, run before the job is submitted (exit 0/1,
nothing written). See [Before receipt work](comparator.md#before-receipt-work).

### Run tools: preflight the project's own executables

A verify script calls more than `lake` and `lean`: an audit script of the
project's own may need `rg`, `jq`, `python3` or `sha256sum`. Probing a
fixed core list does not cover that call graph. A warm run that passed the
build and the import audit then failed with exit 127 at the project's own
inventory script, because `rg` was missing on that host. The project knows
its stage commands, so it declares the list, and the run checks it before
anything starts.

1. **Declare the tools in the project, per version.** Commit a plain list
   beside the verify script, one command name per line (`#` comments),
   covering every executable any stage calls, including those called by the
   project's shell and Python helpers, e.g. `verify/run-tools.txt`:

   ```text
   # every executable verify.sh and its helpers call (keep in step with them)
   lake
   lean
   git
   python3
   rg
   sha256sum
   ```

   It is committed, so the list that was checked is the one at `--commit`.
   Derive it from the scripts, not from memory: `grep -ohE '^[[:space:]]*[a-z][a-z0-9_.+-]*' verify/*.sh`
   is a start, and a dry run of the verify script under
   `env -i PATH="$UNIT_PATH" bash -x verify.sh ...` shows what it really calls.
2. **Check each with `type -P` in the job's own `PATH`.** Not `command -v`,
   which also accepts keywords, builtins, aliases and functions (`time` is a
   bash keyword, so `$RUN time ...` needs a binary that many images lack).
3. **Log the resolved paths and SHA-256 before the job starts**, so the run
   says which binaries it used.

For `receipt systemd --run` the flag does steps 2 and 3, before the unit is
created, in the unit's `PATH` (this process's, or the last
`--setenv PATH=...`):

```bash
lean-pkg receipt systemd --unit audit-gate --commit "$(git rev-parse HEAD)" \
  --log /tmp/gate/verify.log --stdout /tmp/gate/unit.out --stderr /tmp/gate/unit.err \
  --require-tools "$(grep -v '^#' verify/run-tools.txt | paste -sd, -)" \
  --run -- bash verify.sh /tmp/gate/verify.log
```

Each resolved tool is printed on stderr
(`lean-pkg: receipt systemd: run tool rg: /usr/bin/rg sha256 <hex>`, with
`-> <real path>` when it is a symlink) and returned by `--json` as
`run_tools` {`required`, `resolved[]` {`name`, `path`, `realpath`,
`sha256`}, `missing`}. A missing one refuses with
`--require-tools: not found in the unit's PATH (type -P): rg; nothing was run`.
The paths are local, so they are not written into the receipt.

In a Slurm job the template's `RUN_TOOLS` does step 2 under `$RUN`:
`RUN_TOOLS="$(grep -v '^#' verify/run-tools.txt | tr '\n' ' ')"`. For a
custom gate of your own (no lean-pkg in the job), the same check in the
job's environment, after its own `export PATH=...` line:

```bash
missing=
while read -r t; do
  case $t in ''|'#'*) continue ;; esac
  if p=$(type -P "$t"); then
    echo "run-tool $t $p $(sha256sum "$(readlink -f "$p")" | cut -d' ' -f1)"
  else
    missing="$missing $t"
  fi
done < verify/run-tools.txt
[ -z "$missing" ] || { echo "error: run tools not found:$missing" >&2; exit 127; }
```

This establishes the named executables only, not their closure: shared
libraries, Python modules and anything a tool runs in turn are not
checked. Keep the list in step with the scripts, and treat a run that
still exits 127 as an incomplete list, not as a host fault.

## A lower-tier receipt from GitHub Actions

`lean-pkg receipt ci` writes the same lower-tier receipt inside a GitHub
Actions job, for an author with a public repository and no cluster
([proposal 0008](proposals/0008-github-actions-compute-receipt.md), stage
S2). Its `job_id` is `gha-<run_id>-<run_attempt>` and it carries the
additive [`ci` block](formats.md#the-ci-block) naming the run, built from
the variables the runner sets, never from the workflow's inputs. Everything
after the runner checks is the Slurm pipeline above: the seal, the fields,
redaction, the public-safety scan, the files written. It reads and writes
no registry and needs no token. Such a receipt backs a `github-actions`
compute job ([Compute sites](sites.md#github-actions)) at level 1, which is
as strong as a Slurm receipt and as forgeable; it puts the GitHub Actions
sentence on the page only once the run is corroborated against GitHub's
record ([level 2, `--corroborate`](#corroborating-the-run-level-2---corroborate)).

You do not usually run it yourself: lean-pkg's reusable workflow
`.github/workflows/verify.yml` runs it as its last step, and
`lean-pkg receipt ci --template` prints the caller workflow a package commits
([Writing the receipt in CI](sites.md#writing-the-receipt-in-ci)). In the
job:

```bash
# the verify script's log, sealed in-log (verify.yml appends this line after the script)
printf 'verify-log-sha256: %s\n' "$(sha256sum "$LOG" | cut -d' ' -f1)" >> "$LOG"
lean-pkg receipt ci --log "$LOG" --repo .     # --receipt-commit defaults to GITHUB_SHA
```

**Refusals** (exit 1, nothing written), before the pipeline's own:

| Refusal | Why |
|---|---|
| `not in GitHub Actions` | `GITHUB_ACTIONS` is not `true`. On your own machine use `receipt local`; to fetch a run's receipt, `--collect` |
| `RUNNER_ENVIRONMENT is 'self-hosted', not github-hosted` | a self-hosted runner is the author's machine; its receipt is worth what `receipt local` writes, so use that |
| `missing runner variable(s) ...` | every one of `GITHUB_SERVER_URL`, `GITHUB_REPOSITORY`, `GITHUB_REPOSITORY_ID`, `GITHUB_RUN_ID`, `GITHUB_RUN_ATTEMPT`, `GITHUB_JOB`, `GITHUB_EVENT_NAME`, `GITHUB_SHA`, `GITHUB_WORKFLOW_REF`, `GITHUB_WORKFLOW_SHA`, `RUNNER_ENVIRONMENT`, `RUNNER_OS`, `RUNNER_ARCH` is required (`ImageOS` and `ImageVersion` are recorded when set, else null) |
| `event '...' is not accepted` | only `push` and `workflow_dispatch`: a `pull_request` run is on a merge commit, `pull_request_target` runs the base's workflow with the pull request's code |
| `GitHub Enterprise Server is not accepted` | `GITHUB_SERVER_URL` must be `https://github.com` |
| `--receipt-commit X is not GITHUB_SHA` | the job ran on `GITHUB_SHA`; leave the flag out to use it (`--commit` is an old spelling, kept working) |
| a malformed run id, attempt, repository id, SHA or workflow ref | the value the `ci` block would carry fails level 1 |
| `the workflow file ... cannot be read: commit ... is not in this clone` | `workflow_file_sha256` hashes the workflow file at `GITHUB_WORKFLOW_SHA`; a shallow clone lacks that commit when it is not the pushed one (`verify.yml` fetches it; otherwise `fetch-depth: 0`) |
| `the workflow file ... does not exist at ...` | `GITHUB_WORKFLOW_REF` names a file the commit does not have |
| `ci.job_workflow: the OIDC token request failed` | the job has `id-token: write` (lean-pkg's `verify.yml` does) but the token could not be read; rerun the job |
| `--attest: the job has no OIDC token` | `--attest` (which `verify.yml` passes) records `ci.attestation`, the bundle the next step signs with the job's OIDC token; a job without `id-token: write` cannot sign one |
| `public-safety: a private string remains ...` | a path the built-in redactions do not cover (another `/home/<x>`, say); add a `--redact REGEX` |

Then every refusal of `receipt slurm` without `--stdout`: the in-log seal,
a `sorry`, an axiom the `axioms:` line omits, a `job-id:` line naming
another job (it must be `gha-<run>-<attempt>`), a missing `commit:` line.

**`job_workflow`** is the `job_workflow_ref` claim of the job's OIDC token,
the reusable workflow the job ran (`lean-pkg/lean-pkg/.github/workflows/verify.yml@<sha>`
under `verify.yml`). It is read only when the runner offers a token (the
job has `id-token: write`), else it is null, which level 1 accepts and
corroboration (level 2) does not. The token is read to take that one claim and is
never printed, logged or written.

**Built-in redactions**, longest path first: the checkout to `<repo>`,
`GITHUB_WORKSPACE` to `<GITHUB_WORKSPACE>`, `RUNNER_TEMP` to
`<RUNNER_TEMP>`, `RUNNER_TOOL_CACHE` to `<RUNNER_TOOL_CACHE>`, `$HOME` and
`/home/runner` to `<HOME>`, `/run/user/N/` to `/run/user/<UID>/`, then
every `--redact`. A home directory left after them is blocked by the scan.

**Output.** `.lean-receipts/<c12>-gha-<run>-<attempt>.json` and
`<c12>-gha-<run>-<attempt>-verify.redacted.log` (with `--compress-log`, the
`.gz`), the README entry (run, attempt, repository, event, job, runner,
workflow), and then exactly one workflow notice binding the written bytes,
which corroboration ([level 2](#corroborating-the-run-level-2---corroborate)) reads from the run:

```text
::notice title=lean-pkg-receipt::receipt_sha256=<64 hex> report_sha256=<64 hex>
```

It goes to stdout (to stderr under `--json`, where stdout is the one JSON
document, which adds `ci` and `producer`), and a short entry is appended to
the job's step summary (`GITHUB_STEP_SUMMARY`). The same log and the same
runner variables write the same bytes again.

### Collecting the receipt (`--collect`)

```bash
lean-pkg receipt ci --collect RUN [--attempt N] [--repo DIR] [--json]
```

On your machine, in the package checkout: downloads the artifact
`lean-pkg-receipt-RUN-N` (without `--attempt`, the run's only
`lean-pkg-receipt-RUN-*` artifact) with `gh run download`, using your own
`gh` login; checks the receipt as `gate --check` does against the
checkout's `HEAD` (the validator with the `ci` block's level 1, and the
redacted log against `report_sha256`); and copies the receipt and its log
into `.lean-receipts/`, and the Sigstore bundle `ci.attestation` names
when the receipt has one ([level 3](#attesting-the-run-level-3---attested)).
It never commits or pushes: commit the files as an evidence-only
descendant. It refuses, copying nothing, when the receipt names a bundle the
artifact does not hold, or one whose subjects are not exactly the receipt
and its log; when `gh` is not
on `PATH`, the artifact cannot be downloaded, a run has several receipt
artifacts and no `--attempt`, the artifact does not hold exactly one
`<c12>-gha-R-A.json`, the receipt's `ci.run_id` is not RUN (or its
`run_attempt` not `--attempt`), the receipt fails the gate's checks, a file
already in `.lean-receipts/` has other bytes, or `.lean-receipts/` is a
symlink. A file already there with the same bytes is left as it is.

### Corroborating the run (level 2, `--corroborate`)

Level 1 shows that a receipt is consistent with itself; every `ci` value is
still text the author could write. Level 2 asks GitHub's public record of
the run, so a reader who trusts GitHub need not trust the author:

```bash
lean-pkg receipt check --repo . --commit <X> --corroborate --github OWNER/REPO
GH_TOKEN=... lean-pkg page NAME --check --corroborate     # in CI: GITHUB_TOKEN
```

`receipt check --corroborate`, `page --corroborate` and
`publish NAME --dry-run --corroborate` read, for each receipt with a `ci`
block that passes level 1, these endpoints of `https://api.github.com`
(unauthenticated for a public repository), and nothing else:

| Row | What passes |
|---|---|
| `run` | `GET /repos/{ci.repository}/actions/runs/{run_id}/attempts/{run_attempt}` answers for that run and that attempt: the attempt the receipt names, never the run's latest state, so `gha-R-1` is refused when attempt 1 failed even though attempt 2 passed, and `gha-R-2` passes |
| `run status`, `run conclusion` | `completed` and `success` |
| `run commit` | `head_sha` is the receipt's `commit` |
| `run workflow` | `path` is the workflow file of `ci.workflow_ref` |
| `run event` | `event` is `ci.event` |
| `run repository` | `repository.id` is `ci.repository_id` (a fork's run has the fork's id) |
| `package repository` | that id is also the package's own repository's: `--github OWNER/REPO` (`receipt check`), the registry's repository URL (`page`, `publish`); without `--github`, `receipt check` takes `ci.repository` and prints that it did |
| `annotation` | exactly one `lean-pkg-receipt` annotation among the attempt's jobs (`GET .../attempts/{n}/jobs`, then each job's check-run annotations), whose `receipt_sha256` is the SHA-256 of the committed receipt bytes and whose `report_sha256` is the receipt's (the committed log's); a second one (build code imitating it) refuses, and so does a receipt edited after download |
| `job`, `runner` | the job that wrote it completed with `success`, in the `GitHub Actions` runner group and not labelled `self-hosted` |
| `workflow file` | the workflow file at `ci.workflow_sha` (contents API) hashes to `ci.workflow_file_sha256` |
| `verify.yml call` | that file calls `lean-pkg/lean-pkg/.github/workflows/verify.yml@<40-hex>` at the job level, never a tag or branch (a ref that can move), and `ci.job_workflow` is that same reference (null, a job without `id-token: write`, refuses) |
| `verify.yml pin` | lean-pkg's `verify.yml` at that commit hashes to an entry of the shipped pin list [`verify-workflow-pins.yaml`](../src/lean_pkg/data/verify-workflow-pins.yaml), the content SHA-256 of every released `verify.yml`: a commit SHA alone is not enough, because GitHub serves a fork's commits through the parent repository's path |

Every request that fails stops there with one `api` row naming why, and
fails closed: HTTP 404 (the run deleted, its records expired, 90 days by
default, or the repository not public), 403 or 429 (the rate limit: set
`GH_TOKEN` or `GITHUB_TOKEN`), a network error, and a redirect off
`api.github.com` (refused before anything is sent there; a redirect within
it, a renamed repository, is followed). None is ever a pass, and none
lowers the receipt below level 1: it still backs its `compute` job. The
level is computed each time and never stored, so the page never claims
level 2 from memory.

A token, when `GH_TOKEN` (else `GITHUB_TOKEN`) is set, only raises the
rate limit: it is sent only in the `Authorization` header of requests to
`api.github.com`, and never printed, logged, written to a file or put in
`--json`. `--corroborate` downloads no logs or artifacts.

`receipt check --corroborate` adds one `... ci level 2 CHECK` row per check
and a `... ci level` row, exits 1 when a receipt does not reach level 2, and
its `--json` gains `ci: {level, rows[]}` (each row with its `receipt`),
`github` and `network: true`. `page --corroborate` renders the GitHub
Actions sentence only when every listed job reaches level 2, with `{runs}`
filled by the runs' links; its `--json` site `github-actions` gains
`corroboration` (`{job: rows}`) and `runs`. A job that does not reach level 2
is a warning naming why, and the sentence is left out.

Level 2 proves a real, successful run of lean-pkg's pinned verify workflow,
in that repository, on that commit, on a GitHub-hosted runner, which wrote
exactly the committed receipt and log bytes. It does not prove the
mathematics (build code runs in the same job), and it says nothing once
the run's records are gone ([Trust model](trust-model.md#not-covered-lean-pkg-relies-on-honesty-here)).

### Attesting the run (level 3, `--attested`)

Level 2 decays: once the run's records expire, it fails. Level 3 is the
durable route. lean-pkg's `verify.yml` runs `receipt ci --attest`, which
records in the receipt's `ci.attestation` the name
`<c12>-gha-<run>-<attempt>.sigstore.json`, and then signs the receipt and
its redacted log with `actions/attest-build-provenance` (pinned to a 40-hex
commit): a Sigstore bundle signed with the job's OIDC token and recorded in
the public transparency log. The workflow copies the bundle beside the
receipt under that name and uploads the three files; `--collect` copies
the bundle too, and you commit it with the receipt. The bundle is the one
committed corroboration record lean-pkg accepts, because it is signed.

```bash
lean-pkg receipt check --repo . --commit <X> --attested [--github OWNER/REPO]
lean-pkg receipt check --repo . --commit <X> --attested --trusted-root trusted_root.json   # offline
lean-pkg page NAME --check --attested
lean-pkg publish NAME --dry-run --attested      # the release checklist's page line
```

`receipt check --attested`, `page --attested` and
`publish NAME --dry-run --attested` run, for each receipt
with a `ci` block that passes level 1, these checks (in `receipt check`,
rows `ci level 3 CHECK`):

| Row | What passes |
|---|---|
| `bundle` | the receipt has `ci.attestation`, and `.lean-receipts/<ci.attestation>` is committed at the ref read |
| `bundle subjects` | the bundle's in-toto statement (read without cryptography) has exactly two subjects: the SHA-256 of the committed receipt bytes and the receipt's `report_sha256` (the redacted log); a receipt edited after the run, another log, or a third subject fails |
| `attestation repository` | only when `--github OWNER/REPO` (or the registry's repository URL, for `page`) names another repository than `ci.repository`: fails |
| `verifier` | `gh attestation verify RECEIPT --bundle BUNDLE --repo ci.repository --signer-workflow lean-pkg/lean-pkg/.github/workflows/verify.yml --deny-self-hosted-runners --format json` exits 0 (with `--trusted-root FILE`, also `--custom-trusted-root FILE`, offline). `gh` is an optional outside tool, as `sacct` is; lean-pkg has no Sigstore dependency |
| `certificate repository` | the verified certificate's source repository is `ci.repository` and its numeric id `ci.repository_id` (a fork's run has the fork's id) |
| `certificate commit` | its source commit is the receipt's `commit` |
| `certificate run` | its run invocation is run `ci.run_id` attempt `ci.run_attempt` |
| `certificate signer` | its build signer is `https://github.com/<ci.job_workflow>`, lean-pkg's `verify.yml` at the pinned commit |
| `certificate runner` | `github-hosted` |

Every failure is named and fails closed: a missing `gh` (with
`--attested`), a bundle not committed, a subject mismatch, a verifier that
exits non-zero, a certificate naming another repository, commit, run or
signer. None lowers the receipt below level 1. With both `--attested` and
`--corroborate` both levels run, and level 3 needs both; once the run has expired,
drop `--corroborate`. `receipt check --attested` exits 1 when a receipt
does not reach level 3; its `--json` gains `ci: {level, rows[]}`, `github`,
`attested: true` and `trusted_root`, and `network` is true unless
`--trusted-root` is given without `--corroborate`. `page --attested`
renders the GitHub Actions sentence at level 3 (`page --json`
`sites.github-actions.level` and `levels` reach 3).
`publish NAME --dry-run --attested [--trusted-root FILE]` renders the
checklist's page line the same way (not with `--yes`); its `--json` `page`
gains `sites` {name: {level, levels}} and the page's `warnings[]`. After the run has expired, check with
`--attested` instead of `--corroborate`: `--corroborate` fails, alone or
beside `--attested`. Without `--attested`,
`receipt check` shows a receipt that names a bundle with a `ci attestation`
skip row (saying when `gh` is not on `PATH`), and never runs `gh`.

Level 3 proves the run identity level 2 proves, through a signature
instead of the API, so it holds after the run's records expire. Like level
2 it does not prove the mathematics, nor that build code in the same job did
not lie.

## Comparator receipt schema (`comparator-receipt/2`; `/1` still validates)

| Field | Rule |
|---|---|
| `schema` | `"comparator-receipt/2"` (a `"comparator-receipt/1"` receipt is read as the legacy mechanism) |
| `mechanism` | `"toolchain"` (`lake comparator` with the toolchain's bundled kernels, Lean v4.35.0-rc2+) or `"legacy"` (pinned stack); see [Comparator](comparator.md#mechanisms) |
| `commit` | equals the lower-tier receipt commit; HEAD, or HEAD is an evidence-only descendant |
| `lean_toolchain` | equals the `lean-toolchain` file committed at `commit` |
| `tools` | legacy: `comparator`, `lean4export`, `nanoda`, `landrun` as 40-hex commits; toolchain: `lean_toolchain` and the 64-hex sha256 of `lake`, `leanexport`, `leanchecker`, `nanoda_bin`, `con-ron` |
| `host`, `job_id`, `generated_at` | nonempty; `generated_at` must parse as ISO-8601. `host`, and the host in `job_id` (`local-<host>-<pid>-<stamp>` outside Slurm), is the host's label, never its name: `h-` and 12 hex digits of the SHA-256 of the lower-cased host name (the label `receipt systemd` uses) or the runner's `--host-label`; a receipt written by lean-pkg 0.10.0 or earlier may name the host itself (still valid; `public-safety` reports it as `receipt-raw-host`, see [Comparator](comparator.md#host-policy)) |
| `host_label` | the label in `host` (always written since host labels; before, only with `--host-label`); not validated |
| `host_policy` | the runner's host-policy reason (an override run is visible here), naming the host by its label |
| `producer` | optional, additive, not validated: the lean-pkg that **wrote** this receipt (`receipt comparator`, alias `comparator-receipt`, when it writes it), in the lower-tier receipt's `producer` shape; no path, host or user name. A receipt without it (any receipt written before) is valid, as before; see [Which lean-pkg wrote a receipt](#which-lean-pkg-wrote-a-receipt-producer-skew) |
| `slurm_sacct` | optional, additive: the sacct seal of a Slurm claim (`job_id` J, `host_policy` `Slurm job J ...`), written after the job by `lean-pkg receipt comparator --seal-sacct`: `{schema: slurm-sacct-seal/1, job, file, sha256, state, exit_code, start, end, elapsed, checks, source}`, `file` the normalized record `.lean-receipts/<commit12>-comparator-sacct.txt` it hashes. Only a sealed claim backs a `coverage.yaml` `compute` job; see [Comparator](comparator.md#seal-the-slurm-claim-with-sacct). A lower-tier receipt carries the same block with [`receipt slurm --seal-sacct`](#sealing-the-sacct-record---seal-sacct) |
| `ci` | optional, additive: the GitHub Actions run, written when the runner runs on a GitHub-hosted runner (`job_id` `gha-<run_id>-<run_attempt>`, `host_policy` `GitHub Actions run <run_id> attempt <run_attempt>`): the lower-tier receipt's [`ci` block](formats.md#in-a-comparator-receipt) less `verify_log_sha256`. `gate` and `receipt check` refuse a block that fails level 1; only a passing one backs a `github-actions` `compute` job; see [Comparator](comparator.md#on-a-github-hosted-runner) |
| `stack_limit` | optional, additive, not validated: `{soft_kb, hard_kb, source}`, the soft stack limit the runner's `lake`/`lean` children ran under (`soft_kb`/`hard_kb` an integer or `unlimited`; `source` `inherited` or `COMPARATOR_RECEIPT_STACK`); see [Comparator](comparator.md#stages-and---prepare) |
| `lean_threads` | optional, additive, not validated: the `LEAN_NUM_THREADS` the runner gave its `lake`/`lean` children (`COMPARATOR_RECEIPT_LEAN_THREADS`), or `null` when unset; see [Comparator](comparator.md#stages-and---prepare) |
| `judges`, `unit_size` | optional, additive, not validated (toolchain mechanism): the judge pool width (`--judges`, `LEAN_PKG_COMPARATOR_JOBS`) and the names per judge unit (`--unit-size`, `LEAN_PKG_COMPARATOR_UNIT_SIZE`), `unit_size` `null` when each configuration was cut into `judges` shards (the default); see [Comparator](comparator.md#stages-and---prepare) |
| `build_provenance` | optional, additive, not validated: `{compiled, modules_built, prebuilt, source}`, whether the `build` stage compiled any of the package's oleans (`modules_built` an integer, or `null` when the stage was skipped) or found them prebuilt; `source` is `COMPARATOR_RECEIPT_BUILD_SOURCE` (free text, redacted) or `null`; carried from `stages.json` when the setup was reused; printed by `comparator --check` and `gate --check`; see [Comparator](comparator.md#stages-and---prepare) |
| `olean_manifest` | optional, additive, not validated: `{schema, files, sha256, lean_toolchain, lake_manifest_sha256, captured}`, the digest of the sorted `<path> <size> <sha256>` lines of the package's own compiled modules under `.lake/build/lib` the judge read (`comparator-stages/03-build.oleans.sha256`); `captured` is `build`, or `reuse (...)` for a setup prepared before the field existed; the runner refused the run had they changed between the setup and the end of the comparison; printed by `comparator --check` and `gate --check`; see [Olean manifest](comparator.md#stages-and---prepare) |
| `container` | optional, additive, not validated by `gate`: `{engine, image_sha256, ref}` when the runner runs inside Apptainer or Singularity and `APPTAINER_CONTAINER` (else `SINGULARITY_CONTAINER`) names a SIF file readable inside the container, hashed when the receipt is written; `ref` is redacted like every receipt path. Absent otherwise: outside a container, for a sandbox directory, when the image path is not visible inside, and under an OCI runtime (no digest is visible from inside one). `receipt check` shows it (a malformed one fails) |
| `stages` | optional, additive, not validated: the runner's stage summary (`stage`, `status`, `exit`, `wall_s` for `checkout`, `cache-get`, `build`, `comparator`); the full logs stay in the runner's evidence directory, see [The comparator tier](comparator.md) |
| `test_only` | present and true only on receipts produced under the runner's test-only digest override; such a receipt is refused by every validator |
| `result` | `"pass"` (the runner writes a receipt only on PASS) |
| `configs[]` | exactly the `comparator*.json` / `comparator/config*.json` files tracked at the bound commit, no omissions, no extras. Each entry: `path`; `sha256` of the file's bytes at the bound commit; `challenge_module`, `solution_module`, `theorem_names` (non-empty), `definition_names`, `permitted_axioms` (each equal to the file); `signoff` (present when the configuration has definition holes: `{source: sidecar|inline, definitions: {<hole>: {reviewer, date, judged_as}}}`, the runner's copy of the sign-off it linted); `judged_as` (only for a deprecated inline sign-off, copied from the file); `log` = `.lean-receipts/<commit12>-comparator-<cfgname>.log` where `cfgname` is the path without `.json` and with `/` replaced by `_`; `log_sha256`; `result: "pass"`. The log must contain the full line `Your solution is okay!` for both mechanisms (`lake comparator` prints it last, after the per-kernel acceptance lines; the runner and the validator share one predicate). Symlinked evidence is refused |

A config whose file at the bound commit has a non-empty `definition_names` must be signed off in `lean-pkg-signoff.json` at that commit, its `config_sha256` equal to the config's bytes (deprecated fallback, with a warning: an inline `judged_as` in the config; see [Comparator](comparator.md#definition-holes-need-a-human-sign-off)); the rule is judged against the tracked bytes, never the receipt's copy, and a `signoff` copy in the receipt must equal it. Because the receipt binds each config's bytes, migrating a config's inline keys to the sidecar (`comparator migrate-signoff`) needs a new comparator receipt.

Validation fails closed on the first miss and names the field. A file already
at the canonical `.lean-receipts/` path that differs from the receipt being
recorded is refused, so a registry pointer can never silently refer to
different bytes. Every check on both copies (the lower-tier receipt and the
comparator receipt) runs before either is written, so a refusal leaves
`.lean-receipts/` as it was; a `.lean-receipts` or destination file that is
a symlink is refused, never written through.

## Evidence binding: the evidence-only descendant rule

A receipt names commit X, but the receipt file is committed afterwards, so it
can never be tracked at the commit it names. The rule:

> A receipt bound to commit X is accepted at HEAD H when H = X, or when H
> descends from X and `git diff --name-only X H` is non-empty and contains
> only paths under `.lean-receipts/`. Any other difference is drift.

Three exceptions keep "evidence" from changing what the build reads:

- A Lake build cache or compiled artifact is never evidence, even under
  `.lean-receipts/`: a path with a `.lake` component at any depth, or a file
  ending in one of Lake's artifact suffixes (`.olean`, `.olean.server`,
  `.olean.private`, `.ilean`, `.ir`, `.ir.sig`, `.trace`, `.hash`, `.c`,
  `.c.o.export`, `.c.o.noexport`, `.bc`, `.bc.o`, `.o`, `.ltar`, `.so`,
  `.dylib`, `.dll`, `.a`, `.lib`, `.exe`; compared case-insensitively). The
  refusal names the path and says `build cache/artifact`.

- For a package in a subdirectory of its repository, a `.gitattributes`,
  `.gitmodules` or `.lfsconfig` changed at the repository root or in any
  directory between it and the package is drift, named in the refusal, even
  when nothing under the package directory changed (filters, eol and LFS
  change the bytes the build sees).
- No committed symlink at X may resolve into `.lean-receipts/` or to the
  recorded `formalization_yaml` (chains and directory symlinks are followed):
  `gate`, `comparator` and `receipt` refuse such a symlink at X, naming it,
  and a changed evidence path that a symlink at X points to is drift.

One more path may differ (#23.5): the package's recorded `formalization_yaml`
(usually `formalization.yaml`). Its `status.evidence` cites the receipt, so,
like the receipt, it cannot be inside X. It is accepted when it was already
tracked at X and, compared as YAML data, only the keys the
formalization renderer derives changed (`version`, `project.name`,
`project.license`, `automation.notes`, `status.sorry_count`,
`status.axioms`, `status.evidence`, `status.main_results`, `alignment`). A
changed kept key (a hand-authored one such as `project.description` or
`project.authors`) is drift, and the refusal names it. `claims.yaml` is
hand-authored and never exempt. A `formalization.yaml` first added after X
is drift too: render it (`lean-pkg formalization render NAME --write`) and commit
it with the source before gating, then regenerate it after the gate.

With no `formalization_yaml` pointer recorded, the exception does not apply,
except under `gate NAME --receipt R --refresh-formalization` (#26.4). That
command owns the file at the pointer path, or `formalization.yaml` when no
pointer is set, and records the pointer right after the gate, so it judges
the exception for that path. The tested sequence is: on a clean checkout at
X, `gate --receipt R --refresh-formalization`; commit the regenerated file
with `.lean-receipts/` as H; then `gate --check` and `comparator --check`
both pass at H. Every kept key's text is byte-equal before and after the
refresh, as long as the file was in the renderer's own layout (the renderer
rewrites the whole file, so comments and hand formatting do not survive;
the values do).

The source closure stays byte-identical to the certified commit while the
evidence travels with the code. The rule applies to both tiers, to the
`promote` checklist, and to the `receipt-drift` / `comparator-drift`
findings of `audit`. Comparator configurations and `lean-toolchain` are read
at X, not at H, and never from the working tree. Modified tracked files in
the checkout print a WARN at `gate` and `comparator`; `--refuse-dirty` turns
the WARN into a refusal.

For a public package (status `public` or `upstreamed`, or visibility
`public`), `gate` also prints a WARN, never a refusal, when the checkout's
effective author or committer email is not a GitHub noreply address: the
evidence commit made there is public history. `doctor NAME` reports the same
as its `identity` line. Set the checkout's own identity first:
`git -C CHECKOUT config user.email ID+LOGIN@users.noreply.github.com`.

### Docs-only descendants (opt-in)

An agent that commits only notes inside the package directory (a README, a
`docs/` page, notes on the cluster run) after the source commit X moves HEAD
away from X, and the evidence-only rule then refuses the receipt: the only
ways forward were to rerun the check at the new HEAD or to rebind by hand. A
package can opt in to a second rule, by committing a small file in the
package directory (proposal 0002, #319):

```yaml
# lean-pkg-binding.yaml: commit it before the verify run whose receipt it should cover
schema: lean-pkg-binding/1
docs_descendants: true
build_inputs:            # optional: files the build reads that Lake does not declare
  - data/*.csv
  - Verify/strings.txt
```

> With the opt-in, a receipt bound to commit X is also accepted at HEAD H
> when H descends from X and no build input under the package directory
> changed between X and H.

#### The file, read at the bound commit only

`lean-pkg-binding.yaml` lives in the package directory: the repository
root, or the package's subdirectory in a monorepo.

| Key | Rule |
|---|---|
| `schema` | `lean-pkg-binding/1` |
| `docs_descendants` | required, the literal `true` or `false`; only `true` opts in |
| `build_inputs` | optional list of globs, the same rule as the registry field (package-relative, no leading `/`, no `..`) |

The file is strict, and a file that does not validate does not opt in (the
evidence-only rule binds, and the output names the file and the key): an
unknown key, a repeated key, a value of the wrong type, an anchor, an alias
or an explicit tag is refused, and `docs_descendants` must be the plain
`true` or `false` (`yes`, `on`, `True`, `"true"` and `1` are refused, though
YAML 1.1 reads some of them as true). It must be a regular file (git mode
100644 or 100755) of at most 64 KiB; a symlink, a gitlink or a directory at
that path does not opt in. A newer `lean-pkg-binding/N` does not opt in
either, and says to upgrade lean-pkg ([on-disk formats](formats.md)).

Every command that binds a receipt to its commit X reads the file **at X and
nowhere else**:

1. The opt-in is the file in X's tree. The working tree, the index, HEAD and
   every commit between X and HEAD are never read for it, so an untracked or
   staged copy changes nothing, and neither does a copy added after X and
   removed again.
2. A file that exists at HEAD but not at X has no effect. The refusal adds
   the clause

   ```
   lean-pkg-binding.yaml was added after <X12>; the opt-in is read at the bound commit only
   ```

   To use the file, commit it first and run the verify step again: the new
   receipt binds a commit that contains it.
3. The file is itself a build input under the docs-only rule: adding,
   editing (even whitespace) or removing it between X and HEAD is refused,
   at any depth, as `claims.yaml` is. A reader at HEAD therefore sees either
   no file or the very bytes that bound X.
4. A file at X that does not validate does not opt in, whatever the
   registry says.
5. Only the package's own directory counts: a copy under `.lean-receipts/`,
   at the repository root above a subdirectory package, or in a nested
   registered package's directory is never this package's opt-in. The nested
   package reads its own.

#### Writing the file

`lean-pkg new` writes the file (`docs_descendants: true`, with a comment
saying what it permits) into every new package; `new --evidence-only`
leaves it out. For an existing package, write it from the registry record
(the migration off the registry route, below) or by hand, then commit it:

```
lean-pkg update NAME --write-binding-file            # from the record's docs_descendants: true and build_inputs
# or by hand:
printf 'schema: lean-pkg-binding/1\ndocs_descendants: true\n' > lean-pkg-binding.yaml
git add lean-pkg-binding.yaml && git commit -m "Opt in to docs-only descendants"
lean-pkg verify NAME     # or the receipt step and gate: the new receipt binds a commit with the file
```

`update NAME --write-binding-file` writes the file into the package
directory and nothing else: the registry is not written, nothing is staged
or committed, and it takes the lease rule of `update`. It writes nothing
(exit 0) when the record does not opt in (`docs_descendants` absent or
`false`); an identical file (or one that parses to the same keys) is a
no-op; a different file, a symlink or a directory at the path is refused
(exit 1) and left as it is. `--dry-run` prints the file. It goes on its own:
with a field, `--status` or `--path` it is a usage error (exit 2).

Commit it on its own, right before the verify run, not together with a
README edit made after the gate (`git add -A` would): a file committed after
X is rule 2's case and unbinds the current receipts until the next verify
run. The command prints this advice.

#### The registry record (deprecated)

The registry fields set the same opt-in for commands that read a registry.
Granting it there (`docs_descendants: true`) is deprecated: the committed
file replaces it, and the veto (`docs_descendants: false`) and
`build_inputs` stay.

```
lean-pkg update NAME --accept-docs-descendants --reason "notes are committed beside the code"
lean-pkg update NAME --no-accept-docs-descendants --reason "back to evidence-only"
lean-pkg update NAME --build-inputs 'data/*.csv,*.json' --reason "read at elaboration time"
```

The record field is `docs_descendants` (boolean; absent means false) and the
optional `build_inputs` is a list of globs. Each flag needs `--reason`,
records an `updated` event (the field in `fields`, its old value as
`<field>_from`), follows the lease rule and accepts `--dry-run`. The
committed file and the record combine as follows:

| File at X | Record `docs_descendants` | Rule applied | Output |
|---|---|---|---|
| absent | absent or `false` | evidence-only | unchanged |
| absent | `true` | docs-only | `opted in by the registry record` |
| `true` | absent or `true` | docs-only | `opted in at <X12> by lean-pkg-binding.yaml` |
| `true` | `false` (set with `--no-accept-docs-descendants`) | evidence-only | the record's refusal is named |
| `false` or invalid | any | evidence-only (a record `true` is ignored once the file exists at X) | the file is named |

A registry operator can therefore still refuse the rule for a package it
coordinates (`docs_descendants: false`), but it cannot grant it where the
committed file says `false`. `build_inputs` is the union of the file's globs
at X and the record's, so the record can only add inputs.

The registry route keeps working during a deprecation period, with a
warning. A stderr line

```
WARN: deprecated: NAME: the docs-only rule admitted HEAD through the registry record's docs_descendants: true, with no lean-pkg-binding.yaml at <X12>; replacement: `lean-pkg update NAME --write-binding-file`, then commit lean-pkg-binding.yaml in a commit of its own right before the next verify run; removed no earlier than 1.0.0 (docs/receipts.md#docs-only-descendants-opt-in)
```

and a `deprecations[]` entry in `--json` (with the keys `id`
(`registry-docs-descendants`), `message`, `replacement`, `earliest_removal`
and `removal_rule`) appear:

- in `gate`, `gate --regate`, `gate --check` and `comparator` (attach and
  `--check`), only when the docs-only rule admitted HEAD through the record;
- in `publish --dry-run` whenever the opt-in exists only in the record (a
  `WARN` checklist item too), whether or not HEAD needs it;
- in `update NAME --accept-docs-descendants` (`--no-accept-docs-descendants`,
  the veto, is not deprecated);
- in `page --write`, which keeps the record's opt-in for a package without
  the file at its gated commit and prints the move to the file as deferred
  advice (`deferred[]`); it writes the file only with `--write-binding-file`
  ([page](page.md)).

A package with the file at X, or with neither, prints none of them. The
receipts bound at a commit without the file can only use the registry route,
so the warning lasts until the package's next verify run after the file is
committed. The route is removed in the latest of: 1.0.0, one minor release
after the release that deprecated it, and two minor releases plus 60 days
(RELEASING.md, "Aliases and deprecations"); after that, a record `true` with
no file at X no longer opts in.

Readers without a registry read the same file at the same commit:
`receipt check` applies it by default (the outside referee's check, below:
[Checking a published package's receipts](#checking-a-published-packages-receipts-receipt-check)),
and an `index check` run without a registry reads it at the entry's pin
([Index catalog](index-catalog.md)). Neither ever reads it at HEAD, at the
published ref or in a working tree.

Build inputs, matched on paths relative to the package directory:

- every `*.lean` file a `lean_lib` or `lean_exe` of the package owns, read
  from `lakefile.toml` at X and at H, following Lake: a library owns every
  module that has one of its `roots` as a prefix (the roots default to the
  library's name) or matches one of its `globs` (`Foo`, `Foo.*`, `Foo.+`, all
  read as prefixes), under the package `srcDir` joined with the library's
  `srcDir`; an executable owns its `root` module (default: its name) and the
  modules below it. A `.lean` file outside every target (a `#check` /
  `#print axioms` generator under `verification/`, a scratch file) is not a
  build input unless the checker names it or `build_inputs` matches it.
  Every `*.lean` file at any depth counts when the package has a
  `lakefile.lean` (Lake uses it over `lakefile.toml`; it is code, so it is not
  read), has no `lakefile.toml`, or has one this rule cannot read precisely
  (it does not parse, declares no `lean_lib`/`lean_exe`, declares an unknown
  `[[...]]` table, or a `srcDir` that leaves the package); the refusal then
  says which;
- every file under an `input_file` / `input_dir` target's path and under a
  `require` path dependency's directory;
- `lakefile.*` (`lakefile.lean`, `lakefile.toml`), `lake-manifest.json` and
  `lean-toolchain`, at any depth;
- every path matching a glob in `build_inputs`, the file's and the record's (`fnmatch`, so
  `*` also crosses `/`; a glob without `/` also matches a file name at any
  depth), except a path under `.lean-receipts/`: that directory is never a
  build input whatever `build_inputs` says. It holds the evidence the gate
  reads (receipt JSON, redacted logs, `.log.gz`, unit properties), which the
  evidence-only rule already admits, so an extension-wide glob (`*.json`,
  `**/*.json`) or an "everything but `README.md`" glob such as `[!R]*` does
  not turn a newly committed receipt into a build input. A symlink into
  `.lean-receipts/` stays refused (below);
- best effort: each word of the receipt's `checker` text that names a file
  tracked at X (a `scripts/check.sh` named there, for example).

Always refused under the opt-in, whatever `build_inputs` says:

- a Lake build cache or compiled artifact (#5), checked before any other
  admission, `.lean-receipts/` included: any path with a `.lake` component at
  any depth (`.lake/build/lib/lean/X.olean`, a `.trace` or `.hash` there,
  `.lake/packages/dep/...`, a nested package's `sub/.lake/...`), and any file
  ending in a Lake artifact suffix anywhere (`Foo.olean`, `libFoo.so`,
  `build/ir/Foo.c`; the list is the one above). Lake reads committed caches
  in place of rebuilding, so such a commit could change what a build loads
  while every `.lean` file stays the same. The refusal names the path and
  says `build cache/artifact`; a `.lake` path inside `.lean-receipts/` is
  refused too, while ordinary evidence there stays admitted. A nested
  registered package this package does not depend on stays ignored as a
  whole, its `.lake/` included;
- a symlink (mode 120000) or a gitlink/submodule (mode 160000) added,
  changed or removed anywhere under the package directory;
- a change to a file (or under a directory) that a symlink committed at X
  points to: the build reads it through the symlink;
- any change to `.gitattributes`, `.gitmodules` or `.lfsconfig`;
- for a package in a subdirectory of its repository, any change to a
  `.gitattributes`, `.gitmodules` or `.lfsconfig` at the repository root or in
  any directory between the root and the package directory (`lean/` for a
  package at `lean/contrib/`): smudge/clean filters, eol conversion and LFS
  change the bytes the build sees without changing a `.lean` blob. The refusal
  names the file;
- any change to `lean-pkg-binding.yaml`, at any depth (rule 3 above);
- any change to `claims.yaml` (and to the recorded `claims_file`): `gate`
  reads the claims at the receipt commit, so they stay part of what it binds.
  When it is the only change, the refusal says
  `claims.yaml changed after the receipt commit`: commit the claims before
  the verify run, or re-gate (see
  [Commit the claims before the gate](lifecycle.md#commit-the-claims-before-the-gate)).

Deletions and renames of build inputs count: the diff is read with
`git diff --no-renames --raw`, so renaming `Main.lean` to `Main.md` is a
deleted `.lean` file. The recorded `formalization_yaml` keeps the
derived-keys-only rule above. Apart from those attribute files above the
package, paths outside the package directory stay irrelevant, as for the
evidence-only rule. The evidence-only rule is always
tried first; the docs-only rule only applies when it refuses.

The rule compares bytes, not Lake semantics: a lakefile edit that only
changes metadata Lake does not build from (`license`, `description`,
`keywords`, `version`) still changes a build input. Relicensing a gated
package by setting the lakefile's `license` therefore needs a new receipt at
HEAD; so does a `LICENSE`, `NOTICE`, `CITATION.cff` or `formalization.yaml`
edit when the record's `build_inputs` matches it. Plan the license, and the
metadata that names it, before the gate run.

The gated commit stays X, never H: the receipt is copied under X's name and
the event records `commit: X`. When the docs-only rule admitted H, the text
output says

```
✓ HEAD <H12> is a docs-only descendant of <X12> (3 non-build file(s): README.md, docs/x.md, evidence/notes.md; opted in at <X12> by lean-pkg-binding.yaml)
```

(`opted in by the registry record` on the registry route), and the
`gate-passed`, `regated`, `comparator-attached` (or `comparator-replaced`)
event and the `--json` payloads (also of `gate --check` and
`comparator --check`, which write nothing) carry the additive fields
`descendant_of: X`, `docs_paths` (the changed non-build paths, at most 50)
and `opt_in: {source, commit, path}`, with `source` `committed` (the file at
X; `path` is `lean-pkg-binding.yaml`, package-relative) or `registry` (`path`
null). An admission by the evidence-only rule carries none of the three. The
same rule decides `promote`'s binding line (and so `publish --dry-run`'s
`gate receipt bound to HEAD` line, which names the source), `audit`'s
`receipt-drift`/`comparator-drift`, `next`, `palomar prepare`,
`update --path` and the claims-synced checks. A refusal under the opt-in
says `docs-only rule (<source>)`, names the first changed build input(s)
and says the receipt must be rebuilt at HEAD. Without the opt-in nothing
changes, except that a refusal the docs-only rule would have admitted ends
with the hint that the package can opt in (commit `lean-pkg-binding.yaml`,
or `lean-pkg update NAME --accept-docs-descendants`), and that a refusal
names a file at X that does not opt in, a file added after X, and a
record's veto.

Why it is opt-in: the receipt then no longer certifies that HEAD's package
directory is byte-identical to X. It certifies X; what H adds is limited to
files the build is assumed not to read. That assumption holds for a package
whose build reads only the listed inputs, and fails for one that reads other
files while elaborating (`include_str`, a data file loaded by a macro or
`initialize`, a script outside the list called from the lakefile): such a
package must list them in `build_inputs`, or stay with the evidence-only rule.
lean-pkg cannot check that the list is complete, so the maintainer decides per
package.

#### Before opting in: inventory every file the checker reads

The rule knows what Lake builds and the words of the receipt's `checker`
line. It does not know what the checker script runs or reads at run time:
the checker line names `verify.sh`, not the files `verify.sh` opens. A
field report found two kinds of file left unprotected by the first proposed
`build_inputs` globs, and caught them only because its own adoption policy
asked for a check before opting in: Lean tests compiled at run time from
outside every `lean_lib` root (`tests/Escape*.lean`), and an owner list
that a native gate reads (`EXPECTED-PRODUCTION-OWNERS.txt`). An edit to
either would have passed as docs.

So, before opting in (committing `lean-pkg-binding.yaml`, or the deprecated `update NAME --accept-docs-descendants`):

1. Read `verify.sh` and every script, hook or native gate it calls, and list
   every file they execute, compile or read dynamically. Typical entries:
   escape or negative-test fixtures compiled with `lean` or `lake env lean`
   outside the Lake targets, disabled or expected-failure controls, owner
   and allow lists, data files, sourced shell files, and `coverage.yaml`
   (or any other file) when the gate treats it as claim configuration.
2. Write globs for them, to be recorded with
   `lean-pkg update NAME --build-inputs GLOB,GLOB --reason TEXT`.
3. Run the docs rule's own classifier over the tracked files, with the
   globs you plan to record, and check that every file of the inventory
   prints a reason (from the package directory; `python3` here is the
   interpreter lean-pkg is installed in: for a pip or pipx install, the one
   on the first line of `$(command -v lean-pkg)`; for a clone,
   `PYTHONPATH=CLONE/src python3`):

```bash
git ls-files | python3 -c '
import pathlib, sys
from lean_pkg.build_scope import lake_scope
from lean_pkg.cli import docs_build_input, git_show_bytes
scope, why = lake_scope(lambda rel: git_show_bytes(pathlib.Path("."), rel))
if scope is None:
    print(f"lakefile.toml not read ({why}): every .lean file counts", file=sys.stderr)
for path in sys.stdin.read().splitlines():
    reason = docs_build_input(path, sys.argv[1:], set(), None if scope is None else [scope])
    print(reason or "NOT A BUILD INPUT", path, sep="\t")
' 'tests/Escape*.lean' 'EXPECTED-PRODUCTION-OWNERS.txt'
```

It prints one line per tracked file: the reason it is a build input
(`lean_lib Foo`, `lakefile.*`, `build_inputs tests/Escape*.lean`, ...) or
`NOT A BUILD INPUT`, which is a file the docs-only rule would let change
under the receipt. It reads the committed `lakefile.toml` at HEAD and
writes nothing. It is stricter than the rule in one way: it does not count
the files named on the receipt's `checker` line, so list those too. For
example, in a package whose `lakefile.toml` declares only `lean_lib Foo`,
the command above prints (in part; reason and path are separated by a tab,
shown here as spaces)

```text
build_inputs EXPECTED-PRODUCTION-OWNERS.txt  EXPECTED-PRODUCTION-OWNERS.txt
lean_lib Foo  Foo/Bar.lean
NOT A BUILD INPUT  README.md
build_inputs tests/Escape*.lean  tests/EscapeA.lean
```

and, without the two globs, `NOT A BUILD INPUT` for both
`EXPECTED-PRODUCTION-OWNERS.txt` and `tests/EscapeA.lean`.

Rerun the inventory when `verify.sh` or a gate starts reading a new file.

### Path dependencies

A receipt binds the package directory at one commit. A Lake
`require ... from "../lean"` makes the build read sources outside that directory: they appear in
`lake-manifest.json` as a `path` package, and an edit to them is never drift.
So `gate` (and every reader that re-validates a receipt) refuses a receipt
whose `lake-manifest.json`, as committed at the bound commit, has a `path`
package whose `dir` is absolute or leaves the package directory. Require the
dependency from git pinned to a rev (the manifest then pins the exact
commit), or move it inside the package directory.

A `dir` that looks inside can still lead outside, so the check reads the
tree of the bound commit, never the working tree (the receipt binds a
historical commit). A path dependency is accepted only when its directory,
and every directory on the way to it, is a tracked directory at that commit:
not a symlink, not a submodule (gitlink), not untracked such as `.lake/`;
and nothing under it may be a gitlink. Independently of path dependencies,
any committed symlink whose target is absolute or has a `..` component is
refused, since the build follows it out of the package. A symlink whose
target only descends stays inside, and so does any chain of them. Reading
the tree fails closed: a git error is a refusal, never an empty tree.

## Sibling packages in one repository

A manuscript repository can hold several packages side by side, for example
`lean/` for a first round and `lean-r2/` for the next. Each is registered on
its own and gated on its own receipt, and because the binding is scoped to
the package directory, commits to `lean-r2/` are never drift for `lean/`.
Register the second with `register NAME --path DIR --like OTHER`: it takes
the repository and project fields from OTHER and notes whether the toolchain
and Mathlib pin match. Prefer siblings to nesting (`register` warns about a
package directory inside another). A nested package that is registered
itself (`lean/contrib/` inside `lean/`) is not drift for the outer one: both
binding rules (and so `gate`, `gate --check`, `comparator`, `next`, `audit`,
the claims ledger and `promote`) leave out the changes under the root of
every other registered package that lies inside the outer package's
directory, as the declaration scan does. That holds only while the outer
package does not read it. The inner directory stays a build input of the
outer one, and the refusal names it with the reason, when, at X or at H, the
outer `lake-manifest.json` has a `path` package at, inside or above it (or
cannot be read), the outer `lakefile.toml` requires it by path or has a
`lean_lib`, `lean_exe` or input target whose sources lie there, the outer
`lakefile.lean` mentions its name at all (read conservatively), or a symlink
committed at X outside it resolves into it. An unregistered nested directory
is part of the outer package as before. To reuse the first package's results,
depend on it from git at a pinned rev, not by path (see above).

## Progress files live outside the package directory

Any change inside the package directory, other than `.lean-receipts/`, needs
a new receipt and a replay. That is deliberate and has no opt-out. So files
that change after every replay (a progress log, a state file, a statement
ledger, a roadmap, wave notes) belong outside the package directory, where
they are never drift:

```text
Article-X/                      manuscript repository
  PROGRESS.md                   progress log, state file, ledgers, roadmap
  .lean-dev-state.json
  STATEMENT_LEDGER.md  BOUNDARIES.md  ROADMAP.md
  verification/<wave>/          wave notes and replay transcripts
  lean/                         the package: registered local_path
    lakefile.toml  lean-toolchain  lake-manifest.json  claims.yaml
    Pkg/ ...
    .lean-receipts/             receipts (`receipt slurm` writes here)
```

When the package is its own repository checked out inside the manuscript
repository (as `lean/` above), the progress files go in the manuscript
repository beside it. A companion repository that holds both keeps the Lake
package in a subdirectory, registers that subdirectory as `local_path`, and
keeps the progress files at its root. `claims.yaml` stays inside the package:
`gate` reads it at the receipt's commit. A change to a `.lean` file, even to a
docstring, always needs a new receipt.

## Where evidence lives

Receipts and logs are copied into `<repo>/.lean-receipts/` by `gate` and
`comparator` (never committed by the tool; you commit them). The registry
stores only the relative paths; `promote` re-reads the bytes, and refuses
unless the receipts and every comparator log are committed at HEAD unmodified
and HEAD is contained in `origin/<branch>` (judged on local refs; nothing is
fetched). An
[index entry](index-catalog.md) keeps verbatim copies of the receipts (not
the logs) and `index check --clone` re-derives them at the pin, so the logs,
the lower-tier receipt's sealed verify log among them, must be committed at
the pin or an evidence-only descendant.

`lean-pkg formalization` reports the receipts under `status.evidence` of the
package's `formalization.yaml` (commit, gate receipt, comparator receipt) and
lists every tracked comparator configuration under `status.main_results`; see
[formalization.yaml](formalization.md).

### Checking a published package's receipts (`receipt check`)

`gate`, `comparator` and `promote` read the author's registry record. A
reader who has only the public repository runs the same validators with
`receipt check`, which reads no registry, opens no network connection (unless
`--corroborate` asks GitHub about a GitHub Actions run) and never runs Lean:

```bash
git clone https://github.com/OWNER/REPO && cd REPO
lean-pkg receipt check --repo . --commit <X>              # X: the page's `git checkout` commit
lean-pkg receipt check --repo . --commit <X> --json       # every check with its verdict
```

It clones `--repo` privately (local transport only), checks out the published
ref (`--at REF`, default HEAD) and reads everything from git there and at X;
the working tree of `--repo` is never read or changed. It checks:

| Check | What passes |
|---|---|
| `receipts` | at least one lower-tier receipt tracked under `.lean-receipts/` at REF binds X; a receipt file named for X that binds another commit fails |
| `receipt <file>` | each `*.json` directly under `.lean-receipts/` whose name starts with X's 12-character prefix is a receipt that binds X; otherwise it fails, unless it is one of the comparator runner's own records (see the naming rule below), which is `skip` |
| `opt-in` | only when `lean-pkg-binding.yaml` is committed at X (or at REF): the author's docs-only opt-in, read at X and nowhere else. `pass` when it opts in and is applied; `skip` with the reason when it says `false`, does not validate (the problem and the key are named), is ignored with `--evidence-only`, or exists only at REF (added after X: it grants nothing) |
| `binding` | REF is X or an evidence-only descendant of it, with `gate`'s `formalization.yaml` exemption (below); also a docs-only one ([Docs-only descendants](#docs-only-descendants-opt-in)) when `lean-pkg-binding.yaml` at X opts in (the default), or, for a package without the file, with the referee's `--docs-descendants` |
| `lower <receipt>` | `gate`'s validator: every receipt key, the binding, `lean_toolchain` and `mathlib_rev` against `lean-toolchain` and `lake-manifest.json` at X, no path dependency outside the package, `sorry_count` 0, axioms within `propext`, `Quot.sound`, `Classical.choice` |
| `... report log` | `report_sha256` is the SHA-256 of the committed redacted log (or of its `.gz`, decompressed); a missing log fails |
| `... evidence files` | `manifest_sha256`, `artifacts_manifest_sha256`, `unit_properties_sha256` against the files they name, when present; `job_stdout_sha256` is not checkable (the job's stdout is not published) |
| `... sacct seal` | only when the receipt has a `slurm_sacct` block ([`--seal-sacct`](#sealing-the-sacct-record---seal-sacct)): shown (job, window, record); the validator of `lower <receipt>` already failed it unless the sealed record is committed at REF and still hashes and parses to the block |
| `... ci` | only when the receipt has a `ci` block (a GitHub Actions run): shown (the run, its attempt, repository, event and job, at level 1); the validator of `lower <receipt>` already failed it unless every level-1 rule holds. `... ci workflow file`: the workflow file at `ci.workflow_sha` rehashed (`skip` when that commit is not in the clone). A receipt with a `gha-` job id and no block: `skip` (it backs no compute job). With `--corroborate`: `... ci level 2 CHECK`, one row per level-2 check, and `... ci level` ([level 2](#corroborating-the-run-level-2---corroborate)). With `--attested`: `... ci level 3 CHECK` rows and `... ci level`, which then needs level 3 ([level 3](#attesting-the-run-level-3---attested)); without it, a receipt whose block names a bundle gets a `... ci attestation` skip row |
| `... container` | only when the receipt has a `container` key: shown (engine, digest, image ref); a malformed one fails; the digest is not re-derivable (the image is not published) |
| `... claim axioms` | only when the receipt has a `claim_axioms` key: re-derived from the committed sealed log against `claims.yaml` at X (every claim checked, none missing, no `sorryAx`, no axiom in the log's `#print axioms` output that the walk did not find) and equal to the key |
| `claims` | `claims.yaml` at X passes the claims/1 schema and the declaration check `gate` runs |
| `comparator <receipt>` | `gate`'s validator: the exact set of configurations tracked at X, each one's SHA-256, theorem names and sign-off, each log's SHA-256 and PASS line, the lower tier's commit |
| `... olean manifest` | the receipt's `olean_manifest` names the toolchain and `lake-manifest.json` of X (the manifest file itself is not published) |
| `claimed theorems` | every `reusable` theorem or lemma claim at X is named by a comparator configuration at X: by its `judged_as` when set (that exact name), else by the naming rule; any `judged_as` that names no configured theorem, or whose `decl` is not declared in its file, fails whatever the claim's status ([explicit mapping](comparator.md#how-a-theorem-name-maps-to-a-claim)) |
| `hypotheses` | only when `claims.yaml` at X uses `hypotheses`, `discharges` or `witness`: the discharge states recomputed from the sealed log (see [below](#the-hypotheses-check-of-receipt-check)) |
| `coverage` | `coverage.yaml` at REF passes `coverage check`, R11 included: each compared theorem is the declaration of a claim a row names, or of a claim `claims.yaml` marks `internal` or `reusable`. Its first warning is appended to the detail, and so is the first unlisted assumption (proposal 0003, open question 7: an assumption a mapped theorem takes, per the `hyp-decl` lines of the sealed log of the lower-tier receipt that binds X, that neither its claim's `hypotheses` nor its row's inputs name; [Unlisted assumptions](page.md#unlisted-assumptions)), with how many more there are; a warning never fails the check |
| `page: ...` | the README page block at REF states X, the pins of X, each receipt row's path, commit and SHA-256 as committed (the *Receipts* table; *Evidence* on a page written before 0.11), and the receipts' sorry count, axioms and comparator counts |

A check that does not apply (no `coverage.yaml`, no page block, no olean
manifest) is `skip`, with the reason. Exit 0 only when no check fails, 1
otherwise, 2 on a usage error. Re-running Lean is not part of it: see
[Re-verify a page yourself](trust-model.md#re-verify-a-page-yourself).

#### The hypotheses check of `receipt check`

Stage H4 of [proposal 0003](proposals/0003-conditional-claims-and-discharge.md). When `claims.yaml` at X
uses `hypotheses`, `discharges` or `witness` ([conditional claims](lifecycle.md#conditional-claims)),
`receipt check` reads the [hyp-probe/1 section](#hypotheses-section-hyp-probe1) of the sealed log of the
lower-tier receipt that binds X and recomputes the discharge states by the claims ledger's rule: at the
promote stage when the comparator tier passed in this run (a hypothesis is discharged only through a
corollary compared in that build), else at the gate stage, where nothing is discharged. It prints, for
example:

```text
  PASS hypotheses: 2 conditional claim(s); discharged Hyp.A (demo/main-of-b); outstanding Hyp.B
```

It fails on any failed-class code (`hypothesis-not-in-type`, `hypothesis-inadmissible`,
`discharge-type-mismatch`, `witness-type-mismatch`, each named with its claim), on a sealed log that is not
readable, and on a log without a complete section (a verify script without the probe: regenerate it and
re-gate). Open-class codes (`hypotheses-unchecked`, `discharge-not-compared`) do not fail the check; the
detail lists them as "not judged". It is `skip` when no lower-tier receipt binds X. `--json` gains
`hypotheses` {stage, checked, conditional, discharged [{decl, claim, corollary, proof}], outstanding, failed,
open, claims}. The trust tier the summary line names is unchanged: it grades the receipts, not the
hypotheses. A package whose claims use none of the keys gets no row and no `hypotheses` key, so its output
is byte for byte what it was.

**Which descendants bind: the author's opt-in, or the referee's choice.**
A published page is committed after the evidence, so the published ref is
usually a docs-only descendant of X, and the `binding` check passes only
under the docs-only rule. `receipt check` takes that rule from the package
itself: `lean-pkg-binding.yaml` committed at X
([Docs-only descendants](#docs-only-descendants-opt-in)), read at X only,
exactly as `gate` reads it for the author. For a package with the file the
referee passes no flag:

```text
  rule: evidence-only or docs-only descendants (docs-only: the author's opt-in, lean-pkg-binding.yaml committed at 3f2a9c1e0b7d; --evidence-only to refuse them)
  ...
  PASS opt-in: lean-pkg-binding.yaml at 3f2a9c1e0b7d opts in to docs-only descendants (build_inputs: 0 glob(s))
  PASS binding: docs-only descendant of 3f2a9c1e0b7d (1 non-build file(s): README.md; opted in at 3f2a9c1e0b7d by lean-pkg-binding.yaml)
```

The `binding` line lists the paths that changed after X; read it, since a
`pass` there does not mean that nothing changed. The rule never admits a
build input (`*.lean`, the lakefile, `lake-manifest.json`, `lean-toolchain`,
the file's own `build_inputs`, the files the receipt's checker names) or any
change to `lean-pkg-binding.yaml` itself. The two flags, mutually exclusive
(both at once is a usage error, exit 2):

- `--evidence-only` ignores the committed opt-in: only an evidence-only
  descendant binds, the `opt-in` check is `skip` (`ignored: --evidence-only`)
  and the validators apply the same rule.
- `--docs-descendants` is for a package **without** the file (one whose
  author opted in only in a registry, which the referee cannot read): the
  docs-only rule is then the referee's choice, and the result says so
  (`docs-only accepted by the referee: --docs-descendants`, and
  `(accepted with --docs-descendants)` on the `binding` line). A file at X
  that says `false` or does not validate is the author's committed choice
  and overrides the flag: the `opt-in` check and the `binding` refusal say
  `--docs-descendants is overridden`.

A package with no file at X and a referee with no flag get the evidence-only
rule, and the output is the one lean-pkg printed before the file existed.
`--json` keeps `docs_descendants` (true whenever the docs-only rule was
applied) and adds `evidence_only` and `opt_in`
(`{source, commit, path, build_inputs, file, problems}`), with `source`
`committed`, `referee` or null
and `file` `absent`, `true`, `false` or `invalid`; `opt_in` is null when no
file is at X and the evidence-only rule applied.

**Toolchain advisories.** A receipt made on a Lean release with a known
kernel or runtime soundness bug is weaker evidence than one made on the
release that fixed it. lean-pkg ships a dated list of such releases,
[`toolchain-advisories.yaml`](../src/lean_pkg/data/toolchain-advisories.yaml)
(schema `lean-pkg-toolchain-advisories/1`), each entry naming the affected
releases, the fixed release and its primary sources (the Lean release notes,
the lean4 issue and pull request). When the receipts' `lean_toolchain` (for
`palomar check`, `lean-toolchain` at the commit) is on it, `gate`,
`gate --check`, `receipt check` and `palomar check` print one line per
matching entry:

```text
WARN: toolchain advisory lean-v4.32.1-kernel-opaque-fvars: leanprover/lean4:v4.32.0 has a known Lean soundness bug, fixed in v4.32.1; https://lean-lang.org/doc/reference/latest/releases/v4.32.1/ (a warning, not a refusal; a receipt made on v4.32.1 or later is stronger evidence)
```

(`gate` on stderr; `receipt check` and `palomar check` in their report, after
the verdict line). `--json` gains `toolchain_advisories`: one object per
match with `id`, `toolchain`, `summary`, `fixed_in`, `links` and
`date_added`, an empty list when none matches. It is never a refusal and
never changes a verdict or an exit code: the proofs may well be sound, and
the comparator tier's independent kernels catch several of these bugs. The
verification page adds a line under *How this was checked* naming the entry
and linking its release notes (`page --write`). Advisory lines never count
towards staleness: `page --check` (and `publish`'s page line) compares the
block, `verification.md` and `coverage.md` without them (an `--html` file is
current when it matches the render with or without them), so a page written
before an entry existed stays current. It prints one non-failing
`NOTE: toolchain advisory ID applies; the next page --write will show it`
per entry the block does not show yet, and the page `--json` lists the
entries that apply in `toolchain_advisories[]`. To lose the warning, rebuild on the
fixed release (or later) and re-gate. A release matches when it sorts below
the entry's `affected.below` (an rc sorts before its release), or is one of
`affected.also` (release candidates of the next line cut before the fix was
backported); a `nightly-YYYY-MM-DD` toolchain matches when dated on or before
`affected.nightlies_through`. Channel names (`stable`), pull-request
toolchains and other strings match nothing.

**`formalization.yaml` after X.** An evidence commit has to refresh
`formalization.yaml`: its `status.evidence` cites the receipt, so the file
cannot be inside the commit the receipt binds. `gate` admits that change in an
evidence-only descendant when only the file's derived keys changed (the keys
`lean-pkg formalization` regenerates: `version`, `project.name`,
`project.license`, `automation.notes`, `status.sorry_count`, `status.axioms`,
`status.evidence`, `status.main_results`, and `alignment`), compared as YAML
data. None of them is read by the build, so they cannot change what was
verified. `receipt check` applies the same rule with no registry, to the one
path it can know from the repository: `formalization.yaml` at the package
root (the renderer's default). The file must be tracked at X (a
`formalization.yaml` first committed after X is never exempt), and a change
to any other key (`project.description`, `fidelity`, a hand-written
`acknowledgements` line) fails the binding. When the exemption was needed,
the `binding` line says so (it ends with `exemption applied: ...`), an
`exemption:` line follows the rule line, and `--json` lists it under `exemptions`. A package whose registry
records another `formalization_yaml` path gets the strict reading for that
file here: commit it at the default path, or commit `lean-pkg-binding.yaml`
(the docs-only rule then applies by default).

**Naming rule for `.lean-receipts/`.** Every `*.json` file directly under
`.lean-receipts/` whose name starts with the bound commit's 12-character
prefix must be a receipt that binds that commit: a lower-tier receipt
(`sorry_count` and `axioms`) or a comparator receipt (`schema`
`comparator-receipt/N`). The only exception is a record the comparator runner
itself writes, identified by its exact `schema`: `comparator-stages/1`
(`stages.json`), `olean-manifest/1`, `comparator-attempt/1`,
`comparator-partial/1`, `comparator-slot/1` and `comparator-estimate/2`.
Such a file is listed as `skip` (`not a receipt: ...`) and under `skipped_records` in `--json`, and only when it is not
receipt-shaped: a file with `sorry_count` and `axioms` is checked as a
receipt whatever its `schema`. Any other JSON named for the commit (no
`schema`, an unknown one, a receipt schema this version cannot read, or
invalid JSON) fails. Absence of a field is never a reason to skip, because
a truncated or hand-edited receipt looks exactly like that. Keep other data
under a name that does not start with the commit prefix, under another
extension (`.txt`, `.log`, `.sha256`), or outside `.lean-receipts/`. `gate`
reads only the receipt paths its record names, so the rule does not change
what it accepts.

### Sealed logs and whitespace checks

A receipt binds each log by its sha256, so a committed log must keep its
bytes exactly. Checker output can contain lines of only spaces, which
`git diff --check` (and editors or hooks that strip trailing whitespace)
flag. Never normalize a sealed log: the receipt would no longer match it.
Narrow the whitespace check instead, for example in CI:

```bash
git diff --check origin/main...HEAD -- . ':(exclude).lean-receipts/'
```

lean-pkg does not write a `.gitattributes` (such as `*.log -whitespace`) for
you: `gate` treats a changed `.gitattributes` as a build input, so adding one
would itself require a new gate. Add it yourself, before gating, if you prefer
it to a pathspec.

### Restoring preserved evidence

Two lookup rules apply, and they differ on purpose:

- **The redacted verify log** of a lower-tier receipt (`report_sha256`) is
  found beside the receipt file, in the package's `.lean-receipts/`, or
  tracked there at HEAD. An archived receipt with its log next to it checks
  wherever the pair lives.
- **Comparator logs** resolve relative to the package checkout only (the
  registered `local_path`, or `--repo DIR` for `--check`): each
  `configs[].log` is `.lean-receipts/<commit12>-comparator-<cfgname>.log`
  under that checkout, never beside the comparator receipt. A log that is
  not there is refused as `comparator log missing: ...`, naming the
  checkout and the absolute path tried.

So evidence preserved outside the checkout (a paper repository's evidence
folder, a backup) has to be put back before `gate --check` or
`comparator --check` passes. Restore it; never rerun or reseal. This copy uses only what
the comparator receipt records, refuses a file whose bytes differ from its
`log_sha256`, and never overwrites a file already at the target:

```bash
python3 - PRESERVED/<commit12>-comparator.json PRESERVED PKG <<'EOF'
import hashlib, json, pathlib, shutil, sys
receipt, src, repo = json.loads(pathlib.Path(sys.argv[1]).read_text()), *map(pathlib.Path, sys.argv[2:4])
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
bad = 0
for c in receipt["configs"]:
    rel, want = c["log"], c["log_sha256"].lower()
    if not rel.startswith(".lean-receipts/") or ".." in rel.split("/"):
        print("REFUSED (log path outside .lean-receipts/):", rel); bad = 1; continue
    s, d = src / pathlib.PurePosixPath(rel).name, repo / rel
    if not s.is_file() or s.is_symlink() or sha(s) != want:
        print("REFUSED (preserved copy missing or not the receipt's bytes):", s); bad = 1; continue
    if d.exists():
        print("present" if d.is_file() and sha(d) == want else "REFUSED (target differs):", d)
        bad |= not (d.is_file() and sha(d) == want); continue
    d.parent.mkdir(exist_ok=True); shutil.copyfile(s, d)
    print("restored" if sha(d) == want else "REFUSED (copy differs):", d); bad |= sha(d) != want
sys.exit(bad)
EOF
```

`PRESERVED` is the folder holding the comparator receipt and its logs (flat,
by file name); `PKG` is the package checkout the check reads (the registered
`local_path`, which is the package directory, not necessarily the repository
root, or the `--repo DIR` you pass). Then rerun
`lean-pkg gate NAME --check --receipt ... --comparator ...`, which rehashes
every log itself: the copy's own checks are a convenience, the validator is
the judge. A log that was preserved with different bytes (re-encoded,
whitespace-stripped, truncated) cannot be restored; only a new comparator
run can replace it.

## Recovering an interrupted campaign (read-only)

A verification campaign that stopped part-way leaves several frozen source
commits (candidates), an evidence-only descendant for some of them, failed
local attempts, and perhaps a job still queued. For one checkout,
`lean-pkg next NAME --repo DIR` names the next command and
`lean-pkg gate NAME --check --repo DIR` re-validates the recorded receipts;
both read the registry record. Across several checkouts and collected job
directories, the existing read-only commands compose into a recovery report.
Nothing below resubmits a job, deletes a file, writes the registry or a
checkout, or says anything about whether the mathematics is right: the only
files written are the report's own, in `$OUT`. Whether a statement says what
the paper says is the comparator tier and its sign-off
([What each artifact certifies](trust-model.md#what-each-artifact-certifies),
[the explicit mapping](comparator.md#how-a-theorem-name-maps-to-a-claim)),
not something this report infers.

Name the inputs explicitly; nothing outside the lists is read:

```bash
CANDIDATES=("../pkg-a src/try-1" "../pkg-a src/try-2" "../pkg-b HEAD")   # "PACKAGE-DIR REV" per frozen candidate
CHECKOUTS=(../pkg-a ../pkg-b ../pkg-evidence)    # package directories that may hold evidence commits
JOBDIRS=(../collect/attempt-1 ../collect/attempt-2)  # collected job files: verify-<J>.log, .out, .err
OUT=$(mktemp -d)                                 # the report; the only directory written
```

**1. Candidate to evidence links.** An evidence commit for candidate C is
a descendant of C that adds a receipt named for C (`<C12>-<job>.json`,
the [stored name](#lower-tier-receipt-schema)). `git log` finds them;
`git merge-base --is-ancestor` confirms each link:

```bash
for cand in "${CANDIDATES[@]}"; do
  read -r cdir rev <<<"$cand"
  c=$(git -C "$cdir" rev-parse --verify "$rev^{commit}") || continue
  found=0
  for d in "${CHECKOUTS[@]}"; do
    git -C "$d" cat-file -e "$c^{commit}" 2>/dev/null || continue
    for e in $(git -C "$d" log --branches --tags --remotes --format=%H --diff-filter=A -- ".lean-receipts/${c:0:12}-*.json"); do
      git -C "$d" merge-base --is-ancestor "$c" "$e" && { echo "$c $e $d" >> "$OUT/links.txt"; found=1; }
    done
  done
  [ "$found" = 1 ] || echo "$c $cdir" >> "$OUT/no-evidence.txt"
done
```

`git -C DIR branch -a --contains C` lists the branches that carry a
candidate. A candidate in `no-evidence.txt` has no committed receipt in any
listed checkout: its job is pending, failed or never collected (step 3).

**2. Validate each link.** `receipt check` runs the gate's own validators
from git alone (no registry, no network, no Lean), at the evidence commit:

```bash
while read -r c e d; do
  lean-pkg receipt check --repo "$d" --commit "$c" --at "$e" --json > "$OUT/check-${c:0:12}-at-${e:0:12}.json"
done < "$OUT/links.txt"
```

A package that committed `lean-pkg-binding.yaml` at the commit gets the
docs-only rule without a flag ([Docs-only descendants](#docs-only-descendants-opt-in));
add `--docs-descendants` only for a package that opted in in a registry
alone (`--evidence-only` asks for the strict rule), and
`--at TIP` (a branch tip after the evidence commit) to ask whether a later
tip still carries the receipts. The job ids the validated receipts record
are in their file names (`slurm-<J>`,
`systemd-user-<unit>-<InvocationID>-<host label>`):

```bash
while read -r c e d; do git -C "$d" ls-tree --name-only "$e" -- .lean-receipts/ | grep "/${c:0:12}-.*\.json$"; done < "$OUT/links.txt"
```

**3. Job files and live references.** For each collected Slurm job, ask
Slurm for its state and preflight its files; both are read-only, and
`receipt slurm --check` writes nothing:

```bash
for j in "${JOBDIRS[@]}"; do
  for log in "$j"/verify-*.log; do
    [ -e "$log" ] || continue
    J=${log##*/verify-}; J=${J%.log}
    c=$(sed -n 's/^commit: *//p' "$log" | head -n 1)      # the commit the job says it verified
    d=$(for x in "${CHECKOUTS[@]}"; do git -C "$x" cat-file -e "$c^{commit}" 2>/dev/null && { echo "$x"; break; }; done)
    squeue -h -j "$J" -o '%i %T %M %R' > "$OUT/squeue-$J.txt" 2>/dev/null       # empty once the job left the queue
    sacct -j "$J" --format=JobID,State,ExitCode,Elapsed,TotalCPU -P -n > "$OUT/sacct-$J.txt" 2>/dev/null
    S=(); [ -s "$OUT/sacct-$J.txt" ] && S=(--sacct-file "$OUT/sacct-$J.txt")   # no Slurm here: state not checked
    lean-pkg receipt slurm --check --repo "${d:-.}" --receipt-commit "$c" --job "$J" "${S[@]}" \
      --log "$log" --stdout "$j/verify-$J.out" --stderr "$j/verify-$J.err" --json > "$OUT/job-$J.json"
  done
done
```

Add `--artifacts DIR` for a job run with the artifact seal. A job still in
`squeue` has nothing to collect yet; collect only after `sacct` reports it
`COMPLETED` with `0:0` ([the collection barrier](#recollecting-a-finished-job)).
On a host without Slurm, save the `sacct` line on the cluster and pass the
file. For a systemd unit (`systemd-user:<unit>:<InvocationID>@<label>`),
the live reference is read with

```bash
systemctl --user show "$UNIT" -p Id,LoadState,ActiveState,SubState,Result,InvocationID,NRestarts
```

`LoadState=not-found` means the unit was collected; a receipt can then
only be written from a properties file captured while it was loaded
([A unit that has already run](#a-lower-tier-receipt-from-a-systemd-unit)).
`receipt systemd` has no `--check` mode: its receipt is judged after it is
written, by `receipt check` and `gate --check`, like any other.

**4. Classify.** This script reads the JSON files of steps 2 and 3 and
prints one line per receipt check and per job. It reads only `$OUT`,
imports nothing from lean-pkg, and never upgrades a verdict: *passes now*
is printed only when `receipt check` itself said `ok`; every other line
explains the failing checks, the worst class first:

```bash
python3 - "$OUT" <<'EOF'
"""Classify `receipt check --json` and `receipt slurm --check --json` payloads saved under OUT (read-only)."""
import json, pathlib, re, sys
# (check id, detail marker or None, class, what): the first matching rule decides; any other failing check is
# a new run. The table "Why a receipt check fails, and what it takes" in docs/receipts.md says the same.
RULES = [
    (r"lower \S+: report log", "report log missing: ", "restore", "the sealed log, byte-exact (SHA-256 = report_sha256)"),
    (r"lower \S+: report log", "mismatch", "restore", "the sealed log: the committed copy is not the receipt's bytes"),
    (r"lower \S+: claim axioms", "sealed verify log is not readable", "restore", "the sealed log"),
    (r"lower \S+: evidence files", "lake-manifest.json", "new-run", "manifest_sha256 is not the commit's lake-manifest.json"),
    (r"lower \S+: evidence files", None, "restore", "the artifacts.sha256 or unit.properties file the job wrote"),
    (r"lower \S+", "sacct seal record missing or changed: ", "restore", "the sealed sacct record <c12>-slurm-<J>-sacct.txt, byte-exact"),
    (r"lower \S+(: .*)?", None, "new-run", "the receipt itself: a field, a pin, sorry_count, axioms, container"),
    (r"receipts", None, "restore", "the lower-tier receipt for the commit and its sealed log, byte-exact"),
    (r"receipt \S+", None, "restore", "a file named for the commit that is not its receipt: rename it or restore the receipt"),
    (r"binding", None, "new-run", "the published ref is not the commit or an accepted descendant: check at the evidence commit"),
    (r"claims", None, "new-run", "claims.yaml is bound to the commit"),
    (r"comparator \S+", "comparator log missing: ", "restore", "the comparator log, byte-exact (Restoring preserved evidence)"),
    (r"comparator \S+", "log_sha256 mismatch", "restore", "the comparator log: the committed copy is not the receipt's bytes"),
    (r"comparator \S+(: .*)?", None, "new-run", "the comparator tier: configurations, sign-off, olean manifest"),
    (r"claimed theorems", None, "new-run", "comparator configurations are bound to the commit"),
    (r"hypotheses", "sealed verify log is not readable", "restore", "the sealed log"),
    (r"hypotheses", None, "new-run", "the hyp-probe/1 facts are sealed in the log of the commit"),
    (r"coverage", None, "restore", "coverage.yaml at the published ref (metadata, a docs-only descendant)"),
    (r"page: .*", None, "restore", "the README page block: lean-pkg page NAME --write (a docs-only descendant)"),
]
RANK = {"new-run": 2, "restore": 1}
WAITING = ("PENDING", "RUNNING", "CONFIGURING", "COMPLETING", "REQUEUED", "RESIZING", "SUSPENDED")


def receipt_line(name, p):
    where = f"{p['commit'][:12]} at {p['at'][:12]}"
    if p.get("ok") is True:
        return "passes-now", where, [f"tier {p.get('tier')}"]
    why, worst = [], None
    for c in p.get("checks", []):
        if c.get("verdict") != "fail":
            continue
        cls, what = "new-run", "unclassified: read the detail"
        for pat, marker, rcls, rwhat in RULES:
            if re.fullmatch(pat, c["id"]) and (marker is None or marker in c["detail"]):
                cls, what = rcls, rwhat
                break
        worst = cls if worst is None or RANK[cls] > RANK[worst] else worst
        why.append(f"{cls}: {c['id']}: {what}")
    return worst or "new-run", where, sorted(why, key=lambda w: -RANK[w.split(":")[0]])


def job_line(name, p):
    probs = p.get("problems", [])
    if p.get("ok") is True:
        state = any(x.startswith("✓ sacct") for x in p.get("checks", []))
        return "collect", name, ["files acceptable: write the receipt with receipt slurm --job J (same files)"] + (
            [] if state else ["job state not checked here: confirm sacct says COMPLETED 0:0 first"])
    if any(re.search(r"State=(%s)\b" % "|".join(WAITING), x) for x in probs):
        return "pending", name, ["not terminal: wait (squeue -j J); collect after COMPLETED 0:0"]
    return "new-run", name, probs[:3] + ["a partial copy fails the same way: recollect once into a fresh attempt first"]


for f in sorted(pathlib.Path(sys.argv[1]).glob("*.json")):
    try:
        p = json.loads(f.read_text())
    except ValueError:
        print(f"unreadable\t{f.name}")
        continue
    cls, where, why = (job_line if p.get("check") is True else receipt_line)(f.stem, p)
    print(f"{cls}\t{where}\t{f.name}")
    for w in why:
        print(f"\t{w}")
EOF
```

A line marked *restore* holds only when a byte-exact copy exists (its
SHA-256 is the one the receipt records) or the file is one lean-pkg
regenerates (`page --write`) or the author edits (`coverage.yaml`); a lost
sealed log or comparator log makes it a new run. Restoring is copying, never
resealing or editing a receipt ([Restoring preserved evidence](#restoring-preserved-evidence)).
After a restoration, rerun step 2: the validators decide, not the script.

**5. The next commands** (the report runs none of them):

| Line | Next command |
|---|---|
| `passes-now` | `lean-pkg gate NAME --check --repo DIR --receipt R` (author side, writes nothing), then `gate NAME --receipt R` when you decide to record it; `lean-pkg next NAME --repo DIR` |
| `restore` | copy the named file back (the script in [Restoring preserved evidence](#restoring-preserved-evidence) for comparator logs), or `lean-pkg page NAME --write`; commit in a descendant; rerun step 2 |
| `collect` | `lean-pkg receipt slurm --job J --receipt-commit C --repo DIR --log ... --stdout ... --stderr ...` (writes the receipt into the checkout), then `gate NAME --check --receipt R` |
| `pending` | nothing yet: `squeue -j J`; collect after `sacct` says `COMPLETED` `0:0` |
| `new-run` | read the detail; a new run is your decision (`lean-pkg receipt slurm --template`, or `lean-pkg verify NAME --dry-run` on a workstation) |

### Why a receipt check fails, and what it takes

Each failing check of `receipt check --json` (`checks[].id`, with
`verdict` `fail` and the reason in `detail`) falls in one of three classes.
The classes only explain: a receipt passes when `receipt check` (or
`gate --check`) says so, never because of this table.

| Check id | Reason in `detail` | Class | What it takes |
|---|---|---|---|
| any | (none failed: `ok` is true) | passes now | nothing |
| `lower R: report log` | `report log missing: ...` | restoration only | the sealed log `.lean-receipts/<c12>-<job>-verify.redacted.log` (or `.gz`), byte-exact, SHA-256 = `report_sha256`; lost: new run |
| `lower R: report log` | `report_sha256 mismatch`, `report_compressed... mismatch` | restoration only | the byte-exact log in place of the committed copy; none: new run |
| `lower R: claim axioms` | `the sealed verify log is not readable here ...` | restoration only | the sealed log, as above |
| `lower R: claim axioms` | any other | new run | the log does not support the receipt's `claim_axioms` |
| `lower R: evidence files` | `artifacts_manifest_sha256` or `unit_properties_sha256` `!= sha256 of ...` | restoration only | the `<c12>-<job>-artifacts.sha256` or `-unit.properties` file the job wrote, byte-exact |
| `lower R: evidence files` | `manifest_sha256 ... != sha256 of lake-manifest.json at X` | new run | the receipt names another manifest than the commit pins |
| `lower R` | `receipt missing required field`, `toolchain mismatch`, `mathlib mismatch`, path dependency, `sorry_count`, `axioms ... outside`, `generated_at`, `job_id` | new run | the receipt's own content; receipts are never edited |
| `lower R` | `receipt commit ... != repo HEAD` | new run (for that ref) | as `binding` |
| `lower R: container` | malformed `container` | new run | the receipt's own content |
| `lower R` | `sacct seal record missing or changed: ...` | restoration only | the sealed sacct record `.lean-receipts/<c12>-slurm-<J>-sacct.txt` ([`receipt slurm --seal-sacct`](#sealing-the-sacct-record---seal-sacct)), byte-exact, committed; lost: a new `receipt slurm --seal-sacct` run |
| `lower R` | `sacct seal: ...` (another job, a window that does not contain the run, fields that differ from the record) | new run | the receipt's own `slurm_sacct` block; receipts are never edited |
| `receipts` | `no lower-tier receipt ... binds X` | restoration only | the receipt JSON and its sealed log, byte-exact, committed after X; never produced: new run |
| `receipt FILE` | `named for X but binds Y`, `not a readable receipt` | restoration only | the file under X's name is not X's receipt: rename it (`<commit12>-<job>.json` of its own commit) or keep it outside `.lean-receipts/`, or restore X's receipt |
| `binding` | `... is not ... an evidence-only descendant` | new run (for that ref) | the receipts certify X, not the ref: check X at its evidence commit (`--at`); a ref with source changes needs its own run. A detail ending in the docs-only hint is the package's opt-in to decide |
| `binding` | `lean-pkg-binding.yaml was added after X; the opt-in is read at the bound commit only` | new run (for that ref) | the file grants nothing after X: verify a commit that contains it (or check X at its evidence commit with `--at`) |
| `claims` | claims/1 schema or declaration check | new run | `claims.yaml` is bound to X; fix it at a new commit |
| `comparator R` | `comparator log missing: ...` | restoration only | the comparator log, byte-exact ([Restoring preserved evidence](#restoring-preserved-evidence)) |
| `comparator R` | `log_sha256 mismatch` | restoration only | the byte-exact comparator log in place of the committed copy |
| `comparator R` | any other (configurations, SHA-256, sign-off, PASS line, commit) | new run | a new comparator run (the lower tier may stand) |
| `comparator R: olean manifest` | toolchain or manifest digest | new run | a new comparator run |
| `comparator R: container` | malformed `container` | new run | a new comparator run |
| `claimed theorems` | reusable claim named by no configuration, `judged_as` not backed | new run | configurations and claims are bound to X |
| `hypotheses` | `the sealed verify log is not readable here ...` | restoration only | the sealed log, as for `lower R: claim axioms` |
| `hypotheses` | a failed-class code (`hypothesis-not-in-type`, `hypothesis-inadmissible`, `discharge-type-mismatch`, `witness-type-mismatch`), or no complete hyp-probe/1 section | new run | the facts are sealed in the log of X and the claims are bound to X: fix them at a new commit, with a verify script that writes the section |
| `coverage` | `coverage check` refusal | restoration only | edit `coverage.yaml` (not a build input; commit it as a docs-only descendant) |
| `page: commit`, `page: pins`, `page: evidence`, `page: trust boundary` | the block disagrees with the receipts | restoration only | `lean-pkg page NAME --write` and commit (a docs-only descendant) |

A `skip` never fails a check and needs nothing. `lower R: evidence files`
skips `artifacts_manifest_sha256` and `unit_properties_sha256` whose file
is not committed: committing the job's file, byte-exact, adds the check.

### Will my old receipts still pass? (upgrade impact)

After upgrading lean-pkg, run the new version's `receipt check` on every
receipt already committed: it is the same validator `gate` runs, so its
verdict is the answer, and nothing is rebuilt to get it. The classes above
then separate the receipts that need only a restored file or a regenerated
page from those that genuinely need a new run.

```bash
mkdir -p "$OUT/inventory"
for d in "${CHECKOUTS[@]}"; do
  inv="$OUT/inventory/$(basename "$d").json"
  lean-pkg receipt check --repo "$d" --commit HEAD --json > "$inv"     # its receipts{} lists every receipt at HEAD
  for c in $(python3 -c 'import json,sys; p=json.load(open(sys.argv[1])); print(*sorted({r["commit"] for k in p["receipts"] for r in p["receipts"][k]}))' "$inv"); do
    e=$(git -C "$d" log -1 --format=%H --diff-filter=A -- ".lean-receipts/${c:0:12}-*.json")
    [ -n "$e" ] && lean-pkg receipt check --repo "$d" --commit "$c" --at "$e" --json > "$OUT/check-${c:0:12}-at-${e:0:12}.json"
  done
done
```

Then run the step 4 script on `$OUT` (it reads `$OUT/*.json` only, not
`$OUT/inventory/`). To see why a receipt that passed before fails now, read
the curated behaviour changes since the version that wrote it (records
start at 0.11.0; a wheel install adds `--source DIR`, a clone of the
lean-pkg repository):

```bash
lean-pkg doctor --upgrade-from 0.10.0 --json | python3 -c 'import json,sys
for b in json.load(sys.stdin)["behavior"]:
    if any(a in b["area"] for a in ("receipt", "gate", "page", "comparator")): print(b["id"], "-", b["action"])'
```

For example, 0.11.0 made a missing sealed log a refusal
(`receipt-sealed-log-required`): such a receipt is *restoration only*
when the log was kept, and the page rewrite of that release (`page --write`)
is a regenerated file, not a run. Nothing here weakens a check: no receipt
is edited, every restored file must hash to what the receipt recorded, and
`receipt check` still decides. For a registered package,
`lean-pkg gate NAME --check --repo DIR` gives the author's view of the same
receipts, with the registry's recorded paths and opt-ins.

### Which lean-pkg wrote a receipt (producer skew)

A package's evidence chain can mix lean-pkg versions: the lower-tier
receipt written by one release, the comparator receipt by another, and
`gate` or `receipt check` run by a third (a field report). Each receipt
names its writer in `producer.lean_pkg` (`receipt slurm`,
`receipt comparator`, `receipt systemd --run`). `lean-pkg status NAME` compares it,
for the two receipts the package's gate state rests on (the registry's
`gate.receipt` and `gate.comparator`, read from the checkout), with the
running lean-pkg, and `lean-pkg doctor --package NAME` runs the same check
on demand:

| Producer | Result |
|---|---|
| no `producer` key (written before receipts recorded it, or by `receipt systemd` without `--run`), or not `X.Y.Z` | info: `producer unknown`; nothing to compare |
| the running version | info; commits between releases are not compared |
| older, with a breaking upgrade-record entry in an evidence area after it | **WARN** naming the entry ids and `lean-pkg doctor --upgrade-from vPRODUCER --source DIR` (DIR: a lean-pkg clone; omit `--source` when lean-pkg runs from its own checkout) |
| older, with no such entry in between | info only: the breaking entries in other areas (the page, the CLI) are named, no warning |
| newer than the running lean-pkg | **WARN**, always: an older checker ignores evidence it does not know (lean-pkg 0.19.0 and older never check a sealed `slurm_sacct` record), and its list cannot name later releases' changes; upgrade lean-pkg to at least the producer's version before trusting `gate`, `gate --check` or `receipt check` on it |

The breaking entries come from `src/lean_pkg/data/upgrade-breaking.yaml`,
generated from `docs/upgrades/*.yaml` and shipped in the package, so a wheel
install can read it. It ships with the running lean-pkg, so every entry in
it is part of the running code: the range is (producer, running], the
running lean-pkg's own unreleased record included. The evidence areas are
the `area` components that change what a receipt holds or how it is judged:
`receipts`, `receipt slurm`, `receipt check`, `comparator receipts`,
`comparator`, `comparator (legacy mechanism)`, `stage logs`, `gate`, and
what turns evidence into credited claims: `claims`, `claims ledger`,
`claims mark`, `coverage check`, `lean-pkg-signoff.json`, `palomar check`,
`verify`. An entry counts when any component of its `area` is one of them.

The check never refuses and never changes an exit status. `status --json`
adds `producer_skew` {running, receipts[], warnings[], skew, data_problem};
each receipt row has its `role`, `producer` (or `unknown`), `direction`
(`unknown`, `same`, `older` or `newer`), `breaking[]`, `other_breaking[]`,
`level` (`info` or `warn`), `message` and the `command`. With `--json` the
WARN lines also go to stderr as `lean-pkg: WARN: producer skew: ...`.
`doctor --package NAME` prints one `producer lower-tier` and one
`producer comparator` line (`warn`, `ok`, or `n/a` when unknown) and adds
the same object as `producer_skew` to `doctor --json`.

## Publishing a package incubated beside private work

`promote` makes the whole repository public, history included. A package
that grew next to private material (unpublished drafts, approval notes,
absolute paths of a work machine) can carry it in old commits even when the
current tree is clean. The sequence:

1. `lean-pkg public-safety NAME` scans the tree and every blob and commit
   message reachable from any ref. Path names count too: every path in the
   tree and every path a commit added is checked against the private block
   patterns (the patterns file's `block:` lines and the names derived from the
   registry record; a hit is `kind: path-name`), since a receipt's file name
   carries its systemd unit's name. `receipt systemd` warns when the unit name
   holds such a name, or this machine's host or user name: name a unit after
   the package and version. Private strings specific to the package
   go in an untracked `.lean-pkg-private-patterns` (one regular expression
   per line; `allow: REGEX` exempts a public string). Hits are printed
   redacted. `promote` runs the same scan and refuses while blocking hits
   remain. Warn-only hits (the `latex-label` family and `warn:` lines) are
   printed as `WARN` lines and do not block unless `--strict` is given.
   Before a push of a branch, `--baseline origin/main` counts only what is
   new since main: history reachable from it is not scanned (much faster on
   a long history), a tree hit the same file at main also has is listed as
   pre-existing, and the exit code counts the new hits only; a tracked file
   byte-identical to its blob at REF is not read again, so only what changed
   since REF costs time. `--repo DIR`
   scans another clone for one call, with the registered checkout's
   untracked patterns file when DIR has none.
2. Fix the hits. A hit only in the tree is fixed with a commit, followed by
   a new gate, since the gate-bound commit changes. A hit in the history
   needs a history rewrite, or, simpler, a fresh-history export:
   `lean-pkg repo export NAME DIR [--remote URL] --dry-run`, then
   the same without `--dry-run`. It exports the gate-bound tree (internal
   files and the patterns file dropped) into a new repository with one
   commit, scans it, and moves the registry entry there. The commit's
   author and committer are set explicitly: `--author 'NAME <EMAIL>'`, else
   `user.name` and `user.email` of the source repository's local git config
   (`git -C SRC config user.email ...`), never the global identity; with
   neither the export refuses. An address that is not a GitHub noreply one
   (`ID+LOGIN@users.noreply.github.com`) refuses too, unless
   `--allow-author-email` says it is meant to be public, and the export's
   scan checks the identity and the commit message like the tree. The
   patterns file's `allow:` lines that the export's own scan used (to exempt
   something in the tree, the commit message or the identity), and only
   those, are carried into a committed `.lean-pkg-public-allow`, so the new
   repository's own `public-safety` still exempts the benign strings the
   export scan exempted (a fixture address under `.invalid`, a generic CI
   runner path in an archived log). An unused allow line is dropped, since
   its pattern names what it allows and so can leak; the plan counts the
   dropped lines without printing them, and when no line was used no
   `.lean-pkg-public-allow` is written. A used allow line that itself holds a
   private string refuses the export. Gate and comparator
   evidence is cleared, with a dated note keeping the old receipt paths and
   the source commit. When the publishable tree was cleaned by hand (files
   removed or edited) and is not a commit of the source repository, which
   must stay untouched, export the working tree instead:
   `lean-pkg repo export NAME DIR --from-tree SRCDIR`. It applies
   the same exclusions and scan (SRCDIR's `.gitignore` is honoured) and
   records "source commit: none (hand-cleaned tree)" in the one commit. If
   the public repository was already built by hand, adopt it as it is:
   `lean-pkg repo adopt NAME DIR [--remote URL]` scans its tree
   and whole history, refuses more than one commit unless
   `--allow-history`, makes no new commit, and relocates the entry the same
   way.
3. Run a new gate on the new commit: the lower-tier check, then
   `lean-pkg gate NAME --receipt R`. Receipts copied with `--keep-receipts`
   are provenance only, because a receipt binds one exact commit and the
   export commit is not a descendant of the old one.
4. Run the comparator on the new commit:
   `lean-pkg receipt comparator --repo DIR --prepare`, then the run, then
   `lean-pkg comparator attach NAME --receipt ...`.
5. `lean-pkg publish NAME --dry-run --public-safety`, push the new
   repository, and `lean-pkg publish NAME --yes --dry-run` (dry run first, then `--yes`).

### Paper-incubated packages

A package that formalizes an unposted manuscript leaks it through content,
not only through paths. A doc-comment such as "the bound of `lem:main_bound`"
or "Theorem 3.2 of the draft" quotes the numbering and labels of a paper that
is not public, and no path appears in it. The built-in `latex-label` family
reports the common forms as warnings: cross-reference keys (`lem:`, `thm:`,
`cor:`, `prop:`, `def:`, `eq:`, `sec:`, `rem:`, `ex:`, `fig:`, `tab:`,
`conj:`, also with `-`), `main.tex`, `\ref{`, `\eqref{`, `\cite{`, `\label{`,
`\input{`, `\include{`, `Overleaf` and arXiv identifiers. They are warnings
because a published paper may be cited legitimately.
The family is calibrated for Lean sources: a key inside a longer name
(`foo_eq_bar`, `eq_comm`), `def-eq`, `defeq`, `eq-of-...`, `ex-falso` and
other all-lowercase hyphen prose are not reported, and the summary line says
how many warnings came from `latex-label`, so you can judge whether a
package needs `allow:` lines at all.

For a package incubated beside a paper, make the paper's own identifiers
blocking. Keep `.lean-pkg-private-patterns` untracked (list it in
`.gitignore`) and give it:

```text
# the manuscript repository and its working title
block: Article-Example
block: (?i)example working title
# the manuscript's label prefixes, and any paper-specific identifiers
block: \b(lem|thm|prop|cor|eq|sec):
block: \bmain\.tex\b
block: SpecialConstantName
# what the public tree may say
allow: arXiv:2401\.01234
```

A bare line is blocking, as before; `block:` says so explicitly, and
`warn: REGEX` adds a warn-only pattern.

Any of the three tags takes a path scope, `TAG: GLOB: REGEX`, which applies
the line only to files whose package-relative path matches GLOB (`*` and `?`
within a path segment, `**` across directories; a GLOB without `/` matches
the file name at any depth; a trailing `/` matches everything under that
directory). Scoped lines never apply to commit messages. A package whose
documentation quotes the built-in patterns on purpose can then allow them
there and nowhere else:

```text
# docs/ explains the private-path rules, so it quotes them
allow: docs/**: ^(?:approvals/|notes/|TODO-private)$
# the test fixtures carry the working title on purpose; nothing else may
allow: tests/fixtures/**: (?i)example working title
```

Theorem numbers quoted from an
unposted manuscript ("Lemma 4.1 of the paper") are a leak even without a
label or a path; add a `block:` line for the phrasing you use, or rewrite
those doc-comments to state the result itself.

Then run `lean-pkg public-safety NAME --strict` before
`lean-pkg repo export NAME DIR`: under `--strict` every warning is
blocking, so the run exits 0 only when nothing manuscript-shaped is left.
`repo export` itself refuses only on blocking hits and lists the
warnings in its plan.

public-safety is necessary, not sufficient: a second release audit found two
comment-only paper-specific leaks (provenance and proof-narrative wording)
that no pattern can catch. Keep an independent human-style read of comments
and docstrings before adopting the public tree.

### Before freezing a public candidate

A field report: a public candidate was about to be frozen from private
history. A read-only review found 113 references to the project's private
working citations in each of five ancestor commits, yet
`lean-pkg public-safety NAME --history --strict` reported 0 hits, and the tree
at HEAD was clean. The built-in patterns know generic private strings (home
paths, internal directories, e-mail addresses, LaTeX-label shapes, the
record's own agent and host names); they cannot know a project's own terms.
Before freezing a candidate made from private history:

1. Write the project's own terms into `.lean-pkg-private-patterns` as
   `block:` lines. The kinds that matter: private citation-key prefixes and
   key formats, internal note and review file names or directories, reviewer
   and agent handles, private repository names and working titles. Write
   them as regular expressions that match the family, not as a list of
   every string, and never quote the strings themselves in public
   documentation or issues; the shapes below are placeholders:

   ```text
   # private citation keys of the working bibliography
   block: \b<key-prefix>[a-z]+:[0-9]{2}:
   # internal review and note files, by name
   block: (?i)\b<internal-review-file>\b
   # reviewer and agent handles
   block: \b(?:<handle-1>|<handle-2>)\b
   # private repositories and working titles
   block: (?i)<private-repo-name>|<working-title>
   ```

2. Run `lean-pkg public-safety NAME --history --strict` and read the whole
   report, including `skipped[]` (`--json`) or the `skipped:` lines: a file
   or blob listed there was not scanned in full, so its content is not
   covered by the verdict. Gzip files and blobs are decoded and their
   decoded content scanned (`decoded:` lines, JSON `decoded[]`; a hit
   inside one reads `path (decoded):LINE`), so a `.gz` report or log needs
   no `allow:` line for chance matches in its compressed bytes; one that
   could not be decoded in full (corrupt, truncated, over `--gzip-limit`,
   default 512M) is a blocking `unscanned` hit until you raise the limit or
   allow it explicitly. A `.tar.gz` is decoded but not unpacked: its tar is
   scanned through its printable runs.
3. Treat 0 hits as "none of the patterns matched", not as "no private
   content". When the patterns file has no blocking line the report says
   so (`note: no project-specific patterns: built-ins only`, JSON
   `builtins_only: true`). Sample-check the history with the project's own
   key formats before trusting the result, for example
   `git log --all -p | grep -cE '<your-key-regex>'` for content and
   `git log --all --format=%B | grep -cE '<your-key-regex>'` for commit
   messages. A non-zero count with 0 scan hits means a pattern is missing.
4. When the history holds private material, do not try to clean it commit by
   commit: prefer `lean-pkg repo export NAME DIR` (one fresh commit
   of the gate-bound tree, or of `--source-commit SHA`) or, for a tree cleaned
   by hand, `--fresh-repo DIR --from-tree SRCDIR`. The export is scanned with
   the source checkout's patterns file. After the export the registry entry
   points at DIR, which has no patterns file (the export drops it), so copy
   the file into DIR, keep it out of git there (`.git/info/exclude` or
   `.gitignore`), and run `lean-pkg public-safety NAME --history --strict`
   again on the fresh repository.
5. Keep `.lean-pkg-private-patterns` itself out of the published tree. It
   lists the private strings: when it is tracked, `public-safety` reports a
   blocking `patterns-file` hit and a `WARN` naming the fix
   (`git rm --cached .lean-pkg-private-patterns`, then add it to
   `.gitignore`), and `repo export` never exports it. A copy left
   in an old commit is a history hit like any other.

Next: [The comparator tier](comparator.md).
