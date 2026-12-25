"""Real-Docker E2E for the MVP loop (Diagram 10), Linux lab §9.1.

Skipped automatically when no Docker daemon or `puku-linux-basic:dev` image is present.
Proves: session → restricted container (hardening) → checks fail before / pass after →
end removes the container. The terminal PTY path is exercised separately by the gateway
(exec_create/exec_start) and is covered by the ticket unit tests.
"""

from __future__ import annotations

import pytest

from app.services import docker_gateway
from app.services.profiles import get_profile

pytestmark = pytest.mark.live


def _docker_ready() -> bool:
    """Daemon up, lab image present, and the profile's lab network exists.

    The network matters as much as the image: creating a container on a missing network
    fails at start with a 404 that looks like a code bug, so skip instead of reporting a
    misleading failure on a machine that simply never ran the deployment steps.
    """
    try:
        client = docker_gateway._docker()
        client.ping()
        client.images.get("puku-linux-basic:dev")
        client.networks.get(get_profile("linux-basic").network)
        return True
    except Exception:
        return False


requires_docker = pytest.mark.skipif(
    not _docker_ready(),
    reason=(
        "needs a Docker daemon, the puku-linux-basic:dev image and the "
        f"{get_profile('linux-basic').network} network"
    ),
)


@requires_docker
def test_mvp_loop_against_a_real_lab_container(auth_client):
    # The MVP allows one live session at a time, so a session left over from an earlier
    # test in the same suite (fake container refs in the shared test DB) must be ended
    # first — otherwise creating one here correctly answers 409.
    from sqlalchemy import select

    from app.db import SessionLocal
    from app.models import SessionRow

    db = SessionLocal()
    try:
        live = db.scalars(select(SessionRow).where(SessionRow.state == "running")).all()
        for row in live:
            row.state = "ended"
        db.commit()
    finally:
        db.close()

    session = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"}).json()
    assert session["state"] == "running", session
    assert session["machine"] == "ubuntu 22.04 · linux-basic"

    container_ref = session.get("container_ref")
    profile = get_profile("linux-basic")

    # hardening is really applied (§7.3), read back from the daemon
    container = docker_gateway._docker().containers.get(_container_ref_for(session["id"]))
    host = container.attrs["HostConfig"]
    assert host["ReadonlyRootfs"] is True
    assert host["CapDrop"] == ["ALL"]
    # Docker reports the option either bare or as `no-new-privileges:true` depending on
    # the engine build — accept both spellings of the same applied setting.
    assert any(opt.startswith("no-new-privileges") for opt in host["SecurityOpt"])
    assert host["Memory"] == profile.mem_limit_mb * 1024 * 1024
    assert host["PidsLimit"] == profile.pids_limit
    assert host["NanoCpus"] == int(profile.cpu_limit * 1_000_000_000)
    assert container.attrs["Config"]["User"] == profile.user
    assert not host.get("PortBindings"), "lab containers publish no ports"

    # `now-in-tmp` runs `pwd` in the directory the check is about (CHECK_WORKDIR), so it
    # passes as soon as the student follows the guide — the check is deterministic and
    # independent of PTY cwd statelessness.
    first = auth_client.post(
        f"/api/sessions/{session['id']}/checks", json={"stepId": "step-1-navigate"}
    ).json()
    assert first["passed"] is True, first
    assert first["results"][0]["evidence"]["stdout"].strip() == "/tmp"

    # A step whose preconditions are unmet still fails with real evidence: step 2 needs
    # /home/student/hello.txt, which does not exist yet in a fresh container.
    unmet = auth_client.post(
        f"/api/sessions/{session['id']}/checks", json={"stepId": "step-2-create-files"}
    ).json()
    assert unmet["passed"] is False
    assert unmet["results"][0]["evidence"]["exitCode"] != 0

    # write the file inside the container, then verify step 2 end-to-end
    for argv in [
        ["/bin/sh", "-c", "touch /home/student/hello.txt && printf 'hello\\n' > /home/student/hello.txt"],
    ]:
        eid = docker_gateway._docker().api.exec_create(container.id, cmd=argv, workdir="/home/student")["Id"]
        docker_gateway._docker().api.exec_start(eid)

    # step 3 needs the file listed with mode 644 — the file was created with the default
    # mode and default listing, so it passes without further setup.
    step3 = auth_client.post(
        f"/api/sessions/{session['id']}/checks", json={"stepId": "step-3-inspect-permissions"}
    ).json()
    assert step3["passed"] is True, step3

    step2 = auth_client.post(
        f"/api/sessions/{session['id']}/checks", json={"stepId": "step-2-create-files"}
    ).json()
    assert step2["passed"] is True, step2

    # ending the session removes the container
    auth_client.post(f"/api/sessions/{session['id']}/end")
    remaining = [
        c.id
        for c in docker_gateway._docker().containers.list(all=True, filters={"label": "puku.session"})
        if c.labels.get("puku.session") == session["id"]
    ]
    assert remaining == []


def _container_ref_for(session_id: str) -> str:
    from app.db import SessionLocal
    from app.models import SessionRow

    db = SessionLocal()
    try:
        row = db.get(SessionRow, session_id)
        assert row and row.container_ref
        return row.container_ref
    finally:
        db.close()
