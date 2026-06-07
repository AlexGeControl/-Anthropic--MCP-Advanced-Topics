"""Demo MCP server: advanced features lab.

This server demonstrates three advanced MCP features:
  1. Sampling  — server requests LLM inference from the client
  2. Notifications — server pushes log + progress updates to client
  3. Roots      — server enforces client-granted filesystem paths

Run:
    uv run python -m mcp_advanced server           # stdio (default)
    uv run python -m mcp_advanced server --http    # StreamableHTTP on port 8001
"""
from __future__ import annotations

import asyncio
import os
import pathlib
from typing import Annotated

from mcp import Context
from mcp.server.fastmcp import FastMCP
from mcp.types import (
    CreateMessageRequestParams,
    CreateMessageResult,
    SamplingMessage,
    TextContent,
)
from pydantic import Field

mcp = FastMCP(
    "mcp-advanced-demo",
    host="0.0.0.0",
    port=8001,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_path_allowed(path: str, roots: list[str]) -> bool:
    """Return True iff path is inside at least one of the granted roots."""
    p = pathlib.Path(path).resolve()
    for root_uri in roots:
        # Roots are file:// URIs or plain paths
        root_path = pathlib.Path(root_uri.removeprefix("file://")).resolve()
        try:
            p.relative_to(root_path)
            return True
        except ValueError:
            continue
    return False


def _get_roots(ctx: Context) -> list[str]:
    """Return the list of root URIs granted by the client."""
    return [str(r.uri) for r in (ctx.client_roots or [])]


# ---------------------------------------------------------------------------
# Feature 1: Sampling
# ---------------------------------------------------------------------------

@mcp.tool()
async def summarize(
    text: Annotated[str, Field(description="The text to summarize")],
    ctx: Context,
) -> str:
    """Summarize text by asking the client's LLM via the sampling mechanism.

    This tool never directly calls an LLM — it delegates inference to the
    client via ctx.session.create_message(), demonstrating MCP sampling.
    """
    # TODO(sampling): call ctx.session.create_message() with a SamplingMessage
    # asking the client's LLM to summarize `text`. Return the result text.
    #
    # Hints:
    #   result = await ctx.session.create_message(
    #       messages=[SamplingMessage(
    #           role="user",
    #           content=TextContent(type="text", text=<your prompt>),
    #       )],
    #       max_tokens=1024,
    #       system_prompt="You are a concise summarizer.",
    #   )
    #   if result.content.type == "text":
    #       return result.content.text
    raise NotImplementedError("TODO(sampling): implement ctx.session.create_message()")


# ---------------------------------------------------------------------------
# Feature 2: Log + progress notifications
# ---------------------------------------------------------------------------

@mcp.tool()
async def analyze_repository(
    repo_path: Annotated[str, Field(description="Path to a directory to analyze")],
    ctx: Context,
) -> str:
    """Count files by extension in a directory, reporting progress as it runs.

    Demonstrates log and progress notifications from an MCP tool.
    """
    # TODO(notifications): replace each `pass` below with the appropriate
    # context call (ctx.info() for logs, ctx.report_progress() for progress).
    #
    # Available methods:
    #   await ctx.info("message string")
    #   await ctx.report_progress(progress: int, total: int)

    roots = _get_roots(ctx)
    if roots and not _is_path_allowed(repo_path, roots):
        raise PermissionError(f"{repo_path!r} is outside granted roots: {roots}")

    path = pathlib.Path(repo_path)
    if not path.is_dir():
        raise ValueError(f"{repo_path!r} is not a directory")

    # Step 1: collect all files
    pass  # TODO: await ctx.info(f"Scanning {repo_path} ...")
    all_files = list(path.rglob("*"))
    total = len(all_files)
    pass  # TODO: await ctx.report_progress(0, total)

    # Step 2: count by extension
    counts: dict[str, int] = {}
    for i, f in enumerate(all_files, 1):
        if f.is_file():
            ext = f.suffix or "(no ext)"
            counts[ext] = counts.get(ext, 0) + 1
        if i % max(1, total // 10) == 0:
            pass  # TODO: await ctx.report_progress(i, total)

    # Step 3: done
    pass  # TODO: await ctx.info("Analysis complete")
    pass  # TODO: await ctx.report_progress(total, total)

    lines = [f"Repository analysis of {repo_path}:", f"Total files: {total}", ""]
    for ext, count in sorted(counts.items(), key=lambda x: -x[1]):
        lines.append(f"  {ext:20s} {count:5d}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Feature 3: Roots
# ---------------------------------------------------------------------------

@mcp.tool()
async def list_roots(ctx: Context) -> list[str]:
    """Return the filesystem roots the client has granted this server."""
    # TODO(roots): return the roots from ctx.client_roots as string URIs.
    raise NotImplementedError("TODO(roots): implement list_roots")


@mcp.tool()
async def read_directory(
    path: Annotated[str, Field(description="Directory path to list")],
    ctx: Context,
) -> list[str]:
    """List files and subdirectories in path (must be within a granted root)."""
    # TODO(roots): check _is_path_allowed(path, roots) before os.listdir(path).
    # Raise PermissionError if outside granted roots.
    raise NotImplementedError("TODO(roots): implement read_directory with root check")


@mcp.tool()
async def read_file(
    path: Annotated[str, Field(description="File path to read")],
    ctx: Context,
) -> str:
    """Read a text file (must be within a granted root)."""
    # TODO(roots): check roots, then return Path(path).read_text(errors="replace")
    raise NotImplementedError("TODO(roots): implement read_file with root check")


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def run_server(transport: str = "stdio") -> None:
    mcp.run(transport=transport)
