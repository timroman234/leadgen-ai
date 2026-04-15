from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_business, get_db
from app.models.business import Business
from app.models.prompt_template import PromptTemplate
from app.schemas.template import (
    TemplateCreate,
    TemplateResponse,
    TemplateTestRequest,
    TemplateTestResponse,
    TemplateUpdate,
)
from app.services.template_renderer import render_template

router = APIRouter()


@router.get("/api/v1/templates", response_model=list[TemplateResponse])
async def list_templates(
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> list[TemplateResponse]:
    result = await db.execute(
        select(PromptTemplate)
        .where(PromptTemplate.business_id == business.id)
        .order_by(PromptTemplate.template_type),
    )
    templates = result.scalars().all()
    return [TemplateResponse.model_validate(t) for t in templates]


@router.get("/api/v1/templates/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: UUID,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> TemplateResponse:
    result = await db.execute(
        select(PromptTemplate).where(
            PromptTemplate.id == template_id,
            PromptTemplate.business_id == business.id,
        ),
    )
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found.")
    return TemplateResponse.model_validate(template)


@router.post(
    "/api/v1/templates",
    response_model=TemplateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_template(
    body: TemplateCreate,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> TemplateResponse:
    template = PromptTemplate(
        business_id=business.id,
        template_type=body.template_type,
        name=body.name,
        system_prompt=body.system_prompt,
        user_prompt=body.user_prompt,
    )
    db.add(template)
    await db.flush()
    return TemplateResponse.model_validate(template)


@router.put("/api/v1/templates/{template_id}", response_model=TemplateResponse)
async def update_template(
    template_id: UUID,
    body: TemplateUpdate,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> TemplateResponse:
    result = await db.execute(
        select(PromptTemplate).where(
            PromptTemplate.id == template_id,
            PromptTemplate.business_id == business.id,
        ),
    )
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found.")

    if body.name is not None:
        template.name = body.name
    if body.system_prompt is not None:
        template.system_prompt = body.system_prompt
    if body.user_prompt is not None:
        template.user_prompt = body.user_prompt
    if body.is_active is not None:
        template.is_active = body.is_active

    template.version += 1
    await db.flush()
    await db.refresh(template)
    return TemplateResponse.model_validate(template)


@router.post(
    "/api/v1/templates/{template_id}/test",
    response_model=TemplateTestResponse,
)
async def test_template(
    template_id: UUID,
    body: TemplateTestRequest,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_current_business),
) -> TemplateTestResponse:
    result = await db.execute(
        select(PromptTemplate).where(
            PromptTemplate.id == template_id,
            PromptTemplate.business_id == business.id,
        ),
    )
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found.")

    # Build a sample context from the provided data
    sample_context = _build_sample_context(body.sample_data, business)

    rendered_system = render_template(template.system_prompt, sample_context)
    rendered_user = render_template(template.user_prompt, sample_context)

    return TemplateTestResponse(
        rendered_system_prompt=rendered_system,
        rendered_user_prompt=rendered_user,
    )


def _build_sample_context(sample_data: dict, business: Business) -> dict:
    """Build a template context from raw sample data dict."""

    class _DictProxy:
        def __init__(self, data: dict):
            self._data = data

        def __getattr__(self, name: str):
            return self._data.get(name, "")

    lead_data = sample_data.get("lead", {})
    score_data = sample_data.get("score", {})

    return {
        "lead": _DictProxy(lead_data),
        "score": _DictProxy(score_data),
        "scores": _DictProxy(score_data),
        "business": _DictProxy({"name": business.name}),
        "team_member": _DictProxy(sample_data.get("team_member", {})),
    }
