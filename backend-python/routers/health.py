from datetime import datetime
from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["Health"])


@router.get("/health")
def health_check():
    """Check API health status."""
    return {"status": "ok", "timestamp": datetime.now().isoformat()}
