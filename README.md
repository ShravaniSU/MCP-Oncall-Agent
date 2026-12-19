# MCP Incident Triage Agent (Groq + MCP 2.x)

A minimal Python **Model Context Protocol (MCP)** client-server project where a Groq-backed LLM agent discovers tools dynamically over `stdio`, decides when to invoke them, executes them against an MCP server, and synthesizes an on-call response.

## Overview

Instead of hardcoding API integrations directly inside the LLM prompt loop, this project separates **tool execution** from **reasoning**:

- **MCP Server (`server.py`):** Exposes incident-triage tools using `MCPServer` from the MCP 2.x Python SDK over `stdio`. Currently includes `lookup_service_status` (returns service health, latency, and owning team) and can be extended with additional tools such as `estimate_sla_impact`.
- **MCP Client & Agent (`agent.py`):** Spawns the server as a subprocess, completes the MCP initialization handshake, calls `session.list_tools()`, maps MCP `input_schema` definitions into OpenAI-compatible `tools` schemas, and runs a multi-turn tool-calling loop against Groq's API.

## How It Works

1. **Handshake & Discovery:** `agent.py` launches `server.py` over `stdio_client`, initializes a `ClientSession`, and fetches available tool schemas via `list_tools()`.
2. **Schema Translation:** Each MCP tool's `input_schema` (with fallback to `inputSchema` for compatibility) is converted into a Groq/OpenAI function-calling declaration.
3. **Agent Tool Loop:** The user prompt is sent to Groq (`tool_choice="auto"`). When the model returns `tool_calls`, `agent.py` executes each call via `session.call_tool()`, appends the result as a `tool` message, and repeats until a final text response is produced.

## Prerequisites & Configuration

- Python 3.10+ (tested with Python 3.12)
- A Groq API key (`GROQ_API_KEY`)
- Dependencies: `mcp` (2.x), `openai`, and `python-dotenv`

Configure environment variables in `.env`:

```env
GROQ_API_KEY=gsk_your_key_here
GROQ_MODEL=openai/gpt-oss-20b