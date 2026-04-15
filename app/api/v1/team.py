"""Team member CRUD endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_business, get_db
from app.models.business import Business
from app.models.team_member import TeamMember
from app.schemas.team import TeamMemberCreate, TeamMemberResponse, TeamMemberUpdate

router = APIRouter()


@router.get("/api/v1/team", response_model=list[TeamMemberResponse])
async def list_team_members(
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> list[TeamMemberResponse]:
    result = await db.execute(
        select(TeamMember)
        .where(TeamMember.business_id == business.id)
        .order_by(TeamMember.created_at),
    )
    members = result.scalars().all()
    return [TeamMemberResponse.model_validate(m) for m in members]


@router.get("/api/v1/team/{member_id}", response_model=TeamMemberResponse)
async def get_team_member(
    member_id: UUID,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> TeamMemberResponse:
    result = await db.execute(
        select(TeamMember).where(
            TeamMember.id == member_id,
            TeamMember.business_id == business.id,
        ),
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team member not found.",
        )
    return TeamMemberResponse.model_validate(member)


@router.post(
    "/api/v1/team",
    response_model=TeamMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_team_member(
    body: TeamMemberCreate,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> TeamMemberResponse:
    member = TeamMember(
        business_id=business.id,
        name=body.name,
        email=body.email,
        role=body.role,
        score_threshold_min=body.score_threshold_min,
        score_threshold_max=body.score_threshold_max,
        notification_channels=body.notification_channels,
    )
    db.add(member)
    await db.flush()
    return TeamMemberResponse.model_validate(member)


@router.put("/api/v1/team/{member_id}", response_model=TeamMemberResponse)
async def update_team_member(
    member_id: UUID,
    body: TeamMemberUpdate,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> TeamMemberResponse:
    result = await db.execute(
        select(TeamMember).where(
            TeamMember.id == member_id,
            TeamMember.business_id == business.id,
        ),
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team member not found.",
        )

    if body.name is not None:
        member.name = body.name
    if body.email is not None:
        member.email = body.email
    if body.role is not None:
        member.role = body.role
    if body.score_threshold_min is not None:
        member.score_threshold_min = body.score_threshold_min
    if body.score_threshold_max is not None:
        member.score_threshold_max = body.score_threshold_max
    if body.is_active is not None:
        member.is_active = body.is_active
    if body.notification_channels is not None:
        member.notification_channels = body.notification_channels

    await db.flush()
    return TeamMemberResponse.model_validate(member)


@router.delete(
    "/api/v1/team/{member_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def deactivate_team_member(
    member_id: UUID,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> None:
    """Soft-delete: sets is_active=False."""
    result = await db.execute(
        select(TeamMember).where(
            TeamMember.id == member_id,
            TeamMember.business_id == business.id,
        ),
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team member not found.",
        )

    member.is_active = False
    await db.flush()
