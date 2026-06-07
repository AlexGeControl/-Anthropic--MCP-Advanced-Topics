# Advanced MCP ChatBot — Assignment Guide

This starter extends the completed `MCPChatBot` from the fundamental course.
Each TODO is tagged with the lesson that introduces it.

## Setup

```bash
cp .env.example .env           # fill in ANTHROPIC_API_KEY
uv sync                        # install deps
uv run python -m mcp_advanced  # launch the REPL (client mode)
```

The demo server (`mcp_advanced server`) starts automatically via `server_config.json`.

---

## Feature 1: Sampling (Lesson 2)

**Goal**: let the server's `summarize` tool call the client's LLM via
`ctx.session.create_message()` — no API key on the server.

**Files to edit**:
- `src/mcp_advanced/client.py` — implement `sampling_callback`, wire into `ClientSession`
- `src/mcp_advanced/server.py` — implement `summarize` tool body

**Test**:
```
Human: Summarize this text: "The Model Context Protocol enables standardized communication between AI models and external tools..."
```
You should see the server's `summarize` tool invoke the LLM through your callback.

---

## Feature 2: Log + Progress Notifications (Lesson 4)

**Goal**: make `analyze_repository` push live progress to the terminal.

**Files to edit**:
- `src/mcp_advanced/server.py` — replace `pass` lines with `ctx.info()` / `ctx.report_progress()`
- `src/mcp_advanced/client.py` — implement `log_callback` and `progress_callback`, wire them in

**Test**:
```
Human: Analyze the repository at /home/<you>/Workspace
```
You should see log messages and a progress counter while the tool scans files.

---

## Feature 3: Roots (Lesson 6)

**Goal**: grant the server access to specific paths; have the server enforce the scope.

**Files to edit**:
- `src/mcp_advanced/server.py` — implement `list_roots`, `read_directory`, `read_file`
- `src/mcp_advanced/client.py` — declare roots when connecting (via config or CLI)
- `server_config.json` — add a path to `"roots"` for the `advanced-demo` server

**Test**:
```
Human: What files are available to you?
```
Claude should call `list_roots` then `read_directory`, and refuse paths outside the granted scope.

---

## Feature 4: StreamableHTTP Transport (Lessons 11–13)

**Goal**: connect to a server running over HTTP instead of stdio.

**Files to edit**:
- `src/mcp_advanced/client.py` — implement the `streamable-http` branch in `connect_to_server`
- `server_config.json` — add an HTTP server entry with `"transport": "streamable-http"` and `"url": "http://localhost:8001/mcp"`

**Run the HTTP server** (in a separate terminal):
```bash
uv run python -m mcp_advanced server --http
```

**Update `server_config.json`**:
```json
{
  "mcpServers": {
    "advanced-demo-http": {
      "transport": "streamable-http",
      "url": "http://localhost:8001/mcp"
    }
  }
}
```

**Test**:
```
Human: Summarize this text: "StreamableHTTP allows MCP servers to run at public URLs..."
```

---

## Bonus: Stateless HTTP (Lesson 13)

Run the server with `stateless=True` and `json_response=True`:

```python
# server.py — modify run_server()
mcp = FastMCP("mcp-advanced-demo", host="0.0.0.0", port=8001,
              stateless_http=True, json_response=True)
```

Observe that progress notifications no longer arrive during `analyze_repository`.
This demonstrates the production tradeoff from Lesson 13.
