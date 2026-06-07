---
lesson: 6
slug: "296289"
title: Roots
type: video
duration_min: null
video_id: THAazXK6
transcript: raw/transcripts/06-roots.md
status: notes-complete

# --- knowledge-graph metadata ---
concepts:
  - mcp-roots
  - mcp-client-primitives
  - path-permissions
prerequisites:
  - "[[04-log-and-progress-notifications]]"
  - "[[05-notifications-walkthrough]]"
leads_to:
  - "[[07-roots-walkthrough]]"
related:
  - "[[02-sampling]]"
tags: [roots, permissions, filesystem, mcp, client-primitives]
---

# Lesson 6 — Roots

> **One-line:** Roots are the client's way of declaring which filesystem paths (or URIs) the server is permitted to operate within — both a permission fence and an autonomous discovery mechanism.

## Concept map

```mermaid
graph TD
    USER["User starts server<br/>with --roots /home/user/videos"] 
    USER -->|roots list| SERVER
    
    subgraph SERVER
        LR["ListRoots tool<br/>returns granted roots"]
        RD["ReadDirectory tool<br/>lists files in a root"]
        CV["ConvertVideo tool<br/>(original tool)"]
        PAL["is_path_allowed(path, roots)<br/>must check before file access"]
    end
    
    LR -->|Claude discovers| MODEL["LLM autonomously<br/>finds bikin.mp4"]
    MODEL -->|found file| CV
    PAL -->|blocks paths outside roots| SECURITY["Access denied"]
```

## Why this lesson exists

Without roots, a server either needs the full absolute path from the user ("convert `/home/user/videos/bikin.mp4`") or can scan the entire filesystem. Roots solve both problems:
1. **Permission control** — the server only accesses folders the user explicitly granted
2. **Autonomous discovery** — Claude can explore the granted roots to find files without the user providing full paths

## Key ideas

### Roots = URIs the client grants
A root is any valid URI a client declares as an accessible scope for the server. Typically file paths (`file:///home/user/videos`), but the spec allows HTTP URIs too.

### Three tools to add to a roots-aware server
```python
# 1. List the declared roots
@mcp.tool()
def list_roots(ctx: Context) -> list[str]:
    return [str(r.uri) for r in ctx.client_roots]

# 2. Read directory contents within a root
@mcp.tool()
def read_dir(path: str, ctx: Context) -> list[str]:
    if not is_path_allowed(path, ctx.client_roots):
        raise PermissionError(f"Path {path} is outside granted roots")
    return os.listdir(path)

# 3. Original file operation — now with access check
@mcp.tool()
def convert_video(path: str, ctx: Context) -> str:
    if not is_path_allowed(path, ctx.client_roots):
        raise PermissionError(f"Path {path} is outside granted roots")
    # ... convert
```

### The SDK does NOT enforce roots automatically
The developer must call `is_path_allowed()` (or equivalent) in every tool that accesses the filesystem. The MCP SDK only provides the roots list — enforcement is manual.

### `ListRoots` is optional
Instead of a `list_roots` tool, you can include the roots list in the system prompt directly. The tool approach lets Claude check roots dynamically mid-conversation.

## Connections
- ⬅ Follows [[04-log-and-progress-notifications]]; completes the client-side primitives arc (sampling + roots)
- ➡ Coding demo in [[07-roots-walkthrough]]
- 📖 Pairs with [[02-sampling]] — both are **client-exposed primitives** (not server-exposed)

> [!warning] Staleness
> `ctx.client_roots` access pattern — verify the attribute name in the current Python MCP SDK. The high-level concept is stable but the exact API may vary.

> [!tip] Phone takeaway
> **Roots = the client tells the server "you may only touch these paths."** Add `ListRoots` + `ReadDirectory` + manual `is_path_allowed()` checks to every file-touching tool. The SDK delivers the roots list; enforcement is on you.
