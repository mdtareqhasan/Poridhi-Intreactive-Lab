from __future__ import annotations

import json

import pytest

from app.services import docker_gateway, terminal_gateway


def test_ticket_is_single_use():
    ticket = terminal_gateway.issue_ticket("ses_1", "usr_1")
    terminal_gateway.consume_ticket(ticket["ticket"], "ses_1", "usr_1")
    with pytest.raises(terminal_gateway.TicketError):
        terminal_gateway.consume_ticket(ticket["ticket"], "ses_1", "usr_1")


def test_ticket_is_bound_to_session_and_user():
    ticket = terminal_gateway.issue_ticket("ses_1", "usr_1")
    with pytest.raises(terminal_gateway.TicketError):
        terminal_gateway.consume_ticket(ticket["ticket"], "ses_2", "usr_1")
    with pytest.raises(terminal_gateway.TicketError):
        terminal_gateway.consume_ticket(ticket["ticket"], "ses_1", "usr_2")


def test_malformed_and_oversized_frames_are_rejected():
    with pytest.raises(terminal_gateway.TicketError):
        terminal_gateway.parse_frame("not json")
    with pytest.raises(terminal_gateway.TicketError):
        terminal_gateway.parse_frame(json.dumps({"t": "input", "data": "x" * (17 * 1024)}))


def test_output_is_chunked():
    chunks = terminal_gateway.chunk_output(b"a" * 20000)
    assert all(len(c) <= terminal_gateway.OUTPUT_CHUNK for c in chunks)


def test_exec_read_retries_on_socket_timeout():
    calls = {"n": 0}

    class FlakySock:
        def recv(self, size):
            calls["n"] += 1
            if calls["n"] < 3:
                raise TimeoutError("timed out")
            return b"hello"

    assert docker_gateway.exec_read(FlakySock(), 5) == b"hello"
    assert calls["n"] == 3


def test_exec_read_retries_on_oserror_timeout_message():
    calls = {"n": 0}

    class FlakySock:
        def recv(self, size):
            calls["n"] += 1
            if calls["n"] < 3:
                raise OSError("timed out")
            return b"ok"

    assert docker_gateway.exec_read(FlakySock(), 2) == b"ok"
    assert calls["n"] == 3


def test_exec_write_unwraps_to_raw_socket():
    sent: dict[str, bytes] = {}

    class RawSock:
        def sendall(self, data):
            sent["data"] = data

        def recv(self, size):
            return b""

    class Pair:
        raw = RawSock()

        def write(self, data):
            raise OSError("File or stream is not writable")

    docker_gateway.exec_write(Pair(), b"ls\n")
    assert sent["data"] == b"ls\n"


def test_ws_rejects_wrong_user(auth_client, monkeypatch):
    from tests.test_api import FakeDocker

    fake = FakeDocker()
    monkeypatch.setattr(docker_gateway, "create_lab_container", fake.create_lab_container)
    monkeypatch.setattr(docker_gateway, "wait_ready", fake.wait_ready)
    monkeypatch.setattr(docker_gateway, "container_ip", fake.container_ip)
    monkeypatch.setattr(docker_gateway, "container_running", fake.container_running)

    session = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"}).json()
    ticket = auth_client.post(f"/api/sessions/{session['id']}/terminal-ticket").json()

    other = auth_client.__class__(auth_client.app, cookies={})
    other.post("/api/auth/register", json={"email": "ws-other@example.com", "password": "pw"})
    url = f"{ticket['wsPath']}?ticket={ticket['ticket']}"
    with other.websocket_connect(url) as ws:
        frame = json.loads(ws.receive_text())
        assert frame["t"] == "error"


def test_ws_rejects_bad_ticket(auth_client, monkeypatch):
    from tests.test_api import FakeDocker

    fake = FakeDocker()
    monkeypatch.setattr(docker_gateway, "create_lab_container", fake.create_lab_container)
    monkeypatch.setattr(docker_gateway, "wait_ready", fake.wait_ready)
    monkeypatch.setattr(docker_gateway, "container_ip", fake.container_ip)
    monkeypatch.setattr(docker_gateway, "container_running", fake.container_running)

    session = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"}).json()
    with auth_client.websocket_connect(f"/ws/sessions/{session['id']}/terminal?ticket=nope") as ws:
        frame = json.loads(ws.receive_text())
        assert frame["t"] == "error" and frame["code"] == 4401
