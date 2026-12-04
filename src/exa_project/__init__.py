"""Use Exa (https://exa.ai) through its hosted MCP server."""

from exa_project.client import (
    ExaMCP,
    ExaMCPError,
    MissingAPIKeyError,
    advanced_search,
    agent_run,
    agent_run_status,
    fetch,
    search,
)

__all__ = [
    "ExaMCP", "ExaMCPError", "MissingAPIKeyError",
    "search", "advanced_search", "fetch", "agent_run", "agent_run_status",
]
