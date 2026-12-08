"""A stand-in for a running Obsidian: a loopback HTTP server that checks the
token, records every request and answers what the test tells it to, with a
discovery file held open the way Obsidian holds its own."""

from __future__ import annotations

import json
import os
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

STATE: dict[str, Any] = {
    "api_version": 1,
    "obsidian_version": "2026.12.1",
    "pid": 0,
    "signed_in": True,
    "read_only": False,
    "mode": "modeling.overview",
    "well_count": 3,
    "selected_count": 0,
    "shown_count": 3,
    "database": "field.obsdb",
    "database_id": "loc-00000000000000000000000000000001",
    "database_path": "C:\\data\\field.obsdb",
}


def done(result: Any = None, **state: Any) -> dict[str, Any]:
    return {
        "status": "done",
        "ok": True,
        "result": {} if result is None else result,
        "warnings": [],
        "_state": state,
    }


def accepted(job: str) -> dict[str, Any]:
    return {"status": "accepted", "ok": True, "job": job, "warnings": []}


def rejected(
    reason: str,
    message: str = "",
    detail: dict[str, Any] | None = None,
    remedy: str | None = None,
) -> dict[str, Any]:
    """A refusal. Without `remedy` it is an older Obsidian's, which named none:
    the client then reads the remedy from its own reasons table."""
    reply: dict[str, Any] = {
        "status": "rejected",
        "ok": False,
        "reason": reason,
        "message": message or reason,
        "warnings": [],
    }
    if detail is not None:
        reply["detail"] = detail
    if remedy is not None:
        reply["remedy"] = remedy
    return reply


def failed(reason: str, message: str = "", remedy: str | None = None) -> dict[str, Any]:
    reply: dict[str, Any] = {
        "status": "failed",
        "ok": False,
        "reason": reason,
        "message": message or reason,
        "warnings": [],
    }
    if remedy is not None:
        reply["remedy"] = remedy
    return reply


def running_job(done_steps: int, total: int, message: str) -> dict[str, Any]:
    return {"status": "running", "done_count": done_steps, "total_count": total, "message": message}


# What a handler answers to close the connection without a reply.
DROP = object()


def hold_open(path: Path, text: str) -> Callable[[], None]:
    """Write the file and keep it open so that no one else can open it for
    writing: what tells a client the writer still runs. Returns the release."""
    if os.name == "nt":
        import _winapi

        generic_write, share_read, create_always = 0x40000000, 0x00000001, 2
        handle = _winapi.CreateFile(str(path), generic_write, share_read, 0, create_always, 0, 0)
        _winapi.WriteFile(handle, text.encode("utf-8"))
        return lambda: _winapi.CloseHandle(handle)
    path.write_text(text, encoding="utf-8")
    return lambda: None


class FakeObsidian:
    """One fake Obsidian. `handler(request) -> reply` answers a POST; `jobs[id]`
    is the list of bodies its GETs answer in turn (the last one repeats), each
    under HTTP 200 as the app answers a job it found. `statuses` keeps the HTTP
    status of every answer. A handler or a job body that is `DROP` closes the
    connection with no answer; one that is `bytes` is sent as it is."""

    def __init__(
        self,
        folder: Path,
        pid: int,
        contract: str,
        state: dict[str, Any] | None = None,
        api_version: int = 1,
    ) -> None:
        self.folder = folder
        self.pid = pid
        self.contract = contract
        self.token = f"token-{pid}"
        self.state: dict[str, Any] = {**STATE, "pid": pid, **(state or {})}
        self.requests: list[dict[str, Any]] = []
        self.user_agents: list[str | None] = []
        self.gets: list[str] = []
        self.statuses: list[int] = []
        self.jobs: dict[str, list[Any]] = {}
        # How many of the next POSTs find every connection busy (the listener's 503).
        self.crowded = 0
        self.handler: Callable[[dict[str, Any]], Any] = lambda request: done()
        self.describe: Callable[[dict[str, Any]], dict[str, Any]] | None = None
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                pass

            def answer(self, reply: Any, status: int = 200) -> None:
                if reply is DROP:
                    fake.statuses.append(0)
                    self.close_connection = True
                    return
                if isinstance(reply, bytes):
                    data = reply
                else:
                    reply = dict(reply)
                    extra = reply.pop("_state", {})
                    if reply.get("status") != "running":
                        reply.setdefault("state", {**fake.state, **extra})
                    data = json.dumps(reply).encode("utf-8")
                fake.statuses.append(status)
                try:
                    self.send_response(status)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(data)
                except ConnectionError:
                    pass  # the client stopped waiting for the answer

            def authorized(self) -> bool:
                fake.user_agents.append(self.headers.get("User-Agent"))
                if self.headers.get("Authorization") == f"Bearer {fake.token}":
                    return True
                self.answer(
                    {
                        "status": "rejected",
                        "ok": False,
                        "reason": "unauthorized",
                        "message": "the token is not this launch's",
                        "warnings": [],
                        "state": None,
                    },
                    401,
                )
                return False

            def do_POST(self) -> None:  # noqa: N802
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
                if fake.crowded > 0:
                    fake.crowded -= 1
                    self.answer(
                        {
                            "status": "rejected",
                            "ok": False,
                            "reason": "too_many_connections",
                            "remedy": "wait",
                            "message": "4 connections are already open; retry shortly",
                            "warnings": [],
                            "state": None,
                        },
                        503,
                    )
                    return
                if not self.authorized():
                    return
                fake.requests.append(body)
                if body.get("verb") == "status":
                    self.answer(
                        done(
                            {
                                "uptime_secs": 1,
                                "request_count": len(fake.requests),
                                "contract": fake.contract,
                            }
                        )
                    )
                elif body.get("verb") == "describe" and fake.describe is not None:
                    self.answer(fake.describe(body))
                else:
                    self.answer(fake.handler(body))

            def do_GET(self) -> None:  # noqa: N802
                if not self.authorized():
                    return
                fake.gets.append(self.path)
                job = self.path.split("/v1/jobs/", 1)[-1].split("?", 1)[0]
                bodies = fake.jobs.get(job)
                if not bodies:
                    self.answer(failed("job_not_found"), 404)
                    return
                self.answer(bodies.pop(0) if len(bodies) > 1 else bodies[0])

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.path = folder / f"app_api.{pid}.json"
        self.api_version = api_version
        self.release = self.write_discovery()
        self.stopped = False

    def write_discovery(self) -> Callable[[], None]:
        info = {
            "api_version": self.api_version,
            "port": self.port,
            "token": self.token,
            "pid": self.pid,
            "obsidian_version": self.state["obsidian_version"],
            "started": "2026-11-24T15:04:05Z",
        }
        return hold_open(self.path, json.dumps(info))

    def new_token(self, token: str) -> None:
        """What turning the Local API off and on does: the same file, a new token."""
        self.release()
        self.token = token
        self.release = self.write_discovery()

    def sent(self, verb: str) -> list[dict[str, Any]]:
        return [request for request in self.requests if request.get("verb") == verb]

    def stop(self) -> None:
        if self.stopped:
            return
        self.stopped = True
        self.server.shutdown()
        self.server.server_close()
        self.release()
