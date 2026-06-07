---
lesson: 4
slug: "296284"
title: Log and progress notifications
type: video
duration_min: null
video_id: S1NN5gQM
transcript: raw/transcripts/04-log-and-progress-notifications.md
status: notes-complete

# --- knowledge-graph metadata ---
concepts:
  - mcp-notifications
  - log-notification
  - progress-notification
prerequisites:
  - "[[02-sampling]]"
  - "[[03-sampling-walkthrough]]"
leads_to:
  - "[[05-notifications-walkthrough]]"
related:
  - "[[02-sampling]]"
tags: [notifications, progress, logging, mcp, ux]
---

# Lesson 4 — Log and Progress Notifications

> **One-line:** Servers push real-time log messages and progress updates to the client during long-running tools — purely a UX feature, but critical for not alarming users with silent waits.

## Concept map

```mermaid
graph TD
    TOOL["@mcp.tool(context: Context)"]
    TOOL -->|context.info('message')| LOG[LoggingMessage → client]
    TOOL -->|context.report_progress(done, total)| PROG[ProgressNotification → client]
    LOG -->|log_callback| DISPLAY["Terminal / UI output"]
    PROG -->|progress_callback| DISPLAY
```

## Why this lesson exists

A long-running tool call (e.g. web research, report generation) appears frozen to the user without feedback. Progress and log notifications let the server **push intermediate status** back to the client in real time. Unlike sampling, these are **fire-and-forget notifications** — no response required.

## Key ideas

### Server side: `context` argument is automatic
FastMCP tools receive the `Context` object automatically as the last parameter. No decorator change needed.

```python
@mcp.tool(name="research", description="Research a given topic")
async def research(
    topic: str = Field(description="Topic to research"),
    *,
    context: Context
):
    await context.info("About to do research...")
    await context.report_progress(20, 100)
    sources = await do_research(topic)

    await context.info("Writing report...")
    await context.report_progress(70, 100)
    results = await generate_report(sources)
    return results
```

### Client side: two callbacks
```python
async def log_handler(params: LoggingMessageNotificationParams):
    print(f"[LOG] {params.data}")

async def progress_handler(params: ProgressNotificationParams):
    print(f"[PROGRESS] {params.progress}/{params.total}")

# Pass log handler to session:
async with ClientSession(read, write, logging_callback=log_handler) as session:
    # Pass progress handler to the tool call:
    result = await session.call_tool(
        "research", {"topic": "quantum computing"},
        progress_callback=progress_handler
    )
```

### Optional — purely UX
If the client doesn't pass these callbacks, the server's `context.info()` / `context.report_progress()` calls are no-ops. The feature is additive and safe to omit.

## Code examples
See `raw/assignments/04-log-and-progress-notifications/`:
- `01_example.py` — server-side tool with `context.info()` and `context.report_progress()`
- `02_example.py` — (implied) client-side callback wiring

## Connections
- ⬅ Follows [[02-sampling]] (the other server-initiated message pattern)
- ➡ Coding demo in [[05-notifications-walkthrough]]
- ➡ Architecture context: [[09-json-message-types]] explains `ProgressNotification` as a notification type

> [!warning] Staleness
> The `logging_callback` parameter name and `progress_callback` placement (on `call_tool` not the session) should be verified against the current MCP Python SDK. These APIs can shift between minor releases.

> [!tip] Phone takeaway
> Server-side: `context.info("msg")` and `context.report_progress(done, total)`. Client-side: `logging_callback` on the session, `progress_callback` on `call_tool`. No changes to tool signatures needed — `Context` auto-injects.
