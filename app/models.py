import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Float, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base

def utc_now():
    return datetime.datetime.now(datetime.timezone.utc)

class Release(Base):
    __tablename__ = "releases"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    software_name = Column(String(100), nullable=False, index=True)
    version = Column(String(100), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    release_date = Column(String(100), nullable=True) # Normalized date string YYYY-MM-DD
    raw_content = Column(Text, nullable=False) # Preserved original for verification!
    cleaned_content = Column(Text, nullable=False)
    source_url = Column(String(500), nullable=False)
    is_reviewed = Column(Boolean, default=False)
    collected_via = Column(String(50), default="Firecrawl")
    collected_at = Column(DateTime, default=utc_now)
    has_security_updates = Column(Boolean, default=False)
    has_breaking_changes = Column(Boolean, default=False)

    __table_args__ = (
        UniqueConstraint('software_name', 'version', name='uq_software_version'),
    )

    analysis = relationship("ReleaseAnalysis", back_populates="release", uselist=False, cascade="all, delete-orphan")


class ReleaseAnalysis(Base):
    __tablename__ = "release_analyses"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    release_id = Column(Integer, ForeignKey("releases.id", ondelete="CASCADE"), nullable=False, unique=True)
    summary = Column(Text, nullable=False)
    importance = Column(String(20), default="Medium") # High, Medium, Low
    importance_reason = Column(Text, nullable=False)
    new_features = Column(Text, default="[]") # JSON list of strings
    security_updates = Column(Text, default="[]") # JSON list of strings
    breaking_changes = Column(Text, default="[]") # JSON list of strings
    compatibility_concerns = Column(Text, default="")
    developer_impact = Column(Text, nullable=False)
    recommended_actions = Column(Text, default="[]") # JSON list of strings
    analyzed_at = Column(DateTime, default=utc_now)

    release = relationship("Release", back_populates="analysis")


class DigestHistory(Base):
    __tablename__ = "digest_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    executive_summary = Column(Text, nullable=False)
    important_updates = Column(Text, default="[]") # JSON or formatted string
    security_updates = Column(Text, default="[]") # JSON or formatted string
    breaking_changes = Column(Text, default="[]") # JSON or formatted string
    developer_impact = Column(Text, nullable=False)
    recommended_actions = Column(Text, default="[]") # JSON or formatted string
    historical_context = Column(Text, nullable=True)
    release_ids_json = Column(Text, default="[]")
    generated_at = Column(DateTime, default=utc_now)
    generation_time_sec = Column(Float, default=0.0)

    feedback = relationship("EvaluationFeedback", back_populates="digest", cascade="all, delete-orphan")


class TeamMemory(Base):
    __tablename__ = "team_memory"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    category = Column(String(50), default="tech_stack") # tech_stack, project_context, preference, reviewed_update
    key = Column(String(100), nullable=False, index=True)
    value = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


class EvaluationFeedback(Base):
    __tablename__ = "evaluation_feedback"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    digest_id = Column(Integer, ForeignKey("digest_history.id", ondelete="SET NULL"), nullable=True)
    accuracy_rating = Column(Integer, nullable=False) # 1 to 5
    relevance_rating = Column(Integer, nullable=False) # 1 to 5
    clarity_rating = Column(Integer, nullable=False) # 1 to 5
    usefulness_rating = Column(Integer, nullable=False) # 1 to 5
    comments = Column(Text, nullable=True)
    submitted_at = Column(DateTime, default=utc_now)

    digest = relationship("DigestHistory", back_populates="feedback")
