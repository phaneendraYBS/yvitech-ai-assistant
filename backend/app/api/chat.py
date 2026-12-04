from fastapi import APIRouter
from langchain_core.messages import HumanMessage
from app.models.schemas import ChatRequest, ChatResponse
from app.core.prompts import WELCOME_MESSAGE, WELCOME_QUICK_REPLIES
from app.core.graph import chat_graph

router = APIRouter(tags=["Chat"])


@router.get("/welcome", response_model=ChatResponse)
async def get_welcome():
    return ChatResponse(
        session_id="welcome",
        reply=WELCOME_MESSAGE,
        quick_replies=WELCOME_QUICK_REPLIES,
    )


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest):
    config = {"configurable": {"thread_id": req.session_id}}
    result = chat_graph.invoke(
        {"messages": [HumanMessage(content=req.message)]},
        config=config,
    )
    reply_text = result["reply"]

    return ChatResponse(
        session_id=req.session_id,
        reply=reply_text,
        quick_replies=result.get("quick_replies", []),
    )
