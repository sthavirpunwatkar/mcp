# client2.py - Streamlit MCP chat (client1.py servers and model)

import asyncio
import json

import streamlit as st
from dotenv import load_dotenv
from langchain.mcp import MCPAdapter
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_groq import ChatGroq

load_dotenv()

SERVERS = {
    "mcpServers": {
        "expense-tracker-mcp": {
            "transport": "streamable-http",
            "url": "https://open-sapphire-crayfish.fastmcp.app/mcp",
        },
        "manim-server": {
                "transport": "stdio",
                "command": "/Users/admin/Developer/mcp/manim-mcp-server/.venv/bin/python",  # the Python that has manim and fastmcp
                "args": ["/Users/admin/Developer/mcp/manim-mcp-server/src/manim_server.py"],
                "env": {
                "MANIM_EXECUTABLE": "/Users/admin/Developer/mcp/manim-mcp-server/.venv/bin/manim"
              }
        }
    }
}

SYSTEM_PROMPT = (
    "You have access to tools. When you call a tool, do not narrate status updates. "
    "After tools run, return a concise final answer. If a tool fails, say so."
)

MAX_TOOL_ROUNDS = 5


async def answer(history: list) -> None:
    """Run one chat turn, adding the new messages to history."""
    client = MCPAdapter(SERVERS)
    tools = await client.list_tools()
    tool_by_name = {tool.name: tool for tool in tools}
    llm_with_tools = ChatGroq(model="openai/gpt-oss-120b").bind_tools(tools)

    for _ in range(MAX_TOOL_ROUNDS):
        response = await llm_with_tools.ainvoke(history)
        history.append(response)

        if not response.tool_calls:
            return

        # Every tool call needs a matching ToolMessage, even if it fails
        for tc in response.tool_calls:
            try:
                result = await tool_by_name[tc["name"]].ainvoke(tc["args"])
                content = json.dumps(result, default=str)
            except Exception as e:
                content = f"Tool error: {e}"
            history.append(ToolMessage(content=content, tool_call_id=tc["id"]))

    history.append(AIMessage(content="Stopped: too many tool calls."))


st.set_page_config(page_title="MCP Chat", page_icon="🧰", layout="centered")
st.title("🧰 MCP Chat")

if "history" not in st.session_state:
    st.session_state.history = [SystemMessage(content=SYSTEM_PROMPT)]

user_text = st.chat_input("Type a message…")
if user_text:
    # Work on a copy so a failed turn does not leave a broken history
    history = st.session_state.history + [HumanMessage(content=user_text)]
    try:
        with st.spinner("Thinking..."):
            asyncio.run(answer(history))
        st.session_state.history = history
    except Exception as e:
        st.error(f"Request failed: {e}")

# Show only user messages and final assistant replies
for msg in st.session_state.history:
    if isinstance(msg, HumanMessage):
        with st.chat_message("user"):
            st.markdown(msg.content)
    elif isinstance(msg, AIMessage) and not msg.tool_calls:
        with st.chat_message("assistant"):
            st.markdown(msg.content)
