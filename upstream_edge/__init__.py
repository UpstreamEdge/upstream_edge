"""Upstream Edge Python integrations.

AI agents: read ``AGENTS.md`` in this directory before writing code against
``obsidian_db`` or ``obsidian_api``. It is also at
https://github.com/UpstreamEdge/upstream_edge/blob/main/AGENTS.md.
"""

from importlib.metadata import version

__all__ = ["__version__"]

__version__ = version("upstream-edge")
