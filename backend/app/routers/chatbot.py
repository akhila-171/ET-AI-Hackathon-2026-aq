from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import traceback

from app.services.chatbot_service import ask_documents

router = APIRouter(
    prefix="/chat",
    tags=["Chatbot"],
)


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    document_id: str | None = None
    previous_interaction_id: str | None = None


@router.post("")
@router.post("/", include_in_schema=False)
def chat_with_documents(payload: ChatRequest):
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        return ask_documents(
            question=question,
            document_id=payload.document_id,
            previous_interaction_id=payload.previous_interaction_id,
        )
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(exc)) from exc
