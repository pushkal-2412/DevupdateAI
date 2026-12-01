# DevUpdate AI – REST API Guide & Reference

The DevUpdate AI backend exposes a RESTful API powered by FastAPI.  
Interactive OpenAPI 3.1 Swagger documentation is accessible at:
```
http://localhost:8000/docs
```
Interactive ReDoc documentation is available at:
```
http://localhost:8000/redoc
```

---

## 1. System Health

### `GET /api/health`
Checks backend connectivity, database status, and external service configurations.

**Response (200 OK)**:
```json
{
  "status": "healthy",
  "app": "DevUpdate AI – Developer Release Digest",
  "version": "1.0.0",
  "database_connected": true,
  "firecrawl_status": "Not Configured",
  "llm_status": "GEMINI (gemini-1.5-flash)",
  "memory_status": "Local SQLite Memory"
}
```

---

## 2. Release Management

### `GET /api/releases`
Retrieves stored software releases from the database.

**Query Parameters**:
- `search` (string, optional): Search keyword matching software name, version, title, or content.
- `software` (string, optional): Filter by software name (e.g., `FastAPI`, `Python`).
- `is_reviewed` (boolean, optional): Filter by review status (`true` / `false`).
- `has_security` (boolean, optional): Filter releases containing identified security updates.
- `has_breaking` (boolean, optional): Filter releases containing identified breaking changes.
- `limit` (integer, default: 50): Maximum number of records to return.

**Response (200 OK)**:
```json
[
  {
    "id": 1,
    "software_name": "FastAPI",
    "version": "0.115.0",
    "title": "FastAPI 0.115.0",
    "release_date": "2024-09-20",
    "source_url": "https://github.com/tiangolo/fastapi/releases",
    "is_reviewed": false,
    "collected_via": "Official GitHub API",
    "collected_at": "2026-11-22T18:00:00Z",
    "has_security_updates": false,
    "has_breaking_changes": true,
    "cleaned_content": "Support defining lifespan events directly on APIRouter...",
    "analysis": null
  }
]
```

---

### `POST /api/releases/fetch`
Collects releases from official sources.

**Request Body**:
```json
{
  "source_type": "official",
  "software_name": "FastAPI"
}
```
*Options*:
- `source_type`: `"official"` (fetches from verified GitHub release APIs) or `"firecrawl"` (scrapes via Firecrawl).
- `software_name`: Optional filter for a single tool (`Python`, `GitHub`, `Docker`, `React`, `Node.js`, `FastAPI`, `Visual Studio Code`). Omit to fetch all.

**Response (200 OK)**:
```json
{
  "status": "success",
  "collected_new": 2,
  "duplicates_skipped": 0,
  "errors": []
}
```

---

### `GET /api/releases/{id}`
Returns full details of a single release, including preserved raw content for auditability.

**Response (200 OK)**:
```json
{
  "id": 1,
  "software_name": "FastAPI",
  "version": "0.115.0",
  "title": "FastAPI 0.115.0",
  "release_date": "2024-09-20",
  "source_url": "https://github.com/tiangolo/fastapi/releases",
  "is_reviewed": false,
  "collected_via": "Official GitHub API",
  "collected_at": "2026-11-22T18:00:00Z",
  "has_security_updates": false,
  "has_breaking_changes": true,
  "raw_content": "# FastAPI 0.115.0\n\n### Features...",
  "cleaned_content": "FastAPI 0.115.0\n\nFeatures...",
  "analysis": null
}
```

---

### `POST /api/releases/{id}/review`
Toggles the review status of a release.

**Response (200 OK)**:
```json
{
  "id": 1,
  "is_reviewed": true
}
```

---

## 3. AI Digest Generation

### `POST /api/digest/generate`
Synthesizes a release digest using Google Gemini based strictly on actual collected releases.

**Query Parameters**:
- `max_releases` (integer, default: 10): Number of recent releases to include.

**Response (200 OK)**:
```json
{
  "id": 1,
  "title": "High-Impact Python and FastAPI Upgrades",
  "executive_summary": "Recent updates introduce APIRouter lifespan events in FastAPI and performance optimizations in Python 3.12.",
  "important_updates": [
    "FastAPI 0.115.0 enables sub-router lifespan handlers."
  ],
  "security_updates": [],
  "breaking_changes": [
    "Deprecated on_event('startup') in FastAPI in favor of lifespan handlers."
  ],
  "developer_impact": "Developers using legacy startup handlers should migrate to async lifespan context managers.",
  "recommended_actions": [
    "Update APIRouter definitions to use lifespan context handlers.",
    "Run integration test suite against FastAPI 0.115.0."
  ],
  "historical_context": "Aligns with the team's FastAPI and Python 3.12 backend stack.",
  "generated_at": "2026-11-22T18:05:00Z",
  "generation_time_sec": 2.14
}
```

---

### `GET /api/digest/history`
Returns previously generated digests.

**Query Parameters**:
- `limit` (integer, default: 10): Maximum history records.

---

## 4. Team Memory

### `GET /api/memory`
Retrieves stored team tech stack and preferences.

**Response (200 OK)**:
```json
{
  "status": "Local SQLite Memory",
  "items": [
    {
      "id": 1,
      "category": "tech_stack",
      "key": "backend_framework",
      "value": "Python 3.12, FastAPI, PostgreSQL",
      "created_at": "2026-11-22T18:00:00Z",
      "updated_at": "2026-11-22T18:00:00Z"
    }
  ]
}
```

---

### `POST /api/memory`
Adds or updates a memory item.

**Request Body**:
```json
{
  "category": "tech_stack",
  "key": "database",
  "value": "PostgreSQL 16 & Redis 7"
}
```

---

### `DELETE /api/memory/{id}`
Deletes a memory item.

**Response**: `204 No Content`.

---

## 5. Evaluation

### `GET /api/evaluation`
Returns actual calculated evaluation metrics based on database records.

**Response (200 OK)**:
```json
{
  "total_releases_collected": 14,
  "total_releases_analyzed": 0,
  "high_priority_count": 0,
  "security_releases_count": 2,
  "breaking_releases_count": 4,
  "total_digests_generated": 1,
  "avg_generation_time_seconds": 2.14,
  "feedback_count": 3,
  "avg_accuracy_rating": 4.67,
  "avg_relevance_rating": 4.33,
  "avg_clarity_rating": 5.0,
  "avg_usefulness_rating": 4.67
}
```

---

### `POST /api/evaluation/submit`
Submits verified evaluation feedback for a digest.

**Request Body**:
```json
{
  "accuracy_rating": 5,
  "relevance_rating": 4,
  "clarity_rating": 5,
  "usefulness_rating": 5,
  "digest_id": 1,
  "comments": "Accurately extracted the APIRouter breaking change without hallucinations."
}
```
