# Speed to Lead -- Technical Architecture

## Overview

Speed to Lead is a multi-tenant, AI-powered lead qualification and auto-response system. It captures inbound leads via webhook, scores them using a two-stage BANT framework (rule-based + AI), qualifies and routes them to sales team members, and sends personalized auto-response emails -- all within seconds of submission.

---

## System Architecture

### Four-Layer Design

```
+------------------+     +----------------------+     +------------------+
|   INTAKE LAYER   | --> | PROCESSING PIPELINE  | --> |  ACTION LAYER    |
|                  |     |                      |     |                  |
| - Webhook API    |     | - BANT Scoring       |     | - Auto-Response  |
| - Field Mapping  |     | - AI Analysis        |     | - Team Notify    |
| - HTML Sanitize  |     | - Qualification      |     | - CRM Webhook    |
| - Lead Persist   |     | - Routing            |     | - Audit Logging  |
+------------------+     +----------------------+     +------------------+
                                                              |
                          +----------------------+            |
                          |    ADMIN LAYER       | <----------+
                          |                      |
                          | - Streamlit Dashboard|
                          | - Config Management  |
                          | - Lead Monitoring    |
                          +----------------------+
```

### Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Runtime | Python 3.12+ | Application runtime |
| Package Manager | uv (Astral) | Dependency management |
| Web Framework | FastAPI | Async API server with auto-docs |
| ASGI Server | Uvicorn | HTTP server |
| ORM | SQLAlchemy 2.0+ (async) | Database abstraction |
| Database (dev) | SQLite via aiosqlite | Zero-config local dev |
| Database (prod) | PostgreSQL via asyncpg | Production database |
| Migrations | Alembic | Schema versioning |
| Validation | Pydantic 2 | Request/response schemas |
| AI Provider | OpenAI (gpt-4.1-mini) | Scoring analysis + email generation |
| Template Engine | Jinja2 (sandboxed) | Prompt template rendering |
| Email (default) | Resend | Transactional email API |
| Email (alt) | SendGrid, SMTP | Alternative email providers |
| Dashboard | Streamlit | Admin UI |
| Charting | Plotly | Score visualizations |
| Logging | structlog | Structured JSON logging |
| HTTP Client | httpx | Dashboard-to-API communication |
| Encryption | cryptography (Fernet) | Email config encryption at rest |

---

## Project Structure

```
LeadGen_AI/
|-- app/                          # FastAPI application
|   |-- main.py                   # App factory, middleware, lifespan
|   |-- config.py                 # Settings via pydantic-settings
|   |-- logging.py                # structlog configuration
|   |
|   |-- api/                     # API layer
|   |   |-- deps.py              # Auth (API key), DB session injection
|   |   |-- router.py            # Root router aggregator
|   |   |-- middleware/
|   |   |   +-- rate_limit.py    # Sliding-window rate limiter
|   |   +-- v1/
|   |       |-- health.py        # GET /api/v1/health
|   |       |-- leads.py         # Webhook, CRUD, CSV export
|   |       |-- businesses.py    # Business config GET/PUT, test email
|   |       |-- team.py          # Team member CRUD
|   |       +-- templates.py     # Prompt template CRUD + test render
|   |
|   |-- models/                  # SQLAlchemy models
|   |   |-- base.py              # DeclarativeBase, UUID/timestamp mixins
|   |   |-- business.py          # Business (tenant root)
|   |   |-- lead.py              # Lead + LeadScore
|   |   |-- team_member.py       # TeamMember
|   |   |-- prompt_template.py   # PromptTemplate
|   |   |-- email_log.py         # EmailLog
|   |   +-- audit_log.py         # AuditLog
|   |
|   |-- schemas/                 # Pydantic request/response models
|   |   |-- lead.py              # WebhookPayload, LeadDetail, LeadList
|   |   |-- business.py          # BusinessResponse, BusinessUpdate
|   |   |-- score.py             # ScoreResponse
|   |   |-- team.py              # TeamMemberCreate/Update/Response
|   |   |-- template.py          # TemplateCreate/Update/Response
|   |   +-- email.py             # Email schemas
|   |
|   |-- services/               # Business logic
|   |   |-- intake.py            # Field normalization + lead creation
|   |   |-- scoring.py           # Rule-based BANT scoring engine
|   |   |-- ai_scoring.py        # OpenAI scoring + email generation
|   |   |-- qualification.py     # Composite score + threshold logic
|   |   |-- routing.py           # Round-robin + threshold routing
|   |   |-- email_service.py     # Email orchestration + retry
|   |   |-- template_renderer.py # Jinja2 template rendering
|   |   |-- audit.py             # Audit event logging
|   |   |-- crm_webhook.py       # Outbound CRM webhook
|   |   +-- encryption.py        # Fernet encryption for configs
|   |
|   |-- providers/               # Email provider implementations
|   |   |-- base.py              # EmailProvider Protocol + factory
|   |   |-- resend_provider.py   # Resend API
|   |   |-- sendgrid_provider.py # SendGrid API
|   |   +-- smtp_provider.py     # SMTP via aiosmtplib
|   |
|   |-- pipeline/
|   |   +-- processor.py         # Lead processing orchestrator
|   |
|   +-- db/
|       |-- session.py           # Async engine + session factory
|       +-- seed.py              # Demo data seeder
|
|-- dashboard/                   # Streamlit admin dashboard
|   |-- app.py                   # Entry point, sidebar, tab navigation
|   |-- .streamlit/config.toml   # Theme configuration
|   |-- views/                   # Page modules
|   |   |-- leads_page.py        # Lead monitoring + detail
|   |   |-- scoring_page.py      # BANT weight/threshold config
|   |   |-- templates_page.py    # Prompt template editor
|   |   |-- team_page.py         # Team member management
|   |   |-- email_page.py        # Email provider config
|   |   |-- settings_page.py     # Business settings
|   |   +-- test_form_page.py    # Built-in test form
|   |-- components/
|   |   |-- carbon_theme.py      # IBM Carbon CSS injection
|   |   |-- score_display.py     # BANT Plotly chart
|   |   +-- lead_table.py        # Reusable lead table
|   +-- utils/
|       +-- api_client.py        # Synchronous httpx wrapper
|
|-- tests/                       # 109 tests
|-- scripts/                     # CLI utilities
|-- alembic/                     # Database migrations
+-- pyproject.toml               # Project config + dependencies
```

---

## Data Model

### Entity Relationship Diagram

```
businesses (tenant root)
    |
    +-- 1:N -- team_members
    +-- 1:N -- leads
    |              |
    |              +-- 1:1 -- lead_scores
    |              +-- N:1 -- team_members (assigned_to)
    |              +-- 1:N -- email_log
    |
    +-- 1:N -- prompt_templates
    +-- 1:N -- email_log
    +-- 1:N -- audit_log
```

### Key Tables

**businesses** -- Tenant root. Stores all per-business configuration as JSON columns:
- `scoring_config`: BANT weights, thresholds, signal definitions, routing strategy
- `field_mapping`: Maps form field names to canonical fields (email, first_name, etc.)
- `email_config`: Provider-specific credentials (API keys, SMTP settings)
- `api_key` / `api_key_hash`: Authentication (SHA-256 hashed, with plaintext fallback)

**leads** -- Every inbound lead with both raw payload and normalized fields. Lifecycle status: `new` -> `scored` -> `qualified`/`disqualified` -> `contacted` -> `converted`.

**lead_scores** -- One-to-one with leads. Stores each BANT dimension (0-100), completeness bonus (0-10), AI adjustment (-20 to +20), composite score (0-100), and qualification tier.

**team_members** -- Sales reps with roles (sdr, closer, manager), score threshold ranges for routing, and active/inactive status.

**prompt_templates** -- Jinja2 templates for AI prompt generation. Five types: `lead_scoring`, `auto_response_hot`, `auto_response_warm`, `auto_response_cold`, `team_notification`. Versioned.

**email_log** -- Every email sent (auto-response or team notification) with provider, status, and message ID.

**audit_log** -- Immutable event log: `lead_scored`, `lead_routed`, `email_sent`, `email_failed`, `crm_webhook_sent`.

---

## Processing Pipeline

The pipeline runs as a FastAPI `BackgroundTask` after the webhook returns `202 Accepted`. Total processing time is typically 5-10 seconds.

### Stage-by-Stage Flow

```
Webhook POST received
        |
        v
[1] INTAKE: Normalize payload via field_mapping
    - Match inbound fields to canonical names (email, first_name, etc.)
    - Strip HTML from all string values
    - Preserve unmatched fields in custom_fields
    - Persist Lead record
    - Return 202 immediately
        |
        v
[2] STAGE 1 SCORING: Rule-based BANT (app/services/scoring.py)
    - Budget (0-100): company provided, senior title, budget/pricing keywords
    - Authority (0-100): 4-tier title matching (CEO=90, VP=70, Manager=50, Coord=30, none=15)
    - Need (0-100): message presence/length, problem specificity, current solution mentions
    - Timeline (0-100): urgency keywords (ASAP, this quarter), demo/pricing requests
    - Completeness bonus (0-10): points per field provided
        |
        v
[3] STAGE 2 SCORING: AI analysis (app/services/ai_scoring.py)
    - Render lead_scoring template with lead data + Stage 1 scores
    - Send to OpenAI gpt-4.1-mini
    - Receive structured JSON: ai_adjustment (-20 to +20), ai_reasoning, detected_signals
    - On failure: graceful fallback (adjustment=0)
        |
        v
[4] QUALIFICATION (app/services/qualification.py)
    - composite = weighted_bant + completeness_bonus + ai_adjustment (clamped 0-100)
    - Thresholds: hot >= 75, warm >= 45, cold >= 20, else disqualified
    - Persist LeadScore record
    - Update lead status to "scored"
        |
        v
[5] CRM WEBHOOK (app/services/crm_webhook.py)
    - If crm_webhook_url configured: POST lead + score data to external CRM
    - Timeout: 15s, failure logged but does not block pipeline
        |
        v
[6] ROUTING (app/services/routing.py)
    - Round-robin: Sequential rotation among active team members
    - Threshold-based: Match composite score to member's min/max range
    - Assign lead.assigned_to = team_member.id
        |
        v
[7] AUTO-RESPONSE EMAIL (app/services/email_service.py)
    - Select template by tier: hot -> auto_response_hot, etc.
    - Render Jinja2 template, send to OpenAI for email body generation
    - Wrap in responsive HTML template (IBM blue header)
    - Send via configured provider (Resend/SendGrid/SMTP)
    - 3 retries with exponential backoff (1s, 2s delays)
    - Log to email_log table
        |
        v
[8] TEAM NOTIFICATION EMAIL
    - Render team_notification template with lead + score + member data
    - Generate via OpenAI, wrap in HTML, send to team member
    - Log to email_log table
        |
        v
[9] AUDIT LOGGING (app/services/audit.py)
    - Events logged at each step: lead_scored, lead_routed, email_sent, email_failed
    - Immutable audit trail in audit_log table
```

---

## API Endpoints

All endpoints except `/api/v1/health` require `X-API-Key` header.

### Leads

| Method | Path | Purpose | Returns |
|--------|------|---------|---------|
| POST | `/api/v1/leads/webhook` | Receive inbound lead | 202 + lead_id |
| GET | `/api/v1/leads` | List leads (paginated, filterable) | Lead summaries |
| GET | `/api/v1/leads/{id}` | Get lead detail with score | Full lead + score |
| GET | `/api/v1/leads/export` | CSV export | Streaming CSV file |

### Business Config

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/v1/business` | Get business config |
| PUT | `/api/v1/business` | Update business config |
| POST | `/api/v1/business/test-email` | Send test email |

### Team Members

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/v1/team` | List team members |
| GET | `/api/v1/team/{id}` | Get team member |
| POST | `/api/v1/team` | Create team member |
| PUT | `/api/v1/team/{id}` | Update team member |
| DELETE | `/api/v1/team/{id}` | Deactivate (soft delete) |

### Prompt Templates

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/v1/templates` | List all templates |
| GET | `/api/v1/templates/{id}` | Get template |
| POST | `/api/v1/templates` | Create template |
| PUT | `/api/v1/templates/{id}` | Update template (bumps version) |
| POST | `/api/v1/templates/{id}/test` | Test render with sample data |

### System

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/v1/health` | Health check (no auth) |

---

## Authentication and Security

### API Key Authentication (`app/api/deps.py`)

1. Client sends `X-API-Key` header with every request
2. System computes SHA-256 hash of the provided key
3. Looks up `businesses.api_key_hash` index for O(1) match
4. Falls back to plaintext comparison for un-migrated keys
5. Returns the matched `Business` object for tenant scoping

### Security Features

| Feature | Implementation |
|---------|---------------|
| API Key Hashing | SHA-256, stored in `api_key_hash` column |
| Rate Limiting | 100 req/min per API key (in-memory sliding window) |
| Input Sanitization | HTML stripped from all webhook fields before storage |
| Email Config Encryption | Fernet symmetric encryption (`ENCRYPTION_KEY` env var) |
| CORS | Restricted to known origins (Streamlit dashboard) |
| Multi-Tenant Isolation | All queries scoped by `business_id` |
| PII Protection | Structured logging with PII redaction |

---

## Email Provider Architecture

Uses the Strategy pattern via Python Protocol:

```
EmailProvider (Protocol)
    |
    +-- ResendProvider     # Resend API (default)
    +-- SendGridProvider   # SendGrid API
    +-- SMTPProvider       # SMTP via aiosmtplib
```

Factory function `get_email_provider(business)` reads `business.email_provider` and returns the correct implementation. Each provider receives config from `business.email_config` JSON.

### Retry Logic

Email sends use exponential backoff: up to 3 attempts with delays of 1s and 2s between retries. Failures are logged but do not crash the pipeline.

---

## Scoring Configuration

Stored in `businesses.scoring_config` JSON. Fully editable via the dashboard.

### BANT Weights (must sum to 1.0)

| Dimension | Default Weight | What It Measures |
|-----------|---------------|-----------------|
| Budget | 0.20 | Company presence, senior titles, budget/pricing keywords |
| Authority | 0.25 | Job title tier (CEO=90, VP=70, Manager=50, etc.) |
| Need | 0.30 | Message presence, length, problem specificity |
| Timeline | 0.25 | Urgency signals (ASAP, quarterly, demo requests) |

### Qualification Thresholds

| Tier | Default Threshold | Action |
|------|------------------|--------|
| Hot | >= 75 | High-priority auto-response + senior closer notification |
| Warm | >= 45 | Moderate auto-response + SDR notification |
| Cold | >= 20 | Brief acknowledgment + junior SDR notification |
| Disqualified | < 20 | Logged only, no email |

### Composite Score Formula

```
raw_bant = sum(dimension_score * dimension_weight)    # 0-100
composite = raw_bant + completeness_bonus + ai_adjustment
composite = clamp(round(composite), 0, 100)
```

---

## Dashboard Architecture

Streamlit single-page app with tab-based navigation. Communicates with the FastAPI backend via synchronous httpx calls. Styled with IBM Carbon Design System (light theme with blue accents).

### Pages

| Tab | Module | Purpose |
|-----|--------|---------|
| Leads | `leads_page.py` | Lead feed, filters, detail view with BANT chart |
| Scoring Config | `scoring_page.py` | Weight sliders, threshold controls, live preview |
| Prompt Templates | `templates_page.py` | Template editor, variable reference, test render |
| Team Members | `team_page.py` | CRUD, role assignment, threshold ranges |
| Email Config | `email_page.py` | Provider selection, credentials, test send |
| Settings | `settings_page.py` | Business name, timezone, field mapping, CRM webhook |
| Test Form | `test_form_page.py` | Built-in form for end-to-end testing |

---

## Environment Variables

```bash
# Application
APP_ENV=development          # development | production
APP_PORT=8000

# Database
DATABASE_URL=sqlite+aiosqlite:///./speed_to_lead.db    # Dev
# DATABASE_URL=postgresql+asyncpg://user:pass@host/db   # Prod

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4.1-mini
OPENAI_TEMPERATURE=0.3

# Email
RESEND_API_KEY=re_...
DEFAULT_FROM_EMAIL=leads@yourdomain.com
DEFAULT_FROM_NAME=Your Company

# Security
ENCRYPTION_KEY=              # Fernet key for email_config encryption

# Dashboard
DASHBOARD_API_URL=http://localhost:8000
```

---

## Testing

109 tests across 14 test files, all using in-memory SQLite.

| Test File | Count | Coverage |
|-----------|-------|----------|
| test_intake.py | 10 | Field mapping, HTML stripping, custom fields |
| test_scoring.py | 17 | Each BANT dimension, Maria Garcia walkthrough |
| test_qualification.py | 8 | Threshold boundaries, clamping |
| test_webhook.py | 6 | 202/401/422 responses, lead persistence |
| test_ai_scoring.py | 10 | OpenAI mock, clamping, fallback, email generation |
| test_template_renderer.py | 8 | Jinja2 rendering, context building |
| test_templates.py | 8 | Template CRUD API endpoints |
| test_pipeline.py | 5 | Full pipeline flow, AI fallback |
| test_routing.py | 7 | Round-robin, threshold, no-match |
| test_email.py | 6 | Auto-response, notification, failure logging |
| test_audit.py | 4 | Event logging, persistence |
| test_multi_tenant.py | 5 | Business isolation, key uniqueness |
| test_integration.py | 10 | Encryption, CSV export, CRM webhook, rate limits |

Run with: `uv run pytest tests/ -v`

---

## Deployment

### Development

```bash
uv sync --all-extras
uv run alembic upgrade head
uv run python scripts/seed_demo.py
uv run uvicorn app.main:app --reload --port 8080
# Separate terminal:
uv run streamlit run dashboard/app.py --server.port 8501
```

### Production (Railway)

- API service: FastAPI/Uvicorn on port 8000
- Dashboard service: Streamlit on port 8501
- Database: Railway PostgreSQL addon
- Environment variables set via Railway dashboard
- Health check: `GET /api/v1/health`
