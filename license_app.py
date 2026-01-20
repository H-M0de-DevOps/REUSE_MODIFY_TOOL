"""
Streamlit UI for license generation and user provisioning.
This wraps license_generator to avoid manual CLI use.
"""
import streamlit as st
import os
import json
from datetime import datetime, timedelta
from license_generator import generate_license, add_user

USERS_FILE = "users.json"

st.set_page_config(
    page_title="License Generator",
    page_icon="🔑",
    layout="centered"
)

st.title("🔑 License Generator")
st.caption("Create user accounts and license keys without touching the code.")

with st.form("license_form"):
    email = st.text_input("User Email", placeholder="user@example.com")
    password = st.text_input("Password", type="password")
    days = st.number_input("License duration (days)", min_value=1, max_value=3650, value=30, step=1)
    submitted = st.form_submit_button("Generate License")

if submitted:
    if not email or not password:
        st.error("Email and password are required.")
    else:
        try:
            key = generate_license(email)
            add_user(email, password, key, int(days))
            expiry = (datetime.now() + timedelta(days=int(days))).strftime("%d-%m-%Y")
            st.success("License generated and user added.")
            st.code(key, language="text")
            st.info(f"Expires on: {expiry}")
        except Exception as exc:
            st.error(f"Failed to generate license: {exc}")

st.markdown("---")

# Show current users (masked passwords)
if os.path.exists(USERS_FILE):
    try:
        with open(USERS_FILE, "r") as f:
            users = json.load(f)
        if users:
            st.subheader("Existing Users")
            for mail, data in users.items():
                expiry = data.get("license_expiry")
                expiry_display = expiry
                try:
                    expiry_display = datetime.fromisoformat(expiry).strftime("%d-%m-%Y") if expiry else "Not set"
                except Exception:
                    expiry_display = expiry or "Not set"
                st.write(f"• {mail} | Expires: {expiry_display}")
        else:
            st.caption("No users yet.")
    except Exception as exc:
        st.warning(f"Could not load users: {exc}")
else:
    st.caption("No users.json found yet. A new file will be created on first license generation.")
