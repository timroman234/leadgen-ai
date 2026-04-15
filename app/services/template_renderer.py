"""Jinja2 template rendering for prompt templates.

Uses a SandboxedEnvironment for security since templates are user-editable.
Builds context dicts from lead, score, business, and team member data.
"""

from jinja2 import Undefined
from jinja2.sandbox import SandboxedEnvironment

from app.models.business import Business
from app.models.lead import Lead, LeadScore
from app.models.team_member import TeamMember

_env = SandboxedEnvironment(undefined=Undefined)


def render_template(template_text: str, context: dict) -> str:
    """Render a Jinja2 template string with the given context.

    Missing variables render as empty strings.
    """
    template = _env.from_string(template_text)
    return template.render(**context)


def build_template_context(
    lead: Lead,
    score: LeadScore | None = None,
    business: Business | None = None,
    team_member: TeamMember | None = None,
) -> dict:
    """Build the full Jinja2 variable context from ORM objects.

    Available variables match PRD Section 4.2:
      lead.first_name, lead.last_name, lead.email, lead.company,
      lead.job_title, lead.message, lead.phone, lead.custom_fields.<key>
      score.composite_score, score.qualification_result,
      score.budget_score, score.authority_score, score.need_score,
      score.timeline_score
      business.name
      team_member.name, team_member.email
    """
    lead_ctx = _LeadContext(lead)
    score_ctx = _ScoreContext(score)
    business_ctx = _BusinessContext(business)
    member_ctx = _TeamMemberContext(team_member)

    return {
        "lead": lead_ctx,
        "score": score_ctx,
        "business": business_ctx,
        "team_member": member_ctx,
    }


def build_scoring_context(
    lead_data: dict,
    stage1_scores: dict,
) -> dict:
    """Build a context dict for the lead_scoring prompt template.

    Uses raw dicts instead of ORM objects (scoring happens before
    LeadScore is persisted).
    """
    return {
        "lead": lead_data,
        "scores": stage1_scores,
    }


class _LeadContext:
    """Proxy object that exposes lead fields as attributes for Jinja2."""

    def __init__(self, lead: Lead):
        self._lead = lead

    @property
    def first_name(self) -> str:
        return self._lead.first_name or ""

    @property
    def last_name(self) -> str:
        return self._lead.last_name or ""

    @property
    def email(self) -> str:
        return self._lead.email or ""

    @property
    def company(self) -> str:
        return self._lead.company or ""

    @property
    def job_title(self) -> str:
        return self._lead.job_title or ""

    @property
    def message(self) -> str:
        return self._lead.message or ""

    @property
    def phone(self) -> str:
        return self._lead.phone or ""

    @property
    def custom_fields(self) -> dict:
        return self._lead.custom_fields or {}


class _ScoreContext:
    """Proxy object for score data in templates."""

    def __init__(self, score: LeadScore | None):
        self._score = score

    @property
    def composite_score(self) -> int:
        return self._score.composite_score if self._score else 0

    @property
    def qualification_result(self) -> str:
        return self._score.qualification_result if self._score else ""

    @property
    def budget_score(self) -> int:
        return self._score.budget_score if self._score else 0

    @property
    def authority_score(self) -> int:
        return self._score.authority_score if self._score else 0

    @property
    def need_score(self) -> int:
        return self._score.need_score if self._score else 0

    @property
    def timeline_score(self) -> int:
        return self._score.timeline_score if self._score else 0

    @property
    def ai_reasoning(self) -> str:
        return self._score.ai_reasoning if self._score else ""


class _BusinessContext:
    """Proxy object for business data in templates."""

    def __init__(self, business: Business | None):
        self._business = business

    @property
    def name(self) -> str:
        return self._business.name if self._business else ""


class _TeamMemberContext:
    """Proxy object for team member data in templates."""

    def __init__(self, member: TeamMember | None):
        self._member = member

    @property
    def name(self) -> str:
        return self._member.name if self._member else ""

    @property
    def email(self) -> str:
        return self._member.email if self._member else ""
