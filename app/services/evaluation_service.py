from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import Release, ReleaseAnalysis, DigestHistory, EvaluationFeedback

class EvaluationService:
    """
    Computes real, verifiable evaluation metrics for DevUpdate AI.
    Never invents or fabricates benchmark percentages or dummy numbers.
    """

    def get_metrics(self, db: Session) -> Dict[str, Any]:
        total_releases = db.query(func.count(Release.id)).scalar() or 0
        total_analyzed = db.query(func.count(ReleaseAnalysis.id)).scalar() or 0
        high_priority = db.query(func.count(ReleaseAnalysis.id)).filter(ReleaseAnalysis.importance == "High").scalar() or 0
        security_releases = db.query(func.count(Release.id)).filter(Release.has_security_updates == True).scalar() or 0
        breaking_releases = db.query(func.count(Release.id)).filter(Release.has_breaking_changes == True).scalar() or 0
        total_digests = db.query(func.count(DigestHistory.id)).scalar() or 0

        # Average digest generation time in seconds
        avg_time = db.query(func.avg(DigestHistory.generation_time_sec)).scalar()
        avg_time_val = round(float(avg_time), 2) if avg_time else None

        # User evaluation feedback metrics
        feedback_count = db.query(func.count(EvaluationFeedback.id)).scalar() or 0
        avg_accuracy = db.query(func.avg(EvaluationFeedback.accuracy_rating)).scalar()
        avg_relevance = db.query(func.avg(EvaluationFeedback.relevance_rating)).scalar()
        avg_clarity = db.query(func.avg(EvaluationFeedback.clarity_rating)).scalar()
        avg_usefulness = db.query(func.avg(EvaluationFeedback.usefulness_rating)).scalar()

        return {
            "total_releases_collected": total_releases,
            "total_releases_analyzed": total_analyzed,
            "high_priority_count": high_priority,
            "security_releases_count": security_releases,
            "breaking_releases_count": breaking_releases,
            "total_digests_generated": total_digests,
            "avg_generation_time_seconds": avg_time_val,
            "feedback_count": feedback_count,
            "avg_accuracy_rating": round(float(avg_accuracy), 2) if avg_accuracy else None,
            "avg_relevance_rating": round(float(avg_relevance), 2) if avg_relevance else None,
            "avg_clarity_rating": round(float(avg_clarity), 2) if avg_clarity else None,
            "avg_usefulness_rating": round(float(avg_usefulness), 2) if avg_usefulness else None,
        }

    def submit_feedback(
        self,
        db: Session,
        accuracy: int,
        relevance: int,
        clarity: int,
        usefulness: int,
        digest_id: Optional[int] = None,
        comments: Optional[str] = None
    ) -> EvaluationFeedback:
        feedback = EvaluationFeedback(
            digest_id=digest_id,
            accuracy_rating=accuracy,
            relevance_rating=relevance,
            clarity_rating=clarity,
            usefulness_rating=usefulness,
            comments=comments
        )
        db.add(feedback)
        db.commit()
        db.refresh(feedback)
        return feedback

evaluation_service = EvaluationService()
