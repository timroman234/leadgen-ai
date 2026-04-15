"""Prompt templates management page."""

import json

import streamlit as st

from dashboard.utils.api_client import get_client


TEMPLATE_VARIABLES = """
**Available template variables:**

| Variable | Description |
|----------|-------------|
| `{{ lead.first_name }}` | Lead's first name |
| `{{ lead.last_name }}` | Lead's last name |
| `{{ lead.email }}` | Lead's email |
| `{{ lead.company }}` | Company name |
| `{{ lead.job_title }}` | Job title |
| `{{ lead.message }}` | Inquiry message |
| `{{ lead.phone }}` | Phone number |
| `{{ score.composite_score }}` | Composite score (0-100) |
| `{{ score.qualification_result }}` | hot/warm/cold/disqualified |
| `{{ score.budget_score }}` | Budget dimension score |
| `{{ score.authority_score }}` | Authority dimension score |
| `{{ score.need_score }}` | Need dimension score |
| `{{ score.timeline_score }}` | Timeline dimension score |
| `{{ score.ai_reasoning }}` | AI analysis reasoning |
| `{{ business.name }}` | Business name |
| `{{ team_member.name }}` | Assigned team member name |
| `{{ team_member.email }}` | Assigned team member email |

**Scoring templates** use `{{ scores.budget_score }}` etc. (dict-style access).
"""


def render():
    client = get_client()
    if not client:
        st.warning("API client not configured.")
        return

    st.markdown("### Prompt Templates")

    try:
        templates = client.list_templates()
    except Exception as e:
        st.error(f"Failed to load templates: {e}")
        return

    if not templates:
        st.info("No templates found. Create one below.")

    # Variable reference
    with st.expander("Variable Reference"):
        st.markdown(TEMPLATE_VARIABLES)

    # Template selector
    template_names = {t["name"]: t for t in templates}
    selected_name = st.selectbox(
        "Select template",
        ["(New Template)"] + list(template_names.keys()),
        key="template_selector",
    )

    if selected_name == "(New Template)":
        _render_create_form(client)
    else:
        template = template_names[selected_name]
        _render_edit_form(client, template)


def _render_edit_form(client, template: dict):
    """Edit an existing template."""
    st.markdown(f"**Type:** `{template['template_type']}` &nbsp; **Version:** {template['version']} &nbsp; **Active:** {'Yes' if template['is_active'] else 'No'}")

    name = st.text_input("Name", value=template["name"], key="tmpl_edit_name")
    system_prompt = st.text_area(
        "System Prompt",
        value=template["system_prompt"],
        height=200,
        key="tmpl_edit_system",
    )
    user_prompt = st.text_area(
        "User Prompt",
        value=template["user_prompt"],
        height=200,
        key="tmpl_edit_user",
    )
    is_active = st.checkbox("Active", value=template["is_active"], key="tmpl_edit_active")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Save Changes", type="primary", key="btn_save_template"):
            try:
                client.update_template(template["id"], {
                    "name": name,
                    "system_prompt": system_prompt,
                    "user_prompt": user_prompt,
                    "is_active": is_active,
                })
                st.success("Template updated.")
                st.rerun()
            except Exception as e:
                st.error(f"Failed to save: {e}")

    with col2:
        if st.button("Test Render", key="btn_test_render"):
            _render_test(client, template["id"])


def _render_create_form(client):
    """Create a new template."""
    template_type = st.selectbox(
        "Template Type",
        ["lead_scoring", "auto_response_hot", "auto_response_warm",
         "auto_response_cold", "team_notification"],
        key="tmpl_new_type",
    )
    name = st.text_input("Name", key="tmpl_new_name")
    system_prompt = st.text_area("System Prompt", height=150, key="tmpl_new_system")
    user_prompt = st.text_area("User Prompt", height=150, key="tmpl_new_user")

    if st.button("Create Template", type="primary", key="btn_create_template"):
        if not name or not system_prompt or not user_prompt:
            st.warning("All fields are required.")
            return
        try:
            client.create_template({
                "template_type": template_type,
                "name": name,
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
            })
            st.success("Template created.")
            st.rerun()
        except Exception as e:
            st.error(f"Failed to create: {e}")


def _render_test(client, template_id: str):
    """Test-render a template with sample data."""
    st.markdown("---")
    st.markdown("#### Test Render")

    sample = st.text_area(
        "Sample data (JSON)",
        value=json.dumps({
            "lead": {
                "first_name": "Maria",
                "last_name": "Garcia",
                "email": "maria@acme.com",
                "company": "Acme Corp",
                "job_title": "VP of Operations",
                "message": "Need CRM before Q3",
            },
            "score": {
                "composite_score": 82,
                "qualification_result": "hot",
                "budget_score": 60,
                "authority_score": 80,
            },
        }, indent=2),
        height=200,
        key="tmpl_test_sample",
    )

    try:
        sample_data = json.loads(sample)
        result = client.test_template(template_id, sample_data)
        st.markdown("**Rendered System Prompt:**")
        st.code(result.get("rendered_system_prompt", ""), language=None)
        st.markdown("**Rendered User Prompt:**")
        st.code(result.get("rendered_user_prompt", ""), language=None)
    except json.JSONDecodeError:
        st.error("Invalid JSON sample data.")
    except Exception as e:
        st.error(f"Render failed: {e}")
