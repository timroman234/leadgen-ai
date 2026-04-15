import pytest

from app.models.business import DEFAULT_SCORING_CONFIG
from app.services.scoring import (
    score_authority,
    score_budget,
    score_completeness,
    score_lead,
    score_need,
    score_timeline,
)


class TestScoreBudget:
    def test_company_provided(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["budget"]
        score = score_budget({"company": "Acme"}, rules)
        assert score >= 15

    def test_message_mentions_budget(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["budget"]
        score = score_budget(
            {"message": "We have budget approved for this quarter"},
            rules,
        )
        assert score >= 25

    def test_no_signals_returns_zero(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["budget"]
        score = score_budget({}, rules)
        assert score == 0


class TestScoreAuthority:
    def test_tier_1_ceo(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["authority"]
        score = score_authority({"job_title": "CEO"}, rules)
        assert score == 90

    def test_tier_2_vp(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["authority"]
        score = score_authority({"job_title": "VP of Operations"}, rules)
        assert score == 70

    def test_tier_3_manager(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["authority"]
        score = score_authority({"job_title": "Marketing Manager"}, rules)
        assert score == 50

    def test_tier_4_analyst(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["authority"]
        score = score_authority({"job_title": "Business Analyst"}, rules)
        assert score == 30

    def test_no_title(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["authority"]
        score = score_authority({}, rules)
        assert score == 15

    def test_unrecognized_title(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["authority"]
        score = score_authority({"job_title": "Intern"}, rules)
        assert score == 15


class TestScoreNeed:
    def test_message_provided(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["need"]
        score = score_need({"message": "We need help."}, rules)
        assert score >= 20  # message_provided + message_specific_problem

    def test_long_message(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["need"]
        long_msg = "We need a comprehensive solution. " * 10
        score = score_need({"message": long_msg}, rules)
        assert score >= 40  # message_provided + long + specific

    def test_current_solution_mention(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["need"]
        score = score_need(
            {"message": "Currently using Salesforce but looking for alternatives"},
            rules,
        )
        assert score >= 35  # provided + current_solution + specific

    def test_no_message_zero(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["need"]
        score = score_need({}, rules)
        assert score == 0


class TestScoreTimeline:
    def test_asap_urgency(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["timeline"]
        score = score_timeline({"message": "We need this ASAP"}, rules)
        assert score >= 30

    def test_this_quarter(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["timeline"]
        score = score_timeline(
            {"message": "Looking to implement before Q3"},
            rules,
        )
        assert score >= 25

    def test_demo_request(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["timeline"]
        score = score_timeline(
            {"message": "Can we schedule a demo?"},
            rules,
        )
        assert score >= 20

    def test_phone_adds_points(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["timeline"]
        score_without = score_timeline({"message": ""}, rules)
        score_with = score_timeline({"phone": "+1-555-0123"}, rules)
        assert score_with > score_without


class TestScoreCompleteness:
    def test_all_fields(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["completeness"]
        data = {
            "email": "test@test.com",
            "first_name": "Maria",
            "last_name": "Garcia",
            "phone": "+1-555-0123",
            "company": "Acme",
            "job_title": "VP",
            "message": "Hello",
        }
        score = score_completeness(data, rules)
        assert score == 10  # 0+1+1+2+2+2+2 = 10

    def test_only_email(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["completeness"]
        score = score_completeness({"email": "test@test.com"}, rules)
        assert score == 0  # email gives 0 points

    def test_empty_data(self):
        rules = DEFAULT_SCORING_CONFIG["rules"]["completeness"]
        score = score_completeness({}, rules)
        assert score == 0


class TestScoreLeadIntegration:
    def test_maria_garcia_walkthrough(self):
        """Test the Maria Garcia example from PRD Appendix A."""
        lead_data = {
            "email": "maria@acmecorp.com",
            "first_name": "Maria",
            "last_name": "Garcia",
            "phone": "+1-555-0123",
            "company": "Acme Corp",
            "job_title": "VP of Operations",
            "message": (
                "We're looking to implement a new CRM before Q3. "
                "Currently using Salesforce but need something more "
                "customizable. Budget approved for this quarter."
            ),
        }

        scores = score_lead(lead_data, DEFAULT_SCORING_CONFIG)

        # Budget: company_provided(15) + job_title_senior(10) + message_mentions_budget(25) = 50
        assert scores["budget_score"] == 50

        # Authority: tier_2 VP = 70
        assert scores["authority_score"] == 70

        # Need: message_provided(20) + message_length_long(20) + specific_problem(25) + current_solution(15) + phone(10) = 90, capped at 100
        assert scores["need_score"] >= 45

        # Timeline: this_quarter(25) + phone(10) = 35
        assert scores["timeline_score"] >= 35

        # Completeness: all fields provided = 10
        assert scores["completeness_bonus"] == 10
