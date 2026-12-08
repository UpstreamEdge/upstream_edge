"""`status`: Where the app is (the reply's state), how long the Local API has been on and the
contract's fingerprint. It and describe are the only calls answered before sign-in.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from typing import Unpack

from ..app import BaseApp
from ..types import Common, StatusResult

__all__ = ["Status"]


class Status:
    """`status`: Where the app is (the reply's state), how long the Local API has been on and the
    contract's fingerprint. It and describe are the only calls answered before sign-in.

    Reads: changes nothing in the open database or on screen.

    Returns:
        uptime_secs: Seconds since the Local API started.
        request_count: Requests answered since Obsidian started.
        contract: The contract's fingerprint, as describe answers it: a client generated from
            another contract can tell.

    Example:
        # Where the app is (the state block) and the contract's fingerprint.
        app.status()
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        **common: Unpack[Common],
    ) -> StatusResult:
        """`status`: Where the app is (the reply's state), how long the Local API has been on and
        the contract's fingerprint. It and describe are the only calls answered before sign-in.

        Reads: changes nothing in the open database or on screen.

        Returns:
            uptime_secs: Seconds since the Local API started.
            request_count: Requests answered since Obsidian started.
            contract: The contract's fingerprint, as describe answers it: a client generated from
                another contract can tell.

        Example:
            # Where the app is (the state block) and the contract's fingerprint.
            app.status()
        """
        result = self._app._invoke("status", {**common}, action=None)
        return result
