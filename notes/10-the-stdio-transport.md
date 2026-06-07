---
lesson: 10
slug: "296291"
title: The STDIO transport
type: video
duration_min: null
video_id: cTx3hRiA
transcript: raw/transcripts/10-the-stdio-transport.md
status: notes-complete

# --- knowledge-graph metadata ---
concepts:
  - stdio-transport
  - mcp-transport
  - mcp-protocol
prerequisites:
  - "[[09-json-message-types]]"
leads_to:
  - "[[11-the-streamablehttp-transport]]"
related:
  - "[[11-the-streamablehttp-transport]]"
tags: [stdio, transport, mcp, protocol, subprocess]
---

# Lesson 10 — The STDIO Transport

> **One-line:** Stdio is the simplest MCP transport — the client spawns the server as a subprocess and they communicate via `stdin`/`stdout` pipes, giving fully bidirectional communication at the cost of requiring both to run on the same machine.

## Concept map

```mermaid
graph LR
    CLIENT["MCP Client"] -->|write to stdin| SERVER["MCP Server subprocess"]
    SERVER -->|write to stdout| CLIENT
    
    subgraph "Initialization sequence"
        IR["initialize_request<br/>(client → server)"]
        IRES["initialize_result<br/>(server → client)"]
        IN["initialized_notification<br/>(client → server, no reply)"]
        IR --> IRES --> IN
    end
    
    CLIENT -->|can initiate requests| SERVER
    SERVER -->|can initiate requests!| CLIENT
```

## Why this lesson exists

Stdio is the transport you've been using throughout the fundamental course — understanding it explicitly helps contrast it with StreamableHTTP. The key property: **fully bidirectional** — either party can initiate a request at any time. This is what HTTP lacks.

## Key ideas

### Mechanism: pipes over subprocess
The client calls `subprocess.Popen(server_command, stdin=PIPE, stdout=PIPE)`. MCP messages are newline-delimited JSON written to `stdin` and read from `stdout`. The transport is invisible to your tool code.

### Initialization sequence (required, in order)
1. `initialize_request` (client → server): declares protocol version + capabilities
2. `initialize_result` (server → client): server acknowledges + declares its capabilities
3. `initialized_notification` (client → server, no reply): signals readiness

### Fully bidirectional = no transport constraint
Either party can initiate a message at any time. This is why sampling (server→client LLM request) and progress notifications work seamlessly over stdio — there is no HTTP "who can call whom" problem.

### The one hard constraint: same machine
Client and server **must run on the same physical machine**. Stdio pipes don't cross network boundaries. This is why HTTP transport exists at all — to enable servers at remote URLs.

### Message types over stdio

| Direction | Example messages |
|---|---|
| Client → Server | `initialize_request`, `call_tool_request`, `list_resources_request` |
| Server → Client | `initialize_result`, `call_tool_result`, sampling requests, log/progress notifications |

## Connections
- ⬅ [[09-json-message-types]] introduced the message categories that flow over this transport
- ➡ [[11-the-streamablehttp-transport]] solves the remote-hosting limitation at the cost of bidirectionality complexity
- 📖 This is the transport from the fundamental MCP course; remote deployment → StreamableHTTP

> [!tip] Phone takeaway
> **Stdio = subprocess + pipes.** Fully bidirectional (either side initiates). Same machine only. The initialization is always: `initialize_request` → `initialize_result` → `initialized_notification`. Everything that's hard about HTTP transport is easy here.
