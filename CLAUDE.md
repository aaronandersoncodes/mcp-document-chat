# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
uv pip install -e .            # install into .venv (Python 3.10–3.13)
uv run main.py                 # run the chat CLI (interactive; needs a TTY)
uv run main.py other_server.py # also connect extra MCP server scripts
uv run mcp_client.py           # smoke test: start mcp_server.py and print its tools
mcp dev mcp_server.py          # MCP Inspector for the server (from mcp[cli]; needs Node/npx)
```

There are no tests, linter or formatter configured yet.

Settings come from `.env` (see `.env.example`): `ANTHROPIC_API_KEY`, `CLAUDE_MODEL` (both asserted non-empty at import time in `main.py`), and `USE_UV` (`1` → server is started with `uv run mcp_server.py`, `0` → `python mcp_server.py`). Extra servers passed on the command line are always started with `uv run`, whatever `USE_UV` says.

## Conventions

- Always give function arguments appropriate type hints. For MCP tools and prompts this matters even more, because FastMCP generates the input schema Claude sees from those types.

## Architecture

`main.py` starts `mcp_server.py` as a child process and talks to it over stdio JSON-RPC through `MCPClient` (`mcp_client.py`, an async context manager around `mcp.ClientSession`). Every client, the doc server and any extras, goes into a `clients` dict that is passed to the chat.

- **Tools come from every client; prompts and resources come only from the doc client.** `core/tools.py` (`ToolManager`) merges `list_tools()` from all clients into Anthropic tool dicts. `core/cli_chat.py` (`CliChat`) uses only `doc_client` for `/commands` (prompts) and `@mentions` (resources).
- **Agent loop** (`core/chat.py`): send the history plus all tools to Claude; while `stop_reason == "tool_use"`, run each `tool_use` block via `ToolManager.execute_tool_requests` and append the results as a user message; otherwise return the text. Tools are re-listed from every server on each turn and again for each tool call (to find which client owns the name).
- **`@mentions`**: `CliChat._extract_resources` reads `docs://documents` for the ID list, then `docs://documents/{id}` for each mentioned doc, and inlines them as `<document id="...">` blocks inside a wrapper prompt.
- **`/commands`**: `CliChat._process_command` calls `get_prompt(command, {"doc_id": words[1]})`, so every prompt is assumed to take exactly one `doc_id` argument. The returned `PromptMessage`s are converted into Anthropic `MessageParam`s and appended to the history. A command with no document name raises `IndexError` (known bug).
- **Tab completion** (`core/cli.py`): `CliApp.initialize()` loads prompt names and doc IDs once at startup. Completion for `/cmd ` suggests doc IDs, and the auto-suggest shows `prompt.arguments[0].name`.
- `core/claude.py` is a thin `messages.create` wrapper (`max_tokens=8000`, no system prompt by default).

Documents live in an in-memory `docs` dict in `mcp_server.py`; edits are lost when the process exits.

## Defining MCP tools (and resources/prompts)

All server features use FastMCP decorators on the module-level `mcp = FastMCP("DocumentMCP", log_level="ERROR")` in `mcp_server.py`. The server runs with `mcp.run(transport="stdio")`. **Never `print()` to stdout in the server**: stdout carries the JSON-RPC stream, so log to stderr instead.

### Tools

```python
@mcp.tool(name="edit_document", description="What it does, written for Claude.")
def edit_document(
    doc_id: str = Field(description="Id of the document that will be edited"),
    old_str: str = Field(description="The text to replace. Must match exactly."),
):
    ...
```

- **The schema Claude sees is generated from the signature.** FastMCP builds `inputSchema` from the type hints and `pydantic.Field(description=...)` defaults. Parameters without a default become `required`. `ToolManager.get_all_tools` passes `name`, `description` and `inputSchema` straight through as Anthropic's `input_schema`. Descriptions on the tool and on each parameter are the only guidance Claude gets, so write them carefully.
- `name=` sets the tool name, which can differ from the Python function name (`read_doc_contents` vs `read_document`). Tool names must be unique across all connected servers: `_find_client_with_tool` uses the first client that has a matching name.
- **What a return value becomes** (`_convert_to_content`, mcp 1.8.0): `None` → no content (Claude gets `"[]"`); `str` → one `TextContent`; list/tuple → one item per element; anything else → pretty-printed JSON text; `Image` → `ImageContent`. On the client, `ToolManager` keeps only `TextContent` items and sends Claude `json.dumps([...texts])`, so image output is dropped.
- **Errors:** raise an exception (the code uses `ValueError`) and FastMCP returns `isError=True` with the message, which reaches Claude as a `tool_result` with `is_error: true`. Prefer raising to returning error strings. Note the `except` branch in `execute_tool_requests` reads `tool_output`, which is unbound if `call_tool` itself raised.
- Tools may be `async def`. FastMCP also injects a `Context` if you add a parameter typed `Context`.
- Check a new tool's schema with `uv run mcp_client.py` or `mcp dev mcp_server.py` before trying it through the chat.

### Resources

- Fixed URI: `@mcp.resource("docs://documents", mime_type="application/json")`. Templated: `@mcp.resource("docs://documents/{doc_id}", mime_type="text/plain")`, where the `{doc_id}` placeholder must match a function parameter name.
- `MCPClient.read_resource` reads only `contents[0]`, `json.loads` it when `mimeType == "application/json"`, and otherwise returns the raw text. Non-text resources return `None`. A new JSON resource must declare that MIME type for the client to parse it.

### Prompts

- `@mcp.prompt(name="format", description=...)` returns `list[base.Message]` (e.g. `[base.UserMessage(text)]`). The name is the `/command`, and the description appears in Tab completion.
- Because of how `CliChat` calls prompts, a new prompt (like the planned `/summarize`) should take a single `doc_id: str = Field(...)` parameter. Prompts usually tell Claude which tools to call (e.g. `/format` tells it to use `edit_document`).
