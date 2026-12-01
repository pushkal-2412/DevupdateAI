import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import get_db
from app.models import Release, ReleaseAnalysis
from app.config import settings
from app.services.firecrawl_service import firecrawl_service
from app.services.release_processor import release_processor
from app.services.memento_service import memento_service

router = APIRouter(prefix="/api/releases", tags=["Releases"])

# Mapping of monitored software to their official GitHub repository paths
OFFICIAL_REPOS = {
    "Python": "python/cpython",
    "GitHub": "cli/cli",
    "Docker": "docker/cli",
    "React": "facebook/react",
    "Node.js": "nodejs/node",
    "FastAPI": "tiangolo/fastapi",
    "Visual Studio Code": "microsoft/vscode"
}

class FetchRequest(BaseModel):
    source_type: str = Field("official", description="'firecrawl' or 'official'")
    software_name: Optional[str] = None # Optional filter for a specific tool

@router.get("")
def get_releases(
    search: Optional[str] = None,
    software: Optional[str] = None,
    is_reviewed: Optional[bool] = None,
    has_security: Optional[bool] = None,
    has_breaking: Optional[bool] = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    query = db.query(Release)

    if software:
        query = query.filter(Release.software_name.ilike(f"%{software}%"))
    if is_reviewed is not None:
        query = query.filter(Release.is_reviewed == is_reviewed)
    if has_security is not None:
        query = query.filter(Release.has_security_updates == has_security)
    if has_breaking is not None:
        query = query.filter(Release.has_breaking_changes == has_breaking)

    if search:
        s = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Release.software_name.ilike(s),
                Release.version.ilike(s),
                Release.title.ilike(s),
                Release.cleaned_content.ilike(s)
            )
        )

    releases = query.order_by(Release.collected_at.desc()).limit(limit).all()

    results = []
    for r in releases:
        analysis_data = None
        if r.analysis:
            analysis_data = {
                "summary": r.analysis.summary,
                "importance": r.analysis.importance,
                "importance_reason": r.analysis.importance_reason,
                "new_features": json.loads(r.analysis.new_features or "[]"),
                "security_updates": json.loads(r.analysis.security_updates or "[]"),
                "breaking_changes": json.loads(r.analysis.breaking_changes or "[]"),
                "compatibility_concerns": r.analysis.compatibility_concerns,
                "developer_impact": r.analysis.developer_impact,
                "recommended_actions": json.loads(r.analysis.recommended_actions or "[]"),
            }

        results.append({
            "id": r.id,
            "software_name": r.software_name,
            "version": r.version,
            "title": r.title,
            "release_date": r.release_date,
            "source_url": r.source_url,
            "is_reviewed": r.is_reviewed,
            "collected_via": r.collected_via,
            "collected_at": r.collected_at.isoformat() if r.collected_at else None,
            "has_security_updates": r.has_security_updates,
            "has_breaking_changes": r.has_breaking_changes,
            "cleaned_content": r.cleaned_content[:400] + ("..." if len(r.cleaned_content) > 400 else ""),
            "analysis": analysis_data
        })
    return results

@router.get("/{release_id}")
def get_release_detail(release_id: int, db: Session = Depends(get_db)):
    r = db.query(Release).filter(Release.id == release_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Release not found")

    analysis_data = None
    if r.analysis:
        analysis_data = {
            "summary": r.analysis.summary,
            "importance": r.analysis.importance,
            "importance_reason": r.analysis.importance_reason,
            "new_features": json.loads(r.analysis.new_features or "[]"),
            "security_updates": json.loads(r.analysis.security_updates or "[]"),
            "breaking_changes": json.loads(r.analysis.breaking_changes or "[]"),
            "compatibility_concerns": r.analysis.compatibility_concerns,
            "developer_impact": r.analysis.developer_impact,
            "recommended_actions": json.loads(r.analysis.recommended_actions or "[]"),
        }

    return {
        "id": r.id,
        "software_name": r.software_name,
        "version": r.version,
        "title": r.title,
        "release_date": r.release_date,
        "source_url": r.source_url,
        "is_reviewed": r.is_reviewed,
        "collected_via": r.collected_via,
        "collected_at": r.collected_at.isoformat() if r.collected_at else None,
        "has_security_updates": r.has_security_updates,
        "has_breaking_changes": r.has_breaking_changes,
        "raw_content": r.raw_content,
        "cleaned_content": r.cleaned_content,
        "analysis": analysis_data
    }

@router.post("/{release_id}/review")
def review_release(release_id: int, db: Session = Depends(get_db)):
    r = db.query(Release).filter(Release.id == release_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Release not found")
    r.is_reviewed = not r.is_reviewed
    db.commit()
    db.refresh(r)
    if r.is_reviewed:
        memento_service.store_reviewed_release(db, r)
    return {"id": r.id, "is_reviewed": r.is_reviewed}

@router.post("/fetch")
async def fetch_releases(req: FetchRequest = FetchRequest(), db: Session = Depends(get_db)):
    """
    Fetches real software releases from official sources.
    - If Firecrawl is selected and configured, uses Firecrawl scraper.
    - Otherwise, collects verifiable real releases directly from official repositories.
    - Deduplicates and stores in SQLite.
    """
    use_firecrawl = req.source_type == "firecrawl"
    
    if use_firecrawl and not firecrawl_service.is_configured:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Firecrawl is not configured. Please set FIRECRAWL_API_KEY in .env or select 'official' source collection."
        )

    targets = OFFICIAL_REPOS
    if req.software_name and req.software_name in OFFICIAL_REPOS:
        targets = {req.software_name: OFFICIAL_REPOS[req.software_name]}

    collected_count = 0
    duplicate_count = 0
    errors = []

    for name, repo_path in targets.items():
        try:
            if use_firecrawl:
                # Scrape official URL via Firecrawl
                target_url = settings.OFFICIAL_SOURCES.get(name, f"https://github.com/{repo_path}/releases")
                res = await firecrawl_service.scrape_url(target_url)
                if not res.get("success"):
                    errors.append(f"{name}: {res.get('error')}")
                    continue

                raw_text = res.get("markdown", "")
                processed = release_processor.process_release_data(
                    software_name=name,
                    title=res.get("title", f"{name} Latest Release"),
                    raw_text=raw_text,
                    source_url=target_url
                )

                # Deduplicate
                existing = db.query(Release).filter(
                    Release.software_name == name,
                    Release.version == processed["version"]
                ).first()

                if existing:
                    duplicate_count += 1
                else:
                    rel = Release(
                        software_name=name,
                        version=processed["version"],
                        title=processed["title"],
                        release_date=processed["release_date"],
                        raw_content=processed["raw_content"],
                        cleaned_content=processed["cleaned_content"],
                        source_url=processed["source_url"],
                        collected_via="Firecrawl",
                        has_security_updates=processed["has_security_updates"],
                        has_breaking_changes=processed["has_breaking_changes"]
                    )
                    db.add(rel)
                    collected_count += 1

            else:
                # Collect actual verifiable releases from official GitHub release API
                releases_list = await firecrawl_service.fetch_official_github_releases(repo_path, max_releases=2)
                for item in releases_list:
                    processed = release_processor.process_release_data(
                        software_name=name,
                        title=item["title"],
                        raw_text=item["raw_content"],
                        source_url=item["source_url"],
                        date_str=item["release_date"]
                    )

                    existing = db.query(Release).filter(
                        Release.software_name == name,
                        Release.version == processed["version"]
                    ).first()

                    if existing:
                        duplicate_count += 1
                    else:
                        rel = Release(
                            software_name=name,
                            version=processed["version"],
                            title=processed["title"],
                            release_date=processed["release_date"],
                            raw_content=processed["raw_content"],
                            cleaned_content=processed["cleaned_content"],
                            source_url=processed["source_url"],
                            collected_via="Official GitHub API",
                            has_security_updates=processed["has_security_updates"],
                            has_breaking_changes=processed["has_breaking_changes"]
                        )
                        db.add(rel)
                        collected_count += 1

            db.commit()

        except Exception as e:
            db.rollback()
            errors.append(f"{name}: {str(e)}")

    return {
        "status": "success" if collected_count > 0 or duplicate_count > 0 else "warning",
        "collected_new": collected_count,
        "duplicates_skipped": duplicate_count,
        "errors": errors
    }
