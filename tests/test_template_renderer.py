"""Tests for the Jinja2 template rendering service."""

import pytest

from app.services.template_renderer import (
    build_scoring_context,
    render_template,
)


def test_render_simple_template():
    result = render_template("Hello {{ name }}!", {"name": "Maria"})
    assert result == "Hello Maria!"


def test_render_missing_variable():
    """Missing variables should render as empty strings."""
    result = render_template("Hello {{ name }}!", {})
    assert result == "Hello !"


def test_render_nested_context():
    ctx = {"lead": {"first_name": "Maria", "last_name": "Garcia"}}
    result = render_template(
        "{{ lead.first_name }} {{ lead.last_name }}",
        ctx,
    )
    assert result == "Maria Garcia"


def test_render_with_filters():
    result = render_template(
        "{{ name | upper }}",
        {"name": "maria"},
    )
    assert result == "MARIA"


def test_build_scoring_context():
    lead_data = {
        "first_name": "Maria",
        "last_name": "Garcia",
        "email": "maria@acme.com",
        "company": "Acme Corp",
        "job_title": "VP Operations",
        "phone": "+1-555-0123",
        "message": "Need a CRM.",
    }
    scores = {
        "budget_score": 60,
        "authority_score": 80,
        "need_score": 70,
        "timeline_score": 55,
        "completeness_bonus": 10,
    }

    ctx = build_scoring_context(lead_data, scores)

    # Should have lead and scores keys
    assert "lead" in ctx
    assert "scores" in ctx

    # Access through dict keys
    assert ctx["lead"]["first_name"] == "Maria"
    assert ctx["scores"]["budget_score"] == 60


def test_render_scoring_template():
    """Render a scoring template with lead data and scores."""
    lead_data = {
        "first_name": "Maria",
        "company": "Acme",
        "message": "Need CRM",
    }
    scores = {"budget_score": 60, "authority_score": 80}
    ctx = build_scoring_context(lead_data, scores)

    template = (
        "Lead: {{ lead.first_name }} at {{ lead.company }}. "
        "Budget score: {{ scores.budget_score }}."
    )
    result = render_template(template, ctx)
    assert "Maria" in result
    assert "Acme" in result
    assert "60" in result


def test_render_empty_template():
    result = render_template("", {})
    assert result == ""


def test_render_no_jinja_markers():
    result = render_template("Plain text content.", {})
    assert result == "Plain text content."
