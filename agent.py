
from typing import Annotated

from typing_extensions import TypedDict

from langchain_google_genai import ChatGoogleGenerativeAI

from langchain_core.messages import (
    BaseMessage,
    HumanMessage
)

from langgraph.graph import (
    StateGraph,
    START,
    END
)

from langgraph.graph.message import add_messages

from langgraph.prebuilt import ToolNode

from tools import (
    get_schedule,
    update_schedule
)


# ============================================================
# GEMINI
# ============================================================

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)


# ============================================================
# TOOLS
# ============================================================

tools = [
    get_schedule,
    update_schedule
]

llm_with_tools = llm.bind_tools(
    tools
)


# ============================================================
# AGENT STATE
# ============================================================

class AgentState(TypedDict):

    messages: Annotated[
        list[BaseMessage],
        add_messages
    ]


# ============================================================
# AGENT NODE
# ============================================================

def agent_node(state):

    response = llm_with_tools.invoke(
        state["messages"]
    )

    return {
        "messages": [response]
    }


# ============================================================
# TOOL NODE
# ============================================================

tool_node = ToolNode(tools)


# ============================================================
# ROUTING
# ============================================================

def should_continue(state):

    last_message = state["messages"][-1]

    if last_message.tool_calls:

        return "tools"

    return END


# ============================================================
# GRAPH
# ============================================================

builder = StateGraph(
    AgentState
)

builder.add_node(
    "agent",
    agent_node
)

builder.add_node(
    "tools",
    tool_node
)

builder.add_edge(
    START,
    "agent"
)

builder.add_conditional_edges(
    "agent",
    should_continue,
    {
        "tools": "tools",
        END: END
    }
)

builder.add_edge(
    "tools",
    "agent"
)

schedule_agent = builder.compile()


# ============================================================
# RUN AGENT
# ============================================================

def run_agent(
    user_query: str
) -> str:

    result = schedule_agent.invoke({

        "messages": [
            HumanMessage(
                content=user_query
            )
        ]

    })

    content = (
        result["messages"][-1].content
    )

    # Gemini may return structured content
    if isinstance(content, list):

        text_parts = []

        for block in content:

            if isinstance(block, dict):

                if block.get("type") == "text":

                    text_parts.append(
                        block.get(
                            "text",
                            ""
                        )
                    )

            elif isinstance(block, str):

                text_parts.append(block)

        return "\n".join(
            part
            for part in text_parts
            if part
        )

    return str(content)
