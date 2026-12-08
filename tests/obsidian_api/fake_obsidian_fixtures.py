"""The fixtures of the client's tests: a folder, and stand-in Obsidians
running in it (`fake_obsidian.py`).

A test file loads this module by naming it in `pytest_plugins`, and asks for
`no_sleep` in `pytestmark`. It is not a `conftest.py`: pytest keeps one module
of that name, and tests elsewhere import helpers from theirs by it.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from fake_obsidian import FakeObsidian

from upstream_edge.obsidian_api import CONTRACT, app


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def launch(folder: Path) -> Iterator[Callable[..., FakeObsidian]]:
    """`launch(pid=.., contract=.., state=..)` starts one more fake Obsidian in the folder."""
    started: list[FakeObsidian] = []

    def start(
        pid: int = 4242,
        contract: str | None = None,
        state: dict[str, Any] | None = None,
        api_version: int = 1,
    ) -> FakeObsidian:
        fake = FakeObsidian(
            folder, pid, CONTRACT if contract is None else contract, state, api_version
        )
        started.append(fake)
        return fake

    yield start
    for fake in started:
        fake.stop()


@pytest.fixture
def fake(launch: Callable[..., FakeObsidian]) -> FakeObsidian:
    return launch()


@pytest.fixture
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """The client's pauses between tries, recorded and not slept. (`time.sleep`
    itself is replaced, so a test that has to wait uses a `threading.Event`.)"""
    slept: list[float] = []
    monkeypatch.setattr(app.time, "sleep", lambda seconds: slept.append(seconds))
    return slept
