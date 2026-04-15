import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.business import Business
    from app.models.team_member import TeamMember


class Lead(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "leads"
    __table_args__ = (
        Index("ix_leads_business_status_created", "business_id", "status", "created_at"),
        Index("ix_leads_business_email", "business_id", "email"),
    )

    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("businesses.id"), nullable=False,
    )
    source: Mapped[str] = mapped_column(String(50), nullable=False, default="form")
    raw_payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    company: Mapped[str | None] = mapped_column(String(255), nullable=True)
    job_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    custom_fields: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="new")
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("team_members.id"), nullable=True,
    )

    # Relationships
    business: Mapped["Business"] = relationship(back_populates="leads")
    score: Mapped["LeadScore | None"] = relationship(
        back_populates="lead", uselist=False, cascade="all, delete-orphan",
    )
    assigned_member: Mapped["TeamMember | None"] = relationship(
        foreign_keys=[assigned_to],
    )


class LeadScore(Base, UUIDMixin):
    __tablename__ = "lead_scores"
    __table_args__ = (
        Index("ix_lead_scores_qualification", "qualification_result"),
    )

    lead_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("leads.id"), unique=True, nullable=False,
    )
    composite_score: Mapped[int] = mapped_column(Integer, nullable=False)
    budget_score: Mapped[int] = mapped_column(Integer, default=0)
    authority_score: Mapped[int] = mapped_column(Integer, default=0)
    need_score: Mapped[int] = mapped_column(Integer, default=0)
    timeline_score: Mapped[int] = mapped_column(Integer, default=0)
    completeness_bonus: Mapped[int] = mapped_column(Integer, default=0)
    ai_adjustment: Mapped[int] = mapped_column(Integer, default=0)
    ai_reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    qualification_result: Mapped[str] = mapped_column(String(20), nullable=False)
    scored_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), nullable=False,
    )

    # Relationships
    lead: Mapped["Lead"] = relationship(back_populates="score")
