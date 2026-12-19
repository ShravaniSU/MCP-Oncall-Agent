import asyncio
import json
import os
from contextlib import AsyncExitStack

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import OpenAI

load_dotenv()


def mcp_tools_to_openai_tools(mcp_tools) -> list[dict]:
    openai_tools = []
    for tool in mcp_tools:
        schema = getattr(tool, "input_schema", None)
        if schema is None:
            schema = getattr(tool, "inputSchema", None)
        if hasattr(schema, "model_dump"):
            schema = schema.model_dump(by_alias=True, exclude_none=True)

        openai_tools.append(
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": schema or {"type": "object", "properties": {}},
                },
            }
        )
    return openai_tools


async def run_agent(prompt: str) -> None:
    groq_client = OpenAI(
        api_key=os.environ["GROQ_API_KEY"],
        base_url="https://api.groq.com/openai/v1",
    )
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

    server_params = StdioServerParameters(
        command="python",
        args=["server.py"],
    )

    async with AsyncExitStack() as stack:
        read_stream, write_stream = await stack.enter_async_context(
            stdio_client(server_params)
        )
        session = await stack.enter_async_context(
            ClientSession(read_stream, write_stream)
        )
        await session.initialize()

        tools_response = await session.list_tools()
        openai_tools = mcp_tools_to_openai_tools(tools_response.tools)
        print("Discovered MCP tools:", [t.name for t in tools_response.tools])

        messages = [
            {
                "role": "system",
                "content": "You are an on-call assistant. Use MCP tools whenever live service status is needed.",
            },
            {"role": "user", "content": prompt},
        ]

        while True:
            response = groq_client.chat.completions.create(
                model=model,
                messages=messages,
                tools=openai_tools,
                tool_choice="auto",
            )
            msg = response.choices[0].message
            messages.append(msg.model_dump(exclude_none=True))

            if not msg.tool_calls:
                print("\nFinal answer:\n" + (msg.content or ""))
                break

            for call in msg.tool_calls:
                args = json.loads(call.function.arguments or "{}")
                print(f"Calling MCP tool `{call.function.name}` with {args}")
                result = await session.call_tool(call.function.name, arguments=args)

                tool_output = "\n".join(
                    block.text for block in result.content if hasattr(block, "text")
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": tool_output,
                    }
                )


if __name__ == "__main__":
    asyncio.run(run_agent("Check the status of search-index and tell me who owns it."))