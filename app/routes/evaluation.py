from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.evaluation_service import evaluation_service

router = APIRouter(prefix="/api/evaluation", tags=["Evaluation"])

class FeedbackSubmit(BaseModel):
    accuracy_rating: int = Field(..., ge=1, le=5, description="1 to 5 rating on factual accuracy")
    relevance_rating: int = Field(..., ge=1, le=5, description="1 to 5 rating on relevance to engineering team")
    clarity_rating: int = Field(..., ge=1, le=5, description="1 to 5 rating on readability and clarity")
    usefulness_rating: int = Field(..., ge=1, le=5, description="1 to 5 rating on actionable usefulness")
    digest_id: Optional[int] = None
    comments: Optional[str] = None

@router.get("")
def get_evaluation_metrics(db: Session = Depends(get_db)):
    """Returns actual, verified evaluation metrics computed from SQLite data."""
    return evaluation_service.get_metrics(db)

@router.post("/submit", status_code=status.HTTP_201_CREATED)
def submit_evaluation_feedback(data: FeedbackSubmit, db: Session = Depends(get_db)):
    fb = evaluation_service.submit_feedback(
        db=db,
        accuracy=data.accuracy_rating,
        relevance=data.relevance_rating,
        clarity=data.clarity_rating,
        usefulness=data.usefulness_rating,
        digest_id=data.digest_id,
        comments=data.comments
    )
    return {
        "status": "success",
        "id": fb.id,
        "submitted_at": fb.submitted_at.isoformat() if fb.submitted_at else None
    }
