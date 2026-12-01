import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app.models import Release, TeamMemory

test_engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=test_engine)

@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=test_engine)
    session = TestingSession()
    yield session
    session.close()
    Base.metadata.drop_all(bind=test_engine)

@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "DevUpdate AI" in data["app"]
    assert data["database_connected"] is True

def test_serve_frontend(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "DevUpdate AI" in res.text

def test_releases_empty_state(client):
    res = client.get("/api/releases")
    assert res.status_code == 200
    assert res.json() == []

def test_create_and_query_release(client, db_session):
    rel = Release(
        software_name="FastAPI",
        version="0.115.0",
        title="FastAPI Release 0.115.0",
        release_date="2024-09-20",
        raw_content="Lifespan router event support.",
        cleaned_content="Lifespan router event support.",
        source_url="https://github.com/tiangolo/fastapi/releases",
        has_security_updates=False,
        has_breaking_changes=True
    )
    db_session.add(rel)
    db_session.commit()
    db_session.refresh(rel)

    # 1. Query all
    res = client.get("/api/releases")
    assert res.status_code == 200
    items = res.json()
    assert len(items) == 1
    assert items[0]["software_name"] == "FastAPI"
    assert items[0]["version"] == "0.115.0"

    # 2. Query detail
    detail_res = client.get(f"/api/releases/{rel.id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["title"] == "FastAPI Release 0.115.0"

    # 3. Toggle reviewed
    rev_res = client.post(f"/api/releases/{rel.id}/review")
    assert rev_res.status_code == 200
    assert rev_res.json()["is_reviewed"] is True

def test_memory_crud(client):
    # 1. Create memory
    post_res = client.post("/api/memory", json={
        "category": "tech_stack",
        "key": "backend_framework",
        "value": "FastAPI with Python 3.12"
    })
    assert post_res.status_code == 201
    mem_id = post_res.json()["id"]

    # 2. List memories
    list_res = client.get("/api/memory")
    assert list_res.status_code == 200
    data = list_res.json()
    assert len(data["items"]) >= 1
    assert any(i["id"] == mem_id for i in data["items"])

    # 3. Delete memory
    del_res = client.delete(f"/api/memory/{mem_id}")
    assert del_res.status_code == 204

def test_evaluation_crud(client):
    # 1. Get initial metrics
    metrics_res = client.get("/api/evaluation")
    assert metrics_res.status_code == 200
    m = metrics_res.json()
    assert "total_releases_collected" in m
    assert "avg_accuracy_rating" in m

    # 2. Submit user rating
    sub_res = client.post("/api/evaluation/submit", json={
        "accuracy_rating": 5,
        "relevance_rating": 4,
        "clarity_rating": 5,
        "usefulness_rating": 5,
        "comments": "Accurate extraction of breaking change."
    })
    assert sub_res.status_code == 201

    # 3. Re-verify metrics count
    updated = client.get("/api/evaluation").json()
    assert updated["feedback_count"] >= 1

def test_memento_service_fallback(client):
    from app.services.memento_service import memento_service
    try:
        # 1. Unconfigured state fallback
        memento_service.api_key = ""
        assert memento_service.is_configured is False
        assert memento_service.status == "Local SQLite Memory"

        # 2. Key present operating in Local SQLite Memory
        memento_service.api_key = "test_dummy_key"
        assert memento_service.is_configured is True
        assert memento_service.status == "Local SQLite Memory"
    finally:
        memento_service.api_key = None
        memento_service.api_url = None

def test_memento_reviewed_release_and_deduplication(client, db_session):
    from app.services.memento_service import memento_service
    rel = Release(
        software_name="Docker",
        version="27.0.0",
        title="Docker 27.0.0 Release",
        release_date="2024-06-20",
        raw_content="Docker release notes with security fixes.",
        cleaned_content="Docker release notes with security fixes.",
        source_url="https://github.com/docker/cli/releases",
        has_security_updates=True,
        has_breaking_changes=False
    )
    db_session.add(rel)
    db_session.commit()
    db_session.refresh(rel)

    # 1. Store reviewed release
    memento_service.store_reviewed_release(db_session, rel)

    # 2. Check context prompt includes reviewed update
    hist_prompt = memento_service.get_historical_context_prompt(db_session)
    assert "Docker v27.0.0" in hist_prompt
    assert "Security: Yes" in hist_prompt

    # 3. Call again to test deduplication
    memento_service.store_reviewed_release(db_session, rel)
    count = db_session.query(TeamMemory).filter(TeamMemory.key == "reviewed_docker_27_0_0").count()
    assert count == 1
