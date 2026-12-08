"""lean-pkg palomar host-check: the execute stage's host prerequisites (LO field report: prepare ran, execute could
not, for want of the pinned bubblewrap, build tools, passwordless sudo and an AppArmor profile). Every probe is
injected, so the tests do not depend on the host they run on."""

from __future__ import annotations

from lean_pkg import palomar_host as ph

READY_FILES = {
    "/proc/sys/kernel/apparmor_restrict_unprivileged_userns": "0",
    "/proc/sys/user/max_user_namespaces": "63000",
    "/sys/fs/cgroup/cgroup.controllers": "cpuset cpu io memory pids",
    "/proc/self/cgroup": "0::/user.slice/user-1000.slice/user@1000.service/app.slice/x.scope",
    "/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/cgroup.controllers": "cpu memory pids",
}


def fakes(files=None, missing=(), bwrap_version="bubblewrap 0.12.0", userns_rc=0, sudo_rc=0, libcap_rc=0):
    files = {**READY_FILES, **(files or {})}
    calls: list[list[str]] = []

    def which(name):
        return None if name in missing else f"/usr/bin/{name}"

    def run(argv, timeout=20):
        calls.append(argv)
        if argv[1:] == ["--version"]:
            return 0, bwrap_version
        if "--unshare-user" in argv:
            return userns_rc, ""
        if argv[:2] == ["sudo", "-n"]:
            return sudo_rc, "" if sudo_rc == 0 else "sudo: a password is required"
        if argv[:2] == ["pkg-config", "--exists"]:
            return libcap_rc, ""
        raise AssertionError(f"unexpected command {argv}")

    return which, run, files.get, calls


def items(res):
    return {i["item"]: i for i in res["items"]}


def test_a_ready_host_passes_and_names_no_route():
    which, run, read, calls = fakes()
    res = ph.host_check(which, run, read)
    assert res["ok"] and res["route"] is None and all(i["ok"] for i in res["items"])
    assert ph.report_lines(res)[-1].startswith("ready:")
    assert ["sudo", "-n", "true"] in calls                         # never a prompting sudo
    assert not any(c[0] == "sudo" and "-n" not in c for c in calls)


def test_the_field_host_shows_every_gap_and_the_workflow_route():
    """The reported host: bubblewrap 0.9.0, AppArmor-restricted user namespaces, no libcap headers, sudo asking
    for a password, and a shell outside the systemd user manager."""
    which, run, read, _ = fakes(
        files={"/proc/sys/kernel/apparmor_restrict_unprivileged_userns": "1",
               "/proc/self/cgroup": "0::/system.slice/ssh.service"},
        bwrap_version="bubblewrap 0.9.0", sudo_rc=1, libcap_rc=1)
    res = ph.host_check(which, run, read)
    got = items(res)
    assert not res["ok"] and res["route"] == ph.WORKFLOW_ROUTE
    assert "0.9.0, below the 0.12.0" in got["bubblewrap"]["detail"]
    assert not got["user namespaces"]["ok"] and "AppArmor profile" in got["user namespaces"]["detail"]
    assert "libcap headers" in got["build tools"]["detail"]
    assert "needs a password" in got["sudo"]["detail"]
    assert not got["cgroup delegation"]["ok"]
    last = ph.report_lines(res)[-1]
    assert last.startswith("not ready: 5 gap(s)") and "submission.yml" in last


def test_a_newer_bubblewrap_passes_and_a_missing_one_is_a_gap():
    which, run, read, _ = fakes(bwrap_version="bubblewrap 0.13.1")
    assert items(ph.host_check(which, run, read))["bubblewrap"]["ok"]
    which, run, read, _ = fakes(missing=("bwrap",))
    got = items(ph.host_check(which, run, read))
    assert not got["bubblewrap"]["ok"] and "not on PATH" in got["bubblewrap"]["detail"]
    assert not got["user namespaces"]["ok"]                         # nothing to try a namespace with


def test_cgroup_delegation_needs_memory_and_pids():
    which, run, read, _ = fakes(files={
        "/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/cgroup.controllers": "cpu"})
    got = items(ph.host_check(which, run, read))["cgroup delegation"]
    assert not got["ok"] and "memory, pids" in got["detail"]
    which, run, read, _ = fakes(files={"/sys/fs/cgroup/cgroup.controllers": None})
    assert "no cgroup v2" in items(ph.host_check(which, run, read))["cgroup delegation"]["detail"]


def test_the_cli_exit_code_and_json(lp, capsys, monkeypatch):
    import json
    which, run, read, _ = fakes(sudo_rc=1)
    real = ph.host_check
    monkeypatch.setattr(ph, "host_check", lambda: real(which, run, read))
    rc = lp.main(["palomar", "host-check", "--json"])
    p = json.loads(capsys.readouterr().out)
    assert rc == 1 and p["ok"] is False and p["bwrap_pinned"] == ph.PALOMAR_BWRAP_VERSION
    assert [i["item"] for i in p["items"] if not i["ok"]] == ["sudo"]
