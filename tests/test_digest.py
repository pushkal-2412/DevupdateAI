import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Release, DigestHistory
from app.services.digest_service import digest_service
from app.services.llm_service import llm_service

# Setup in-memory SQLite for testing
test_engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=test_engine)

@pytest.fixture
def db():
    Base.metadata.create_all(bind=test_engine)
    session = TestingSession()
    yield session
    session.close()
    Base.metadata.drop_all(bind=test_engine)

@pytest.mark.asyncio
async def test_digest_fails_when_no_releases(db):
    # Expect error when database has 0 releases
    with pytest.raises(ValueError, match="No releases collected yet"):
        await digest_service.generate_digest(db)

def test_missing_llm_key_handling():
    # Verify that LLM service reports unconfigured when keys are missing or empty
    try:
        llm_service.gemini_key = ""
        llm_service.openai_key = ""
        assert llm_service.is_configured is False
        assert llm_service.provider_name == "LLM Not Configured"
    finally:
        llm_service.gemini_key = None
        llm_service.openai_key = None

@pytest.mark.asyncio
async def test_llm_service_raises_on_unconfigured():
    try:
        llm_service.gemini_key = ""
        llm_service.openai_key = ""
        with pytest.raises(RuntimeError, match="LLM is not configured"):
            await llm_service.generate_digest([Release(software_name="FastAPI", version="0.115.0", title="Test", cleaned_content="Test")])
    finally:
        llm_service.gemini_key = None
        llm_service.openai_key = None
