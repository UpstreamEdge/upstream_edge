"""Finding a running Obsidian and sending it one request.

Every running Obsidian whose Local API is on writes a small file with its port
and its token for this launch into one folder of the Windows user
(`%LOCALAPPDATA%\\UpstreamEdge\\Obsidian\\app_api`). It holds the file open for
as long as it listens, which is how a reader tells a running one from a file a
crash left behind. The API listens on this computer only (127.0.0.1).
"""

from __future__ import annotations

import glob
import http.client
import json
import os
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, cast

from .errors import ConnectionLostError, NotRunningError, ProtocolError

# Names the client on every request.
USER_AGENT = f"obsidian_api (Python {sys.version_info.major}.{sys.version_info.minor})"

API_VERSION = 1

# Seconds to open the connection. One to this computer's own address opens at
# once, also while Obsidian is busy, so one that does not is being blocked; the
# answer itself may then take the call's whole timeout.
CONNECT_TIMEOUT = 10.0

NOT_RUNNING = "Obsidian is not running, or its Local API is off (Settings > Local API for scripts and AI agents)"

# Overrides the discovery folder: an Obsidian and a script started with the same
# value find each other there.
FOLDER_VARIABLE = "OBSIDIAN_APP_API_CONFIG_DIR"


# What a script is told when there is no folder to look in.
NO_FOLDER = (
    "this script cannot look for a running Obsidian: the LOCALAPPDATA variable is not set, so "
    "there is no per-user folder to find it in. The Local API is reached by a program of the "
    "same Windows user on the same computer (not from a service account, WSL or another "
    "computer): run the script as the Windows user who has Obsidian open"
)

# What a script is told when the connection to this computer's own address is
# refused by the computer and not by Obsidian.
BLOCKED = (
    "a security product or a network setting on this computer may be blocking connections to "
    "its own address (127.0.0.1): ask IT to allow Obsidian.exe and Python to connect on loopback"
)


def default_folder() -> str:
    """The folder a running Obsidian writes its discovery file to; empty when
    there is none to name (no `LOCALAPPDATA` and no override)."""
    override = os.environ.get(FOLDER_VARIABLE, "").strip()
    if override:
        return override
    local = os.environ.get("LOCALAPPDATA", "").strip()
    if not local:
        return ""
    return os.path.join(local, "UpstreamEdge", "Obsidian", "app_api")


@dataclass(frozen=True)
class Discovered:
    """One running Obsidian, as its discovery file describes it."""

    path: str
    pid: int
    port: int
    obsidian_version: str
    started: str
    api_version: int
    token: str

    def __repr__(self) -> str:  # the token never reaches a log
        return f"Discovered(pid={self.pid}, port={self.port}, obsidian_version={self.obsidian_version!r}, started={self.started!r})"


def is_live(path: str) -> bool:
    """Whether the Obsidian that wrote the file still runs. The writer holds its
    file open with read sharing only, so opening it for writing fails while it
    runs and succeeds on a file a crash left (Windows). Never creates the file.
    Elsewhere every file counts as live.

    Any refusal counts as live, so a file a crash left that cannot be written
    for another reason (read-only) is believed too."""
    if os.name != "nt":
        return True
    try:
        handle = os.open(path, os.O_WRONLY)
    except PermissionError:
        return True
    except OSError:
        return False
    os.close(handle)
    return False


def read_discovery(path: str) -> Discovered | None:
    """The file as a `Discovered`; None when it is gone, half written or not one."""
    try:
        with open(path, encoding="utf-8") as file:
            info = json.load(file)
        return Discovered(
            path=path,
            pid=int(info["pid"]),
            port=int(info["port"]),
            obsidian_version=str(info.get("obsidian_version", "")),
            started=str(info.get("started", "")),
            api_version=int(info.get("api_version", API_VERSION)),
            token=str(info["token"]),
        )
    except (OSError, ValueError, KeyError, TypeError):
        return None


def running(folder: str | None = None) -> list[Discovered]:
    """Every running Obsidian whose Local API is on, by pid."""
    found: list[Discovered] = []
    where = folder or default_folder()
    if not where:
        return found
    for path in glob.glob(os.path.join(where, "app_api.*.json")):
        if not is_live(path):
            continue
        info = read_discovery(path)
        if info is not None:
            found.append(info)
    return sorted(found, key=lambda info: info.pid)


class Transport:
    """One Obsidian: its discovery file, and requests to it. A connection per
    request (the app closes each), no proxy (http.client never reads the proxy
    variables), JSON both ways."""

    def __init__(self, discovered: Discovered) -> None:
        self.discovered = discovered

    @property
    def pid(self) -> int:
        return self.discovered.pid

    def _gone(self) -> str:
        """The message when this Obsidian's discovery file is no longer held:
        Obsidian closed, or the engineer unticked the switch. The client cannot
        tell the two apart."""
        return (
            f"{NOT_RUNNING}; the Obsidian with pid {self.pid} has closed or its Local API "
            "was switched off"
        )

    def reread(self) -> bool:
        """Read the discovery file again; True when the port or the token changed
        (the Local API was turned off and on). NotRunningError when this
        Obsidian is gone."""
        if not is_live(self.discovered.path):
            raise NotRunningError(self._gone())
        info = read_discovery(self.discovered.path)
        if info is None:
            raise NotRunningError(f"{NOT_RUNNING}; {self.discovered.path} is gone")
        changed = (info.port, info.token) != (self.discovered.port, self.discovered.token)
        self.discovered = info
        return changed

    def _headers(self, with_body: bool) -> dict[str, str]:
        """The request's headers, the token among them. Built here and never
        kept in a local of `request`, so a traceback that prints every frame's
        locals never shows the token."""
        headers = {"Authorization": f"Bearer {self.discovered.token}", "User-Agent": USER_AGENT}
        if with_body:
            headers["Content-Type"] = "application/json"
        return headers

    def request(
        self, method: str, path: str, body: Mapping[str, Any] | None, timeout: float
    ) -> dict[str, Any]:
        """One request and its reply, whatever the HTTP status: the body says what
        happened. A refused connection sent nothing, so after one the discovery
        file is read again and the request goes once more.

        Raises `NotRunningError` when this Obsidian is gone, `ConnectionLostError`
        when it runs and no reply was read (the caller adds which call that was),
        `ProtocolError` when what came back is not a reply."""
        payload = None if body is None else json.dumps(body, allow_nan=False)
        for attempt in (1, 2):
            connection = http.client.HTTPConnection(
                "127.0.0.1", self.discovered.port, timeout=min(timeout, CONNECT_TIMEOUT)
            )
            sent = False  # whether any of the request may have left this process
            try:
                connection.connect()
                connection.sock.settimeout(timeout)
                sent = True
                connection.request(method, path, payload, self._headers(payload is not None))
                raw = connection.getresponse().read()
            except ConnectionRefusedError:
                if attempt == 2:
                    raise NotRunningError(
                        f"{NOT_RUNNING}; nothing listens on port {self.discovered.port}"
                    ) from None
                self.reread()
                continue
            except TimeoutError:
                if not sent:
                    raise ConnectionLostError(
                        f"the connection to Obsidian on 127.0.0.1:{self.discovered.port} did not "
                        f"open within {min(timeout, CONNECT_TIMEOUT):.0f} s; {BLOCKED}",
                        may_have_run=False,
                    ) from None
                raise ConnectionLostError(
                    f"Obsidian did not answer within {timeout:.0f} s", may_have_run=sent
                ) from None
            except (ConnectionError, http.client.HTTPException) as error:
                if not is_live(self.discovered.path):
                    raise NotRunningError(self._gone()) from None
                raise ConnectionLostError(
                    f"the connection to Obsidian broke ({error!r})", may_have_run=sent
                ) from None
            except OSError as error:
                # Neither a refusal nor a timeout: Windows itself turned the
                # socket away (WSAEACCES under a security product, no route, no
                # buffers). Never a bare OSError to the script.
                if not sent:
                    raise ConnectionLostError(
                        f"this computer did not let the script connect to Obsidian on "
                        f"127.0.0.1:{self.discovered.port} ({error}); {BLOCKED}",
                        may_have_run=False,
                    ) from None
                raise ConnectionLostError(
                    f"the connection to Obsidian broke ({error!r})", may_have_run=True
                ) from None
            finally:
                connection.close()
            try:
                reply = json.loads(raw)
            except ValueError:
                raise ProtocolError(
                    f"Obsidian answered something that is not JSON: {raw[:200]!r}"
                ) from None
            if not isinstance(reply, dict) or "status" not in reply:
                raise ProtocolError(
                    f"Obsidian answered something that is not a reply: {raw[:200]!r}"
                )
            return cast("dict[str, Any]", reply)
        raise AssertionError("unreachable")
