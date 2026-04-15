import pytest

from app.models.business import DEFAULT_SCORING_CONFIG
from app.services.qualification import compute_composite_score, qualify_lead


class TestCompositeScore:
    def test_basic_calculation(self):
        scores = {
            "budget_score": 50,
            "authority_score": 70,
            "need_score": 45,
            "timeline_score": 35,
            "completeness_bonus": 10,
        }
        composite = compute_composite_score(scores, DEFAULT_SCORING_CONFIG)
        # raw_bant = 50*0.20 + 70*0.25 + 45*0.30 + 35*0.25
        # = 10 + 17.5 + 13.5 + 8.75 = 49.75
        # composite = 49.75 + 10 + 0 = 59.75 -> 60
        assert composite == 60

    def test_with_ai_adjustment(self):
        scores = {
            "budget_score": 50,
            "authority_score": 70,
            "need_score": 45,
            "timeline_score": 35,
            "completeness_bonus": 10,
        }
        composite = compute_composite_score(scores, DEFAULT_SCORING_CONFIG, ai_adjustment=12)
        # 49.75 + 10 + 12 = 71.75 -> 72
        assert composite == 72

    def test_clamped_at_100(self):
        scores = {
            "budget_score": 100,
            "authority_score": 100,
            "need_score": 100,
            "timeline_score": 100,
            "completeness_bonus": 10,
        }
        composite = compute_composite_score(scores, DEFAULT_SCORING_CONFIG, ai_adjustment=20)
        assert composite == 100

    def test_clamped_at_zero(self):
        scores = {
            "budget_score": 0,
            "authority_score": 0,
            "need_score": 0,
            "timeline_score": 0,
            "completeness_bonus": 0,
        }
        composite = compute_composite_score(scores, DEFAULT_SCORING_CONFIG, ai_adjustment=-20)
        assert composite == 0


class TestQualifyLead:
    def test_hot_threshold(self):
        scores = {
            "budget_score": 100,
            "authority_score": 100,
            "need_score": 100,
            "timeline_score": 100,
            "completeness_bonus": 10,
        }
        composite, result = qualify_lead(scores, DEFAULT_SCORING_CONFIG)
        assert result == "hot"
        assert composite >= 75

    def test_exactly_hot(self):
        """Score of exactly 75 should qualify as hot."""
        scores = {
            "budget_score": 65,
            "authority_score": 65,
            "need_score": 65,
            "timeline_score": 65,
            "completeness_bonus": 10,
        }
        composite, result = qualify_lead(scores, DEFAULT_SCORING_CONFIG)
        # raw_bant = 65*0.20 + 65*0.25 + 65*0.30 + 65*0.25 = 65
        # composite = 65 + 10 = 75
        assert composite == 75
        assert result == "hot"

    def test_warm(self):
        scores = {
            "budget_score": 50,
            "authority_score": 70,
            "need_score": 45,
            "timeline_score": 35,
            "completeness_bonus": 10,
        }
        composite, result = qualify_lead(scores, DEFAULT_SCORING_CONFIG)
        assert result == "warm"
        assert 45 <= composite < 75

    def test_cold(self):
        scores = {
            "budget_score": 25,
            "authority_score": 30,
            "need_score": 20,
            "timeline_score": 15,
            "completeness_bonus": 3,
        }
        composite, result = qualify_lead(scores, DEFAULT_SCORING_CONFIG)
        assert result == "cold"
        assert 20 <= composite < 45

    def test_disqualified(self):
        scores = {
            "budget_score": 0,
            "authority_score": 0,
            "need_score": 0,
            "timeline_score": 0,
            "completeness_bonus": 0,
        }
        composite, result = qualify_lead(scores, DEFAULT_SCORING_CONFIG)
        assert result == "disqualified"
        assert composite < 20
