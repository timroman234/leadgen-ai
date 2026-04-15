"""Leads dashboard page — summary cards, filterable table, lead detail view."""

import streamlit as st

from dashboard.components.carbon_theme import THEME, metric_card, qualification_badge
from dashboard.components.lead_table import render_lead_table
from dashboard.components.score_display import render_score_breakdown, render_score_summary
from dashboard.utils.api_client import get_client


def render():
    client = get_client()
    if not client:
        st.warning("API client not configured.")
        return

    st.markdown("### Lead Dashboard")

    # Filters
    col_f1, col_f2, col_f3 = st.columns([1, 1, 2])
    with col_f1:
        status_filter = st.selectbox(
            "Status",
            ["All", "new", "scored", "contacted"],
            index=0,
            key="lead_status_filter",
        )
    with col_f2:
        qual_filter = st.selectbox(
            "Qualification",
            ["All", "hot", "warm", "cold", "disqualified"],
            index=0,
            key="lead_qual_filter",
        )
    with col_f3:
        per_page = st.selectbox("Per page", [10, 25, 50], index=1, key="lead_per_page")

    try:
        data = client.list_leads(
            page=st.session_state.get("lead_page", 1),
            per_page=per_page,
            status=status_filter if status_filter != "All" else None,
            qualification=qual_filter if qual_filter != "All" else None,
        )
    except Exception as e:
        st.error(f"Failed to load leads: {e}")
        return

    leads = data.get("items", [])
    total = data.get("total", 0)

    # Summary cards
    scored = [l for l in leads if l.get("composite_score") is not None]
    avg_score = (
        round(sum(l["composite_score"] for l in scored) / len(scored))
        if scored else 0
    )

    qual_counts = {}
    for l in leads:
        q = (l.get("qualification_result") or "pending").lower()
        qual_counts[q] = qual_counts.get(q, 0) + 1

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(metric_card("Total Leads", str(total), THEME["primary"]), unsafe_allow_html=True)
    with c2:
        st.markdown(metric_card("Avg Score", str(avg_score), THEME["info"]), unsafe_allow_html=True)
    with c3:
        hot_count = qual_counts.get("hot", 0)
        st.markdown(metric_card("Hot Leads", str(hot_count), THEME["hot"]), unsafe_allow_html=True)
    with c4:
        warm_count = qual_counts.get("warm", 0)
        st.markdown(metric_card("Warm Leads", str(warm_count), "#f1c21b"), unsafe_allow_html=True)

    st.divider()

    # Lead table
    selected_id = render_lead_table(leads)

    # Pagination
    page = st.session_state.get("lead_page", 1)
    total_pages = max(1, (total + per_page - 1) // per_page)
    p1, p2, p3 = st.columns([1, 2, 1])
    with p1:
        if st.button("Previous", disabled=page <= 1, key="prev_page"):
            st.session_state["lead_page"] = page - 1
            st.rerun()
    with p2:
        st.caption(f"Page {page} of {total_pages}")
    with p3:
        if st.button("Next", disabled=page >= total_pages, key="next_page"):
            st.session_state["lead_page"] = page + 1
            st.rerun()

    # Lead detail
    if selected_id:
        st.divider()
        st.markdown("### Lead Detail")
        try:
            lead = client.get_lead(selected_id)
        except Exception as e:
            st.error(f"Failed to load lead: {e}")
            return

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown(f"**Name:** {lead.get('first_name', '')} {lead.get('last_name', '')}")
            st.markdown(f"**Email:** {lead.get('email', '')}")
            st.markdown(f"**Phone:** {lead.get('phone', '') or '—'}")
            st.markdown(f"**Company:** {lead.get('company', '') or '—'}")
            st.markdown(f"**Title:** {lead.get('job_title', '') or '—'}")
        with col_b:
            st.markdown(f"**Status:** {lead.get('status', '')}")
            if lead.get("assigned_to"):
                at = lead["assigned_to"]
                st.markdown(f"**Assigned to:** {at.get('name', '')} ({at.get('email', '')})")
            st.markdown(f"**Source:** {lead.get('source', '—')}")
            st.markdown(f"**Created:** {lead.get('created_at', '')[:19].replace('T', ' ')}")

        if lead.get("message"):
            st.markdown("**Message:**")
            st.text_area("", value=lead["message"], disabled=True, height=100, key="lead_message_detail")

        score = lead.get("score")
        if score:
            st.divider()
            render_score_summary(score)
            render_score_breakdown(score)

        if lead.get("custom_fields"):
            with st.expander("Custom Fields"):
                for k, v in lead["custom_fields"].items():
                    st.markdown(f"**{k}:** {v}")
