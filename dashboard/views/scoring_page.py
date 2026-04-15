"""Scoring configuration page — BANT weights, thresholds, signal points."""

import json

import streamlit as st

from dashboard.utils.api_client import get_client


def render():
    client = get_client()
    if not client:
        st.warning("API client not configured.")
        return

    st.markdown("### Scoring Configuration")

    try:
        business = client.get_business()
    except Exception as e:
        st.error(f"Failed to load business config: {e}")
        return

    config = business.get("scoring_config", {})

    # BANT Weights
    st.markdown("#### BANT Weights")
    st.caption("Weights must sum to 1.0. They will be auto-normalized on save.")

    weights = config.get("bant_weights", {})
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        w_budget = st.slider("Budget", 0.0, 1.0, weights.get("budget", 0.20), 0.05, key="w_budget")
    with col2:
        w_authority = st.slider("Authority", 0.0, 1.0, weights.get("authority", 0.25), 0.05, key="w_authority")
    with col3:
        w_need = st.slider("Need", 0.0, 1.0, weights.get("need", 0.30), 0.05, key="w_need")
    with col4:
        w_timeline = st.slider("Timeline", 0.0, 1.0, weights.get("timeline", 0.25), 0.05, key="w_timeline")

    raw_sum = w_budget + w_authority + w_need + w_timeline
    if raw_sum > 0:
        norm = {
            "budget": round(w_budget / raw_sum, 2),
            "authority": round(w_authority / raw_sum, 2),
            "need": round(w_need / raw_sum, 2),
            "timeline": round(w_timeline / raw_sum, 2),
        }
    else:
        norm = {"budget": 0.25, "authority": 0.25, "need": 0.25, "timeline": 0.25}

    st.caption(f"Normalized: B={norm['budget']}, A={norm['authority']}, N={norm['need']}, T={norm['timeline']}")

    st.divider()

    # Qualification Thresholds
    st.markdown("#### Qualification Thresholds")
    thresholds = config.get("qualification_thresholds", {})

    tc1, tc2, tc3 = st.columns(3)
    with tc1:
        t_hot = st.slider(
            "Hot (>=)", 0, 100, thresholds.get("hot", 75), key="t_hot",
        )
    with tc2:
        t_warm = st.slider(
            "Warm (>=)", 0, 100, thresholds.get("warm", 45), key="t_warm",
        )
    with tc3:
        t_cold = st.slider(
            "Cold (>=)", 0, 100, thresholds.get("cold", 20), key="t_cold",
        )

    if t_hot <= t_warm or t_warm <= t_cold:
        st.warning("Thresholds should be: Hot > Warm > Cold")

    st.divider()

    # Routing Strategy
    st.markdown("#### Routing Strategy")
    routing = config.get("routing_strategy", "round_robin")
    routing_choice = st.selectbox(
        "Strategy",
        ["round_robin", "threshold"],
        index=0 if routing == "round_robin" else 1,
        key="routing_strategy",
    )

    st.divider()

    # Live Preview
    st.markdown("#### Live Score Preview")
    st.caption("Paste a lead payload to preview the score breakdown.")
    preview_json = st.text_area(
        "Lead payload (JSON)",
        value='{"firstName":"Maria","lastName":"Garcia","email":"maria@acme.com","company_name":"Acme Corp","title":"VP of Operations","inquiry":"Need CRM before Q3. Budget approved."}',
        height=120,
        key="scoring_preview_json",
    )

    if st.button("Preview Score", key="btn_preview_score"):
        try:
            payload = json.loads(preview_json)
            # Submit as webhook and then fetch the lead detail
            result = client.submit_webhook(payload)
            if result:
                st.success(f"Lead submitted. ID: {result.get('lead_id', 'N/A')}")
                st.info("Check the Leads tab for the scored result (processing may take a moment).")
        except json.JSONDecodeError:
            st.error("Invalid JSON payload.")
        except Exception as e:
            st.error(f"Error: {e}")

    st.divider()

    # Save
    if st.button("Save Configuration", type="primary", key="btn_save_scoring"):
        new_config = {
            **config,
            "bant_weights": norm,
            "qualification_thresholds": {
                "hot": t_hot,
                "warm": t_warm,
                "cold": t_cold,
            },
            "routing_strategy": routing_choice,
        }

        try:
            client.update_business({"scoring_config": new_config})
            st.success("Scoring configuration saved.")
        except Exception as e:
            st.error(f"Failed to save: {e}")
