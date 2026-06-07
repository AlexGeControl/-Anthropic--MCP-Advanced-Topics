"""Config loader for the advanced MCP chatbot.

Extends the fundamental-course loader to support two additional server fields:
  transport: "stdio" (default) | "streamable-http"
  roots:     list of file:// URIs or plain paths to grant this server
"""
from __future__ import annotations

import json


def load_server_config(path: str) -> dict:
    """Load and validate server_config.json.

    Returns a dict with the ``mcpServers`` key. Each server entry has:
      - command / args / env  (stdio transport)
      - url                   (streamable-http transport)
      - transport             (optional, default "stdio")
      - roots                 (optional list of path strings)
    """
    try:
        with open(path) as f:
            data = json.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"Server config not found: {path!r}")
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in {path!r}: {e}") from e

    servers = data.get("mcpServers", {})
    return {"mcpServers": servers}
