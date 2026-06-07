---
lesson: 2
slug: "296288"
title: Sampling
type: video
duration_min: null
video_id: 9O1zhiax
transcript: raw/transcripts/02-sampling.md
status: notes-complete

# --- knowledge-graph metadata ---
concepts:
  - sampling
  - mcp-client-primitives
  - create-message
prerequisites:
  - "[[01-my-profile]]"
leads_to:
  - "[[03-sampling-walkthrough]]"
related:
  - "[[04-log-and-progress-notifications]]"
tags: [sampling, mcp, client-primitives, advanced]
---

# Lesson 2 — Sampling

> **One-line:** MCP servers can request LLM text generation from the client, shifting API-key ownership and token costs entirely to the client side.

## Concept map

```mermaid
graph TD
    TOOL["@mcp.tool<br/>summarize(text, ctx)"]
    TOOL -->|ctx.session.create_message()| CB["Client sampling callback"]
    CB -->|calls| LLM["LLM (Anthropic SDK)"]
    LLM -->|CreateMessageResult| CB
    CB -->|text result| TOOL
    TOOL -->|returned text| USER[User]
    
    subgraph Client
        CB
        LLM
    end
    subgraph Server
        TOOL
    end
```

## Why this lesson exists

Standard MCP servers access LLMs directly, requiring API keys and token-budget management server-side. Sampling inverts this: the **server requests inference from the client's LLM**. This is the "client-side primitive" counterpart to tools/resources/prompts. It matters most for **public servers** — a server at `mcpserver.com` can call LLMs without exposing credentials or incurring costs.

## Key ideas

### Sampling = server → client LLM request
The server calls `ctx.session.create_message(messages=[...], max_tokens=N, system_prompt=...)` from inside a tool function. The client's **`sampling_callback`** receives the request, calls the LLM, and returns a `CreateMessageResult`. The server never touches an API key.

### Server-side: `create_message` inside a tool
```python
@mcp.tool()
async def summarize(text_to_summarize: str, ctx: Context):
    result = await ctx.session.create_message(
        messages=[SamplingMessage(role="user", content=TextContent(
            type="text", text=f"Please summarize:\n{text_to_summarize}"
        ))],
        max_tokens=4000,
        system_prompt="You are a helpful research assistant",
    )
    if result.content.type == "text":
        return result.content.text
    raise ValueError("Sampling failed")
```

### Client-side: `sampling_callback` wires to SDK
```python
async def sampling_callback(context: RequestContext, params: CreateMessageRequestParams):
    text = await chat(params.messages)   # calls Anthropic SDK
    return CreateMessageResult(
        role="assistant", model=model,
        content=TextContent(type="text", text=text),
    )

async with ClientSession(read, write, sampling_callback=sampling_callback) as session:
    await session.initialize()
```

### Why public servers need this
A public MCP server exposed on the internet can't embed Anthropic API keys (security risk) or pay for every anonymous user's inference (cost risk). With sampling, the **client** holds the credentials and pays — the server is just orchestration logic.

## Code examples
See `raw/assignments/02-sampling/`:
- `01_example.py` — server-side `@mcp.tool` with `ctx.session.create_message`
- `02_example.py` — client-side `sampling_callback` implementation
- `03_example.py` — `ClientSession` construction with `sampling_callback=`

## Connections
- ⬅ Builds on the fundamental MCP client/server model from the prerequisite course
- ➡ Coding demo in [[03-sampling-walkthrough]]
- 📖 Pairs with [[04-log-and-progress-notifications]] as the two "server-initiated" patterns

> [!tip] Phone takeaway
> **Sampling = server asks the client's LLM.** Server calls `ctx.session.create_message()` → client's `sampling_callback` → LLM → result back to server. No API key on the server; client pays.
