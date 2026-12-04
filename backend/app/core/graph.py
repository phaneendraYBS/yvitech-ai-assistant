from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from app.config import settings
from app.core.state import ChatState
from app.core.prompts import (
    SYSTEM_PROMPT,
    SECURITY_INCIDENT_REPLY,
    OFF_TOPIC_REPLY,
    LEAD_QUESTIONS,
)
from app.core.guardrails import (
    detect_security_emergency,
    detect_lead_intent,
    route_lead_region,
)
from app.rag.retriever import retrieve_context

llm = ChatGoogleGenerativeAI(
    model=settings.chat_model,
    google_api_key=settings.gemini_api_key,
)

CANCEL_KEYWORDS = {"cancel", "stop", "exit", "nevermind", "never mind", "back", "quit"}


def extract_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(item["text"])
        return "".join(parts)
    return str(content)


def build_standalone_query(messages: list, last_msg: str) -> str:
    """Resolve pronouns using the last turn only when prior context exists, so Qdrant retrieval stays accurate."""
    if len(messages) < 2:
        return last_msg
    recent = messages[-3:-1]
    history_snippet = "\n".join(
        f"{'User' if isinstance(m, HumanMessage) else 'Assistant'}: {extract_text(m.content)[:250]}"
        for m in recent
    )
    rewritten = llm.invoke([
        SystemMessage(content=(
            "Rewrite the latest user question into a clear, standalone search query for YVI Technologies' knowledge base. "
            "Resolve pronouns (he, she, it, they, that) using the brief recent context. "
            "Return ONLY the rewritten search query, nothing else."
        )),
        HumanMessage(content=f"Recent context:\n{history_snippet}\n\nLatest question: {last_msg}"),
    ]).content
    cleaned = extract_text(rewritten).strip()
    return cleaned if cleaned else last_msg


def classify_intent(state: ChatState) -> ChatState:
    last_msg = extract_text(state["messages"][-1].content)
    lowered = last_msg.strip().lower()

    if detect_security_emergency(last_msg):
        return {**state, "intent": "security_urgent", "lead_active": False, "lead_data": {}}

    # Allow user to exit the 5-step lead capture flow cleanly at any step
    if state.get("lead_active"):
        if lowered in CANCEL_KEYWORDS:
            return {**state, "intent": "rag_qa", "lead_active": False, "lead_data": {}}
        return {**state, "intent": "lead_capture"}

    if detect_lead_intent(last_msg):
        return {
            **state,
            "intent": "lead_capture",
            "lead_active": True,
            "lead_data": {},
        }

    # Include previous turn context so short follow-ups ("Where is he based?") aren't misclassified as OFF_TOPIC
    recent_context = ""
    if len(state["messages"]) >= 2:
        prev_msg = extract_text(state["messages"][-2].content)[:200]
        recent_context = f"Previous turn: {prev_msg}\n"

    raw_check = llm.invoke([
        SystemMessage(content=(
            "You are a strict intent classifier for YVI Technologies (an IT consulting, "
            "enterprise software, cloud, data/AI, RPA, and cybersecurity company). "
            "If the user message is a greeting, thanks, follow-up question, or related to business/IT/company info, "
            "reply ONLY 'ON_TOPIC'. If it is completely unrelated (sports, weather, jokes, coding homework, etc.), "
            "reply ONLY 'OFF_TOPIC'."
        )),
        HumanMessage(content=f"{recent_context}Latest message: {last_msg}"),
    ]).content

    topic_check = extract_text(raw_check).strip().upper()
    if "OFF_TOPIC" in topic_check:
        return {**state, "intent": "off_topic"}

    return {**state, "intent": "rag_qa"}


def handle_security(state: ChatState) -> ChatState:
    return {
        **state,
        "reply": SECURITY_INCIDENT_REPLY,
        "quick_replies": ["Leave my contact details"],
    }


def handle_off_topic(state: ChatState) -> ChatState:
    return {
        **state,
        "reply": OFF_TOPIC_REPLY,
        "quick_replies": ["Enterprise Solutions", "Digital Solutions", "Data & AI", "Cyber Security"],
    }


def handle_lead_capture(state: ChatState) -> ChatState:
    lead_data = dict(state.get("lead_data") or {})
    last_msg = extract_text(state["messages"][-1].content).strip()

    missing_fields = [field for field, _ in LEAD_QUESTIONS if not lead_data.get(field)]

    # Only skip capturing on the very first trigger turn when lead_data is empty and trigger phrase was sent
    is_initial_trigger = (len(lead_data) == 0 and detect_lead_intent(last_msg))
    if not is_initial_trigger and missing_fields:
        current_field = missing_fields[0]
        lead_data[current_field] = last_msg
        missing_fields.pop(0)

    if missing_fields:
        next_field = missing_fields[0]
        question_text = dict(LEAD_QUESTIONS)[next_field]
        return {
            **state,
            "lead_active": True,
            "lead_data": lead_data,
            "reply": question_text,
            "quick_replies": [],
        }

    assigned_team = route_lead_region(lead_data.get("country", ""))

    confirmation = (
        f"Thank you, {lead_data.get('name')}! Our {assigned_team} will reach out at "
        f"{lead_data.get('contact')} shortly. You can also reach us at **info@yvitech.com**."
    )
    return {
        **state,
        "lead_active": False,
        "lead_data": {},
        "reply": confirmation,
        "quick_replies": ["Enterprise Solutions", "Cyber Security", "Contact Details"],
    }


def handle_rag_qa(state: ChatState) -> ChatState:
    last_msg = extract_text(state["messages"][-1].content)
    search_query = build_standalone_query(state["messages"], last_msg)
    context = retrieve_context(search_query, top_k=4)
    prompt = SYSTEM_PROMPT.format(context=context)

    # Keep a bounded 2-turn window (last 4 messages) + explicit focus on the latest question
    recent_history = state["messages"][-4:]
    response = llm.invoke([
        SystemMessage(content=prompt),
        *recent_history[:-1],
        HumanMessage(content=(
            f"Answer ONLY this latest question directly without repeating earlier answers:\n{last_msg}"
        )),
    ])
    return {
        **state,
        "reply": extract_text(response.content),
        "quick_replies": ["Talk to Sales", "Explore Other Services"],
    }


workflow = StateGraph(ChatState)
workflow.add_node("classify", classify_intent)
workflow.add_node("security", handle_security)
workflow.add_node("off_topic", handle_off_topic)
workflow.add_node("lead_capture", handle_lead_capture)
workflow.add_node("rag_qa", handle_rag_qa)

workflow.set_entry_point("classify")
workflow.add_conditional_edges(
    "classify",
    lambda s: s["intent"],
    {
        "security_urgent": "security",
        "off_topic": "off_topic",
        "lead_capture": "lead_capture",
        "rag_qa": "rag_qa",
    },
)

for node in ["security", "off_topic", "lead_capture", "rag_qa"]:
    workflow.add_edge(node, END)

memory = MemorySaver()
chat_graph = workflow.compile(checkpointer=memory)