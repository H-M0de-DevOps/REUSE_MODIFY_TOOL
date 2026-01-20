"""
Streamlit UI for license generation and user provisioning.
This wraps license_generator to avoid manual CLI use.
Centralized version - works with the backend server.
"""
import streamlit as st
import json
from datetime import datetime, timedelta
from license_generator import generate_license, add_user
import requests
import os

# Server configuration
SERVER_URL = os.getenv("REUSE_SERVER_URL", "http://localhost:5000")

st.set_page_config(
    page_title="License Generator",
    page_icon="🔑",
    layout="centered"
)

st.title("🔑 License Generator")
st.caption("Create user accounts and license keys without touching the code.")
st.info(f"📍 Server: {SERVER_URL}")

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
            # Generate license key
            key = generate_license(email)
            
            # Register user with centralized server
            try:
                response = requests.post(
                    f"{SERVER_URL}/verify-license",
                    json={
                        "email": email,
                        "license_key": key,
                        "days": int(days)
                    },
                    timeout=10
                )
                
                if response.status_code == 200:
                    st.success("✅ License generated and user activated on centralized server.")
                    expiry = (datetime.now() + timedelta(days=int(days))).strftime("%d-%m-%Y")
                    st.code(key, language="text")
                    st.info(f"Expires on: {expiry}")
                    st.success(f"User email: {email}")
                elif response.status_code == 404:
                    # User not found, try to register first
                    st.warning("User not found on server. Registering user first...")
                    reg_response = requests.post(
                        f"{SERVER_URL}/register",
                        json={
                            "email": email,
                            "password": password,
                            "pc_name": "Admin Console"
                        },
                        timeout=10
                    )
                    
                    if reg_response.status_code == 201:
                        # Now activate license
                        lic_response = requests.post(
                            f"{SERVER_URL}/verify-license",
                            json={
                                "email": email,
                                "license_key": key,
                                "days": int(days)
                            },
                            timeout=10
                        )
                        
                        if lic_response.status_code == 200:
                            st.success("✅ User registered and license activated on centralized server.")
                            expiry = (datetime.now() + timedelta(days=int(days))).strftime("%d-%m-%Y")
                            st.code(key, language="text")
                            st.info(f"Expires on: {expiry}")
                        else:
                            st.error("Failed to activate license")
                    else:
                        st.error("Failed to register user")
                else:
                    error_msg = response.json().get('message', 'Unknown error')
                    st.error(f"Server error: {error_msg}")
            
            except requests.exceptions.ConnectionError:
                st.error(f"❌ Cannot connect to server at {SERVER_URL}")
                st.error("Make sure the backend server is running:")
                st.code("python backend_server.py")
            except Exception as e:
                st.error(f"Error communicating with server: {str(e)}")
        
        except Exception as exc:
            st.error(f"Failed to generate license: {exc}")

st.markdown("---")

# Show current users from centralized server
st.subheader("Current Users on Server")

try:
    response = requests.get(
        f"{SERVER_URL}/users",
        timeout=10
    )
    
    if response.status_code == 200:
        data = response.json()
        users = data.get('users', [])
        total = data.get('total', 0)
        
        if users:
            st.success(f"Total users: {total}")
            
            # Create a more readable display
            for user in users:
                email = user.get('email')
                registered = user.get('registered_at', 'N/A')
                expiry = user.get('license_expiry', 'Not set')
                pc_name = user.get('created_from_pc', 'Unknown')
                
                # Parse dates for better display
                try:
                    reg_date = datetime.fromisoformat(registered).strftime("%d-%m-%Y %H:%M")
                except:
                    reg_date = registered
                
                try:
                    exp_date = datetime.fromisoformat(expiry).strftime("%d-%m-%Y")
                except:
                    exp_date = expiry
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.text(f"📧 {email}")
                with col2:
                    st.text(f"📅 {reg_date}")
                with col3:
                    st.text(f"⏰ {exp_date}")
                with col4:
                    st.text(f"💻 {pc_name}")
        else:
            st.caption("No users registered yet.")
    else:
        st.warning("Could not fetch users from server")

except requests.exceptions.ConnectionError:
    st.error(f"❌ Cannot connect to server at {SERVER_URL}")
    st.error("Make sure the backend server is running:")
    st.code("python backend_server.py")
except Exception as e:
    st.warning(f"Could not load users: {str(e)}")

st.markdown("---")
st.markdown("**How to run the backend server:**")
st.code("python backend_server.py")
st.caption("The server will run on http://localhost:5000")
