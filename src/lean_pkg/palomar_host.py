"""`lean-pkg palomar host-check [--json]`: can this host run the execute stage of Palomar's verifier?

Read-only and offline: it reads files under /proc and /sys, runs `bwrap --version`, a one-command bubblewrap
sandbox, `pkg-config --exists libcap` and `sudo -n true` (never prompting), and changes nothing. One line per
prerequisite, each `ok` or `gap` with what to do; exit 0 when every prerequisite is met, 1 otherwise.

Why (a field report): Palomar's `prepare` stage runs anywhere with Python 3.11 and Ruby, but `execute` checks
for the bubblewrap it pins (scripts/install_bwrap.sh at PalomarSubmission PALOMAR_SOURCE: BWRAP_VERSION, built
from the release tarball with meson, ninja and libcap after `sudo apt-get install`, and, where unprivileged user
namespaces are AppArmor-restricted, an /etc/apparmor.d profile naming the binary). On a host without
passwordless sudo, meson or the libcap headers, and with that AppArmor restriction, execute could not run, and
running the system bubblewrap under the pinned version's tag would misstate the sandbox.

The route that needs none of this: Palomar's reusable workflow (`submission.yml`, called from a public
repository at an exact PalomarSubmission commit, docs/comparator.md "Palomar's execute stage"), which only the
repository's owner can add. This check names that route when it finds a gap."""

from __future__ import annotations

import os
import pathlib
import re
import shutil
import subprocess

from . import core

# scripts/install_bwrap.sh at the PalomarSubmission commit palomar check pins (palomar_check.RULES_SOURCE)
PALOMAR_SOURCE = "d4e41c1d5b0d114c4859e6e5831dc6d3ad1d0d44"
PALOMAR_BWRAP_VERSION = "0.12.0"
BUILD_TOOLS = ("meson", "ninja", "pkg-config", "curl", "tar", "xz", "sha256sum")
WORKFLOW_ROUTE = ("Palomar's reusable workflow (PalomarSubmission .github/workflows/submission.yml, called from "
                  "the public repository at an exact commit, mode full) runs the whole job, execute included, "
                  "with none of these host prerequisites; only the repository's owner can add it "
                  "(docs/comparator.md, \"Palomar's execute stage\")")


def _run(argv: list[str], timeout: int = 20) -> tuple[int, str]:
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                           env={**os.environ, "LC_ALL": "C"}, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, str(e)
    return p.returncode, (p.stdout + p.stderr).strip()


def _read(path: str) -> str | None:
    try:
        return pathlib.Path(path).read_text().strip()
    except OSError:
        return None


def _version(text: str) -> tuple[int, ...] | None:
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", text)
    return tuple(int(x or 0) for x in m.groups()) if m else None


def check_bwrap(which=shutil.which, run=_run) -> dict:
    path = which("bwrap")
    want = _version(PALOMAR_BWRAP_VERSION)
    if not path:
        return {"item": "bubblewrap", "ok": False,
                "detail": f"bwrap is not on PATH; Palomar builds bubblewrap {PALOMAR_BWRAP_VERSION} from its "
                          f"release tarball (see build tools)"}
    rc, out = run([path, "--version"])
    have = _version(out) if rc == 0 else None
    if have is None:
        return {"item": "bubblewrap", "ok": False, "detail": f"{path}: `bwrap --version` gave no version ({out[:80]})"}
    shown = ".".join(map(str, have))
    if have < want:
        return {"item": "bubblewrap", "ok": False,
                "detail": f"{path} is {shown}, below the {PALOMAR_BWRAP_VERSION} Palomar pins (the fix for "
                          f"GHSA-pxhw-h44j-8pfx); execute checks the pinned version, and running this one under "
                          f"its tag would misstate the sandbox"}
    return {"item": "bubblewrap", "ok": True, "detail": f"{path} is {shown} (Palomar pins {PALOMAR_BWRAP_VERSION})"}


def check_userns(which=shutil.which, run=_run, read=_read) -> dict:
    restricted = read("/proc/sys/kernel/apparmor_restrict_unprivileged_userns") == "1"
    max_ns = read("/proc/sys/user/max_user_namespaces")
    if max_ns == "0":
        return {"item": "user namespaces", "ok": False,
                "detail": "user.max_user_namespaces is 0: no unprivileged user namespace can be made"}
    path = which("bwrap")
    works = path is not None and run([path, "--ro-bind", "/", "/", "--unshare-user", "true"])[0] == 0
    note = ("; kernel.apparmor_restrict_unprivileged_userns is 1, so a newly built bubblewrap needs its own "
            "AppArmor profile in /etc/apparmor.d (root), as install_bwrap.sh writes") if restricted else ""
    if works:
        return {"item": "user namespaces", "ok": not restricted,
                "detail": f"{path} can create a user namespace{note}"}
    return {"item": "user namespaces", "ok": False,
            "detail": (f"{path} cannot create a user namespace" if path else "no bwrap to try a user namespace with")
                      + note}


def check_build_tools(which=shutil.which, run=_run) -> dict:
    missing = [t for t in BUILD_TOOLS if not which(t)]
    if which("pkg-config") and run(["pkg-config", "--exists", "libcap"])[0] != 0:
        missing.append("libcap headers (libcap-dev)")
    if missing:
        return {"item": "build tools", "ok": False,
                "detail": f"missing: {', '.join(missing)}; Palomar's workflow installs them with `sudo apt-get "
                          f"install -y meson ninja-build libcap-dev pkg-config`"}
    return {"item": "build tools", "ok": True, "detail": "meson, ninja, pkg-config, libcap headers and the "
                                                         "download tools are present"}


def check_sudo(which=shutil.which, run=_run) -> dict:
    if not which("sudo"):
        return {"item": "sudo", "ok": False, "detail": "no sudo: the build packages and the AppArmor profile need root"}
    rc, _out = run(["sudo", "-n", "true"])
    if rc != 0:
        return {"item": "sudo", "ok": False,
                "detail": "sudo needs a password (checked with `sudo -n true`, which never prompts); Palomar's "
                          "workflow installs packages and the AppArmor profile with passwordless sudo"}
    return {"item": "sudo", "ok": True, "detail": "passwordless sudo (`sudo -n true`)"}


def check_cgroups(read=_read) -> dict:
    if read("/sys/fs/cgroup/cgroup.controllers") is None:
        return {"item": "cgroup delegation", "ok": False,
                "detail": "no cgroup v2 hierarchy at /sys/fs/cgroup; execute supervises memory with cgroup v2"}
    own = read("/proc/self/cgroup") or ""
    rel = next((line.split("::", 1)[1] for line in own.splitlines() if line.startswith("0::")), "/")
    parts = pathlib.PurePosixPath(rel).parts
    # the delegated subtree of a systemd user manager: user@UID.service, where memory and pids must be enabled
    for k in range(len(parts), 0, -1):
        if parts[k - 1].startswith("user@") and parts[k - 1].endswith(".service"):
            ctl = read("/sys/fs/cgroup" + "/".join(("",) + parts[1:k]) + "/cgroup.controllers") or ""
            have = set(ctl.split())
            lacking = [c for c in ("memory", "pids") if c not in have]
            if lacking:
                return {"item": "cgroup delegation", "ok": False,
                        "detail": f"the user manager's cgroup lacks {', '.join(lacking)} (controllers: "
                                  f"{ctl or 'none'})"}
            return {"item": "cgroup delegation", "ok": True,
                    "detail": f"cgroup v2, the user manager's cgroup delegates {ctl}"}
    return {"item": "cgroup delegation", "ok": False,
            "detail": "this process is not under a systemd user manager (user@UID.service), so no delegated "
                      "cgroup was found"}


def host_check(which=shutil.which, run=_run, read=_read) -> dict:
    items = [check_bwrap(which, run), check_userns(which, run, read), check_build_tools(which, run),
             check_sudo(which, run), check_cgroups(read)]
    ok = all(i["ok"] for i in items)
    return {"ok": ok, "palomar_source": PALOMAR_SOURCE, "bwrap_pinned": PALOMAR_BWRAP_VERSION, "items": items,
            "route": None if ok else WORKFLOW_ROUTE}


def report_lines(res: dict) -> list[str]:
    lines = [f"palomar host-check: the execute stage's prerequisites (PalomarSubmission {PALOMAR_SOURCE[:12]}, "
             f"bubblewrap {PALOMAR_BWRAP_VERSION})"]
    lines += [f"  {'ok ' if i['ok'] else 'gap'} {i['item']}: {i['detail']}" for i in res["items"]]
    gaps = sum(not i["ok"] for i in res["items"])
    lines.append("ready: this host meets the execute stage's prerequisites" if res["ok"] else
                 f"not ready: {gaps} gap(s); the prepare stage needs none of them. Or: {WORKFLOW_ROUTE}")
    return lines


def cmd_host_check(args) -> int:
    res = host_check()
    if getattr(args, "json_out", False):
        core.print_json(res)
    else:
        print("\n".join(report_lines(res)))
    return 0 if res["ok"] else 1


def add_parser(psub, add_json) -> None:
    p = psub.add_parser("host-check", help="read-only, offline: can this host run the execute stage of Palomar's "
                                           "verifier (pinned bubblewrap, user namespaces, build tools, "
                                           "passwordless sudo, cgroup delegation); exit 0 ready / 1 gaps")
    add_json(p)
    p.set_defaults(fn=cmd_host_check, palomar_fn="host-check")
