---
lesson: 9
slug: "296290"
title: JSON message types
type: video
duration_min: null
video_id: UaJREBzo
transcript: raw/transcripts/09-json-message-types.md
status: notes-complete

# --- knowledge-graph metadata ---
concepts:
  - mcp-protocol
  - json-rpc
  - mcp-message-types
prerequisites:
  - "[[06-roots]]"
  - "[[07-roots-walkthrough]]"
leads_to:
  - "[[10-the-stdio-transport]]"
related:
  - "[[10-the-stdio-transport]]"
  - "[[11-the-streamablehttp-transport]]"
tags: [mcp, protocol, json-rpc, message-types, internals]
---

# Lesson 9 — JSON Message Types

> **One-line:** MCP is JSON-RPC under the hood; knowing the three message categories (Request/Result pairs, Notifications) and their direction (client→server vs server→client) is the key to understanding transport constraints.

## Concept map

```mermaid
graph LR
    subgraph "Request/Result pairs"
        CTS1["call_tool_request"] -->|expects| CTS2["call_tool_result"]
        CTS3["initialize_request"] -->|expects| CTS4["initialize_result"]
    end
    
    subgraph "Notifications (fire-and-forget)"
        N1["progress_notification"]
        N2["logging_message_notification"]
        N3["tool_change_notification"]
    end
    
    subgraph "Direction"
        C2S["Client → Server<br/>(most requests)"]
        S2C["Server → Client<br/>(sampling, logging, progress)"]
    end
```

## Why this lesson exists

The transport lessons ([[10-the-stdio-transport]], [[11-the-streamablehttp-transport]]) make no sense without understanding the message types. The **key insight** is that servers can initiate messages to clients (sampling requests, progress notifications) — and this **server→client direction** is exactly what HTTP struggles to support, creating the complexity in StreamableHTTP.

## Key ideas

### Three message categories

| Category | Pattern | Example |
|---|---|---|
| **Request/Result** | Always paired; one expects the other | `call_tool_request` + `call_tool_result` |
| **Notifications** | Fire-and-forget; no response | `progress_notification`, `logging_message_notification` |
| *(implicit)* **Results** | Responses to requests | Any `*_result` message |

### Two directions

| Direction | Messages |
|---|---|
| Client → Server | Most requests: tool calls, resource reads, prompt fetches, initialize |
| **Server → Client** | Sampling requests, progress notifications, log notifications, tool-change notifications |

The **server→client** direction is the critical one: HTTP naturally supports client→server requests but not server→client pushes. The StreamableHTTP transport's entire complexity stems from working around this.

### Schema source: TypeScript, not Python
The canonical MCP schema is a TypeScript file (`schema.ts`) in the MCP spec repository. It's type descriptions only — not executable code. The Python SDK implements this schema.

### JSON-RPC wire format
```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "search", "arguments": {}}}
{"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": "..."}]}}
```
Notifications omit the `id` field (no response expected).

## Connections
- ⬅ Conceptual foundation; follows the client-primitives arc (sampling, roots)
- ➡ [[10-the-stdio-transport]] shows how these messages flow over stdio
- ➡ [[11-the-streamablehttp-transport]] shows the HTTP constraint on server→client messages

> [!tip] Phone takeaway
> MCP = JSON-RPC. Three message types: **Request/Result pairs**, **Notifications** (no reply). **Servers can initiate messages to clients** — this fact alone explains why HTTP transport is complicated.
