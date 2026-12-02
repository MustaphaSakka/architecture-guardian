"""Top-level stdio entry point for the Architecture Guardian MCP server."""

from __future__ import annotations

from architecture_guardian.bootstrap.mcp import main

__all__ = ["main"]

if __name__ == "__main__":
    main()
