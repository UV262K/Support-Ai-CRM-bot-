import logging
import os
import uuid

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from google import genai
from pydantic import BaseModel

from rag_service import retrieve_policy_context

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("supportai")

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY is missing from .env")

client = genai.Client(api_key=api_key)

app = FastAPI(
    title="SupportAI",
    description="AI-powered Customer Support Platform",
    version="1.0.0",
)

# Prototype-only process-local conversation state.
conversations: dict[str, list[dict[str, str]]] = {}


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None


@app.get("/")
def home():
    return {"message": "Welcome to SupportAI!", "status": "running"}


@app.get("/health")
def health():
    # Liveness only; does not check Gemini or ChromaDB readiness.
    return {"status": "healthy"}


@app.post("/chat")
def chat(request: ChatRequest):
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    conversation_id = request.conversation_id or str(uuid.uuid4())
    history = conversations.setdefault(conversation_id, [])
    recent_history = history[-10:]

    try:
        context = retrieve_policy_context(request.message)
        if not context.strip():
            context = "No relevant company policy was found."
    except Exception:
        logger.exception("RAG retrieval failed")
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve company information.",
        )

    previous_messages = "\n".join(
        f"{item['role']}: {item['content']}" for item in recent_history
    )
    prompt = f"""
You are SupportAI, a professional customer support assistant.
Use company policy context as the source of company-specific facts.
Never invent company policies or order details.
If policy information is insufficient, clearly say so.
Previous conversation is context, not proof of company policy.

COMPANY POLICY CONTEXT:
{context}

PREVIOUS CONVERSATION:
{previous_messages}

CUSTOMER QUESTION:
{request.message}

SUPPORTAI RESPONSE:
"""

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        reply = response.text
        if not reply:
            raise ValueError("Gemini returned an empty response.")
    except Exception:
        logger.exception("Gemini response generation failed")
        raise HTTPException(
            status_code=502,
            detail="AI service temporarily unavailable.",
        )

    history.extend([
        {"role": "Customer", "content": request.message},
        {"role": "SupportAI", "content": reply},
    ])
    return {
        "conversation_id": conversation_id,
        "reply": reply,
        "status": "success",
    }
