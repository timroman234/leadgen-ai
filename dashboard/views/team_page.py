"""Team members management page."""

import pandas as pd
import streamlit as st

from dashboard.utils.api_client import get_client


def render():
    client = get_client()
    if not client:
        st.warning("API client not configured.")
        return

    st.markdown("### Team Members")

    try:
        members = client.list_team()
    except Exception as e:
        st.error(f"Failed to load team: {e}")
        return

    # Team table
    if members:
        rows = []
        for m in members:
            rows.append({
                "id": m["id"],
                "Name": m["name"],
                "Email": m["email"],
                "Role": m["role"].title(),
                "Score Range": f"{m['score_threshold_min']}–{m['score_threshold_max']}",
                "Active": "Yes" if m["is_active"] else "No",
            })

        df = pd.DataFrame(rows)
        st.dataframe(
            df.drop(columns=["id"]),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No team members. Add one below.")

    st.divider()

    # Edit / Deactivate
    if members:
        st.markdown("#### Edit Team Member")
        member_map = {f"{m['name']} ({m['email']})": m for m in members}
        selected = st.selectbox(
            "Select member",
            list(member_map.keys()),
            key="team_edit_selector",
        )

        if selected:
            member = member_map[selected]
            with st.form("edit_member_form"):
                name = st.text_input("Name", value=member["name"])
                email = st.text_input("Email", value=member["email"])
                role = st.selectbox(
                    "Role",
                    ["sdr", "closer", "manager"],
                    index=["sdr", "closer", "manager"].index(member["role"]) if member["role"] in ["sdr", "closer", "manager"] else 0,
                )
                c1, c2 = st.columns(2)
                with c1:
                    score_min = st.number_input("Min Score", 0, 100, member["score_threshold_min"])
                with c2:
                    score_max = st.number_input("Max Score", 0, 100, member["score_threshold_max"])
                is_active = st.checkbox("Active", value=member["is_active"])

                if st.form_submit_button("Update"):
                    try:
                        client.update_team_member(member["id"], {
                            "name": name,
                            "email": email,
                            "role": role,
                            "score_threshold_min": score_min,
                            "score_threshold_max": score_max,
                            "is_active": is_active,
                        })
                        st.success("Team member updated.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to update: {e}")

            if st.button("Deactivate Member", key="btn_deactivate_member"):
                try:
                    client.deactivate_team_member(member["id"])
                    st.success(f"{member['name']} deactivated.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to deactivate: {e}")

    st.divider()

    # Add new member
    st.markdown("#### Add Team Member")
    with st.form("add_member_form"):
        new_name = st.text_input("Name", key="new_member_name")
        new_email = st.text_input("Email", key="new_member_email")
        new_role = st.selectbox("Role", ["sdr", "closer", "manager"], key="new_member_role")
        nc1, nc2 = st.columns(2)
        with nc1:
            new_min = st.number_input("Min Score", 0, 100, 0, key="new_member_min")
        with nc2:
            new_max = st.number_input("Max Score", 0, 100, 100, key="new_member_max")

        if st.form_submit_button("Add Member"):
            if not new_name or not new_email:
                st.warning("Name and email are required.")
            else:
                try:
                    client.create_team_member({
                        "name": new_name,
                        "email": new_email,
                        "role": new_role,
                        "score_threshold_min": new_min,
                        "score_threshold_max": new_max,
                    })
                    st.success("Team member added.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to add: {e}")
