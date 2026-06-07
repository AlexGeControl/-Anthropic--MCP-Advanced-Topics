---
lesson: 13
slug: "296285"
title: State and the StreamableHTTP transport
type: video
duration_min: null
video_id: HvW2By5D
transcript: raw/transcripts/13-state-and-the-streamablehttp-transport.md
status: notes-complete

# --- knowledge-graph metadata ---
concepts:
  - streamable-http-transport
  - stateless-http
  - horizontal-scaling
  - mcp-session
prerequisites:
  - "[[12-streamablehttp-in-depth]]"
leads_to:
  - "[[14-assessment-on-mcp-concepts]]"
  - "[[15-wrapping-up]]"
related:
  - "[[11-the-streamablehttp-transport]]"
tags: [streamablehttp, stateless, scaling, mcp, production, deployment]
---

# Lesson 13 — State and the StreamableHTTP Transport

> **One-line:** `stateless=True` enables horizontal scaling across multiple server instances but drops all server→client features; `json_response=True` drops streaming mid-response — both flags exist for production scaling scenarios where those features are unneeded.

## Concept map

```mermaid
graph TD
    SCALE["High traffic<br/>Need horizontal scaling"] -->|multiple instances<br/>+ load balancer| PROBLEM["Problem: GET SSE on Server A<br/>POST may go to Server B"]
    PROBLEM -->|solution| STATELESS["stateless=True<br/>No session IDs<br/>No long-lived SSE"]
    
    STATELESS --> LOST["Features lost:<br/>- Sampling<br/>- Progress notifications<br/>- Logging notifications<br/>- Resource subscriptions<br/>- Client initialization sequence"]
    STATELESS --> GAINED["Gained:<br/>- Horizontal scaling<br/>- Simpler load balancing<br/>- Reduced server load"]
    
    JSON["json_response=True"] --> NSTREAM["No streaming responses<br/>Client waits for complete result<br/>No intermediate progress"]
```

## Why this lesson exists

The previous two lessons explained *how* StreamableHTTP maintains server→client channels via SSE. This lesson explains *why* you'd deliberately give that up with `stateless=True` — and what the production tradeoffs are.

## Key ideas

### The scaling problem
With a single server instance, the long-lived GET SSE connection and POST requests go to the same machine. With a **load balancer** across N instances:
- Client's GET SSE connection → goes to Server A
- Client's POST (tool call) → may go to Server B
- Server B needs to push progress to Server A's client → impossible without cross-instance coordination

### The stateless solution
`stateless=True` eliminates session IDs and the GET SSE pathway. Every POST is independent — no session, no routing complexity. The load balancer can send requests anywhere.

### What `stateless=True` disables

| Feature | Disabled? |
|---|---|
| Session IDs | Yes — server assigns none |
| Long-lived SSE connection (GET) | Yes — server doesn't maintain one |
| Sampling requests (server→client) | Yes |
| Progress notifications | Yes |
| Logging notifications | Yes |
| Resource subscriptions | Yes |
| Client initialization sequence | Yes — client skips `initialize` + `initialized_notification` |

### What `json_response=True` does
POST requests return the final result as a single JSON object — no streaming SSE. The client waits for the full tool execution to complete. No intermediate `progress_notification` or `logging_message_notification` messages reach the client during the wait.

### The takeaway rule
> Use the same transport settings in development as in production. If you plan to deploy stateless+json, develop with those flags — otherwise you'll debug "why do progress bars work locally but not in production?" at 2am.

```python
# Production stateless server
mcp = FastMCP("my-server", host="0.0.0.0", port=8001, stateless=True, json_response=True)
mcp.run(transport='streamable-http')
```

## Connections
- ⬅ [[12-streamablehttp-in-depth]] established the session/SSE mechanism that `stateless=True` bypasses
- ⬅ [[11-the-streamablehttp-transport]] introduced the two flags and their effect
- ➡ Completes the transport arc; now you can make an informed production transport decision

> [!tip] Phone takeaway
> **`stateless=True` = horizontal scaling, no server→client features.** The load balancer can't route SSE connections to the right instance, so the entire SSE mechanism is dropped. Use it when you need to scale and don't need sampling/progress/logging. Match dev and prod settings.
