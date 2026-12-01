# DevUpdate AI – System Architecture Documentation

## 1. High-Level Architecture Overview

DevUpdate AI is built as a modular, decoupled web service. The architecture consists of four primary subsystems:

```
[Official Sources]
(GitHub / Python / Docker / React / Node / FastAPI / VS Code)
         │
         ▼
[Ingestion Subsystem]
 ├── FirecrawlService (Live API Web Scraper)
 └── Official Release Collector (GitHub Releases REST API)
         │
         ▼
[Processing Subsystem]
 └── ReleaseProcessor (HTML stripping, date normalization, security & breaking keyword detection)
         │
         ▼
[Storage Subsystem]
 └── SQLite Engine (releases, release_analyses, digest_history, team_memory, evaluation_feedback)
         │
         ▼
[AI Reasoning & Memory Subsystem]
 ├── MementoService (Team tech stack, context injection)
 ├── LLMService (Google Gemini 1.5 Flash / OpenAI GPT-4o-mini)
 └── DigestService (Executive synthesis, timing measurement)
         │
         ▼
[API & Presentation Subsystem]
 ├── FastAPI Router (/api/releases, /api/digest, /api/memory, /api/evaluation)
 └── Minimalist White SPA (HTML5 / Vanilla JS / Responsive CSS)
```

---

## 2. Database Schema (SQLite)

### Table: `releases`
Stores verifiable software releases collected from official sources.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | Unique release identifier |
| `software_name` | VARCHAR(100) | NOT NULL, INDEX | Name of monitored software (e.g. Python, React) |
| `version` | VARCHAR(100) | NOT NULL, INDEX | Version string (e.g. 3.12.1, 0.115.0) |
| `title` | VARCHAR(255) | NOT NULL | Release headline or tag title |
| `release_date` | VARCHAR(100) | NULLABLE | Normalized date (YYYY-MM-DD) |
| `raw_content` | TEXT | NOT NULL | Preserved original text for auditability |
| `cleaned_content` | TEXT | NOT NULL | Normalized text used by AI |
| `source_url` | VARCHAR(500) | NOT NULL | Direct link to official release |
| `is_reviewed` | BOOLEAN | DEFAULT FALSE | Review status toggle |
| `collected_via` | VARCHAR(50) | DEFAULT 'Firecrawl' | Ingestion mechanism |
| `collected_at` | DATETIME | DEFAULT UTC NOW | Ingestion timestamp |
| `has_security_updates` | BOOLEAN | DEFAULT FALSE | Flagged if CVE/security terms found |
| `has_breaking_changes` | BOOLEAN | DEFAULT FALSE | Flagged if breaking/incompatible terms found |

*Unique Constraint*: `(software_name, version)` prevents duplicate insertions.

---

### Table: `release_analyses`
Stores individual AI analysis for a specific release.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY | Unique analysis identifier |
| `release_id` | INTEGER | FOREIGN KEY (`releases.id`), UNIQUE | Associated release record |
| `summary` | TEXT | NOT NULL | Concise 2-3 sentence overview |
| `importance` | VARCHAR(20) | NOT NULL | High, Medium, or Low |
| `importance_reason` | TEXT | NOT NULL | Reason for importance rating |
| `new_features` | TEXT | DEFAULT '[]' | JSON list of new capabilities |
| `security_updates` | TEXT | DEFAULT '[]' | JSON list of security patches |
| `breaking_changes` | TEXT | DEFAULT '[]' | JSON list of breaking modifications |
| `compatibility_concerns` | TEXT | NULLABLE | Runtime/compiler compatibility |
| `developer_impact` | TEXT | NOT NULL | Direct operational consequences |
| `recommended_actions` | TEXT | DEFAULT '[]' | Actionable migration items |
| `analyzed_at` | DATETIME | DEFAULT UTC NOW | Analysis timestamp |

---

### Table: `digest_history`
Stores synthesized executive digests across multiple collected releases.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY | Unique digest identifier |
| `title` | VARCHAR(255) | NOT NULL | Headline of the digest |
| `executive_summary` | TEXT | NOT NULL | High-level synthesis |
| `important_updates` | TEXT | DEFAULT '[]' | High-priority highlights |
| `security_updates` | TEXT | DEFAULT '[]' | Verified security updates |
| `breaking_changes` | TEXT | DEFAULT '[]' | Verified breaking changes |
| `developer_impact` | TEXT | NOT NULL | Team-level architectural impact |
| `recommended_actions` | TEXT | DEFAULT '[]' | Practical developer steps |
| `historical_context` | TEXT | NULLABLE | Contextual relation to team stack |
| `release_ids_json` | TEXT | DEFAULT '[]' | Foreign IDs of included releases |
| `generated_at` | DATETIME | DEFAULT UTC NOW | Generation timestamp |
| `generation_time_sec` | FLOAT | DEFAULT 0.0 | Actual measured execution duration |

---

### Table: `team_memory`
Stores team technology stack and contextual preferences.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY | Memory identifier |
| `category` | VARCHAR(50) | NOT NULL | `tech_stack`, `project_context`, `preference`, `reviewed_update` |
| `key` | VARCHAR(100) | NOT NULL, INDEX | Memory lookup key |
| `value` | TEXT | NOT NULL | Memory value |
| `created_at` | DATETIME | DEFAULT UTC NOW | Creation timestamp |
| `updated_at` | DATETIME | DEFAULT UTC NOW | Last modified timestamp |

---

### Table: `evaluation_feedback`
Stores verified human evaluation feedback.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY | Feedback identifier |
| `digest_id` | INTEGER | FOREIGN KEY (`digest_history.id`), NULLABLE | Evaluated digest |
| `accuracy_rating` | INTEGER | 1–5 | Rating on factual correctness |
| `relevance_rating` | INTEGER | 1–5 | Rating on team relevance |
| `clarity_rating` | INTEGER | 1–5 | Rating on readability |
| `usefulness_rating` | INTEGER | 1–5 | Rating on practical utility |
| `comments` | TEXT | NULLABLE | Qualitative review |
| `submitted_at` | DATETIME | DEFAULT UTC NOW | Submission timestamp |

---

## 3. Data Flow Diagram

```
1. Fetch Action:
   User -> UI -> POST /api/releases/fetch -> Firecrawl / GitHub API
                                                   │
                                                   ▼
                                           ReleaseProcessor
                                            - Clean HTML
                                            - Regex Version
                                            - Normalize Date
                                            - Flag Security & Breaking
                                                   │
                                                   ▼
                                           SQLite (releases)

2. Digest Action:
   User -> UI -> POST /api/digest/generate -> DigestService
                                                   │
                                     ┌─────────────┴─────────────┐
                                     ▼                           ▼
                           SQLite (releases)          TeamMemory Context
                                     │                           │
                                     └─────────────┬─────────────┘
                                                   ▼
                                              LLMService
                                         (Google Gemini 1.5)
                                                   │
                                                   ▼
                                         SQLite (digest_history)
                                                   │
                                                   ▼
                                           Rendered in UI
```
