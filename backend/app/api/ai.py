from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.core.config import GEMINI_API_KEY
from app.models.user import User
from app.api.dependencies import get_current_user

router = APIRouter()

class AIRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)

@router.post("/ask")
def ask_ai(data: AIRequest, user: User = Depends(get_current_user)):
    if not GEMINI_API_KEY:
        raise HTTPException(503, "Gemini API key is not configured. Add GEMINI_API_KEY to backend/.env")
    try:
        from google import genai
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=data.question
        )
        return {"answer": response.text, "provider": "Google Gemini"}
    except Exception as exc:
        raise HTTPException(502, f"Gemini request failed: {str(exc)}")
