"""Qualification decision engine.

Computes composite score from BANT dimensions + completeness + AI adjustment,
then applies threshold logic to determine qualification tier.
"""


def compute_composite_score(
    scores: dict,
    scoring_config: dict,
    ai_adjustment: int = 0,
) -> int:
    """Compute the composite lead score.

    Uses the corrected formula from PRD Appendix A:
    composite = raw_bant + completeness_bonus + ai_adjustment

    Where raw_bant = sum(dimension_score * weight) for each BANT dimension.
    """
    weights = scoring_config.get("bant_weights", {})

    raw_bant = (
        scores.get("budget_score", 0) * weights.get("budget", 0.20)
        + scores.get("authority_score", 0) * weights.get("authority", 0.25)
        + scores.get("need_score", 0) * weights.get("need", 0.30)
        + scores.get("timeline_score", 0) * weights.get("timeline", 0.25)
    )

    completeness_bonus = scores.get("completeness_bonus", 0)

    composite = raw_bant + completeness_bonus + ai_adjustment

    return max(0, min(100, round(composite)))


def qualify_lead(
    scores: dict,
    scoring_config: dict,
    ai_adjustment: int = 0,
) -> tuple[int, str]:
    """Determine the qualification result for a lead.

    Returns:
        (composite_score, qualification_result)
        where qualification_result is one of: hot, warm, cold, disqualified
    """
    composite = compute_composite_score(scores, scoring_config, ai_adjustment)

    thresholds = scoring_config.get("qualification_thresholds", {})
    hot_threshold = thresholds.get("hot", 75)
    warm_threshold = thresholds.get("warm", 45)
    cold_threshold = thresholds.get("cold", 20)

    if composite >= hot_threshold:
        result = "hot"
    elif composite >= warm_threshold:
        result = "warm"
    elif composite >= cold_threshold:
        result = "cold"
    else:
        result = "disqualified"

    return composite, result
