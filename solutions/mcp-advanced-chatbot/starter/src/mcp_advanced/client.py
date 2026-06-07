"""Advanced MCPChatBot — extends the fundamental-course client with:

    * Sampling (L2)        — client-side LLM callback for server-initiated inference
    * Notifications (L4)   — log + progress callbacks during tool execution
    * Roots (L6)           — declare filesystem scopes to servers
    * StreamableHTTP (L11) — connect to remote HTTP servers as well as local stdio

Starting point: the completed MCPChatBot from the fundamental MCP course.
Each advanced feature is marked with a TODO label; implement them in lesson order.
"""

from __future__ import annotations

import asyncio
from contextlib import AsyncExitStack
from collections import defaultdict
from typing import Any

from anthropic import AsyncAnthropic
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
# TODO(streamable-http): also import streamablehttp_client
#   from mcp.client.streamable_http import streamablehttp_client
from mcp.types import (
    CreateMessageRequestParams,
    CreateMessageResult,
    RequestContext,
    TextContent,
)

from .config import load_server_config

DEFAULT_MODEL = "claude-sonnet-4-6"
MAX_TOKENS = 10_240
MAX_TOOL_CALLS = 10


# ---------------------------------------------------------------------------
# TODO(sampling) — implement the client-side sampling callback
# ---------------------------------------------------------------------------
# The sampling_callback is called by the MCP session whenever the server
# calls ctx.session.create_message(). Your job: take the server's message
# list, call the Anthropic LLM, and return a CreateMessageResult.
#
# Signature:
#   async def sampling_callback(
#       context: RequestContext,
#       params: CreateMessageRequestParams,
#   ) -> CreateMessageResult:
#       ...
#
# Hints:
#   - `params.messages` is a list of SamplingMessage objects.
#   - Convert each to Anthropic message format: {"role": m.role, "content": m.content.text}
#   - Call `anthropic_client.messages.create(...)` with these messages.
#   - Return CreateMessageResult(role="assistant", model=model, content=TextContent(...))
#
# You will wire this callback into ClientSession in connect_to_server below.


# ---------------------------------------------------------------------------
# TODO(notifications) — implement log + progress callbacks
# ---------------------------------------------------------------------------
# log_callback:     called with LoggingMessageNotificationParams when the server
#                   calls ctx.info() / ctx.warning() / etc.
# progress_callback: called with ProgressNotificationParams when the server
#                    calls ctx.report_progress().
#
# Simplest implementation: just print the incoming data.
# You will wire these into ClientSession and call_tool below.


class MCPChatBot:
    """MCP chatbot with advanced feature support."""

    def __init__(self, model: str = DEFAULT_MODEL) -> None:
        self.exit_stack = AsyncExitStack()
        self.anthropic = AsyncAnthropic()
        self.model = model
        self.available_capabilities: defaultdict[str, dict[str, Any]] = defaultdict(dict)
        self.sessions: dict[str, ClientSession] = {}

    # ------------------------------------------------------------------
    # Name encoding (unchanged from fundamental course)
    # ------------------------------------------------------------------

    def _enclose_name(self, util_name: str, server_name: str) -> str:
        return f"{server_name}__{util_name}"

    def _disclose_name(self, namespaced: str) -> tuple[str, str]:
        server_name, _, util_name = namespaced.partition("__")
        return server_name, util_name

    # ------------------------------------------------------------------
    # Capability registration (unchanged from fundamental course)
    # ------------------------------------------------------------------

    async def _safe_list_capability(self, list_call, server_name, label):
        try:
            return await list_call()
        except Exception as e:
            print(f"[{server_name}] {label} discovery failed: {e}")
            return None

    async def _register_tools(self, session, server_name):
        result = await self._safe_list_capability(session.list_tools, server_name, "tools")
        for tool in (result.tools if result else []):
            name = self._enclose_name(tool.name, server_name)
            self.available_capabilities["tools"][name] = {
                "name": name,
                "description": tool.description,
                "input_schema": tool.inputSchema,
            }

    async def _register_resources(self, session, server_name):
        result = await self._safe_list_capability(session.list_resources, server_name, "resources")
        for r in (result.resources if result else []):
            self.available_capabilities["resources"][str(r.uri)] = {
                "name": r.name, "description": r.description,
                "uri": str(r.uri), "server_name": server_name,
            }
        result = await self._safe_list_capability(
            session.list_resource_templates, server_name, "resource templates"
        )
        for rt in (result.resourceTemplates if result else []):
            self.available_capabilities["resources"][rt.uriTemplate] = {
                "name": rt.name, "description": rt.description,
                "uri": rt.uriTemplate, "server_name": server_name,
            }

    async def _register_prompts(self, session, server_name):
        result = await self._safe_list_capability(session.list_prompts, server_name, "prompts")
        for p in (result.prompts if result else []):
            self.available_capabilities["prompts"][p.name] = {
                "name": p.name, "description": p.description,
                "arguments": p.arguments, "server_name": server_name,
            }

    # ------------------------------------------------------------------
    # Server connection — ADD advanced features here
    # ------------------------------------------------------------------

    async def connect_to_server(self, server_name: str, server_config: dict[str, Any]) -> None:
        """Connect to one server and register its capabilities.

        Extended from the fundamental course to support:
          - sampling_callback (TODO)
          - log_callback (TODO)
          - StreamableHTTP transport (TODO)
          - roots (TODO)
        """
        transport = server_config.get("transport", "stdio")
        roots = server_config.get("roots", [])

        if transport == "stdio":
            # --- Stdio transport (same as fundamental course) ---
            params = StdioServerParameters(
                command=server_config["command"],
                args=server_config.get("args", []),
                env=server_config.get("env"),
            )
            read, write = await self.exit_stack.enter_async_context(stdio_client(params))

        elif transport == "streamable-http":
            # TODO(streamable-http): connect via HTTP instead of subprocess.
            # Use streamablehttp_client(url) where url = server_config["url"].
            # The call signature mirrors stdio_client:
            #   read, write = await self.exit_stack.enter_async_context(
            #       streamablehttp_client(server_config["url"])
            #   )
            raise NotImplementedError("TODO(streamable-http): implement HTTP transport")

        else:
            raise ValueError(f"Unknown transport: {transport!r}")

        # TODO(sampling): create the sampling_callback (defined above) and
        # pass it as `sampling_callback=` to ClientSession below.
        # TODO(notifications): pass `logging_callback=` to ClientSession below.
        session = await self.exit_stack.enter_async_context(
            ClientSession(
                read,
                write,
                # TODO(sampling):     sampling_callback=sampling_callback,
                # TODO(notifications): logging_callback=log_callback,
            )
        )
        init = await session.initialize()

        # TODO(roots): if roots is non-empty, declare them to the server.
        # In the MCP Python SDK this is done by passing `roots=` to the
        # session initializer or calling session.send_roots_list_changed() after
        # initialization. Check the current SDK docs for the exact API.

        if init.capabilities.tools:
            await self._register_tools(session, server_name)
        if init.capabilities.resources:
            await self._register_resources(session, server_name)
        if init.capabilities.prompts:
            await self._register_prompts(session, server_name)

        self.sessions[server_name] = session

    async def connect_to_servers(self, config_path: str = "server_config.json") -> None:
        config = load_server_config(config_path)
        for server_name, srv_cfg in config["mcpServers"].items():
            await self.connect_to_server(server_name, srv_cfg)

    # ------------------------------------------------------------------
    # Agentic loop — ADD progress_callback here
    # ------------------------------------------------------------------

    async def process_query(self, query: str | list[dict[str, str]]) -> None:
        """Run the agentic loop: Claude → tool calls → repeat."""
        messages = (
            [{"role": "user", "content": query}]
            if isinstance(query, str)
            else query
        )

        for _ in range(MAX_TOOL_CALLS):
            ai_message = await self.anthropic.messages.create(
                model=self.model,
                max_tokens=MAX_TOKENS,
                system=(
                    "You are a helpful assistant connected to MCP tools. "
                    "Use the available tools when they match the user's request."
                ),
                messages=messages,
                tools=self.list_tools(),
                tool_choice={"type": "auto"},
            )
            messages.append({"role": "assistant", "content": ai_message.content})

            for block in ai_message.content:
                if block.type == "text":
                    print(f"\nAssistant: {block.text}")

            if ai_message.stop_reason != "tool_use":
                break

            user_content = []
            for block in ai_message.content:
                if block.type != "tool_use":
                    continue
                server_name, tool_name = self._disclose_name(block.name)
                session = self.sessions[server_name]
                is_error = False
                content = []
                try:
                    result = await session.call_tool(
                        name=tool_name,
                        arguments=block.input,
                        # TODO(notifications): pass progress_callback=progress_callback
                        # to surface ctx.report_progress() updates in the terminal.
                    )
                    for cb in result.content:
                        if hasattr(cb, "text"):
                            content.append({"type": "text", "text": cb.text})
                    is_error = result.isError
                except Exception as e:
                    content = f"Tool {block.name} failed: {e}"
                    is_error = True
                user_content.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": content or "(no output)",
                    "is_error": is_error,
                })
            messages.append({"role": "user", "content": user_content})
        else:
            print("\n[ABORTED] Max tool calls reached.")

    # ------------------------------------------------------------------
    # REPL helpers (unchanged from fundamental course)
    # ------------------------------------------------------------------

    def list_tools(self) -> list[dict]:
        return list(self.available_capabilities["tools"].values())

    async def get_resource(self, resource_uri: str, template_args: dict | None = None) -> str:
        server_name = self.available_capabilities["resources"][resource_uri]["server_name"]
        session = self.sessions[server_name]
        if template_args:
            resource_uri = resource_uri.format(**template_args)
        msg = await session.read_resource(resource_uri)
        return "\n".join(b.text for b in msg.contents if hasattr(b, "text"))

    def list_prompts(self) -> None:
        if not self.available_capabilities["prompts"]:
            print("No prompts available.")
            return
        for i, p in enumerate(self.available_capabilities["prompts"].values(), 1):
            print(f"\n{i}. [{p['server_name']}] {p['name']}: {p['description']}")
            for arg in (p["arguments"] or []):
                req = " (required)" if arg.required else ""
                print(f"   - {arg.name}{req}: {arg.description}")

    async def execute_prompt(self, prompt_name: str, args: dict[str, Any]) -> list[dict]:
        server_name = self.available_capabilities["prompts"][prompt_name]["server_name"]
        session = self.sessions[server_name]
        msg = await session.get_prompt(prompt_name, args)
        return [
            {"role": m.role, "content": m.content.text}
            for m in msg.messages
            if m.content.type == "text"
        ]

    async def chat_loop(self) -> None:
        """Interactive REPL with @resource and /prompt command support."""
        print("\nMCP Advanced ChatBot ready. Commands:")
        print("  @<uri>          — read a resource")
        print("  /prompts        — list available prompts")
        print("  /prompt <name> <k=v> ... — run a prompt")
        print("  quit            — exit")

        while True:
            try:
                query = input("\nHuman: ").strip()
                if not query:
                    continue
                if query.lower() == "quit":
                    break

                if query.startswith("@"):
                    topic = query[1:]
                    uri = "papers://topics" if topic == "topics" else "papers://{topic}"
                    content = await self.get_resource(uri, template_args={"topic": topic})
                    print(f"@{uri}:\n{content}")
                    continue

                if query.startswith("/"):
                    parts = query.split()
                    cmd = parts[0].lower()
                    if cmd == "/prompts":
                        self.list_prompts()
                    elif cmd == "/prompt":
                        if len(parts) < 2:
                            print("Usage: /prompt <name> <arg=value> ...")
                            continue
                        name = parts[1]
                        kv = {}
                        for part in parts[2:]:
                            if "=" in part:
                                k, v = part.split("=", 1)
                                kv[k] = v
                        messages = await self.execute_prompt(name, kv)
                        await self.process_query(messages)
                    else:
                        print(f"Unknown command: {cmd}")
                    continue

                await self.process_query(query)
            except Exception as e:
                print(f"\nError: {e}")

    async def cleanup(self) -> None:
        await self.exit_stack.aclose()


# ---------------------------------------------------------------------------
# Entrypoints
# ---------------------------------------------------------------------------

async def run(config_path: str = "server_config.json") -> None:
    load_dotenv()
    bot = MCPChatBot()
    try:
        await bot.connect_to_servers(config_path)
        await bot.chat_loop()
    finally:
        await bot.cleanup()


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
