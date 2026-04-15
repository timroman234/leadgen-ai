"""Test form page — submit a test lead through the webhook."""

import streamlit as st

from dashboard.utils.api_client import get_client


def render():
    client = get_client()
    if not client:
        st.warning("API client not configured.")
        return

    st.markdown("### Test Lead Submission")
    st.caption("Submit a test lead through the webhook to see the full pipeline in action.")

    with st.form("test_lead_form"):
        col1, col2 = st.columns(2)

        with col1:
            first_name = st.text_input("First Name", placeholder="Maria", key="test_first")
            last_name = st.text_input("Last Name", placeholder="Garcia", key="test_last")
            email = st.text_input("Email", placeholder="maria@acmecorp.com", key="test_email")
            phone = st.text_input("Phone", placeholder="+1-555-0123", key="test_phone")

        with col2:
            company = st.text_input("Company", placeholder="Acme Corp", key="test_company")
            job_title = st.text_input("Job Title", placeholder="VP of Operations", key="test_title")
            source = st.text_input("Source Page", placeholder="https://example.com/contact", key="test_source")

        message = st.text_area(
            "Message / Inquiry",
            placeholder="We're looking to implement a new CRM before Q3. Currently using Salesforce but need something more customizable. Budget approved for this quarter.",
            height=120,
            key="test_message",
        )

        submitted = st.form_submit_button("Submit Test Lead", type="primary")

    if submitted:
        if not email:
            st.error("Email is required.")
            return

        payload = {}
        if first_name:
            payload["firstName"] = first_name
        if last_name:
            payload["lastName"] = last_name
        payload["email"] = email
        if phone:
            payload["phone"] = phone
        if company:
            payload["company_name"] = company
        if job_title:
            payload["title"] = job_title
        if message:
            payload["inquiry"] = message
        if source:
            payload["source_page"] = source

        try:
            result = client.submit_webhook(payload)
            st.success("Lead submitted successfully!")

            st.markdown("#### Response")
            st.json(result)

            lead_id = result.get("lead_id")
            if lead_id:
                st.info(
                    f"Lead ID: `{lead_id}` — Switch to the **Leads** tab "
                    f"to view the scored result (scoring runs in the background "
                    f"and may take a moment)."
                )

        except Exception as e:
            st.error(f"Submission failed: {e}")
