import os
import json
import logging
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.config import settings
from app.models import TeamMemory, Release

logger = logging.getLogger(__name__)

class MementoService:
    """
    Developer Team Memory Service.
    Operates in verified Local SQLite Memory mode with architecture ready for
    future remote Memento cloud synchronization.

    Core Functionality:
    - Persistent SQLite storage for engineering tech stack context & preferences.
    - Historical tracking of reviewed releases to ground AI digest synthesis.
    - Deduplication across memory operations to prevent redundant entries.
    - Grounded context injection into Google Gemini prompts.
    - Status accurately displays 'Local SQLite Memory' (remote Memento is documented as incomplete / future).
    """

    def __init__(self):
        self._override_api_key: Optional[str] = None
        self._override_api_url: Optional[str] = None

    @property
    def api_key(self) -> Optional[str]:
        if self._override_api_key is not None:
            return self._override_api_key.strip() if self._override_api_key else None
        return settings.MEMENTO_API_KEY.strip() if settings.MEMENTO_API_KEY else None

    @api_key.setter
    def api_key(self, val: Optional[str]):
        self._override_api_key = val

    @property
    def api_url(self) -> str:
        if self._override_api_url is not None:
            return self._override_api_url.rstrip('/')
        return settings.MEMENTO_API_URL.rstrip('/')

    @api_url.setter
    def api_url(self, val: Optional[str]):
        self._override_api_url = val

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and len(self.api_key) > 5 and not self.api_key.lower().startswith("demo"))

    @property
    def status(self) -> str:
        """
        Returns active memory mode.
        Currently operates in verified Local SQLite Memory mode.
        Remote Memento memory retrieval is documented as future/incomplete integration.
        """
        return "Local SQLite Memory"

    # --------------------------------------------------------------------------
    # Memory Operations (Powered by Verified Local SQLite)
    # --------------------------------------------------------------------------
    def get_memories(self, db: Session, category: Optional[str] = None) -> List[TeamMemory]:
        """Returns saved team memory records from SQLite."""
        query = db.query(TeamMemory)
        if category:
            query = query.filter(TeamMemory.category == category)
        return query.order_by(TeamMemory.updated_at.desc()).all()

    def add_memory(self, db: Session, category: str, key: str, value: str) -> TeamMemory:
        """
        Stores team context in SQLite with duplicate prevention.
        Updates existing keys or creates a new entry.
        """
        existing = db.query(TeamMemory).filter(TeamMemory.key == key).first()
        if existing:
            existing.value = value
            existing.category = category
            db.commit()
            db.refresh(existing)
            return existing

        new_mem = TeamMemory(
            category=category,
            key=key,
            value=value
        )
        db.add(new_mem)
        db.commit()
        db.refresh(new_mem)
        return new_mem

    def delete_memory(self, db: Session, memory_id: int) -> bool:
        """Deletes a memory item by ID from SQLite."""
        item = db.query(TeamMemory).filter(TeamMemory.id == memory_id).first()
        if not item:
            return False

        db.delete(item)
        db.commit()
        return True

    def store_reviewed_release(self, db: Session, release: Release) -> None:
        """
        Stores reviewed software release information in SQLite.
        Deduplicates by software name and version so no duplicates are created.
        """
        if not release:
            return

        mem_key = f"reviewed_{release.software_name}_{release.version}".lower().replace(" ", "_").replace(".", "_")
        mem_value = (
            f"{release.software_name} v{release.version} (Date: {release.release_date or 'N/A'}) - "
            f"Security: {'Yes' if release.has_security_updates else 'No'}, "
            f"Breaking: {'Yes' if release.has_breaking_changes else 'No'}. "
            f"Source: {release.source_url}"
        )

        existing = db.query(TeamMemory).filter(TeamMemory.key == mem_key).first()
        if not existing:
            new_mem = TeamMemory(
                category="reviewed_update",
                key=mem_key,
                value=mem_value
            )
            db.add(new_mem)
            db.commit()

    def record_digest_event(self, digest_id: int, title: str) -> None:
        """Hooks for recording digest generation history events."""
        pass

    def get_team_context_prompt(self, db: Session) -> str:
        """
        Retrieves relevant team context for AI digest generation.
        Grounded strictly in SQLite TeamMemory records.
        """
        memories = db.query(TeamMemory).filter(TeamMemory.category != "reviewed_update").all()
        if not memories:
            return "No team memory items configured in database."

        lines = ["[Developer Team Context & Preferences from Memory]"]
        for m in memories:
            lines.append(f"- {m.category.upper()} | {m.key}: {m.value}")
        return "\n".join(lines)

    def get_historical_context_prompt(self, db: Session) -> str:
        """
        Retrieves relevant historical reviewed releases to provide context for AI digests.
        """
        reviewed = db.query(TeamMemory).filter(TeamMemory.category == "reviewed_update").order_by(TeamMemory.updated_at.desc()).limit(5).all()
        if not reviewed:
            return ""

        lines = ["[Historical Reviewed Updates in Team Memory]"]
        for r in reviewed:
            lines.append(f"- {r.value}")
        return "\n".join(lines)

memento_service = MementoService()
