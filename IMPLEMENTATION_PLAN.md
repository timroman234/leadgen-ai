# Speed to Lead — Implementation Plan

## Overview

Build an AI-powered, multi-tenant lead qualification and auto-response system from scratch. The project at `F:\AIML_Apps\LeadGen_AI` currently has only scaffolding (stub `main.py`, empty `pyproject.toml`, empty `.env`). The full spec is in `speed-to-lead-prd.md`.

**Tech Stack:** Python 3.12, uv, FastAPI, SQLAlchemy 2.0 (async), aiosqlite/asyncpg, Alembic, Pydantic 2, OpenAI (gpt-4.1-mini), Jinja2, Resend, Streamlit + IBM Carbon Light, structlog

**Build approach:** Phase by phase — build each phase, verify with tests + manual testing, commit, then proceed to the next. Each phase ends with a verification checkpoint.

---

## Phase 1: Core Pipeline

**Goal:** Webhook → field normalization → BANT scoring → qualification → database

### Step 1.1 — Project Scaffold & Dependencies
- **Modify** `pyproject.toml`: Add all dependencies (fastapi, uvicorn, sqlalchemy[asyncio], aiosqlite, asyncpg, alembic, pydantic, pydantic-settings, openai, jinja2, resend, httpx, python-dotenv, structlog) + optional groups (dashboard, email-providers, dev) per PRD §11.2. Use hatchling build backend.
- **Create** `.env.example` with all env vars from PRD §11.1
- **Modify** `.env` with dev defaults (SQLite URL, placeholder keys)
- **Modify** `.gitignore` to add `speed_to_lead.db`, `*.db-journal`
- Run `uv sync --all-extras`

### Step 1.2 — App Config
- **Create** `app/__init__.py`
- **Create** `app/config.py` — `Settings(BaseSettings)` with all env vars, `@lru_cache get_settings()`

### Step 1.3 — Database Layer
- **Create** `app/db/__init__.py`, `app/db/session.py` — async engine + session factory + `get_db()` dependency
- **Create** `app/models/__init__.py`, `app/models/base.py` — `DeclarativeBase`, UUID mixin, timestamp mixin (SQLAlchemy 2.0 `mapped_column` style)

### Step 1.4 — All 7 SQLAlchemy Models
- **Create** `app/models/business.py` — Business (root tenant, JSON cols: scoring_config, field_mapping, email_config)
- **Create** `app/models/team_member.py` — TeamMember (FK → businesses)
- **Create** `app/models/lead.py` — Lead + LeadScore (one-to-one, UNIQUE on lead_id)
- **Create** `app/models/prompt_template.py` — PromptTemplate
- **Create** `app/models/email_log.py` — EmailLog
- **Create** `app/models/audit_log.py` — AuditLog
- All indexes per PRD §4.3

### Step 1.5 — Alembic Migrations
- Run `uv run alembic init -t async alembic` to scaffold
- **Modify** `alembic/env.py` — import all models, set `target_metadata`, `render_as_batch=True` (critical for SQLite)
- Generate + apply initial migration

### Step 1.6 — Pydantic Schemas
- **Create** `app/schemas/__init__.py`, `app/schemas/lead.py`, `app/schemas/business.py`, `app/schemas/score.py`, `app/schemas/email.py`
- `WebhookPayload` accepts arbitrary JSON (`extra="allow"`)
- Response schemas for leads (detail, list, summary), scores, paginated results

### Step 1.7 — Auth & Dependencies
- **Create** `app/api/__init__.py`, `app/api/deps.py` — `get_db()`, `get_current_business()` (X-API-Key header lookup, `secrets.compare_digest`)
- Phase 1: plaintext API keys. Phase 5 adds SHA-256 hashing.

### Step 1.8 — Logging
- **Create** `app/logging.py` — structlog config (JSON in prod, console in dev), PII redaction processor

### Step 1.9 — FastAPI App & Endpoints
- **Create** `app/main.py` — `create_app()` factory, CORS middleware, lifespan handler
- **Create** `app/api/router.py` — root router aggregating v1 routes
- **Create** `app/api/v1/__init__.py`
- **Create** `app/api/v1/health.py` — `GET /api/v1/health`
- **Create** `app/api/v1/leads.py` — `POST /api/v1/leads/webhook` (202), `GET /api/v1/leads/{id}`, `GET /api/v1/leads`
- Delete root `main.py` (replaced by `app/main.py`)

### Step 1.10 — Intake Service
- **Create** `app/services/__init__.py`, `app/services/intake.py`
- `normalize_payload()`: iterate alias lists per canonical field, unmatched → `custom_fields`
- `create_lead()`: normalize + persist. Strip HTML from all string fields.

### Step 1.11 — Rule-Based BANT Scoring
- **Create** `app/services/scoring.py`
- Budget: company presence, title seniority, keyword signals (budget, pricing, industry)
- Authority: tiered title keyword matching (tier 1-4 + no_title)
- Need: message presence/length, problem specificity, current solution mentions, phone
- Timeline: urgency keywords (asap, this quarter, demo, pricing), phone
- Completeness: field presence points, capped at 10
- All case-insensitive, each dimension capped at 100

### Step 1.12 — Qualification Engine
- **Create** `app/services/qualification.py`
- Composite formula (PRD Appendix A corrected): `composite = raw_bant + completeness_bonus + ai_adjustment` (ai_adjustment=0 in Phase 1), clamped 0-100
- `raw_bant = sum(dimension_score * weight)`, where weights sum to 1.0
- Threshold: hot >= 75, warm >= 45, cold >= 20, else disqualified

### Step 1.13 — Seed Scripts
- **Create** `app/db/seed.py`, `scripts/seed_demo.py`, `scripts/generate_api_key.py`
- Demo business "Demo Corp", `stl_test_` key prefix, 2-3 team members, default configs

### Step 1.14 — Phase 1 Tests
- **Create** `tests/__init__.py`, `tests/conftest.py` (in-memory SQLite, fixtures, `pytest-asyncio`)
- **Create** `tests/test_intake.py` — field mapping, unmapped → custom_fields, HTML stripping
- **Create** `tests/test_scoring.py` — each BANT dimension, Maria Garcia walkthrough, edge cases
- **Create** `tests/test_qualification.py` — threshold boundaries, clamping
- **Create** `tests/test_webhook.py` — 202 on valid, 401 on bad key, lead persisted

### Phase 1 Verification
```bash
uv run alembic upgrade head
uv run python scripts/seed_demo.py
uv run uvicorn app.main:app --reload --port 8000
curl -X POST http://localhost:8000/api/v1/leads/webhook -H "Content-Type: application/json" -H "X-API-Key: <key>" -d '{"firstName":"Maria","lastName":"Garcia","email":"maria@acmecorp.com","company_name":"Acme Corp","title":"VP of Operations","inquiry":"Need CRM before Q3. Budget approved."}'
curl http://localhost:8000/api/v1/leads/<lead_id> -H "X-API-Key: <key>"
uv run pytest tests/ -v
```

---

## Phase 2: AI Integration

**Goal:** OpenAI-powered Stage 2 scoring + AI email content generation

### Step 2.1 — OpenAI Scoring Service
- **Create** `app/services/ai_scoring.py` — `AsyncOpenAI` client, structured JSON response (`response_format`), clamp adjustment to [-20, +20], graceful fallback on failure (adjustment=0)

### Step 2.2 — Jinja2 Template Renderer
- **Create** `app/services/template_renderer.py` — `SandboxedEnvironment`, `render_template()`, `build_template_context()` with all PRD variables

### Step 2.3 — Default Prompt Templates
- **Modify** `app/db/seed.py` — seed 5 templates per business: `lead_scoring`, `auto_response_hot`, `auto_response_warm`, `auto_response_cold`, `team_notification` (content from PRD §7.4)

### Step 2.4 — Template CRUD API
- **Create** `app/schemas/template.py`, `app/api/v1/templates.py`
- Endpoints: GET list, GET by id, PUT update, POST create, POST test-render

### Step 2.5 — Pipeline Orchestrator
- **Create** `app/pipeline/__init__.py`, `app/pipeline/processor.py`
- Orchestrates: intake → Stage 1 scoring → template render → Stage 2 AI scoring → composite + qualification → persist LeadScore → update lead status

### Step 2.6 — Wire Pipeline into Webhook
- **Modify** `app/api/v1/leads.py` — add `process_lead()` to FastAPI `BackgroundTasks` after lead creation

### Step 2.7 — Phase 2 Tests
- **Create** `tests/test_templates.py`, `tests/test_ai_scoring.py`, `tests/test_pipeline.py`
- Mock OpenAI client, verify adjustment clamping, fallback, full pipeline integration

---

## Phase 3: Email & Notifications

**Goal:** Send real auto-response emails + team notifications with routing

### Step 3.1 — Email Provider Abstraction
- **Create** `app/providers/__init__.py`, `app/providers/base.py` (Protocol + EmailResult), `app/providers/resend_provider.py`
- Factory: `get_email_provider(business)` reads `email_provider` + `email_config`

### Step 3.2 — Email Service
- **Create** `app/services/email_service.py`
- `send_auto_response()`: select template by qualification tier → render → OpenAI generate → HTML wrap → send → log
- `send_team_notification()`: render → send → log
- Responsive HTML email wrapper template (inline CSS)

### Step 3.3 — Team Member CRUD
- **Create** `app/schemas/team.py`, `app/api/v1/team.py`
- CRUD endpoints + soft-delete (is_active=False)

### Step 3.4 — Routing Engine
- **Create** `app/services/routing.py`
- Round-robin (default) and threshold-based strategies
- Routing strategy stored in `scoring_config.routing_strategy`
- Filter by score thresholds, track rotation

### Step 3.5 — Audit Log Service
- **Create** `app/services/audit.py` — `log_event()` for all event types

### Step 3.6 — Update Pipeline
- **Modify** `app/pipeline/processor.py` — add: route lead → send auto-response → send team notification → audit all events

### Step 3.7 — Business Config API
- **Create** `app/api/v1/businesses.py` — GET/PUT business config, POST test-email

### Step 3.8 — Phase 3 Tests
- **Create** `tests/test_routing.py`, `tests/test_email.py`, `tests/test_audit.py`
- Mock email provider, verify template selection, round-robin fairness, audit logging

### Phase 3 Verification
```bash
# Set real RESEND_API_KEY in .env
# Submit lead, check inbox for auto-response
# Check team member inbox for notification
# Verify email_log and audit_log records
uv run pytest tests/ -v
```

---

## Phase 4: Streamlit Admin Dashboard

**Goal:** Full operational dashboard with IBM Carbon Light theme

### Step 4.0 — Carbon Theme Setup
- Invoke `/carbon-streamlit "Speed to Lead" "AI Lead Qualification Dashboard"` per CLAUDE.md
- Adapt generated theme into `dashboard/` structure per PRD §10

### Step 4.1 — Dashboard Foundation
- **Create** `dashboard/app.py` — entry point, page config, sidebar (API key input, navigation)
- **Create** `dashboard/components/carbon_theme.py` — IBM Carbon Light CSS injection (colors, typography, components from PRD §9.1)
- **Create** `dashboard/utils/api_client.py` — synchronous `httpx.Client` wrapper for all FastAPI endpoints

### Step 4.2 — Lead Dashboard (`dashboard/pages/01_leads.py`)
- Summary cards (total today, avg score, qualification distribution, avg response time)
- Filterable/sortable data table with qualification badges (Carbon status colors)
- Click-through detail: BANT score breakdown (Plotly bar chart), AI reasoning, email history

### Step 4.3 — Scoring Config (`dashboard/pages/02_scoring.py`)
- BANT weight sliders (auto-normalize to sum=1.0)
- Qualification threshold sliders (hot > warm > cold validation)
- Signal toggle/point adjustment per dimension
- Live preview: paste payload → see score breakdown

### Step 4.4 — Prompt Templates (`dashboard/pages/03_templates.py`)
- Template selector, system/user prompt editors
- Variable reference panel (all Jinja2 variables from PRD)
- Test render with sample data, version history

### Step 4.5 — Team Members (`dashboard/pages/04_team.py`)
- Table: name, email, role, score range, active, lead count
- Add/edit/deactivate forms

### Step 4.6 — Email Config (`dashboard/pages/05_email.py`)
- Provider selector (Resend/SendGrid/SMTP), dynamic config fields
- From name/email, test email button

### Step 4.7 — Business Settings (`dashboard/pages/06_settings.py`)
- Name, timezone, API key display (masked) + rotate
- Field mapping editor, CRM webhook config + test, CSV export

### Step 4.8 — Test Form (`dashboard/pages/07_test_form.py`)
- All canonical fields with realistic placeholders
- Submit → show response → link to lead detail

### Step 4.9 — Score Display Component
- **Create** `dashboard/components/score_display.py` — BANT breakdown visualization (Plotly)
- **Create** `dashboard/components/lead_table.py` — reusable sortable/filterable table

---

## Phase 5: Multi-Tenant & Hardening

**Goal:** Production security, additional providers, isolation

### Step 5.1 — Additional Email Providers
- **Create** `app/providers/sendgrid_provider.py`, `app/providers/smtp_provider.py`

### Step 5.2 — API Key Hashing
- Add `api_key_prefix` + `api_key_hash` (SHA-256) columns to Business model
- New Alembic migration, backfill, update auth dependency

### Step 5.3 — Email Config Encryption
- **Create** `app/services/encryption.py` — Fernet encryption for `email_config` JSON
- Add `cryptography` dependency

### Step 5.4 — CRM Webhook
- **Create** `app/services/crm_webhook.py` — outbound POST on qualification, with timeout + audit

### Step 5.5 — Rate Limiting
- **Create** `app/api/middleware/rate_limit.py` — 100 req/min per API key (in-memory, Redis for production)

### Step 5.6 — CSV Export
- **Modify** `app/api/v1/leads.py` — `GET /api/v1/leads/export` returns StreamingResponse CSV

### Step 5.7 — Error Handling & Retry
- **Modify** `app/services/email_service.py` — 3 retries with exponential backoff
- **Modify** `app/pipeline/processor.py` — comprehensive try/except per step

### Step 5.8 — Tests
- **Create** `tests/test_multi_tenant.py` — isolation (leads, auth, config, routing)
- **Create** `tests/test_integration.py` — full end-to-end, round-robin distribution, rate limiting

---

## Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Composite score formula | `raw_bant + completeness_bonus + ai_adjustment` (clamped 0-100) | PRD Appendix A corrected version; simpler and correct |
| Routing strategy storage | `scoring_config.routing_strategy` JSON key | Avoids extra DB column/migration |
| API key security (Phase 1) | Plaintext storage | Dev speed; SHA-256 hashing added in Phase 5 |
| Background processing | FastAPI `BackgroundTasks` | Sufficient for v1; Celery+Redis is future enhancement |
| Dashboard ↔ API communication | HTTP via httpx (synchronous) | Keeps services decoupled; Streamlit is sync |
| Dashboard auth | API key input in sidebar | Simple for v1; Railway auth for production |
| Project name | Keep `leadgen-ai` from existing pyproject.toml | Matches initialized project |

## File Count Summary

| Phase | New Files | Modified Files |
|-------|-----------|---------------|
| Phase 1 | ~42 | 4 |
| Phase 2 | ~9 | 3 |
| Phase 3 | ~11 | 3 |
| Phase 4 | ~14 | 0 |
| Phase 5 | ~7 | 5 |
| **Total** | **~83** | **15** |
