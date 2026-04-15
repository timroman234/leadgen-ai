import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDMixin

if TYPE_CHECKING:
    from app.models.business import Business


class TeamMember(Base, UUIDMixin):
    __tablename__ = "team_members"

    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("businesses.id"), nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(100), nullable=False, default="sdr")
    score_threshold_min: Mapped[int] = mapped_column(Integer, default=0)
    score_threshold_max: Mapped[int] = mapped_column(Integer, default=100)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notification_channels: Mapped[dict] = mapped_column(
        JSON, default=lambda: ["email"],
    )
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), nullable=False,
    )

    # Relationships
    business: Mapped["Business"] = relationship(back_populates="team_members")
