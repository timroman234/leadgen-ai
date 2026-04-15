import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Boolean, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.audit_log import AuditLog
    from app.models.email_log import EmailLog
    from app.models.lead import Lead
    from app.models.prompt_template import PromptTemplate
    from app.models.team_member import TeamMember

DEFAULT_FIELD_MAPPING = {
    "email": ["email", "email_address", "e-mail", "Email"],
    "first_name": ["firstName", "first_name", "fname", "FirstName", "first"],
    "last_name": [
        "lastName", "last_name", "lname", "LastName", "last", "surname",
    ],
    "phone": ["phone", "phone_number", "tel", "telephone", "Phone"],
    "company": [
        "company", "company_name", "organization", "org", "Company", "business",
    ],
    "job_title": [
        "title", "job_title", "jobTitle", "role", "position", "Title",
    ],
    "message": [
        "message", "inquiry", "comments", "notes", "description", "body",
        "Message", "question",
    ],
}

DEFAULT_SCORING_CONFIG = {
    "version": 1,
    "bant_weights": {
        "budget": 0.20,
        "authority": 0.25,
        "need": 0.30,
        "timeline": 0.25,
    },
    "completeness_weight": 0.10,
    "ai_adjustment_weight": 0.15,
    "qualification_thresholds": {
        "hot": 75,
        "warm": 45,
        "cold": 20,
    },
    "routing_strategy": "round_robin",
    "rules": {
        "budget": {
            "description": "Inferred budget signals from company size, industry, and explicit mentions",
            "signals": {
                "company_provided": 15,
                "job_title_senior": 10,
                "message_mentions_budget": 25,
                "message_mentions_pricing": 15,
                "industry_high_value": 20,
            },
            "max_score": 100,
        },
        "authority": {
            "description": "Decision-making authority inferred from title and language",
            "title_tiers": {
                "tier_1": {
                    "score": 90,
                    "keywords": [
                        "ceo", "cto", "cfo", "coo", "founder", "owner",
                        "president", "partner",
                    ],
                },
                "tier_2": {
                    "score": 70,
                    "keywords": [
                        "vp", "vice president", "director", "head of", "chief",
                    ],
                },
                "tier_3": {
                    "score": 50,
                    "keywords": [
                        "manager", "lead", "senior", "supervisor",
                    ],
                },
                "tier_4": {
                    "score": 30,
                    "keywords": [
                        "coordinator", "specialist", "analyst", "associate",
                    ],
                },
                "no_title": {"score": 15},
            },
            "max_score": 100,
        },
        "need": {
            "description": "Urgency and specificity of the inquiry",
            "signals": {
                "message_provided": 20,
                "message_length_medium": 10,
                "message_length_long": 20,
                "message_specific_problem": 25,
                "message_mentions_current_solution": 15,
                "phone_provided": 10,
            },
            "max_score": 100,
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
                "message_requests_pricing": 15,
            },
            "max_score": 100,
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
                "message": 2,
            },
            "max_score": 10,
        },
    },
}


class Business(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "businesses"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    api_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    api_key_prefix: Mapped[str | None] = mapped_column(String(12), nullable=True)
    api_key_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    email_provider: Mapped[str] = mapped_column(
        String(50), nullable=False, default="resend",
    )
    email_config: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    scoring_config: Mapped[dict] = mapped_column(
        JSON, nullable=False, default=lambda: DEFAULT_SCORING_CONFIG.copy(),
    )
    field_mapping: Mapped[dict] = mapped_column(
        JSON, nullable=False, default=lambda: DEFAULT_FIELD_MAPPING.copy(),
    )
    crm_webhook_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    timezone: Mapped[str] = mapped_column(String(50), nullable=False, default="UTC")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Relationships
    team_members: Mapped[list["TeamMember"]] = relationship(
        back_populates="business", cascade="all, delete-orphan",
    )
    leads: Mapped[list["Lead"]] = relationship(
        back_populates="business", cascade="all, delete-orphan",
    )
    prompt_templates: Mapped[list["PromptTemplate"]] = relationship(
        back_populates="business", cascade="all, delete-orphan",
    )
    email_logs: Mapped[list["EmailLog"]] = relationship(
        back_populates="business", cascade="all, delete-orphan",
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        back_populates="business", cascade="all, delete-orphan",
    )
