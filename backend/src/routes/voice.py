import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.models.prescription import VoiceQuery
from src.services.query_engine import answer_query
from src.services.agent_service import chat_with_agent
from src.services.storage_service import get_prescription

logger = logging.getLogger("routes.voice")
router = APIRouter(prefix="/api/voice", tags=["voice"])


class TextQueryRequest(BaseModel):
    text: str
    prescription_id: str


class AgentChatRequest(BaseModel):
    text: str
    prescription_id: str
    chat_history: list[dict] = []


@router.post("/query")
async def voice_query(request: TextQueryRequest):
    """
    Process a voice query about a prescription.
    Frontend sends text (from browser Speech-to-Text), backend finds the answer.
    Frontend then uses browser Text-to-Speech to speak the response.
    """
    prescription = get_prescription(request.prescription_id)
    if not prescription:
        raise HTTPException(status_code=404, detail="Prescription not found. Please upload a prescription first.")

    query = VoiceQuery(text=request.text, prescription_id=request.prescription_id)
    response = answer_query(query.text, prescription)

    logger.info(f"Query: '{request.text}' → Answer: '{response.answer[:100]}...'")

    return {
        "success": True,
        "query": request.text,
        "answer": response.answer,
        "medicines_referenced": response.medicines_referenced,
    }


@router.post("/agent-chat")
async def agent_chat(request: AgentChatRequest):
    """
    Chat with the AI voice agent about a prescription.
    Uses Cerebras LLM for fast, conversational responses.
    """
    prescription = get_prescription(request.prescription_id)
    if not prescription:
        raise HTTPException(status_code=404, detail="Prescription not found. Please upload a prescription first.")

    try:
        answer = chat_with_agent(request.text, prescription, request.chat_history)
    except Exception as e:
        logger.error(f"Agent chat failed: {e}")
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

    return {
        "success": True,
        "query": request.text,
        "answer": answer,
    }


@router.get("/sample-queries")
async def get_sample_queries():
    """Return sample voice queries users can try."""
    return {
        "queries": [
            "What medicines should I take?",
            "What medicine should I take in the morning?",
            "What is the dosage of my medicines?",
            "How often should I take my medicines?",
            "What are the instructions for taking my medicines?",
            "What should I take at night?",
            "Tell me about my prescription",
        ]
    }
