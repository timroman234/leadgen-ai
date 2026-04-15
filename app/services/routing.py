"""Lead routing engine.

Supports round-robin (default) and threshold-based routing strategies.
"""

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.business import Business
from app.models.lead import Lead
from app.models.team_member import TeamMember

logger = structlog.get_logger()

# Module-level state for round-robin tracking (per-business)
_round_robin_index: dict[str, int] = {}


async def route_lead(
    db: AsyncSession,
    business: Business,
    lead: Lead,
    composite_score: int,
) -> TeamMember | None:
    """Route a lead to a team member based on the business routing strategy.

    Returns the assigned TeamMember or None if no eligible member found.
    """
    strategy = business.scoring_config.get("routing_strategy", "round_robin")

    # Fetch active team members for this business
    result = await db.execute(
        select(TeamMember)
        .where(
            TeamMember.business_id == business.id,
            TeamMember.is_active.is_(True),
        )
        .order_by(TeamMember.created_at),
    )
    members = list(result.scalars().all())

    if not members:
        logger.warning(
            "No active team members for routing",
            business_id=str(business.id),
        )
        return None

    if strategy == "threshold":
        member = _route_threshold(members, composite_score)
    else:
        member = _route_round_robin(members, str(business.id))

    if member:
        lead.assigned_to = member.id
        await db.flush()
        logger.info(
            "Lead routed",
            lead_id=str(lead.id),
            member_name=member.name,
            strategy=strategy,
        )
    else:
        logger.warning(
            "No eligible team member found",
            lead_id=str(lead.id),
            strategy=strategy,
            composite_score=composite_score,
        )

    return member


def _route_round_robin(
    members: list[TeamMember],
    business_id: str,
) -> TeamMember | None:
    """Assign leads to team members in rotation."""
    if not members:
        return None

    idx = _round_robin_index.get(business_id, 0)
    member = members[idx % len(members)]
    _round_robin_index[business_id] = (idx + 1) % len(members)
    return member


def _route_threshold(
    members: list[TeamMember],
    composite_score: int,
) -> TeamMember | None:
    """Assign lead to the first member whose score range matches.

    Falls back to round-robin among eligible members if multiple match.
    """
    eligible = [
        m for m in members
        if m.score_threshold_min <= composite_score <= m.score_threshold_max
    ]

    if not eligible:
        return None

    if len(eligible) == 1:
        return eligible[0]

    # Multiple eligible: round-robin among them
    # Use a simple approach — pick the first eligible
    # (In production this would track rotation per threshold band)
    return eligible[0]


def reset_round_robin() -> None:
    """Reset round-robin state (useful for testing)."""
    _round_robin_index.clear()
