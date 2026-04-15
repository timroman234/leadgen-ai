"""Email configuration page."""

import streamlit as st

from dashboard.utils.api_client import get_client


def render():
    client = get_client()
    if not client:
        st.warning("API client not configured.")
        return

    st.markdown("### Email Configuration")

    try:
        business = client.get_business()
    except Exception as e:
        st.error(f"Failed to load business config: {e}")
        return

    email_config = business.get("email_config", {}) or {}
    current_provider = business.get("email_provider", "resend")

    # Provider selector
    provider = st.selectbox(
        "Email Provider",
        ["resend", "sendgrid", "smtp"],
        index=["resend", "sendgrid", "smtp"].index(current_provider) if current_provider in ["resend", "sendgrid", "smtp"] else 0,
        key="email_provider_select",
    )

    st.divider()

    # Provider-specific config
    st.markdown("#### Provider Settings")

    if provider == "resend":
        api_key = st.text_input(
            "Resend API Key",
            value=email_config.get("api_key", ""),
            type="password",
            key="resend_api_key",
        )
        new_config = {"api_key": api_key} if api_key else {}

    elif provider == "sendgrid":
        api_key = st.text_input(
            "SendGrid API Key",
            value=email_config.get("api_key", ""),
            type="password",
            key="sendgrid_api_key",
        )
        new_config = {"api_key": api_key} if api_key else {}

    elif provider == "smtp":
        host = st.text_input("SMTP Host", value=email_config.get("host", ""), key="smtp_host")
        port = st.number_input("SMTP Port", value=email_config.get("port", 587), key="smtp_port")
        username = st.text_input("Username", value=email_config.get("username", ""), key="smtp_user")
        password = st.text_input("Password", value=email_config.get("password", ""), type="password", key="smtp_pass")
        use_tls = st.checkbox("Use TLS", value=email_config.get("use_tls", True), key="smtp_tls")
        new_config = {
            "host": host,
            "port": port,
            "username": username,
            "password": password,
            "use_tls": use_tls,
        }

    st.divider()

    # From address
    st.markdown("#### Sender Settings")
    from_email = st.text_input(
        "From Email",
        value=email_config.get("from_email", ""),
        placeholder="leads@yourdomain.com",
        key="from_email",
    )
    from_name = st.text_input(
        "From Name",
        value=email_config.get("from_name", ""),
        placeholder="Your Company",
        key="from_name",
    )
    test_email_addr = st.text_input(
        "Test Email Address",
        value=email_config.get("test_email", ""),
        placeholder="you@example.com",
        key="test_email_addr",
    )

    if from_email:
        new_config["from_email"] = from_email
    if from_name:
        new_config["from_name"] = from_name
    if test_email_addr:
        new_config["test_email"] = test_email_addr

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Save Email Config", type="primary", key="btn_save_email"):
            try:
                client.update_business({
                    "email_provider": provider,
                    "email_config": new_config,
                })
                st.success("Email configuration saved.")
            except Exception as e:
                st.error(f"Failed to save: {e}")

    with col2:
        if st.button("Send Test Email", key="btn_test_email"):
            try:
                result = client.test_email()
                st.success(
                    f"Test email sent to {result.get('recipient', 'N/A')} "
                    f"via {result.get('provider', 'N/A')}."
                )
            except Exception as e:
                st.error(f"Test email failed: {e}")
