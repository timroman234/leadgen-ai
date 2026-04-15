import csv
import io
from uuid import UUID

import structlog
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_business, get_db
from app.db.session import async_session_maker
from app.models.business import Business
from app.models.lead import Lead, LeadScore
from app.pipeline.processor import process_lead
from app.schemas.lead import (
    AssignedToResponse,
    LeadDetailResponse,
    LeadListResponse,
    LeadSummary,
    WebhookResponse,
)
from app.schemas.score import ScoreResponse
from app.services.intake import create_lead

logger = structlog.get_logger()

router = APIRouter()


async def _run_pipeline(lead_id: UUID, business_id: UUID) -> None:
    """Background task: open a fresh DB session, re-load entities, run pipeline."""
    async with async_session_maker() as db:
        try:
            result = await db.execute(
                select(Lead).where(Lead.id == lead_id),
            )
            lead = result.scalar_one_or_none()

            biz_result = await db.execute(
                select(Business).where(Business.id == business_id),
            )
            business = biz_result.scalar_one_or_none()

            if not lead or not business:
                logger.error(
                    "Pipeline skipped: lead or business not found",
                    lead_id=str(lead_id),
                    business_id=str(business_id),
                )
                return

            await process_lead(db=db, business=business, lead=lead)
            await db.commit()
            logger.info("Pipeline completed", lead_id=str(lead_id))
        except Exception:
            await db.rollback()
            logger.exception("Pipeline failed", lead_id=str(lead_id))


@router.post(
    "/api/v1/leads/webhook",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=WebhookResponse,
)
async def receive_webhook(
    payload: dict,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> WebhookResponse:
    try:
        lead = await create_lead(db=db, business=business, raw_payload=payload)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )

    # Run pipeline inline to avoid SQLite locking issues with concurrent
    # sessions (BackgroundTasks opens a second connection while the request
    # session is still open).  For production with PostgreSQL, this could
    # be moved back to a background task or Celery worker.
    try:
        await process_lead(db=db, business=business, lead=lead)
        logger.info("Pipeline completed", lead_id=str(lead.id))
    except Exception:
        logger.exception("Pipeline failed", lead_id=str(lead.id))

    return WebhookResponse(
        status="accepted",
        lead_id=lead.id,
        message="Lead received and processing started.",
    )


@router.get("/api/v1/leads/export")
async def export_leads_csv(
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
    status_filter: str | None = Query(None, alias="status"),
    qualification: str | None = None,
) -> StreamingResponse:
    """Export leads as a CSV file."""
    query = (
        select(Lead)
        .where(Lead.business_id == business.id)
        .options(selectinload(Lead.score))
        .order_by(Lead.created_at.desc())
    )

    if status_filter:
        query = query.where(Lead.status == status_filter)

    if qualification:
        query = query.join(Lead.score).where(
            LeadScore.qualification_result == qualification,
        )

    result = await db.execute(query)
    leads = result.scalars().all()

    def generate_csv():
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "id", "email", "first_name", "last_name", "phone",
            "company", "job_title", "message", "status", "source",
            "composite_score", "qualification", "budget_score",
            "authority_score", "need_score", "timeline_score",
            "ai_adjustment", "created_at",
        ])
        yield output.getvalue()
        output.seek(0)
        output.truncate(0)

        for lead in leads:
            score = lead.score
            writer.writerow([
                str(lead.id),
                lead.email,
                lead.first_name or "",
                lead.last_name or "",
                lead.phone or "",
                lead.company or "",
                lead.job_title or "",
                lead.message or "",
                lead.status,
                lead.source or "",
                score.composite_score if score else "",
                score.qualification_result if score else "",
                score.budget_score if score else "",
                score.authority_score if score else "",
                score.need_score if score else "",
                score.timeline_score if score else "",
                score.ai_adjustment if score else "",
                lead.created_at.isoformat() if lead.created_at else "",
            ])
            yield output.getvalue()
            output.seek(0)
            output.truncate(0)

    return StreamingResponse(
        generate_csv(),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=leads_{business.slug}.csv",
        },
    )


@router.get("/api/v1/leads/{lead_id}", response_model=LeadDetailResponse)
async def get_lead(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> LeadDetailResponse:
    result = await db.execute(
        select(Lead)
        .where(Lead.id == lead_id, Lead.business_id == business.id)
        .options(selectinload(Lead.score), selectinload(Lead.assigned_member)),
    )
    lead = result.scalar_one_or_none()

    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found.",
        )

    score_data = None
    if lead.score:
        score_data = ScoreResponse.model_validate(lead.score)

    assigned_data = None
    if lead.assigned_member:
        assigned_data = AssignedToResponse(
            name=lead.assigned_member.name,
            email=lead.assigned_member.email,
        )

    return LeadDetailResponse(
        id=lead.id,
        status=lead.status,
        email=lead.email,
        first_name=lead.first_name,
        last_name=lead.last_name,
        phone=lead.phone,
        company=lead.company,
        job_title=lead.job_title,
        message=lead.message,
        source=lead.source,
        custom_fields=lead.custom_fields or {},
        score=score_data,
        assigned_to=assigned_data,
        created_at=lead.created_at,
    )


@router.get("/api/v1/leads", response_model=LeadListResponse)
async def list_leads(
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
    status_filter: str | None = Query(None, alias="status"),
    qualification: str | None = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(25, ge=1, le=100),
) -> LeadListResponse:
    query = (
        select(Lead)
        .where(Lead.business_id == business.id)
        .options(selectinload(Lead.score))
    )
    count_query = (
        select(func.count())
        .select_from(Lead)
        .where(Lead.business_id == business.id)
    )

    if status_filter:
        query = query.where(Lead.status == status_filter)
        count_query = count_query.where(Lead.status == status_filter)

    if qualification:
        query = query.join(Lead.score).where(
            LeadScore.qualification_result == qualification,
        )
        count_query = count_query.join(Lead.score).where(
            LeadScore.qualification_result == qualification,
        )

    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Get paginated results
    query = query.order_by(Lead.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    leads = result.scalars().all()

    items = []
    for lead in leads:
        items.append(
            LeadSummary(
                id=lead.id,
                email=lead.email,
                first_name=lead.first_name,
                last_name=lead.last_name,
                company=lead.company,
                job_title=lead.job_title,
                status=lead.status,
                composite_score=lead.score.composite_score if lead.score else None,
                qualification_result=(
                    lead.score.qualification_result if lead.score else None
                ),
                created_at=lead.created_at,
            ),
        )

    return LeadListResponse(
        items=items,
        total=total,
        page=page,
        per_page=per_page,
    )
