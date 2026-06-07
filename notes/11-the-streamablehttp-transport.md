---
lesson: 11
slug: "296287"
title: The StreamableHTTP transport
type: video
duration_min: null
video_id: G2sDMd5D
transcript: raw/transcripts/11-the-streamablehttp-transport.md
status: notes-complete

# --- knowledge-graph metadata ---
concepts:
  - streamable-http-transport
  - mcp-transport
  - server-sent-events
prerequisites:
  - "[[10-the-stdio-transport]]"
leads_to:
  - "[[12-streamablehttp-in-depth]]"
related:
  - "[[09-json-message-types]]"
  - "[[13-state-and-the-streamablehttp-transport]]"
tags: [streamablehttp, transport, http, remote, sse, mcp]
---

# Lesson 11 — The StreamableHTTP Transport

> **One-line:** StreamableHTTP lets MCP servers run at public URLs, but HTTP's unidirectional nature means server→client messages (sampling, progress, logging) require workarounds — two special settings can disable those workarounds at the cost of losing those features.

## Concept map

```mermaid
graph TD
    STDIO["Stdio transport<br/>Bidirectional, same machine"] -->|needs remote hosting| HTTP["StreamableHTTP transport<br/>Remote hosting via HTTP"]
    
    HTTP --> LIMIT["HTTP constraint:<br/>Server cannot initiate to client"]
    LIMIT --> WORKAROUND["SSE workaround<br/>(see lesson 12)"]
    
    HTTP --> FLAG1["stateless=true<br/>Breaks sampling, progress, logging"]
    HTTP --> FLAG2["json_response=true<br/>Breaks streaming responses"]
    
    FLAG1 --> SCALE["Horizontal scaling OK<br/>but feature-reduced"]
```

## Why this lesson exists

The fundamental course deployed a server with `mcp.run(transport='sse')` — that transport is now deprecated. StreamableHTTP is the current standard. This lesson explains **why it's more complex than stdio** and what the two critical settings actually do.

## Key ideas

### Remote hosting = the whole point
StreamableHTTP lets your server live at `https://mcpserver.com` instead of a subprocess on the client's machine. Any client anywhere can connect.

### The HTTP constraint
HTTP is client-pulls-from-server. The client knows the server's URL; the server does **not** know the client's address, and the client may not be publicly reachable. This breaks all server→client messages: sampling requests, progress notifications, logging notifications.

### Two settings that trade features for simplicity

| Setting | Default | Effect when `true` |
|---|---|---|
| `stateless` | `false` | No session IDs; disables GET SSE connection; breaks sampling, progress, logging, roots |
| `json_response` | `false` | POST responses return final JSON only; no intermediate streaming; breaks progress/logs during execution |

Setting both to `true` gives a simple request-response API but loses all server→client features. The default (`false` for both) keeps features but requires the SSE workaround (see [[12-streamablehttp-in-depth]]).

### Common deployment trap
A server works locally over stdio → deployed with HTTP → sampling and progress bars break silently. Rule: **always develop with the same transport you'll use in production**.

### Server setup (FastMCP)
```python
# OLD (deprecated SSE transport)
mcp = FastMCP("my-server", port=8001)
mcp.run(transport='sse')

# NEW (StreamableHTTP)
mcp = FastMCP("my-server", host="0.0.0.0", port=8001)
mcp.run(transport='streamable-http')
```

## Connections
- ⬅ Replaces the deprecated SSE transport from [[10-the-stdio-transport]] family
- ➡ [[12-streamablehttp-in-depth]] explains the SSE session mechanism that preserves server→client messaging
- ➡ [[13-state-and-the-streamablehttp-transport]] explains when to use `stateless=true`

> [!warning] Staleness
> The `transport='sse'` from the fundamental course is deprecated since MCP spec `2025-03-26`. Use `transport='streamable-http'`. Client side: `streamablehttp_client(url)` from `mcp.client.streamable_http` replaces the old `sse_client`.

> [!tip] Phone takeaway
> **StreamableHTTP = remote hosting for MCP servers.** HTTP can't push from server to client, so features like sampling and progress require an SSE workaround. `stateless=true` + `json_response=true` drops those features but simplifies deployment. Always match dev and prod transports.
