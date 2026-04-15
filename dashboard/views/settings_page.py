"""Business settings page."""

import json

import streamlit as st

from dashboard.utils.api_client import get_client


def render():
    client = get_client()
    if not client:
        st.warning("API client not configured.")
        return

    st.markdown("### Business Settings")

    try:
        business = client.get_business()
    except Exception as e:
        st.error(f"Failed to load business: {e}")
        return

    # Basic info
    st.markdown("#### General")
    name = st.text_input("Business Name", value=business.get("name", ""), key="biz_name")
    timezone = st.selectbox(
        "Timezone",
        ["UTC", "US/Eastern", "US/Central", "US/Mountain", "US/Pacific",
         "Europe/London", "Europe/Berlin", "Asia/Tokyo", "Asia/Shanghai",
         "Australia/Sydney"],
        index=0,
        key="biz_timezone",
    )
    # Set to current value if it's in the list
    current_tz = business.get("timezone", "UTC")

    crm_url = st.text_input(
        "CRM Webhook URL",
        value=business.get("crm_webhook_url", "") or "",
        placeholder="https://your-crm.com/webhook",
        key="biz_crm_url",
    )

    st.divider()

    # API Key display
    st.markdown("#### API Key")
    st.caption("Your API key is used to authenticate requests.")
    st.code(st.session_state.get("api_key", ""), language=None)

    st.divider()

    # Field Mapping
    st.markdown("#### Field Mapping")
    st.caption("Configure how incoming webhook fields map to canonical fields.")

    field_mapping = business.get("field_mapping", {})
    mapping_json = st.text_area(
        "Field Mapping (JSON)",
        value=json.dumps(field_mapping, indent=2),
        height=300,
        key="biz_field_mapping",
    )

    st.divider()

    # Save
    if st.button("Save Settings", type="primary", key="btn_save_settings"):
        update_data = {"name": name, "timezone": timezone}

        if crm_url:
            update_data["crm_webhook_url"] = crm_url

        # Parse field mapping
        try:
            parsed_mapping = json.loads(mapping_json)
            update_data["field_mapping"] = parsed_mapping
        except json.JSONDecodeError:
            st.error("Invalid JSON in field mapping.")
            return

        try:
            client.update_business(update_data)
            st.success("Settings saved.")
        except Exception as e:
            st.error(f"Failed to save: {e}")
