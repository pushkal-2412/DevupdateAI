import time
import json
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from app.models import Release, DigestHistory
from app.services.llm_service import llm_service
from app.services.memento_service import memento_service

class DigestService:
    """
    Generates and stores AI Developer Release Digests from actual database releases.
    """

    async def generate_digest(self, db: Session, max_releases: int = 10) -> Dict[str, Any]:
        # 1. Fetch real releases from database
        releases = db.query(Release).order_by(Release.collected_at.desc()).limit(max_releases).all()
        if not releases:
            raise ValueError("No releases collected yet. Please fetch updates before generating an AI digest.")

        # 2. Get context from memory (team tech stack & historical reviewed release context)
        team_context = memento_service.get_team_context_prompt(db)
        historical_context = memento_service.get_historical_context_prompt(db)
        if historical_context:
            team_context = f"{team_context}\n\n{historical_context}"

        # 3. Call LLM Service and measure real execution time
        start_time = time.perf_counter()
        ai_output = await llm_service.generate_digest(releases, team_context=team_context)
        elapsed_sec = round(time.perf_counter() - start_time, 2)

        # 4. Extract release IDs
        release_ids = [r.id for r in releases]

        # 5. Save to database history
        digest_record = DigestHistory(
            title=ai_output.get("title", "Developer Release Digest"),
            executive_summary=ai_output.get("executive_summary", "Digest generated."),
            important_updates=json.dumps(ai_output.get("important_updates", [])),
            security_updates=json.dumps(ai_output.get("security_updates", [])),
            breaking_changes=json.dumps(ai_output.get("breaking_changes", [])),
            developer_impact=ai_output.get("developer_impact", "No specific impact noted."),
            recommended_actions=json.dumps(ai_output.get("recommended_actions", [])),
            historical_context=ai_output.get("historical_context"),
            release_ids_json=json.dumps(release_ids),
            generation_time_sec=elapsed_sec
        )
        db.add(digest_record)
        db.commit()
        db.refresh(digest_record)

        # 6. Record digest event in Memento if connected
        memento_service.record_digest_event(digest_record.id, digest_record.title)

        return self.format_digest(digest_record)

    def get_history(self, db: Session, limit: int = 10) -> List[Dict[str, Any]]:
        digests = db.query(DigestHistory).order_by(DigestHistory.generated_at.desc()).limit(limit).all()
        return [self.format_digest(d) for d in digests]

    def format_digest(self, d: DigestHistory) -> Dict[str, Any]:
        return {
            "id": d.id,
            "title": d.title,
            "executive_summary": d.executive_summary,
            "important_updates": json.loads(d.important_updates or "[]"),
            "security_updates": json.loads(d.security_updates or "[]"),
            "breaking_changes": json.loads(d.breaking_changes or "[]"),
            "developer_impact": d.developer_impact,
            "recommended_actions": json.loads(d.recommended_actions or "[]"),
            "historical_context": d.historical_context,
            "generated_at": d.generated_at.isoformat() if d.generated_at else None,
            "generation_time_sec": d.generation_time_sec
        }

digest_service = DigestService()
