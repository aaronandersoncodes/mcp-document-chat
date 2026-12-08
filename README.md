# MCP Document Chat

A command-line chat app that gives Claude access to a set of documents through the **Model Context Protocol (MCP)**. You chat with Claude in your terminal; Claude reads and edits documents by calling tools on a separate MCP server, and you can pull documents into a question or run server-defined commands on them.

```
> What does @report.pdf say about the condenser tower?
> /format plan.md
```

## Features

- **Chat with Claude** in the terminal, with an agent loop that lets Claude call tools until it has an answer.
- **MCP document server** offering:
  - **Tools:** `read_doc_contents` and `edit_document`, which Claude calls on its own.
  - **Resources:** `docs://documents` lists every document; `docs://documents/{doc_id}` returns one.
  - **Prompts:** `/format` rewrites a document in Markdown.
- **`@mentions`** put a document's text straight into your question.
- **`/commands`** run prompts defined on the server, with Tab completion for commands and document names.
- **More servers:** pass extra MCP server scripts on the command line and Claude can use their tools too.

## How it works

```
Claude API  ⇄  Chat loop (core/)  ⇄  MCPClient  ⇄ stdio / JSON-RPC ⇄  mcp_server.py
```

`main.py` starts `mcp_server.py` as a child process and connects to it with `MCPClient`. The two exchange JSON-RPC messages over the process's standard input and output. The chat loop collects the tools from every connected server, sends them to Claude, runs any tool Claude asks for, and returns the results until Claude gives a final answer.

| File | Purpose |
|---|---|
| `main.py` | Entry point: loads settings, starts the MCP servers, runs the CLI |
| `mcp_server.py` | The document server: tools, resources and prompts, built with FastMCP |
| `mcp_client.py` | Connects to an MCP server and wraps its requests |
| `core/chat.py` | The agent loop between Claude and the tools |
| `core/cli_chat.py` | Handles `@mentions` and `/commands` |
| `core/cli.py` | Terminal interface and Tab completion (prompt-toolkit) |
| `core/tools.py` | Gathers tools from every server and runs Claude's tool calls |
| `core/claude.py` | Thin wrapper around the Anthropic API |

## Tech stack

Python 3.10–3.13 · [Anthropic API](https://docs.anthropic.com) · [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) (FastMCP) · prompt-toolkit · uv

## Getting started

You need Python 3.10–3.13 and an [Anthropic API key](https://console.anthropic.com).

1. Clone the repo and create your settings file:

   ```bash
   git clone https://github.com/aaronandersoncodes/mcp-document-chat.git
   cd mcp-document-chat
   cp .env.example .env
   ```

   Then open `.env` and fill in `ANTHROPIC_API_KEY` and `CLAUDE_MODEL`.

2. Install and run with [uv](https://github.com/astral-sh/uv) (recommended):

   ```bash
   uv venv
   source .venv/bin/activate
   uv pip install -e .
   uv run main.py
   ```

   Or with plain Python: set `USE_UV=0` in `.env`, then

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e .
   python main.py
   ```

To connect more MCP servers, pass their scripts as arguments: `uv run main.py other_server.py`.

## What I built

This project started from course starter code for learning MCP, which provided the CLI, the chat loop and the Claude wrapper. My work:

- Implemented the MCP server's tools (`read_doc_contents`, `edit_document`), its resources (document list and single document) and the `/format` prompt.
- Implemented the client side in `mcp_client.py`: listing and calling tools, getting prompts, and reading resources, including parsing JSON resources.

## Next steps

- Add a `/summarize` prompt.
- Store documents in files so edits survive a restart.
- Return a confirmation from `edit_document`, and report an error when the text to replace isn't found.
- Handle a `/command` typed without a document name, which currently crashes.
- Exit cleanly on Ctrl-D, which currently crashes with an `EOFError`.
- Add tests for the server's tools and resources.
