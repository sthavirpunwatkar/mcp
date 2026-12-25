import asyncio
from dotenv import load_dotenv
from langchain.mcp import MCPAdapter
from langchain_groq import ChatGroq
from langchain_core.messages import ToolMessage
import json
load_dotenv()


SERVERS = {
    "mcpServers": {
        # "expense-tracker": {
        #     "transport": "stdio",
        #     "command": "/Users/admin/Library/Python/3.12/bin/uv",
        #     "args": [
        #         "run",
        #         "fastmcp",
        #         "run",
        #         "/Users/admin/Developer/mcp/expense-tracker-mcp/main.py",
        #     ],
        # },
        # "expense-tracker-mcp":{
        #     "transport":"streamable-http",
        #     "url":"https://open-sapphire-crayfish.fastmcp.app/mcp"
        # },
        # "manim-server":{
        #     "transport":"streamable-http",
        #     "url":"https://obvious-coffee-dinosaur.fastmcp.app/mcp"
        # }
        "manim-server": {
        "transport": "stdio",
        "command": "/Users/admin/Developer/mcp/manim-mcp-server/.venv/bin/python",  # the Python that has manim and fastmcp
        "args": ["/Users/admin/Developer/mcp/manim-mcp-server/src/manim_server.py"],
        "env": {
        "MANIM_EXECUTABLE": "/Users/admin/Developer/mcp/manim-mcp-server/.venv/bin/manim"
      }
        },
    }
}


async def main() -> None:
    client = MCPAdapter(SERVERS)
    tools = await client.list_tools()

    named_tools = {}
    for tool in tools:
        named_tools[tool.name] = tool


    llm = ChatGroq(model='openai/gpt-oss-120b')
    llm_with_tools = llm.bind_tools(tools)

    prompt = "Draw a inverted rotating triangle using manim tools"

    messages = [
    ("system", "Write valid Manim Community code and use only real methods. "
                "Avoid Tex and MathTex. If rendering fails, fix the code and retry."),
    ("human", prompt),
    ]

    for attempt in range(4):
        response = await llm_with_tools.ainvoke(messages)
        messages.append(response)

        if not response.tool_calls:
            print("\nFinal Response:", response.content)
            return

        for tc in response.tool_calls:
            try:
                result = await named_tools[tc["name"]].ainvoke(tc["args"])
            except Exception as e:
                result = f"Tool error: {e}"
            print(f"\nTOOL RESULT ({tc['name']}):", str(result)[-2000:])
            messages.append(ToolMessage(content=json.dumps(result, default=str),
                                        tool_call_id=tc["id"]))

    print("\nStopped after 4 attempts without a final answer.")

if __name__ == "__main__":
    asyncio.run(main())