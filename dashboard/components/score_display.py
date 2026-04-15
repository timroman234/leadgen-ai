"""BANT score breakdown visualization using Plotly."""

import plotly.graph_objects as go
import streamlit as st

from dashboard.components.carbon_theme import THEME, qualification_badge


def render_score_breakdown(score: dict) -> None:
    """Render a horizontal bar chart of BANT scores + composite."""
    dimensions = ["Budget", "Authority", "Need", "Timeline"]
    values = [
        score.get("budget_score", 0),
        score.get("authority_score", 0),
        score.get("need_score", 0),
        score.get("timeline_score", 0),
    ]
    colors = ["#0f62fe", "#6929c4", "#1192e8", "#005d5d"]

    fig = go.Figure()

    fig.add_trace(go.Bar(
        y=dimensions,
        x=values,
        orientation="h",
        marker_color=colors,
        text=[str(v) for v in values],
        textposition="auto",
        textfont=dict(family="IBM Plex Sans", size=13, color="#ffffff"),
    ))

    fig.update_layout(
        height=200,
        margin=dict(l=0, r=20, t=10, b=10),
        xaxis=dict(range=[0, 100], showgrid=True, gridcolor="#e0e0e0", title=""),
        yaxis=dict(autorange="reversed"),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        font=dict(family="IBM Plex Sans", size=12, color="#525252"),
    )

    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def render_score_summary(score: dict) -> None:
    """Render composite score, qualification badge, and AI reasoning."""
    composite = score.get("composite_score", 0)
    qual = score.get("qualification_result", "")
    ai_reasoning = score.get("ai_reasoning", "")
    ai_adj = score.get("ai_adjustment", 0)
    bonus = score.get("completeness_bonus", 0)

    col1, col2, col3 = st.columns([1, 1, 1])

    with col1:
        st.markdown(f"""
        <div style="text-align:center;">
            <div style="font-size:2.5rem;font-weight:700;color:{THEME['text_primary']};font-family:IBM Plex Sans;">{composite}</div>
            <div style="font-size:0.75rem;color:{THEME['text_helper']};text-transform:uppercase;letter-spacing:0.05em;">Composite Score</div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div style="text-align:center;padding-top:0.75rem;">
            {qualification_badge(qual)}
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div style="text-align:center;">
            <div style="font-size:1.25rem;font-weight:600;color:{THEME['text_primary']};font-family:IBM Plex Sans;">
                {'+' if ai_adj >= 0 else ''}{ai_adj}
            </div>
            <div style="font-size:0.75rem;color:{THEME['text_helper']};text-transform:uppercase;letter-spacing:0.05em;">AI Adjustment</div>
            <div style="font-size:0.75rem;color:{THEME['text_helper']};margin-top:0.25rem;">+{bonus} completeness</div>
        </div>
        """, unsafe_allow_html=True)

    if ai_reasoning:
        st.markdown(f"**AI Reasoning:** {ai_reasoning}")
