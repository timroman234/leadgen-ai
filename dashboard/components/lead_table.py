"""Reusable lead data table component."""

import pandas as pd
import streamlit as st

from dashboard.components.carbon_theme import THEME, qualification_badge


def render_lead_table(leads: list[dict]) -> str | None:
    """Render a filterable lead table with qualification badges.

    Returns the selected lead_id if a row is clicked, None otherwise.
    """
    if not leads:
        st.info("No leads found.")
        return None

    # Build DataFrame for display
    rows = []
    for lead in leads:
        rows.append({
            "id": lead.get("id", ""),
            "Name": f"{lead.get('first_name', '') or ''} {lead.get('last_name', '') or ''}".strip() or "—",
            "Email": lead.get("email", ""),
            "Company": lead.get("company", "") or "—",
            "Title": lead.get("job_title", "") or "—",
            "Score": lead.get("composite_score") if lead.get("composite_score") is not None else "—",
            "Qualification": (lead.get("qualification_result") or "pending").upper(),
            "Status": (lead.get("status", "new")).title(),
            "Created": lead.get("created_at", "")[:16].replace("T", " "),
        })

    df = pd.DataFrame(rows)

    # Use selectbox to pick a lead for detail view
    display_df = df.drop(columns=["id"])
    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Score": st.column_config.NumberColumn("Score", format="%d"),
        },
    )

    # Lead selector for detail view
    lead_options = {
        f"{r['Name']} — {r['Email']} ({r['Score']})": r["id"]
        for _, r in df.iterrows()
    }

    if lead_options:
        selected = st.selectbox(
            "Select a lead for details",
            options=[""] + list(lead_options.keys()),
            index=0,
            key="lead_selector",
        )
        if selected:
            return lead_options[selected]

    return None
