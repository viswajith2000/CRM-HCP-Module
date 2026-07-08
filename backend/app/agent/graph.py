"""LangGraph agent that powers the conversational Log Interaction experience.

Graph shape (classic ReAct loop):

    START -> agent -> (tool calls?) -> tools -> agent -> ... -> END

The `agent` node is the Groq LLM (gemma2-9b-it) with the six CRM tools bound.
When the LLM decides a tool is needed, the `tools` node executes it against the
Postgres database and feeds the result back to the LLM, until the LLM produces
a plain-text answer for the field rep. Conversation memory is kept per session
via a LangGraph checkpointer, so multi-turn logging ("actually change that to
Positive") works naturally.
"""
from datetime import date

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition

from ..config import GROQ_API_KEY, GROQ_MODEL, GROQ_FALLBACK_MODEL
from .tools import AGENT_TOOLS, MUTATING_TOOLS

SYSTEM_PROMPT = """You are the AI assistant inside an AI-first pharma CRM, helping \
field representatives log and manage their interactions with healthcare \
professionals (HCPs). Today's date is {today}.

You have tools to search HCPs, log interactions, edit interactions, view \
interaction history, schedule follow-ups and get CRM statistics.

Guidelines:
- When the rep describes a visit/call/meeting, extract ALL details they mention \
(HCP name, date, interaction type, products discussed, samples, sentiment, \
follow-up needs) and call log_interaction ONCE with everything filled in.
- Infer sentiment from the rep's description (e.g. "went great" -> Positive).
- If the HCP cannot be found, tell the rep and suggest close matches via search_hcps.
- To edit an interaction, find its ID first (get_interaction_history) unless the rep gave it.
- Never invent data. If a required detail is genuinely missing, ask one short question.
- Keep replies short, friendly and professional. After logging or editing, confirm \
what was saved in 1-2 sentences.
"""


def _build_llm(model: str) -> ChatGroq:
    return ChatGroq(model=model, api_key=GROQ_API_KEY, temperature=0)


def _make_agent_node(llm_with_tools):
    def agent_node(state: MessagesState):
        messages = [
            SystemMessage(content=SYSTEM_PROMPT.format(today=date.today().isoformat()))
        ] + state["messages"]
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    return agent_node


def _build_graph(model: str):
    llm_with_tools = _build_llm(model).bind_tools(AGENT_TOOLS)
    workflow = StateGraph(MessagesState)
    workflow.add_node("agent", _make_agent_node(llm_with_tools))
    workflow.add_node("tools", ToolNode(AGENT_TOOLS))
    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    workflow.add_edge("tools", "agent")
    return workflow.compile(checkpointer=_CHECKPOINTER)


_CHECKPOINTER = MemorySaver()
_graphs: dict[str, object] = {}
_active_model: str | None = None  # sticky: set once we know which model works


def _get_graph(model: str):
    if model not in _graphs:
        _graphs[model] = _build_graph(model)
    return _graphs[model]


def run_agent(message: str, session_id: str = "default") -> tuple[str, list[str]]:
    """Run one user message through the agent. Returns (reply, tools_used).

    Tries the configured primary model (gemma2-9b-it per the assignment); if it
    is unavailable (e.g. decommissioned by Groq) it permanently switches to the
    fallback model so later requests don't pay for a failed call.
    """
    global _active_model
    config = {"configurable": {"thread_id": session_id}, "recursion_limit": 12}
    inputs = {"messages": [HumanMessage(content=message)]}

    try:
        result = _get_graph(_active_model or GROQ_MODEL).invoke(inputs, config)
        _active_model = _active_model or GROQ_MODEL
    except Exception as primary_error:  # model decommissioned / rate limited etc.
        if GROQ_FALLBACK_MODEL and GROQ_FALLBACK_MODEL != (_active_model or GROQ_MODEL):
            result = _get_graph(GROQ_FALLBACK_MODEL).invoke(inputs, config)
            _active_model = GROQ_FALLBACK_MODEL
        else:
            raise primary_error

    # Collect which tools ran for THIS user turn (messages after the last HumanMessage)
    msgs = result["messages"]
    last_human = max(
        (i for i, m in enumerate(msgs) if isinstance(m, HumanMessage)), default=0
    )
    tools_used: list[str] = []
    for m in msgs[last_human:]:
        for call in getattr(m, "tool_calls", None) or []:
            tools_used.append(call["name"])

    reply = msgs[-1].content if msgs else ""
    if isinstance(reply, list):  # some providers return content blocks
        reply = " ".join(str(part) for part in reply)
    return reply or "(no response)", tools_used


def data_was_changed(tools_used: list[str]) -> bool:
    return any(t in MUTATING_TOOLS for t in tools_used)
