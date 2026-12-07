from typing import Annotated

from typing_extensions import TypedDict

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

import tools as schedule_tools


# ============================================================
# GEMINI
# ============================================================

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)


# ============================================================
# AGENT STATE
# ============================================================

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


# ============================================================
# REQUEST-SCOPED AGENT
# ============================================================

def create_schedule_agent(schedule_data: list[dict], vectorstore):
    """Build tools bound to one visitor's schedule and retrieval collection."""

    @tool
    def get_schedule(query: str) -> str:
        """Retrieve events from this browser session's schedule using dates, times, availability, or semantic search."""
        return schedule_tools.get_schedule_logic(
            query,
            schedule_data,
            vectorstore,
        )

    @tool
    def update_schedule(
        action: str,
        event_id: str = None,
        query: str = None,
        title: str = None,
        description: str = None,
        event_type: str = None,
        event_date: str = None,
        start_time: str = None,
        end_time: str = None,
        location: str = None,
        status: str = None,
    ) -> str:
        """Add, update, or delete events in this browser session's schedule. UPDATE and DELETE accept event_id or a natural-language query."""
        return schedule_tools.update_schedule_logic(
            action=action,
            schedule_data=schedule_data,
            vectorstore=vectorstore,
            event_id=event_id,
            query=query,
            title=title,
            description=description,
            event_type=event_type,
            event_date=event_date,
            start_time=start_time,
            end_time=end_time,
            location=location,
            status=status,
        )

    bound_tools = [get_schedule, update_schedule]
    llm_with_tools = llm.bind_tools(bound_tools)
    tool_node = ToolNode(bound_tools)

    def agent_node(state: AgentState):
        response = llm_with_tools.invoke(state["messages"])
        return {"messages": [response]}

    def should_continue(state: AgentState):
        last_message = state["messages"][-1]
        return "tools" if last_message.tool_calls else END

    builder = StateGraph(AgentState)
    builder.add_node("agent", agent_node)
    builder.add_node("tools", tool_node)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges(
        "agent",
        should_continue,
        {"tools": "tools", END: END},
    )
    builder.add_edge("tools", "agent")
    return builder.compile()


# ============================================================
# RUN REQUEST-SCOPED AGENT
# ============================================================

def run_agent(
    user_query: str,
    *,
    schedule_data: list[dict],
    vectorstore,
) -> str:
    schedule_agent = create_schedule_agent(schedule_data, vectorstore)

    result = schedule_agent.invoke({
        "messages": [HumanMessage(content=user_query)]
    })

    content = result["messages"][-1].content

    # Gemini can return text and structured content blocks.
    if isinstance(content, list):
        text_parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                text_parts.append(block.get("text", ""))
            elif isinstance(block, str):
                text_parts.append(block)
        return "\n".join(part for part in text_parts if part)

    return str(content)
