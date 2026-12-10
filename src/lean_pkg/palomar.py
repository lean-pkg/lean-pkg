# lean-pkg palomar -- build a Palomar submission bundle (no network)
"""`lean-pkg palomar prepare NAME [--out DIR] [--dry-run] [--json]` (#22.3): collect what a manual
Palomar submission needs into one directory, check it, and record that it was built. Bundle only:
lean-pkg makes no HTTP request and submits nothing; the README is the staged handoff checklist.

The bundle (default `<checkout>/.lean-receipts/palomar-<HEAD12>/`):

- `formalization.yaml`: rendered by the formalization renderer, schema-valid (placeholders warn);
- `configs/<path>`: every comparator configuration tracked at HEAD, byte-identical, and the headline
  configuration (headline.py) when one is declared: Palomar takes exactly one configuration per
  submission and any repository path, so README.txt names the headline one for the main-results
  entry and says the others are submitted separately;
- `receipts/<file>`: the recorded gate and comparator receipts, validated against HEAD (bound to it
  or to an ancestor whose difference is evidence only);
- `README.txt`: the staged handoff checklist (#402): static readiness (what lean-pkg checked, not
  Palomar's full preflight), the pinned full preflight, the approval fields, intake through the live
  agent contract, editorial review, registration on the user's decision, and the `record` command;
- `MANIFEST.sha256`: `sha256  path` for every other file (`sha256sum -c` checks it).

Refusals (exit 1, nothing written): a missing receipt, a receipt not bound to HEAD, no consent
recorded, a render that fails the schema, any error-severity gap `palomar check` finds at HEAD (each
listed; its warn gaps are warnings, never a refusal), blocking public-safety hits in the bundle, an
existing target. The event `palomar-prepared` {commit, bundle, bundle_sha256} (the sha256 of
MANIFEST.sha256) goes to history and the event log. `--dry-run` runs every check and prints the
plan; it writes nothing.
"""

from __future__ import annotations

import hashlib
import os
import pathlib
import shutil
import tempfile

from . import gate as gate_mod
from . import core

PALOMAR_URL = "https://palomar-registry.org/"
PALOMAR_SUBMISSION_URL = "https://github.com/PalomarRegistry/PalomarSubmission"
# Palomar's live agent contract: intake, proof and cleanup are linked, never copied (they change; #402).
PALOMAR_AGENT_CONTRACT_URL = "https://submit.palomar-registry.org/llms.txt"
# The full mechanical preflight; its PalomarSubmission commit is pinned by the user, from the live contract.
PALOMAR_PREFLIGHT_WORKFLOW = "PalomarRegistry/PalomarSubmission/.github/workflows/submission.yml"
PALOMAR_EXECUTION_PROFILE = "palomar-standard-v1"
HANDOFF_STAGES = ("static-readiness", "full-preflight", "approval", "intake", "editorial-review",
                  "registration", "record")
EVENT = "palomar-prepared"


def _write(root: pathlib.Path, rel: str, data: bytes) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


def config_path(configs: list[str], headline: str | None) -> str:
    """The configuration a submission names: the headline one, else the first tracked one."""
    return headline or (configs[0] if configs else "comparator.json")


def handoff(pkg: dict, head: str, configs: list[str], headline: str | None) -> dict:
    """The staged handoff checklist as data (#402; JSON `handoff`, additive): the README's stages."""
    return {"stages": list(HANDOFF_STAGES),
            "approval_fields": {"repository": pkg.get("repo"), "commit": head,
                                "comparator_config_path": config_path(configs, headline),
                                "authorization_relationship": None},
            "agent_contract": PALOMAR_AGENT_CONTRACT_URL,
            "full_preflight": {"workflow": PALOMAR_PREFLIGHT_WORKFLOW, "mode": "full",
                               "execution_profile": PALOMAR_EXECUTION_PROFILE}}


def readme_text(pkg: dict, head: str, configs: list[str], files: list[str], placeholders: list[str],
                headline: str | None = None) -> str:
    """README.txt: a staged handoff checklist (#402). lean-pkg did stage 1; the rest are the user's and
    Palomar's, in order. Intake and its proof are linked to the live agent contract, never copied."""
    from . import __version__
    name = pkg["name"]
    repo = pkg.get("repo")
    cfg = config_path(configs, headline)
    others = [c for c in configs if c != cfg]
    lines = [
        f"Palomar submission bundle for {name} at commit {head}",
        f"Built by lean-pkg {__version__} on {core.now_iso()}. Nothing was submitted: lean-pkg makes no",
        "network request and does none of the steps below (consent, sign-in, intake, registration).",
        "Work through the stages in order; each one needs the one before it.",
        "",
        "1. Static readiness (done by lean-pkg)",
        "   lean-pkg checked, at the commit above: palomar check (no error gap), the gate and",
        "   comparator receipts (bound to that commit), and public-safety on this bundle.",
        "   This is NOT Palomar's full preflight: lean-pkg read files and built nothing.",
        f"   Make sure commit {head} is pushed to the public repository {repo}.",
        "   Check this bundle: sha256sum -c MANIFEST.sha256 (run inside this directory).",
        "",
        "2. Full mechanical preflight (before intake)",
        f"   Run the reusable workflow {PALOMAR_PREFLIGHT_WORKFLOW}",
        f"   with mode: full and execution_profile: {PALOMAR_EXECUTION_PROFILE}, on the repository,",
        "   commit and configuration of stage 3. Pin `uses:` and `pipeline_commit` to the same full",
        "   PalomarSubmission commit: the one the live agent contract (stage 4) names.",
        "   A local lake build, a repository CI job or a standalone comparator run (lean-pkg's",
        "   comparator receipt included) is not equivalent. Continue only on status: pass.",
        "",
        "3. Approval: show the user these fields before intake",
        f"     repository: {repo}",
        f"     commit: {head}",
        f"     comparator_config_path: {cfg}" + ("   (headline: the paper's main results;" if headline else ""),
    ]
    if headline:
        lines += ["       formalization.yaml status.main_results lists its theorems)"]
    lines += ["     authorization_relationship: (the user states it; Palomar records it permanently)",
              "   Go on only on the user's explicit agreement to all four."]
    if others:
        lines += ["   Palomar takes one configuration per submission: submit each other one separately,",
                  "   through every stage from 2:"]
        lines += [f"     {c}" for c in others]
    lines += [
        "",
        "4. Intake, proof and cleanup",
        f"   Follow Palomar's live agent contract: {PALOMAR_AGENT_CONTRACT_URL}",
        "   It describes intake, the proof of write access and the cleanup after it. They change,",
        "   so they are not copied here.",
        f"   Registry: {PALOMAR_URL}",
        f"   Submission layout: {PALOMAR_SUBMISSION_URL}",
        "",
        "5. Editorial review",
        "   Palomar's editors review the submission. Give the review to the user to read.",
        "",
        "6. Registration",
        "   Register only on the user's explicit decision, made after reading the review.",
        "",
        "7. Record the submission",
        "   Once Palomar returns a submission id, record it:",
        f"     lean-pkg record {name} palomar-submitted --field commit={head} \\",
        f"       --field submission_id=ID --field comparator_config={cfg}",
        "",
        "Files:",
    ]
    lines += [f"  {f}" for f in files]
    if placeholders:
        lines += ["", "formalization.yaml still has placeholders (fill them in the repository, then rebuild):"]
        lines += [f"  {p}" for p in placeholders]
    return "\n".join(lines) + "\n"


def build(pkg: dict, repo: pathlib.Path, stage: pathlib.Path) -> tuple[list[str], dict]:
    """Fill `stage` with the bundle; (warnings, facts). Raises Fail on every refusal."""
    from . import formalization as fz
    from . import publish as publish_mod
    name = pkg["name"]
    head = core.git_head(repo)
    if head is None:
        raise core.Fail(f"{name}: {repo} is not a git checkout with a commit")
    gate = pkg.get("gate") or {}
    if not gate.get("receipt"):
        raise core.Fail(f"{name}: no gate receipt recorded (lean-pkg gate {name} --receipt R)")
    if not gate.get("comparator"):
        raise core.Fail(f"{name}: no comparator receipt recorded (lean-pkg comparator {name} --receipt R)")
    receipt = gate_mod.recorded_json(repo, gate["receipt"])
    if receipt is None:
        raise core.Fail(f"{name}: gate receipt {gate['receipt']} is missing or not JSON in {repo}")
    comp = gate_mod.recorded_json(repo, gate["comparator"])
    if comp is None:
        raise core.Fail(f"{name}: comparator receipt {gate['comparator']} is missing or not JSON in {repo}")
    try:
        gate_mod.validate_receipt(pkg, repo, receipt)
        gate_mod.validate_comparator(pkg, repo, comp, str(receipt.get("commit") or ""))
    except core.Fail as e:
        raise core.Fail(f"{name}: receipts not bound to HEAD {head[:12]}: {e}") from None
    why = gate_mod.recorded_report_log_problem(repo, receipt, gate["receipt"])
    if why:
        raise core.Fail(f"{name}: gate receipt {gate['receipt']}: {why}")
    mark, label = publish_mod.consent_item(pkg)
    if mark != "✓":
        raise core.Fail(f"{name}: {label}")
    text, doc, warnings, _existing = fz.render_for(pkg, repo)
    mode, errors = fz.validate_doc(doc)
    if errors:
        raise core.Fail(f"{name}: the rendered formalization.yaml fails the {fz.SCHEMA_VERSION} schema "
                        f"({mode}):\n  " + "\n  ".join(errors))
    from . import palomar_check   # error gaps refuse (#163 follow-up); warn gaps never do
    try:
        policy, source = palomar_check.load_rules(None)
        rep = palomar_check.check(pkg, repo, head, policy, source)
    except (core.Fail, OSError, ValueError) as e:
        raise core.Fail(f"{name}: the Palomar readiness check could not run at HEAD {head[:12]} ({e}); "
                        f"nothing written") from None
    if errs := palomar_check.error_gaps(rep):
        raise core.Fail(f"{name}: not Palomar-ready at HEAD {head[:12]}: {len(errs)} error gap(s) need a new "
                        f"commit; nothing written (see lean-pkg palomar check {name} --rev {head[:12]}):\n"
                        + "\n".join(palomar_check.gap_lines(errs)))
    warnings = list(warnings) + [f"palomar check: {g['code']}: {g['detail']}"
                                 for g in rep["gaps"] if g["severity"] == "warn"]
    placeholders = fz.find_placeholders(doc)
    warnings = list(warnings) + [f"placeholder at {p} (formalization.yaml is not Palomar-ready)"
                                 for p in placeholders]
    _write(stage, "formalization.yaml", text.encode())
    configs = gate_mod.head_comparator_configs(repo, "HEAD")
    headline = (rep.get("headline") or {}).get("config")
    if headline and not (rep.get("headline") or {}).get("covered"):
        raise core.Fail(f"{name}: the headline configuration {headline} is not judged a subset of the comparison "
                        f"the gate binds at HEAD {head[:12]}; nothing written (see lean-pkg palomar check "
                        f"{name} --rev {head[:12]})")
    for c in configs + ([headline] if headline and headline not in configs else []):
        blob = core.git_show_bytes(repo, c, "HEAD")
        _write(stage, f"configs/{c}", blob or b"")
    for rel in (gate["receipt"], gate["comparator"]):
        _write(stage, f"receipts/{pathlib.PurePosixPath(rel).name}", (repo / rel).read_bytes())
    files = sorted(p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file())
    _write(stage, "README.txt", readme_text(pkg, head, configs, files + ["README.txt", "MANIFEST.sha256"],
                                            placeholders, headline).encode())
    files = sorted(p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file())
    manifest = "".join(f"{hashlib.sha256((stage / f).read_bytes()).hexdigest()}  {f}\n" for f in files)
    _write(stage, "MANIFEST.sha256", manifest.encode())
    from . import public_safety as ps
    scan = ps.scan(pkg, stage, export=True, patterns_root=repo, source_repo=repo)
    nblock = scan["block_hits"]
    if nblock:
        hits = "\n".join(ps.hit_line(h) for h in ps.blocking(scan["hits"]))
        raise core.Fail(f"{name}: public-safety: {nblock} blocking hit(s) in the bundle; nothing written:\n"
                        + hits)
    if scan["warn_hits"]:
        warnings.append(f"public-safety: {scan['warn_hits']} warning(s) in the bundle "
                        f"({ps.warn_families(scan['hits'])}); review them")
    from . import ledger as ledger_mod
    facts = {"commit": head, "configs": configs, "headline_config": headline,
             "handoff": handoff(pkg, head, configs, headline),
             "files": files + ["MANIFEST.sha256"],
             "manuscript_findings": ledger_mod.package_findings(pkg, repo),
             "bundle_sha256": hashlib.sha256(manifest.encode()).hexdigest(), "placeholders": placeholders,
             "palomar_check": {"ready": True, "commit": head, "errors": 0, "warns": rep["counts"]["warn"],
                               "codes": sorted({g["code"] for g in rep["gaps"]}),
                               "command": f"lean-pkg palomar check {name} --rev {head[:12]}"},
             "public_safety": {"block_hits": nblock, "warn_hits": scan["warn_hits"]}}
    return warnings, facts


def do_prepare(reg_path, reg, events_p, name: str, out: str | None, dry_run: bool) -> tuple[list[str], dict, list[str]]:
    pkg = core.get_pkg(reg, name)
    repo = core.repo_path(pkg)
    if not repo.is_dir():
        raise core.Fail(f"{name}: local_path does not exist: {repo}")
    head = core.git_head(repo)
    if head is None:
        raise core.Fail(f"{name}: {repo} is not a git checkout with a commit")
    target = pathlib.Path(out).expanduser() if out else repo / ".lean-receipts" / f"palomar-{head[:12]}"
    target = pathlib.Path(os.path.abspath(target))
    if target.is_symlink() or (target.exists() and (not target.is_dir() or any(target.iterdir()))):
        raise core.Fail(f"{name}: {target} already exists; a bundle is never overwritten (remove it, or "
                        f"pass --out another directory)")
    try:
        shown = target.relative_to(repo).as_posix()
    except ValueError:
        shown = str(target)
    with tempfile.TemporaryDirectory(prefix="lean-pkg-palomar-") as tmp:
        stage = pathlib.Path(tmp) / "bundle"
        stage.mkdir()
        warnings, facts = build(pkg, repo, stage)
        payload = {"ok": True, "name": name, "dry_run": dry_run, "bundle": shown, **facts,
                   "warnings": warnings, "event": None}
        lines = [f"{name}: Palomar bundle for commit {head[:12]} -> {shown}"
                 + (" (dry run: nothing written)" if dry_run else "")]
        lines += [f"  {f}" for f in facts["files"]]
        lines.append(f"  bundle sha256 (of MANIFEST.sha256): {facts['bundle_sha256']}")
        from . import ledger as ledger_mod
        fl = ledger_mod.findings_line(facts["manuscript_findings"])
        if fl:
            lines.append(f"  {fl}")
        if dry_run:
            lines.append("next: run again without --dry-run, then follow README.txt in the bundle")
            return lines, payload, warnings
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            target.rmdir()                 # empty (checked above)
        shutil.copytree(stage, target)
    core.record(reg, events_p, pkg, EVENT, commit=head, bundle=shown, bundle_sha256=facts["bundle_sha256"])
    core.save_registry(reg_path, reg)
    payload["event"] = EVENT
    lines.append(f"{name}: {EVENT} — bundle written (not committed, never submitted); follow "
                 f"{shown}/README.txt to submit by hand")
    return lines, payload, warnings


def cmd_palomar(args) -> int:
    if getattr(args, "palomar_fn", None) is None:
        raise core.UsageError("palomar needs an action: prepare, check, verify, host-check, port-modules")
    reg_path, events_p = core.registry_path(args), core.events_path(args)
    lines, payload, warnings = do_prepare(reg_path, core.load_registry(reg_path), events_p, args.name,
                                          args.out, args.dry_run)
    for w in warnings:
        print(f"lean-pkg: warning: {w}", file=core.sys.stderr)
    if getattr(args, "json_out", False):
        core.print_json(payload)
    else:
        print("\n".join(lines))
    return 0


def add_parsers(sub, add_json) -> None:
    s = sub.add_parser("palomar", help="Palomar: prepare (build a submission bundle), check (read-only readiness), verify (run "
                                       "Palomar's own intake; network), host-check (the execute stage's host prerequisites), "
                                       "port-modules (plan or write the module-system port); no network except verify")
    add_json(s)
    s.set_defaults(fn=cmd_palomar, palomar_fn=None)
    psub = s.add_subparsers(dest="palomar_cmd")
    p = psub.add_parser("prepare", help="build the submission bundle (formalization.yaml, comparator configs, "
                                        "receipts, README.txt, MANIFEST.sha256); event palomar-prepared")
    p.add_argument("name")
    p.add_argument("--out", default=None, metavar="DIR",
                   help="bundle directory (default <checkout>/.lean-receipts/palomar-<HEAD12>/); must not exist "
                        "or be empty")
    p.add_argument("--dry-run", action="store_true", help="run every check and print the plan; write nothing")
    add_json(p)
    p.set_defaults(fn=cmd_palomar, palomar_fn="prepare")
    from . import palomar_check
    palomar_check.add_parser(psub, add_json)
    from . import palomar_verify
    palomar_verify.add_parser(psub, add_json)
    from . import palomar_host
    palomar_host.add_parser(psub, add_json)
    from . import port_modules
    port_modules.add_parser(psub, add_json)
