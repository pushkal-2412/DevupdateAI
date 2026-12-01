from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.digest_service import digest_service
from app.services.llm_service import llm_service

router = APIRouter(prefix="/api/digest", tags=["Digest"])

@router.post("/generate")
async def generate_digest(
    max_releases: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """
    Generates an AI Executive Digest from actual collected software releases.
    If LLM is unconfigured, returns a clear error message.
    If no releases exist, prompts user to collect releases first.
    """
    if not llm_service.is_configured:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="LLM API is not configured. Please set GEMINI_API_KEY (preferred) or OPENAI_API_KEY in .env to generate real AI digests."
        )

    try:
        digest = await digest_service.generate_digest(db, max_releases=max_releases)
        return digest
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Digest generation failed: {str(e)}")

@router.get("/history")
def get_digest_history(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """Retrieves saved digest history from SQLite."""
    return digest_service.get_history(db, limit=limit)
