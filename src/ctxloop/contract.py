"""Versioned discovery for local CtxLoop integration."""

from ctxloop import __version__


def describe() -> dict:
    from ctxloop.mcp_server import TOOLS

    return {
        "name": "ctxloop",
        "contractVersion": 1,
        "implementationVersion": __version__,
        "operations": {
            "index": {"transport": "cli", "command": ["build"]},
            "indexStatus": {"transport": "cli", "command": ["status"]},
            "tokenAnalytics": {"transport": "cli", "command": ["stats", "--json"]},
            "evaluate": {"transport": "cli", "command": ["eval"]},
            "offlineReport": {"transport": "cli", "command": ["report"]},
            "migrate": {"transport": "cli", "command": ["migrate"]},
        },
        "mcp": {"command": ["serve"], "tools": TOOLS},
    }
