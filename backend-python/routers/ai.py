from fastapi import APIRouter, HTTPException
from services.ai_service import AIService
from services.progress import ProgressService
from models.schemas import ChatMessage, CategorizeRequest

router = APIRouter(prefix="/api/ai", tags=["AI"])
ai_service = AIService()
progress_service = ProgressService()


@router.post("/categorize")
async def categorize_task(request: CategorizeRequest):
    """Categorize a task using keyword matching or AI."""
    return await ai_service.categorize_task(request.description)


@router.post("/chat")
async def chat_with_ai(request: ChatMessage):
    """Chat with AI productivity coach."""
    return await ai_service.chat(request.message)


@router.get("/progress/{period}")
def get_progress(period: str):
    """Get progress metrics for a time period."""
    if period not in ["daily", "weekly", "monthly"]:
        raise HTTPException(status_code=400, detail="Use daily, weekly, or monthly")
    return progress_service.get_progress(period)
