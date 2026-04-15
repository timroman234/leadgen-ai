"""Rule-based BANT scoring engine.

Evaluates structured lead fields against configurable scoring rules
to produce dimension scores for Budget, Authority, Need, and Timeline,
plus a completeness bonus.
"""

# Keywords for need-related signals
PROBLEM_KEYWORDS = [
    "need", "looking for", "struggling", "challenge", "problem",
    "pain point", "issue", "help with", "solution", "improve",
    "upgrade", "replace", "migrate", "implement", "integrate",
]

CURRENT_SOLUTION_KEYWORDS = [
    "currently using", "we use", "our current", "existing",
    "switching from", "migrating from", "replacing",
    "salesforce", "hubspot", "zoho", "pipedrive",
]


def score_budget(
    lead_data: dict,
    rules: dict,
) -> int:
    """Score the Budget dimension based on signals."""
    signals = rules.get("signals", {})
    score = 0

    if lead_data.get("company"):
        score += signals.get("company_provided", 0)

    job_title = (lead_data.get("job_title") or "").lower()
    if job_title:
        senior_keywords = [
            "ceo", "cto", "cfo", "coo", "founder", "owner", "president",
            "partner", "vp", "vice president", "director", "head of",
            "chief", "manager", "lead", "senior",
        ]
        if any(kw in job_title for kw in senior_keywords):
            score += signals.get("job_title_senior", 0)

    message = (lead_data.get("message") or "").lower()
    if message:
        if "budget" in message or "invest" in message or "spend" in message:
            score += signals.get("message_mentions_budget", 0)
        if "pricing" in message or "price" in message or "cost" in message or "quote" in message:
            score += signals.get("message_mentions_pricing", 0)

    max_score = rules.get("max_score", 100)
    return min(score, max_score)


def score_authority(
    lead_data: dict,
    rules: dict,
) -> int:
    """Score the Authority dimension based on job title tiers."""
    title_tiers = rules.get("title_tiers", {})
    job_title = (lead_data.get("job_title") or "").lower()

    if not job_title:
        no_title = title_tiers.get("no_title", {})
        return no_title.get("score", 15)

    # Check tiers in order (highest first)
    for tier_key in ["tier_1", "tier_2", "tier_3", "tier_4"]:
        tier = title_tiers.get(tier_key, {})
        keywords = tier.get("keywords", [])
        if any(kw in job_title for kw in keywords):
            return min(tier.get("score", 0), rules.get("max_score", 100))

    # No tier matched
    no_title = title_tiers.get("no_title", {})
    return no_title.get("score", 15)


def score_need(
    lead_data: dict,
    rules: dict,
) -> int:
    """Score the Need dimension based on message content and completeness."""
    signals = rules.get("signals", {})
    score = 0

    message = lead_data.get("message") or ""

    if message:
        score += signals.get("message_provided", 0)

        msg_len = len(message)
        if msg_len > 150:
            score += signals.get("message_length_long", 0)
        elif msg_len >= 50:
            score += signals.get("message_length_medium", 0)

        message_lower = message.lower()
        if any(kw in message_lower for kw in PROBLEM_KEYWORDS):
            score += signals.get("message_specific_problem", 0)

        if any(kw in message_lower for kw in CURRENT_SOLUTION_KEYWORDS):
            score += signals.get("message_mentions_current_solution", 0)

    if lead_data.get("phone"):
        score += signals.get("phone_provided", 0)

    max_score = rules.get("max_score", 100)
    return min(score, max_score)


def score_timeline(
    lead_data: dict,
    rules: dict,
) -> int:
    """Score the Timeline dimension based on urgency signals."""
    signals = rules.get("signals", {})
    score = 0

    message = (lead_data.get("message") or "").lower()

    if message:
        if any(
            kw in message
            for kw in ["asap", "immediately", "urgent", "right away", "as soon as possible"]
        ):
            score += signals.get("message_mentions_asap", 0)

        if any(
            kw in message
            for kw in ["this quarter", "next quarter", "q1", "q2", "q3", "q4", "before q"]
        ):
            score += signals.get("message_mentions_this_quarter", 0)

        if any(kw in message for kw in ["this year", "by end of year", "annual"]):
            score += signals.get("message_mentions_this_year", 0)

        if any(kw in message for kw in ["exploring", "researching", "evaluating", "considering"]):
            score += signals.get("message_mentions_exploring", 0)

        if any(kw in message for kw in ["demo", "demonstration", "walkthrough", "trial"]):
            score += signals.get("message_requests_demo", 0)

        if any(kw in message for kw in ["pricing", "price", "cost", "quote", "estimate"]):
            score += signals.get("message_requests_pricing", 0)

    if lead_data.get("phone"):
        score += signals.get("phone_provided", 0)

    max_score = rules.get("max_score", 100)
    return min(score, max_score)


def score_completeness(
    lead_data: dict,
    rules: dict,
) -> int:
    """Calculate completeness bonus based on fields provided."""
    fields = rules.get("fields", {})
    score = 0

    for field_name, points in fields.items():
        if lead_data.get(field_name):
            score += points

    max_score = rules.get("max_score", 10)
    return min(score, max_score)


def score_lead(
    lead_data: dict,
    scoring_config: dict,
) -> dict:
    """Run full rule-based BANT scoring on a lead.

    Args:
        lead_data: Canonical lead fields (email, first_name, company, etc.)
        scoring_config: The business scoring configuration.

    Returns:
        Dict with budget_score, authority_score, need_score, timeline_score,
        completeness_bonus.
    """
    rules = scoring_config.get("rules", {})

    return {
        "budget_score": score_budget(lead_data, rules.get("budget", {})),
        "authority_score": score_authority(lead_data, rules.get("authority", {})),
        "need_score": score_need(lead_data, rules.get("need", {})),
        "timeline_score": score_timeline(lead_data, rules.get("timeline", {})),
        "completeness_bonus": score_completeness(lead_data, rules.get("completeness", {})),
    }
