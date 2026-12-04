from typing import TypedDict, Annotated, List, Dict, Optional
from langgraph.graph.message import add_messages
class ChatState(TypedDict):
    messages: Annotated[list, add_messages]
    intent: str                          # "security_urgent" | "lead_capture" | "off_topic" | "rag_qa"
    lead_active: bool                    # True while collecting the 5 lead fields
    lead_data: Dict[str, Optional[str]]  # name, company, contact, country, requirement
    reply: str
    quick_replies: List[str]
