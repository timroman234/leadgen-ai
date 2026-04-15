"""Speed to Lead — Admin Dashboard entry point."""

import streamlit as st

from dashboard.components.carbon_theme import inject_carbon_css

st.set_page_config(
    page_title="Speed to Lead",
    page_icon="bolt",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_carbon_css()

# --- Sidebar ---
with st.sidebar:
    st.markdown("## Speed to Lead")
    st.caption("AI Lead Qualification Dashboard")
    st.divider()

    api_url = st.text_input(
        "API URL",
        value=st.session_state.get("api_url", "http://localhost:8000"),
        key="api_url_input",
    )
    st.session_state["api_url"] = api_url

    api_key = st.text_input(
        "API Key",
        type="password",
        value=st.session_state.get("api_key", ""),
        key="api_key_input",
    )
    st.session_state["api_key"] = api_key

    if api_key:
        st.divider()
        # Health check
        from dashboard.utils.api_client import get_client

        client = get_client()
        if client:
            try:
                health = client.health()
                st.markdown(
                    '<span style="color:#24a148;">&#9679;</span> API online',
                    unsafe_allow_html=True,
                )
            except Exception:
                st.markdown(
                    '<span style="color:#da1e28;">&#9679;</span> API offline',
                    unsafe_allow_html=True,
                )

# --- Main Content ---
st.title("Speed to Lead")
st.markdown("AI-powered lead qualification and speed-to-response automation.")

if not st.session_state.get("api_key"):
    st.warning("Enter your API Key in the sidebar to get started.")
    st.stop()

# Navigation
pages = {
    "Leads": "dashboard/pages/01_leads.py",
    "Scoring Config": "dashboard/pages/02_scoring.py",
    "Prompt Templates": "dashboard/pages/03_templates.py",
    "Team Members": "dashboard/pages/04_team.py",
    "Email Config": "dashboard/pages/05_email.py",
    "Settings": "dashboard/pages/06_settings.py",
    "Test Form": "dashboard/pages/07_test_form.py",
}

tabs = st.tabs(list(pages.keys()))

with tabs[0]:
    from dashboard.views import leads_page
    leads_page.render()

with tabs[1]:
    from dashboard.views import scoring_page
    scoring_page.render()

with tabs[2]:
    from dashboard.views import templates_page
    templates_page.render()

with tabs[3]:
    from dashboard.views import team_page
    team_page.render()

with tabs[4]:
    from dashboard.views import email_page
    email_page.render()

with tabs[5]:
    from dashboard.views import settings_page
    settings_page.render()

with tabs[6]:
    from dashboard.views import test_form_page
    test_form_page.render()
