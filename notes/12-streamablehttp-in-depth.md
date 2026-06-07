---
lesson: 12
slug: "296286"
title: StreamableHTTP in depth
type: video
duration_min: null
video_id: 8PKjstab
transcript: raw/transcripts/12-streamablehttp-in-depth.md
status: notes-complete

# --- knowledge-graph metadata ---
concepts:
  - streamable-http-transport
  - server-sent-events
  - mcp-session
prerequisites:
  - "[[11-the-streamablehttp-transport]]"
leads_to:
  - "[[13-state-and-the-streamablehttp-transport]]"
related:
  - "[[09-json-message-types]]"
tags: [streamablehttp, sse, session, mcp, transport, protocol]
---

# Lesson 12 — StreamableHTTP in Depth

> **One-line:** StreamableHTTP uses SSE (server-sent events) to create two types of open connections — one long-lived for server-initiated requests and one short-lived per tool call — giving HTTP bidirectionality through persistent streaming channels.

## Concept map

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server

    C->>S: POST /mcp (initialize_request)
    S-->>C: 200 + MCP-Session-ID header

    C->>S: POST /mcp (initialized_notification) + MCP-Session-ID
    S-->>C: 200 OK

    C->>S: GET /mcp + MCP-Session-ID (open long-lived SSE)
    Note over C,S: Long-lived SSE: keeps connection open<br/>for server-initiated requests (sampling, logs)

    C->>S: POST /mcp (call_tool_request) + MCP-Session-ID
    S-->>C: SSE stream (progress messages + result)
    Note over C,S: Short-lived SSE: closes after tool_result
```

## Why this lesson exists

[[11-the-streamablehttp-transport]] established *that* HTTP can't do server→client pushes and that there's a "workaround." This lesson reveals the workaround: **SSE connections kept open by the client** that the server can write to at any time.

## Key ideas

### Session ID = client identity
During initialization, the server assigns a random `MCP-Session-ID` header in its response. The client includes this ID in every subsequent request. This lets the server route messages back to the correct client connection.

### Two SSE connection types

| Connection | Lifetime | Purpose |
|---|---|---|
| **Long-lived SSE** | Stays open throughout the session (GET /mcp) | Server-initiated: sampling requests, log notifications, tool-change notifications |
| **Short-lived SSE** | Opens on tool call, closes after result | Per-request: progress messages + the final `call_tool_result` |

### Initialization sequence (3 steps)
1. `POST /mcp` → `initialize_request` → server returns `200 + MCP-Session-ID`
2. `POST /mcp` (+ Session-ID) → `initialized_notification` → server returns `200`
3. `GET /mcp` (+ Session-ID) → opens the **long-lived SSE connection** (optional but needed for sampling/logs)

### Message routing

| Message | Which connection |
|---|---|
| Progress notifications | Long-lived SSE |
| Logging messages | Long-lived SSE |
| Sampling requests | Long-lived SSE |
| Tool call results | Short-lived SSE (tied to the specific POST) |

### Setting `stateless=true` kills this workaround
Without session IDs, the server can't route server-initiated messages. The long-lived GET SSE connection becomes impossible. All server→client features disappear.

## Connections
- ⬅ Follows [[11-the-streamablehttp-transport]] which introduced the constraint this solves
- ➡ [[13-state-and-the-streamablehttp-transport]] addresses when stateless makes sense (horizontal scaling)
- 📖 [[09-json-message-types]] classified which messages flow over which connection

> [!tip] Phone takeaway
> **Two SSE channels, one session ID.** Long-lived GET SSE = server pushes (sampling, logs). Short-lived SSE on each POST = progress + result. `stateless=true` eliminates the session ID and kills the long-lived channel. The session ID is how the server finds its client in a stateful HTTP world.
