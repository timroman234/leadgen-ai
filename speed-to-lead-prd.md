# Speed to Lead — AI Lead Qualification & Response Automation

## Product Requirements Document (PRD)

**Version:** 1.0
**Date:** April 13, 2026
**Author:** Tim (Lead Developer)
**Status:** Draft

---

## 1. Executive Summary

Speed to Lead is a self-hosted, multi-tenant AI automation system that captures inbound leads (via form submissions or email), scores and qualifies them in real time using configurable BANT criteria augmented by AI analysis, routes qualified leads to the appropriate team member, and sends an immediate personalized follow-up email to the prospect — all within seconds of submission.

The system is designed as a white-label tool that can be configured per business with custom scoring weights, qualification thresholds, prompt templates, routing rules, and email provider settings. It ships with sensible defaults based on industry best practices, allowing rapid deployment with progressive customization.

**Core Value Proposition:** Research consistently shows that responding to an inbound lead within 5 minutes increases contact rates by up to 10x and qualification rates by 4x compared to a 30-minute response. Speed to Lead automates this critical window.

---

## 2. Goals & Success Metrics

### Primary Goals

- Respond to every inbound lead within 10 seconds of receipt.
- Score and qualify leads with sufficient accuracy to route them to the correct team member without manual triage.
- Provide a customizable, multi-tenant system that can onboard a new business in under 30 minutes via the admin dashboard.
- Maintain a clean abstraction layer so that email providers, form tools, and CRM systems can be swapped without modifying core logic.

### Success Metrics

| Metric | Target |
|--------|--------|
| Webhook-to-email response time | < 10 seconds |
| Lead scoring consistency (AI vs. manual audit) | > 85% agreement |
| System uptime | 99.5% |
| New business onboarding time | < 30 minutes |
| False positive rate (unqualified leads marked as qualified) | < 15% |

---

## 3. Architecture Overview

### 3.1 System Layers

The system is organized into four distinct layers:

**Intake Layer** — FastAPI webhook endpoints that receive form submissions and email forwards, normalize the data through configurable field mappings, persist the raw lead, and push it into the processing pipeline.

**Processing Pipeline** — A two-stage scoring engine (rule-based BANT scoring followed by OpenAI-powered analysis of free-text fields), qualification logic that compares composite scores against configurable thresholds, and a routing engine that determines which team member receives the lead.

**Action Layer** — Sends the AI-generated auto-response email to the lead via the configured email provider, sends a notification to the assigned team member with lead details and score breakdown, and optionally pushes structured lead data to an external CRM webhook.

**Admin Layer** — Streamlit dashboard (IBM Carbon Light design system) for business configuration, lead monitoring, template management, scoring weight customization, and team member routing setup.

### 3.2 High-Level Data Flow

```
[Inbound Source]          [Intake Layer]           [Processing Pipeline]
                                                        
  Web Form ──POST──┐                                   
                    ├──► /api/v1/leads/webhook ──► Normalize Fields
  Email Forward ────┘         │                        │
                              │                        ▼
                         Persist Raw Lead         Rule-Based BANT
                         (leads table)            Scoring Engine
                              │                        │
                              │                        ▼
                              │                   AI Analysis
                              │                   (OpenAI API)
                              │                        │
                              │                        ▼
                              │                   Qualification
                              │                   Decision Engine
                              │                        │
                              ▼                        ▼
                                                        
                         [Action Layer]                 
                                                        
                    ┌─── Route to Team Member           
                    │    (notification email/webhook)   
                    │                                   
                    ├─── Send Auto-Response             
                    │    (personalized AI email)        
                    │                                   
                    └─── Log to Audit Trail             
                         (audit_log table)              
```

### 3.3 Technology Stack

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| Runtime | Python 3.12+ | Consistent with existing stack |
| Package Manager | uv (Astral) | Fast, modern, reproducible |
| Web Framework | FastAPI | Async, high performance, auto-docs |
| AI Provider | OpenAI (gpt-4.1-mini) | Cost-effective for scoring and response generation |
| Database (dev) | SQLite | Zero-config local development |
| Database (prod) | PostgreSQL | Scalable, multi-tenant production |
| ORM | SQLAlchemy 2.0+ | Provider-agnostic DB abstraction |
| Migrations | Alembic | Schema versioning and migration management |
| Admin UI | Streamlit | Rapid dashboard development, Python-native |
| UI Design System | IBM Carbon Light | Clean, professional admin interface |
| Email (default) | Resend | Modern transactional email API |
| Email (alt) | SMTP / SendGrid | Flexibility for client requirements |
| Task Queue (future) | Celery + Redis | Background processing for scale |
| Deployment | Railway | Consistent with existing infrastructure |

---

## 4. Data Model

### 4.1 Entity Relationship Overview

The system is multi-tenant. The `businesses` table is the root entity, and all other tables reference it via `business_id`. This allows a single deployment to serve multiple businesses with isolated configurations and data.

### 4.2 Table Definitions

#### `businesses`

The top-level tenant configuration. Each business has its own scoring config, templates, team members, and leads.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Unique business identifier |
| name | VARCHAR(255) | NOT NULL | Business display name |
| slug | VARCHAR(100) | UNIQUE, NOT NULL | URL-safe identifier |
| api_key | VARCHAR(64) | UNIQUE, NOT NULL | Webhook authentication key |
| email_provider | VARCHAR(50) | NOT NULL, DEFAULT 'resend' | Active email provider: resend, sendgrid, smtp |
| email_config | JSON | NOT NULL, DEFAULT '{}' | Provider-specific config (API keys, SMTP settings) |
| scoring_config | JSON | NOT NULL | BANT weights and threshold config (see §5.2) |
| field_mapping | JSON | NOT NULL, DEFAULT '{}' | Maps client form fields to canonical fields (see §6.2) |
| crm_webhook_url | VARCHAR(500) | NULLABLE | Optional external CRM webhook |
| timezone | VARCHAR(50) | NOT NULL, DEFAULT 'UTC' | Business timezone for timestamps |
| is_active | BOOLEAN | NOT NULL, DEFAULT TRUE | Soft-enable/disable |
| created_at | TIMESTAMP | NOT NULL | Record creation time |
| updated_at | TIMESTAMP | NOT NULL | Last modification time |

#### `team_members`

People who receive lead notifications. Each belongs to a business.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Unique member identifier |
| business_id | UUID | FK → businesses.id | Parent business |
| name | VARCHAR(255) | NOT NULL | Full name |
| email | VARCHAR(255) | NOT NULL | Notification email address |
| role | VARCHAR(100) | NOT NULL, DEFAULT 'sdr' | Role: sdr, closer, manager |
| score_threshold_min | INTEGER | DEFAULT 0 | Minimum lead score to receive (for threshold routing) |
| score_threshold_max | INTEGER | DEFAULT 100 | Maximum lead score to receive |
| is_active | BOOLEAN | NOT NULL, DEFAULT TRUE | Available for routing |
| notification_channels | JSON | DEFAULT '["email"]' | Channels: email, slack_webhook, sms |
| created_at | TIMESTAMP | NOT NULL | Record creation time |

#### `leads`

Every inbound lead, with raw and normalized data.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Unique lead identifier |
| business_id | UUID | FK → businesses.id | Parent business |
| source | VARCHAR(50) | NOT NULL | Intake source: form, email, api |
| raw_payload | JSON | NOT NULL | Unmodified inbound data |
| email | VARCHAR(255) | NOT NULL | Lead's email address |
| first_name | VARCHAR(100) | NULLABLE | Parsed first name |
| last_name | VARCHAR(100) | NULLABLE | Parsed last name |
| phone | VARCHAR(50) | NULLABLE | Phone number |
| company | VARCHAR(255) | NULLABLE | Company or organization |
| job_title | VARCHAR(255) | NULLABLE | Job title or role |
| message | TEXT | NULLABLE | Free-text message or inquiry |
| custom_fields | JSON | DEFAULT '{}' | Any additional mapped fields |
| status | VARCHAR(50) | NOT NULL, DEFAULT 'new' | Lifecycle: new, scored, qualified, disqualified, contacted, converted |
| assigned_to | UUID | FK → team_members.id, NULLABLE | Assigned team member |
| created_at | TIMESTAMP | NOT NULL | Lead receipt time |
| updated_at | TIMESTAMP | NOT NULL | Last status change |

#### `lead_scores`

Detailed scoring breakdown per lead. One-to-one with `leads`.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Unique score record |
| lead_id | UUID | FK → leads.id, UNIQUE | Parent lead |
| composite_score | INTEGER | NOT NULL | Final weighted score (0–100) |
| budget_score | INTEGER | DEFAULT 0 | Budget dimension score (0–100) |
| authority_score | INTEGER | DEFAULT 0 | Authority dimension score (0–100) |
| need_score | INTEGER | DEFAULT 0 | Need dimension score (0–100) |
| timeline_score | INTEGER | DEFAULT 0 | Timeline dimension score (0–100) |
| completeness_bonus | INTEGER | DEFAULT 0 | Bonus for form completeness (0–10) |
| ai_adjustment | INTEGER | DEFAULT 0 | AI model score adjustment (-20 to +20) |
| ai_reasoning | TEXT | NULLABLE | AI model explanation for its adjustment |
| qualification_result | VARCHAR(20) | NOT NULL | Result: hot, warm, cold, disqualified |
| scored_at | TIMESTAMP | NOT NULL | Scoring completion time |

#### `prompt_templates`

Configurable prompt templates per business for AI-generated responses.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Unique template identifier |
| business_id | UUID | FK → businesses.id | Parent business |
| template_type | VARCHAR(50) | NOT NULL | Type: lead_scoring, auto_response_hot, auto_response_warm, auto_response_cold, team_notification |
| name | VARCHAR(255) | NOT NULL | Human-readable template name |
| system_prompt | TEXT | NOT NULL | System prompt with Jinja2 variables |
| user_prompt | TEXT | NOT NULL | User prompt with Jinja2 variables |
| is_active | BOOLEAN | NOT NULL, DEFAULT TRUE | Active template flag |
| version | INTEGER | NOT NULL, DEFAULT 1 | Template version number |
| created_at | TIMESTAMP | NOT NULL | Record creation time |
| updated_at | TIMESTAMP | NOT NULL | Last modification time |

**Available Jinja2 Variables for Templates:**

- `{{ lead.first_name }}`, `{{ lead.last_name }}`, `{{ lead.email }}`, `{{ lead.company }}`, `{{ lead.job_title }}`, `{{ lead.message }}`, `{{ lead.phone }}`
- `{{ lead.custom_fields.<key> }}`
- `{{ score.composite_score }}`, `{{ score.qualification_result }}`
- `{{ score.budget_score }}`, `{{ score.authority_score }}`, `{{ score.need_score }}`, `{{ score.timeline_score }}`
- `{{ business.name }}`
- `{{ team_member.name }}`, `{{ team_member.email }}`

#### `email_log`

Record of every email sent by the system.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Unique log entry |
| lead_id | UUID | FK → leads.id | Related lead |
| business_id | UUID | FK → businesses.id | Parent business |
| email_type | VARCHAR(50) | NOT NULL | Type: auto_response, team_notification |
| recipient | VARCHAR(255) | NOT NULL | Recipient email address |
| subject | VARCHAR(500) | NOT NULL | Email subject line |
| body_html | TEXT | NOT NULL | Rendered email body |
| provider | VARCHAR(50) | NOT NULL | Provider used: resend, sendgrid, smtp |
| provider_message_id | VARCHAR(255) | NULLABLE | Provider tracking ID |
| status | VARCHAR(50) | NOT NULL | Status: sent, failed, bounced |
| error_message | TEXT | NULLABLE | Error details if failed |
| sent_at | TIMESTAMP | NOT NULL | Send timestamp |

#### `audit_log`

Immutable event log for debugging, compliance, and analytics.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Unique event identifier |
| business_id | UUID | FK → businesses.id | Parent business |
| lead_id | UUID | FK → leads.id, NULLABLE | Related lead (if applicable) |
| event_type | VARCHAR(100) | NOT NULL | Event: lead_received, lead_scored, lead_qualified, email_sent, email_failed, lead_routed, config_changed |
| event_data | JSON | NOT NULL | Event-specific payload |
| created_at | TIMESTAMP | NOT NULL | Event timestamp |

### 4.3 Indexes

- `leads`: Composite index on `(business_id, status, created_at DESC)` for dashboard queries.
- `leads`: Index on `(business_id, email)` for duplicate detection.
- `lead_scores`: Index on `(qualification_result)` for filtered views.
- `audit_log`: Index on `(business_id, event_type, created_at DESC)` for log queries.
- `email_log`: Index on `(lead_id)` for lead history lookups.

---

## 5. Scoring Engine

### 5.1 Overview

Lead scoring is a two-stage process. Stage 1 is deterministic: a rule-based engine evaluates structured fields against configurable criteria. Stage 2 is probabilistic: the OpenAI API analyzes free-text fields and context to produce a score adjustment and qualification reasoning. The two stages combine into a composite score (0–100).

### 5.2 Default Scoring Configuration

The following JSON structure is stored in `businesses.scoring_config` and is fully editable via the Streamlit admin dashboard. These defaults represent standard BANT scoring for a B2B service business.

```json
{
  "version": 1,
  "bant_weights": {
    "budget": 0.20,
    "authority": 0.25,
    "need": 0.30,
    "timeline": 0.25
  },
  "completeness_weight": 0.10,
  "ai_adjustment_weight": 0.15,
  "qualification_thresholds": {
    "hot": 75,
    "warm": 45,
    "cold": 20
  },
  "rules": {
    "budget": {
      "description": "Inferred budget signals from company size, industry, and explicit mentions",
      "signals": {
        "company_provided": 15,
        "job_title_senior": 10,
        "message_mentions_budget": 25,
        "message_mentions_pricing": 15,
        "industry_high_value": 20
      },
      "max_score": 100
    },
    "authority": {
      "description": "Decision-making authority inferred from title and language",
      "title_tiers": {
        "tier_1": {
          "score": 90,
          "keywords": ["ceo", "cto", "cfo", "coo", "founder", "owner", "president", "partner"]
        },
        "tier_2": {
          "score": 70,
          "keywords": ["vp", "vice president", "director", "head of", "chief"]
        },
        "tier_3": {
          "score": 50,
          "keywords": ["manager", "lead", "senior", "supervisor"]
        },
        "tier_4": {
          "score": 30,
          "keywords": ["coordinator", "specialist", "analyst", "associate"]
        },
        "no_title": {
          "score": 15
        }
      },
      "max_score": 100
    },
    "need": {
      "description": "Urgency and specificity of the inquiry",
      "signals": {
        "message_provided": 20,
        "message_length_medium": 10,
        "message_length_long": 20,
        "message_specific_problem": 25,
        "message_mentions_current_solution": 15,
        "phone_provided": 10
      },
      "max_score": 100
    },
    "timeline": {
      "description": "Purchase timeline signals",
      "signals": {
        "message_mentions_asap": 30,
        "message_mentions_this_quarter": 25,
        "message_mentions_this_year": 15,
        "message_mentions_exploring": 10,
        "phone_provided": 10,
        "message_requests_demo": 20,
        "message_requests_pricing": 15
      },
      "max_score": 100
    },
    "completeness": {
      "description": "Bonus for providing complete contact information",
      "fields": {
        "email": 0,
        "first_name": 1,
        "last_name": 1,
        "phone": 2,
        "company": 2,
        "job_title": 2,
        "message": 2
      },
      "max_score": 10
    }
  }
}
```

### 5.3 Scoring Algorithm

**Stage 1: Rule-Based BANT Scoring**

```
For each BANT dimension (budget, authority, need, timeline):
    1. Evaluate all applicable signals against lead data.
    2. Sum triggered signal scores, capped at dimension max_score (100).
    3. Result: dimension_score (0–100).

Completeness Bonus:
    Sum field presence points from completeness rules.
    Result: completeness_bonus (0–10).
```

**Stage 2: AI Analysis**

```
Send to OpenAI (gpt-4.1-mini):
    - System prompt: lead_scoring template for the business
    - User prompt: lead data + Stage 1 scores + request for adjustment

Response (structured JSON):
    - ai_adjustment: integer (-20 to +20)
    - ai_reasoning: string explanation
    - detected_signals: list of additional BANT signals found in free text
```

**Composite Score Calculation:**

```
raw_bant = (budget_score × budget_weight) +
           (authority_score × authority_weight) +
           (need_score × need_weight) +
           (timeline_score × timeline_weight)

# Normalize raw_bant to 0-100 scale
# (weights sum to 1.0, scores are 0-100, so raw_bant is already 0-100)

composite = (raw_bant × 0.75) +
            (completeness_bonus × completeness_weight × 100) +
            (ai_adjustment × ai_adjustment_weight × 100)

composite = clamp(round(composite), 0, 100)
```

**Qualification Decision:**

```
if composite >= thresholds.hot:
    qualification_result = "hot"
elif composite >= thresholds.warm:
    qualification_result = "warm"
elif composite >= thresholds.cold:
    qualification_result = "cold"
else:
    qualification_result = "disqualified"
```

---

## 6. API Specification

### 6.1 Authentication

All webhook endpoints require an `X-API-Key` header matching the `api_key` for the target business. The API key is generated on business creation and can be rotated via the admin dashboard.

```
X-API-Key: stl_live_abc123def456...
```

Keys are prefixed with `stl_live_` (production) or `stl_test_` (testing) for clarity.

### 6.2 Endpoints

#### `POST /api/v1/leads/webhook`

Primary intake endpoint. Accepts any JSON payload. The system applies the business's `field_mapping` config to normalize the payload into canonical lead fields.

**Request:**

```http
POST /api/v1/leads/webhook
Content-Type: application/json
X-API-Key: stl_live_abc123def456

{
  "firstName": "Maria",
  "lastName": "Garcia",
  "email": "maria@acmecorp.com",
  "phone": "+1-555-0123",
  "company_name": "Acme Corp",
  "title": "VP of Operations",
  "inquiry": "We're looking to implement a new CRM before Q3. Currently using Salesforce but need something more customizable. Budget approved for this quarter.",
  "source_page": "https://example.com/contact"
}
```

**Default Field Mapping (stored in `businesses.field_mapping`):**

```json
{
  "email": ["email", "email_address", "e-mail", "Email"],
  "first_name": ["firstName", "first_name", "fname", "FirstName", "first"],
  "last_name": ["lastName", "last_name", "lname", "LastName", "last", "surname"],
  "phone": ["phone", "phone_number", "tel", "telephone", "Phone"],
  "company": ["company", "company_name", "organization", "org", "Company", "business"],
  "job_title": ["title", "job_title", "jobTitle", "role", "position", "Title"],
  "message": ["message", "inquiry", "comments", "notes", "description", "body", "Message", "question"]
}
```

The system iterates through each canonical field's alias list and uses the first match found in the inbound payload. Unmatched payload fields are preserved in `leads.custom_fields`.

**Response (Success — 202 Accepted):**

```json
{
  "status": "accepted",
  "lead_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "Lead received and processing started."
}
```

The 202 status indicates the lead has been persisted and processing has begun asynchronously. The webhook returns immediately; scoring, qualification, and email sending happen in the background.

**Response (Auth Failure — 401):**

```json
{
  "detail": "Invalid or missing API key."
}
```

#### `GET /api/v1/leads/{lead_id}`

Retrieve a lead with its score and email history. Requires API key authentication.

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "contacted",
  "email": "maria@acmecorp.com",
  "first_name": "Maria",
  "last_name": "Garcia",
  "company": "Acme Corp",
  "job_title": "VP of Operations",
  "score": {
    "composite_score": 82,
    "qualification_result": "hot",
    "budget_score": 75,
    "authority_score": 90,
    "need_score": 80,
    "timeline_score": 85,
    "completeness_bonus": 10,
    "ai_adjustment": 8,
    "ai_reasoning": "Strong buying signals: explicit budget approval, specific timeline (Q3), named current solution (Salesforce), clear pain point (customizability). Decision-maker title (VP). High-intent lead."
  },
  "assigned_to": {
    "name": "Carlos Reyes",
    "email": "carlos@example.com"
  },
  "emails_sent": [
    {
      "type": "auto_response",
      "sent_at": "2026-04-13T14:32:05Z",
      "status": "sent"
    },
    {
      "type": "team_notification",
      "sent_at": "2026-04-13T14:32:06Z",
      "status": "sent"
    }
  ],
  "created_at": "2026-04-13T14:32:03Z"
}
```

#### `GET /api/v1/leads`

List leads for a business with filtering and pagination.

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| status | string | all | Filter by status |
| qualification | string | all | Filter: hot, warm, cold, disqualified |
| page | integer | 1 | Page number |
| per_page | integer | 25 | Results per page (max 100) |
| sort | string | created_at:desc | Sort field and direction |

#### `GET /api/v1/health`

Health check endpoint. No authentication required.

```json
{
  "status": "healthy",
  "version": "1.0.0",
  "database": "connected",
  "ai_provider": "connected"
}
```

---

## 7. Email System

### 7.1 Provider Abstraction

The email system uses a strategy pattern. All providers implement a common `EmailProvider` interface:

```python
class EmailProvider(Protocol):
    async def send(
        self,
        to: str,
        subject: str,
        html_body: str,
        from_email: str,
        from_name: str,
        reply_to: str | None = None,
    ) -> EmailResult: ...
```

Implementations:

- `ResendProvider` — Default. Uses the Resend API. Requires an API key in `businesses.email_config`.
- `SendGridProvider` — Alternative transactional provider.
- `SMTPProvider` — For clients who want to send from their own mail server. Requires SMTP host, port, username, password in config.

The active provider is set per business via `businesses.email_provider` and configured via `businesses.email_config`.

### 7.2 Auto-Response Email Flow

When a lead is qualified:

1. Select the appropriate prompt template based on `qualification_result` (hot, warm, or cold each have distinct templates).
2. Render the Jinja2 template with lead data, score data, and business context.
3. Send the rendered prompt to OpenAI to generate the email body.
4. Wrap the AI-generated content in a base HTML email template (responsive, mobile-friendly).
5. Send via the configured email provider.
6. Log the result in `email_log`.

### 7.3 Team Notification Flow

When a lead is routed to a team member:

1. Render the `team_notification` prompt template with lead data and score breakdown.
2. Send to the assigned team member's email.
3. The notification includes: lead contact info, score breakdown with AI reasoning, qualification result, and a recommended action based on the lead's score tier.

### 7.4 Default Email Templates

The system ships with four default prompt templates per business. These are seeded on business creation and are fully editable.

**Auto-Response (Hot Lead):**

```
System: You are a professional sales assistant for {{ business.name }}.
Write a warm, enthusiastic email response to a high-value inbound lead.
The tone should be professional but personable. Include a specific
call-to-action to schedule a call or meeting. Reference specific details
from their inquiry to show you've read and understood their needs.
Keep the email under 200 words. Do not use overly salesy language.

User: Lead details:
Name: {{ lead.first_name }} {{ lead.last_name }}
Company: {{ lead.company }}
Title: {{ lead.job_title }}
Their message: {{ lead.message }}
```

**Auto-Response (Warm Lead):**

```
System: You are a professional sales assistant for {{ business.name }}.
Write a helpful email response to an inbound lead who has shown moderate
interest. The tone should be informative and supportive. Offer a helpful
resource or next step without being pushy. Ask one thoughtful question
to learn more about their needs. Keep the email under 150 words.

User: Lead details:
Name: {{ lead.first_name }} {{ lead.last_name }}
Company: {{ lead.company }}
Title: {{ lead.job_title }}
Their message: {{ lead.message }}
```

**Auto-Response (Cold Lead):**

```
System: You are a professional sales assistant for {{ business.name }}.
Write a brief, friendly acknowledgment email. Thank them for reaching
out, provide one piece of useful information or a link to a relevant
resource, and let them know someone will follow up if they have
questions. Keep the email under 100 words. Low-pressure tone.

User: Lead details:
Name: {{ lead.first_name }} {{ lead.last_name }}
Their message: {{ lead.message }}
```

**Team Notification:**

```
System: You are an internal lead routing assistant. Summarize this lead
for the sales team member in a clear, scannable format. Include the
recommended next action based on the lead's qualification tier.

User: New {{ score.qualification_result | upper }} lead assigned to you.

Lead: {{ lead.first_name }} {{ lead.last_name }}
Company: {{ lead.company }}
Title: {{ lead.job_title }}
Email: {{ lead.email }}
Phone: {{ lead.phone }}

Score: {{ score.composite_score }}/100 ({{ score.qualification_result }})
  - Budget: {{ score.budget_score }}
  - Authority: {{ score.authority_score }}
  - Need: {{ score.need_score }}
  - Timeline: {{ score.timeline_score }}

AI Analysis: {{ score.ai_reasoning }}

Their message: {{ lead.message }}

Provide a 2-sentence recommended action for this team member.
```

---

## 8. Routing Engine

### 8.1 Routing Strategies

The system supports two routing strategies, configurable per business:

**Round Robin (default):** Leads are distributed evenly among active team members. The system tracks the last-assigned member and rotates through the list. If a team member has `score_threshold_min` and `score_threshold_max` set, they are only eligible for leads within that range.

**Threshold-Based:** Team members are assigned based on lead score ranges. A typical configuration for a three-person team:

- Hot leads (75–100): Senior closer
- Warm leads (45–74): SDR (Sales Development Rep)
- Cold leads (20–44): Junior SDR or automated nurture sequence
- Disqualified (0–19): No assignment; logged only

### 8.2 Routing Algorithm

```
1. Get all active team members for the business.
2. Filter by score threshold eligibility.
3. If routing_strategy == "round_robin":
       Select the next eligible member in rotation.
   If routing_strategy == "threshold":
       Select the member whose threshold range contains the lead score.
       If multiple match, use round-robin among them.
4. Assign lead.assigned_to = selected member.
5. Update lead.status = "qualified" or "disqualified".
6. Dispatch team notification.
```

---

## 9. Streamlit Admin Dashboard

### 9.1 Design System

The admin dashboard follows the IBM Carbon Design System "Light" theme with the following characteristics:

- **Background:** White (#FFFFFF) with light gray panels (#F4F4F4)
- **Typography:** IBM Plex Sans, clean hierarchy using Carbon type scale
- **Components:** Minimal, functional, with Carbon-style inputs, buttons, and data tables
- **Accent color:** IBM Blue (#0F62FE) for primary actions
- **Status colors:** Green (#24A148) for hot/success, Yellow (#F1C21B) for warm/warning, Blue (#0043CE) for cold/info, Red (#DA1E28) for disqualified/error

### 9.2 Dashboard Pages

**Lead Dashboard (Home)**

- Real-time lead feed showing recent leads with score, qualification, status, and assigned team member.
- Summary cards: total leads today, average score, qualification distribution (hot/warm/cold/disqualified), average response time.
- Filterable and sortable data table.
- Click-through to individual lead detail view with full score breakdown and email history.

**Scoring Configuration**

- BANT weight sliders (must sum to 1.0, with auto-normalization).
- Qualification threshold sliders for hot/warm/cold cutoffs.
- Signal configuration: enable/disable individual scoring signals, adjust point values.
- Live preview: paste a sample lead payload and see the scoring breakdown in real time.

**Prompt Templates**

- Template editor with Jinja2 syntax highlighting.
- Available variables reference panel.
- Test mode: render a template with sample data and preview the AI-generated email.
- Version history with rollback capability.

**Team Members**

- Add/edit/deactivate team members.
- Configure notification channels per member.
- Set score threshold ranges for threshold-based routing.
- View assignment history and lead counts per member.

**Email Configuration**

- Select email provider (Resend, SendGrid, SMTP).
- Provider-specific configuration fields.
- Test email functionality: send a test message to verify configuration.
- From name and from email settings.

**Business Settings**

- Business name, timezone, API key management (view, rotate).
- Field mapping editor: visual mapper for client form fields to canonical fields.
- CRM webhook configuration and test.
- Export lead data (CSV).

**Test Form**

- Built-in HTML form that submits to the business's webhook endpoint.
- All canonical fields included with realistic placeholder data.
- Useful for end-to-end testing without needing an external form tool.

---

## 10. Project Structure

```
speed-to-lead/
├── pyproject.toml                    # uv project config
├── uv.lock                          # Lockfile
├── alembic.ini                      # Alembic migration config
├── .env.example                     # Environment variable template
├── README.md
│
├── alembic/
│   ├── env.py
│   └── versions/                    # Migration scripts
│
├── app/
│   ├── __init__.py
│   ├── main.py                      # FastAPI application factory
│   ├── config.py                    # Settings via pydantic-settings
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py                  # SQLAlchemy declarative base
│   │   ├── business.py              # Business model
│   │   ├── lead.py                  # Lead + LeadScore models
│   │   ├── team_member.py           # TeamMember model
│   │   ├── prompt_template.py       # PromptTemplate model
│   │   ├── email_log.py             # EmailLog model
│   │   └── audit_log.py             # AuditLog model
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── lead.py                  # Pydantic request/response schemas
│   │   ├── business.py
│   │   ├── score.py
│   │   └── email.py
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py                  # Dependency injection (DB session, auth)
│   │   ├── router.py                # Root API router
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── leads.py             # Lead webhook + CRUD endpoints
│   │       ├── health.py            # Health check
│   │       └── businesses.py        # Business config endpoints
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── intake.py                # Field normalization + lead creation
│   │   ├── scoring.py               # Rule-based BANT scoring engine
│   │   ├── ai_scoring.py            # OpenAI-powered scoring analysis
│   │   ├── qualification.py         # Qualification decision logic
│   │   ├── routing.py               # Team member routing engine
│   │   ├── email_service.py         # Email orchestration
│   │   └── template_renderer.py     # Jinja2 prompt template rendering
│   │
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base.py                  # EmailProvider protocol
│   │   ├── resend_provider.py       # Resend implementation
│   │   ├── sendgrid_provider.py     # SendGrid implementation
│   │   └── smtp_provider.py         # SMTP implementation
│   │
│   ├── pipeline/
│   │   ├── __init__.py
│   │   └── processor.py             # Lead processing orchestrator
│   │
│   └── db/
│       ├── __init__.py
│       ├── session.py               # Async session factory
│       └── seed.py                  # Default data seeding (templates, config)
│
├── dashboard/
│   ├── app.py                       # Streamlit entry point
│   ├── pages/
│   │   ├── 01_leads.py              # Lead dashboard
│   │   ├── 02_scoring.py            # Scoring configuration
│   │   ├── 03_templates.py          # Prompt template editor
│   │   ├── 04_team.py               # Team member management
│   │   ├── 05_email.py              # Email provider config
│   │   ├── 06_settings.py           # Business settings
│   │   └── 07_test_form.py          # Built-in test form
│   ├── components/
│   │   ├── __init__.py
│   │   ├── carbon_theme.py          # IBM Carbon Light CSS injection
│   │   ├── score_display.py         # Score breakdown visualization
│   │   └── lead_table.py            # Sortable/filterable lead table
│   └── utils/
│       ├── __init__.py
│       └── api_client.py            # HTTP client for FastAPI backend
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py                  # Fixtures (test DB, sample leads)
│   ├── test_intake.py               # Field mapping + normalization tests
│   ├── test_scoring.py              # BANT scoring engine tests
│   ├── test_qualification.py        # Threshold logic tests
│   ├── test_routing.py              # Routing algorithm tests
│   ├── test_webhook.py              # API endpoint integration tests
│   └── test_templates.py            # Template rendering tests
│
└── scripts/
    ├── seed_demo.py                 # Seed a demo business with sample data
    └── generate_api_key.py          # Utility to generate API keys
```

---

## 11. Configuration & Environment

### 11.1 Environment Variables

```bash
# .env.example

# Application
APP_ENV=development                   # development | staging | production
APP_HOST=0.0.0.0
APP_PORT=8000
APP_LOG_LEVEL=INFO

# Database
DATABASE_URL=sqlite+aiosqlite:///./speed_to_lead.db    # Dev default
# DATABASE_URL=postgresql+asyncpg://user:pass@host/dbname  # Production

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4.1-mini
OPENAI_MAX_TOKENS=500
OPENAI_TEMPERATURE=0.3

# Email — Default Provider (Resend)
RESEND_API_KEY=re_...
DEFAULT_FROM_EMAIL=leads@yourdomain.com
DEFAULT_FROM_NAME=Your Company

# Streamlit Dashboard
DASHBOARD_API_URL=http://localhost:8000
DASHBOARD_SECRET_KEY=...              # Session encryption key

# Optional
SENTRY_DSN=                           # Error tracking
REDIS_URL=                            # Required if using Celery task queue
```

### 11.2 pyproject.toml Dependencies

```toml
[project]
name = "speed-to-lead"
version = "1.0.0"
description = "AI-powered lead qualification and speed-to-response automation"
requires-python = ">=3.12"

dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.30.0",
    "sqlalchemy[asyncio]>=2.0.0",
    "aiosqlite>=0.20.0",
    "asyncpg>=0.30.0",
    "alembic>=1.14.0",
    "pydantic>=2.10.0",
    "pydantic-settings>=2.6.0",
    "openai>=1.60.0",
    "jinja2>=3.1.0",
    "resend>=2.0.0",
    "httpx>=0.28.0",
    "python-dotenv>=1.0.0",
    "structlog>=24.0.0",
]

[project.optional-dependencies]
dashboard = [
    "streamlit>=1.40.0",
    "plotly>=5.24.0",
    "pandas>=2.2.0",
]
email-providers = [
    "sendgrid>=6.11.0",
    "aiosmtplib>=3.0.0",
]
dev = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.24.0",
    "httpx>=0.28.0",
    "ruff>=0.8.0",
    "mypy>=1.13.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.backends"
```

---

## 12. Development Phases

### Phase 1: Core Pipeline (Week 1)

**Objective:** End-to-end data flow from webhook to scored lead in the database.

**Deliverables:**

- FastAPI application scaffold with uv project setup.
- SQLAlchemy models and Alembic migrations for all tables.
- Webhook endpoint (`POST /api/v1/leads/webhook`) with API key authentication.
- Field normalization service with configurable field mapping.
- Rule-based BANT scoring engine with default configuration.
- Qualification decision logic with configurable thresholds.
- SQLite database with seed script for a demo business.
- Health check endpoint.
- Unit tests for intake, scoring, and qualification.

**Validation:** Submit a test JSON payload via curl or Postman; verify the lead is persisted with a correct BANT score breakdown.

### Phase 2: AI Integration (Week 2)

**Objective:** Add OpenAI-powered scoring analysis and email response generation.

**Deliverables:**

- OpenAI integration service with structured JSON response parsing.
- AI scoring adjustment pipeline (Stage 2 of scoring).
- Jinja2 template rendering engine.
- Default prompt templates (4 templates: 3 auto-response tiers + team notification).
- Prompt template CRUD via API.
- Lead processing orchestrator (full pipeline: intake → score → qualify → generate response).

**Validation:** Submit a lead with a detailed message; verify AI adjustment is applied and a generated email response is stored.

### Phase 3: Email & Notifications (Week 3)

**Objective:** Send real emails — auto-responses to leads and notifications to team members.

**Deliverables:**

- Email provider abstraction layer with `ResendProvider` implementation.
- Auto-response email pipeline (qualification-tier-based template selection → AI generation → send).
- Team notification email pipeline.
- Email logging in `email_log` table.
- Team member CRUD endpoints.
- Routing engine (round-robin and threshold-based).
- Audit log for all events.

**Validation:** Submit a lead; verify the lead receives an auto-response email and the assigned team member receives a notification, both within 10 seconds.

### Phase 4: Streamlit Admin Dashboard (Week 4)

**Objective:** Operational dashboard for configuration, monitoring, and testing.

**Deliverables:**

- Streamlit app with IBM Carbon Light theme.
- Lead dashboard with real-time feed, filters, and detail views.
- Scoring configuration page with BANT weight sliders and threshold controls.
- Prompt template editor with variable reference and test rendering.
- Team member management page.
- Email provider configuration page with test send.
- Business settings page with API key management and field mapping editor.
- Built-in test form page.

**Validation:** Onboard a new business entirely through the Streamlit dashboard in under 30 minutes; submit a test lead via the built-in form and observe the full pipeline.

### Phase 5: Multi-Tenant & Provider Abstraction (Week 5)

**Objective:** Production hardening and provider flexibility.

**Deliverables:**

- SendGrid and SMTP email provider implementations.
- Multi-business isolation testing.
- API key rotation functionality.
- CRM webhook integration (outbound POST on lead qualification).
- CSV export for lead data.
- Rate limiting on webhook endpoints.
- Error handling and retry logic for email sends.
- Comprehensive integration test suite.

**Validation:** Configure two businesses with different email providers, scoring configs, and routing strategies; submit leads to both; verify complete isolation and correct behavior.

---

## 13. Testing Strategy

### Unit Tests

- **Scoring engine:** Verify each BANT dimension scores correctly for known inputs. Test edge cases: missing fields, empty message, all fields provided.
- **Field normalization:** Verify correct mapping for common form tools (WordPress, Typeform, JotForm field naming patterns).
- **Qualification logic:** Verify threshold boundaries — a score of exactly 75 should qualify as "hot" (or whichever boundary is configured).
- **Routing:** Verify round-robin fairness and threshold-based assignment.
- **Template rendering:** Verify Jinja2 templates render correctly with complete and partial lead data.

### Integration Tests

- **Webhook → Database:** Submit payload, verify lead and score records.
- **Webhook → Email:** Submit payload, verify email_log records and mock provider calls.
- **API key auth:** Verify 401 for missing/invalid keys.
- **Field mapping:** Submit payloads using Typeform, JotForm, and WordPress field naming conventions; verify correct normalization.

### Manual Testing

- **End-to-end via Streamlit test form:** Submit leads at various completeness levels and verify scoring, qualification, email, and routing.
- **Email rendering:** Verify auto-response emails render correctly on Gmail, Outlook, and Apple Mail.

---

## 14. Deployment

### Development

```bash
# Clone and setup
git clone <repo>
cd speed-to-lead
uv sync --all-extras

# Environment
cp .env.example .env
# Edit .env with API keys

# Database
uv run alembic upgrade head
uv run python scripts/seed_demo.py

# Run API server
uv run uvicorn app.main:app --reload --port 8000

# Run Streamlit dashboard (separate terminal)
uv run streamlit run dashboard/app.py --server.port 8501
```

### Production (Railway)

- **API Service:** FastAPI with uvicorn, exposed on port 8000. Health check on `/api/v1/health`.
- **Dashboard Service:** Streamlit, exposed on port 8501. Protected behind Railway's auth or a simple password.
- **Database:** Railway PostgreSQL addon, connection string via `DATABASE_URL` environment variable.
- **Domain:** Custom domain with SSL via Railway.

---

## 15. Security Considerations

- **API key hashing:** Store API keys hashed (SHA-256) in the database. Only the prefix is displayed in the dashboard for identification.
- **Email config encryption:** `businesses.email_config` containing SMTP passwords and API keys should be encrypted at rest using Fernet symmetric encryption. Encryption key stored as environment variable.
- **Rate limiting:** Webhook endpoint rate-limited to 100 requests per minute per API key (configurable). Prevents abuse.
- **Input sanitization:** All inbound webhook payloads are validated and sanitized. HTML is stripped from all fields before storage and template rendering to prevent XSS.
- **CORS:** FastAPI CORS middleware configured to allow only known origins (the Streamlit dashboard and configured form domains).
- **PII handling:** Lead data containing PII (names, emails, phone numbers) should not be logged in application logs. Use structured logging with PII redaction.

---

## 16. Future Enhancements

These items are out of scope for v1.0 but are anticipated for future development:

- **Webhook retry with exponential backoff** for failed email sends and CRM pushes.
- **Celery + Redis task queue** for processing leads asynchronously at scale.
- **Multi-step follow-up sequences** — automated drip campaigns based on lead tier and engagement.
- **Lead deduplication** — detect and merge duplicate submissions from the same email.
- **A/B testing for prompt templates** — split traffic between template versions and track conversion rates.
- **Analytics dashboard** — conversion funnel visualization, scoring accuracy metrics, response time trends.
- **Direct CRM integrations** — native HubSpot, Salesforce, and Pipedrive connectors (beyond webhook).
- **SMS notifications** — Twilio integration for team alerts and lead follow-up.
- **Calendar booking link** — embed Calendly or Cal.com link in hot lead auto-responses.
- **Sales enablement document** — white-label PDF explaining Speed to Lead ROI for prospecting.

---

## Appendix A: Sample Scoring Walkthrough

**Inbound Lead:**

```json
{
  "firstName": "Maria",
  "lastName": "Garcia",
  "email": "maria@acmecorp.com",
  "phone": "+1-555-0123",
  "company_name": "Acme Corp",
  "title": "VP of Operations",
  "inquiry": "We're looking to implement a new CRM before Q3. Currently using Salesforce but need something more customizable. Budget approved for this quarter."
}
```

**Stage 1 — Rule-Based Scoring:**

| Dimension | Signals Triggered | Raw Score |
|-----------|-------------------|-----------|
| Budget | company_provided (+15), job_title_senior (+10), message_mentions_budget (+25) | 50 |
| Authority | tier_2: "VP" (+70) | 70 |
| Need | message_provided (+20), message_length_medium (+10), message_mentions_current_solution (+15) | 45 |
| Timeline | message_mentions_this_quarter (+25), phone_provided (+10) | 35 |
| Completeness | first_name (1) + last_name (1) + phone (2) + company (2) + job_title (2) + message (2) | 10 |

**Stage 2 — AI Analysis:**

AI detects additional signals: explicit budget approval ("budget approved"), specific timeline ("before Q3"), named pain point ("need something more customizable"), named current solution ("Salesforce"). AI adjustment: +12.

**Composite Calculation:**

```
raw_bant = (50 × 0.20) + (70 × 0.25) + (45 × 0.30) + (35 × 0.25)
         = 10 + 17.5 + 13.5 + 8.75
         = 49.75

composite = (49.75 × 0.75) + (10 × 0.10 × 100) + (12 × 0.15 × 100)
          = 37.31 + 100 + 180
```

*Note: The weighting formula above demonstrates the concept. The actual implementation will normalize the completeness and AI adjustment contributions appropriately to keep the composite in the 0–100 range. The implementation will use:*

```
composite = raw_bant + completeness_bonus + ai_adjustment
          = 49.75 + 10 + 12
          = 71.75 → 72
```

**Qualification:** 72 ≥ 45 (warm threshold) but < 75 (hot threshold) → **warm**

**Routing:** Assigned to SDR team member via round-robin.

**Action:** Warm auto-response email generated and sent. Team notification dispatched.

---

## Appendix B: Supported Form Tool Compatibility

The webhook + field mapping architecture is designed to work with any form tool that supports webhook or HTTP POST actions. Verified compatible tools and their typical field naming patterns:

| Form Tool | Webhook Support | Typical Field Patterns |
|-----------|----------------|----------------------|
| WordPress (Contact Form 7) | Via plugin (CF7 to Webhook) | your-name, your-email, your-message |
| WordPress (Gravity Forms) | Native webhook | input_1, input_2 (configurable) |
| WordPress (WPForms) | Via Zapier or custom | wpforms[fields][1] (requires preprocessing) |
| Typeform | Native webhook | Answers array (requires custom mapping) |
| JotForm | Native webhook | q1_firstName, q2_email |
| Google Forms | Via Apps Script | Configurable via script |
| Tally | Native webhook | Configurable field names |
| Custom HTML/React | Direct POST | Developer-defined |

For tools with non-standard payload formats (Typeform's nested answer arrays, WPForms' bracket notation), the field mapping config supports JSONPath expressions for deep extraction.
