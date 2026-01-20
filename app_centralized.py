"""
Streamlit UI for Reuse Modify Tool
Provides a user-friendly interface with drag-and-drop file upload,
operation mode selection, and tolerance control.
With license protection and centralized backend.
"""
import streamlit as st
import os
import sys
import tempfile
from reuse_modify import process_excel
import time
import json
from datetime import datetime, timedelta
import requests
import socket

# Get the data directory - where session.json should be stored locally
def get_data_dir():
    """Get the directory for storing persistent local data files"""
    if getattr(sys, 'frozen', False):
        # Running as compiled executable - use install directory
        install_dir = os.path.dirname(sys.executable)
    else:
        # Running as script - use current working directory
        install_dir = os.getcwd()
    
    return install_dir

DATA_DIR = get_data_dir()
SESSION_FILE = os.path.join(DATA_DIR, "session.json")

# Server configuration
SERVER_URL = os.getenv("REUSE_SERVER_URL", "http://localhost:5000")

def get_pc_name():
    """Get the name of the current PC"""
    try:
        return socket.gethostname()
    except:
        return "Unknown"

# Remote user management functions (API calls to backend server)
def register_user(email, password):
    """Register a new user with the centralized server"""
    try:
        response = requests.post(
            f"{SERVER_URL}/register",
            json={
                "email": email,
                "password": password,
                "pc_name": get_pc_name()
            },
            timeout=10
        )
        data = response.json()
        if response.status_code == 201:
            return True, data.get('message', 'Registration successful')
        else:
            return False, data.get('message', 'Registration failed')
    except requests.exceptions.ConnectionError:
        return False, f"Cannot connect to server at {SERVER_URL}. Make sure the backend server is running."
    except Exception as e:
        return False, f"Registration error: {str(e)}"

def login_user(email, password):
    """Login user with the centralized server"""
    try:
        response = requests.post(
            f"{SERVER_URL}/login",
            json={"email": email, "password": password},
            timeout=10
        )
        data = response.json()
        if response.status_code == 200:
            return True, data
        else:
            return False, {"message": data.get('message', 'Login failed')}
    except requests.exceptions.ConnectionError:
        return False, {"message": f"Cannot connect to server at {SERVER_URL}. Make sure the backend server is running."}
    except Exception as e:
        return False, {"message": f"Login error: {str(e)}"}

def verify_license(email, license_key, days=30):
    """Verify license with the centralized server"""
    try:
        response = requests.post(
            f"{SERVER_URL}/verify-license",
            json={
                "email": email,
                "license_key": license_key,
                "days": days
            },
            timeout=10
        )
        data = response.json()
        if response.status_code == 200:
            return True, data
        else:
            return False, {"message": data.get('message', 'License verification failed')}
    except requests.exceptions.ConnectionError:
        return False, {"message": f"Cannot connect to server at {SERVER_URL}. Make sure the backend server is running."}
    except Exception as e:
        return False, {"message": f"License verification error: {str(e)}"}

def get_user_data(email):
    """Get user data from the centralized server"""
    try:
        response = requests.get(
            f"{SERVER_URL}/login",
            json={"email": email},
            timeout=10
        )
        data = response.json()
        if response.status_code == 200:
            return True, data.get('user', {})
        else:
            return False, {}
    except:
        return False, {}

# Page configuration
st.set_page_config(
    page_title="Reuse Modify Tool",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .upload-area {
        border: 2px dashed #1f77b4;
        border-radius: 10px;
        padding: 2rem;
        text-align: center;
        background-color: #f0f2f6;
    }
    .stButton>button {
        width: 100%;
        background-color: #1f77b4;
        color: white;
        font-weight: bold;
        border-radius: 5px;
        padding: 0.5rem 1rem;
    }
    .stButton>button:hover {
        background-color: #1565c0;
    }
    button[kind="secondary"] {
        background-color: #dc3545 !important;
        color: white !important;
    }
    button[kind="secondary"]:hover {
        background-color: #c82333 !important;
    }
    .info-box {
        background-color: #e8f1ff;
        color: #0b1e33;
        padding: 1rem;
        border-radius: 5px;
        border-left: 4px solid #1f77b4;
        margin: 1rem 0;
        line-height: 1.5;
    }
    .info-box strong {
        color: #0b1e33;
    }
    </style>
""", unsafe_allow_html=True)

def main():
    # Initialize session state variables
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'licensed' not in st.session_state:
        st.session_state.licensed = False
    if 'user_email' not in st.session_state:
        st.session_state.user_email = ''
    
    # Load persistent session from file
    if os.path.exists(SESSION_FILE):
        try:
            with open(SESSION_FILE, "r") as f:
                session_data = json.load(f)
            user_email = session_data.get("user_email")
            if user_email:
                st.session_state.authenticated = True
                st.session_state.user_email = user_email
                
                # Fetch user data from server to check license
                success, user_data = get_user_data(user_email)
                if success:
                    expiry_str = user_data.get("license_expiry")
                    if expiry_str:
                        try:
                            expiry = datetime.fromisoformat(expiry_str)
                            if datetime.now() <= expiry:
                                st.session_state.licensed = True
                            else:
                                # License expired
                                os.remove(SESSION_FILE)
                                st.session_state.authenticated = False
                        except ValueError:
                            os.remove(SESSION_FILE)
                            st.session_state.authenticated = False
        except Exception as e:
            # Corrupted session file, remove it
            if os.path.exists(SESSION_FILE):
                try:
                    os.remove(SESSION_FILE)
                except:
                    pass
    
    # Authentication
    if not st.session_state.authenticated:
        tab1, tab2 = st.tabs(["Login", "Register"])
        
        with tab1:
            st.title("🔐 Login")
            st.info(f"📍 Server: {SERVER_URL}")
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")
            if st.button("Login"):
                success, result = login_user(email, password)
                if success:
                    st.session_state.authenticated = True
                    st.session_state.user_email = email
                    # Save to session file
                    session_data = {
                        "authenticated": True,
                        "licensed": False,
                        "user_email": email
                    }
                    try:
                        with open(SESSION_FILE, "w") as f:
                            json.dump(session_data, f)
                    except Exception as e:
                        st.warning(f"Session save failed: {e}")
                    
                    # Check if license is valid
                    user_data = result.get('user', {})
                    expiry_str = user_data.get("license_expiry")
                    if expiry_str:
                        try:
                            expiry = datetime.fromisoformat(expiry_str)
                            if datetime.now() <= expiry:
                                st.session_state.licensed = True
                                session_data["licensed"] = True
                                try:
                                    with open(SESSION_FILE, "w") as f:
                                        json.dump(session_data, f)
                                except:
                                    pass
                                st.success("Login successful! Welcome back.")
                                st.rerun()
                            else:
                                st.success("Login successful! Please enter your license key (expired).")
                        except ValueError:
                            st.success("Login successful! Please enter your license key.")
                    else:
                        st.success("Login successful! Please enter your license key.")
                    st.rerun()
                else:
                    st.error(result.get('message', 'Login failed'))
        
        with tab2:
            st.title("📝 Register")
            st.info(f"📍 Server: {SERVER_URL}")
            reg_email = st.text_input("Email", key="reg_email")
            reg_password = st.text_input("Password", type="password", key="reg_password")
            pc_name_display = get_pc_name()
            st.caption(f"This PC: {pc_name_display}")
            if st.button("Register"):
                if reg_email and reg_password:
                    success, message = register_user(reg_email, reg_password)
                    if success:
                        st.success("✅ Registration successful! Your data is now on the centralized server. You can now login.")
                    else:
                        st.error(message)
                else:
                    st.error("Please fill all fields.")
        return
    
    if not st.session_state.licensed:
        st.title("🔑 License Verification")
        st.info(f"📍 Server: {SERVER_URL}")
        license_key = st.text_input("License Key", type="password")
        if st.button("Verify License"):
            success, result = verify_license(st.session_state.user_email, license_key)
            if success:
                expiry_str = result.get('expiry')
                if expiry_str:
                    expiry = datetime.fromisoformat(expiry_str)
                    st.session_state.licensed = True
                    # Update session file
                    try:
                        session_data = {
                            "authenticated": True,
                            "licensed": True,
                            "user_email": st.session_state.user_email
                        }
                        with open(SESSION_FILE, "w") as f:
                            json.dump(session_data, f)
                    except Exception as e:
                        st.warning(f"Session update failed: {e}")
                    st.success(f"License verified! Access granted until {expiry.strftime('%d-%m-%y')}.")
                    st.rerun()
                else:
                    st.error("Failed to verify license")
            else:
                st.error(result.get('message', 'Invalid license key. Contact the developer for a valid key.'))
        return
    
    # Main app content
    # Header
    st.markdown('<h1 class="main-header">📊 Reuse Modify Tool</h1>', unsafe_allow_html=True)
    
    # Sidebar for settings
    with st.sidebar:
        # User info section
        with st.expander("👤 User Account", expanded=False):
            user_info = f"**Logged in as:** {st.session_state.user_email}"
            success, user_data = get_user_data(st.session_state.user_email)
            if success:
                license_key = user_data.get("license")
                if license_key:
                    user_info += f" | **License key:** {license_key}"
                expiry_str = user_data.get("license_expiry")
                if expiry_str:
                    try:
                        expiry = datetime.fromisoformat(expiry_str)
                        user_info += f" | **License expires:** {expiry.strftime('%d-%m-%y')}"
                    except ValueError:
                        user_info += " | **License expiry:** Invalid format"
            st.write(user_info)
            st.caption(f"📍 PC Name: {get_pc_name()}")
            if st.button("Logout", key="logout_sidebar"):
                st.session_state.authenticated = False
                st.session_state.licensed = False
                st.session_state.user_email = None
                # Remove session file
                if os.path.exists(SESSION_FILE):
                    try:
                        os.remove(SESSION_FILE)
                    except Exception as e:
                        st.warning(f"Session file removal failed: {e}")
                st.rerun()
        
        st.markdown("---")
        st.header("⚙️ Settings")
        
        # Operation Mode Selection
        st.subheader("Operation Mode")
        operation_mode = st.radio(
            "Select operation mode:",
            ["Both (REUSE & MODIFY)", "REUSE Only", "MODIFY Only"],
            index=0,
            help="Choose whether to perform REUSE matching, MODIFY operations, or both"
        )
        
        # Tolerance Slider
        st.subheader("Kerf Cutting Tolerance")
        tolerance = st.slider(
            "Tolerance (mm):",
            min_value=0,
            max_value=100,
            value=10,
            step=1,
            help="Tolerance in millimeters for modify/cut operations (kerf cutting allowance)"
        )
        st.caption(f"Current tolerance: **{tolerance} mm**")
        
        # Cut Mode Selection
        st.subheader("Cut Mode")
        cut_mode = st.radio(
            "Select cut mode:",
            ["Both", "Length", "Width"],
            index=0,
            help="Length: Cut along length dimension\nWidth: Cut along width dimension\nBoth: Allow cuts in either direction"
        )
        
        st.markdown("---")
        st.markdown("### 📋 Instructions")
        st.markdown("""
        1. **Upload Excel File**: Drag and drop your Excel file with "New" and "Old" sheets
        2. **Select Mode**: Choose REUSE, MODIFY, or Both
        3. **Set Tolerance**: Adjust the kerf cutting tolerance (0-100 mm)
        4. **Choose Cut Mode**: Select Length, Width, or Both
        5. **Process**: Click the Process button to generate results
        6. **Download**: Download the processed output file
        """)
        
        st.markdown("---")
        st.markdown(f"**🌐 Server:** {SERVER_URL}")
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.header("📁 Upload Excel File")
        
        # File uploader with drag and drop
        uploaded_file = st.file_uploader(
            "Drag and drop your Excel file here, or click to browse",
            type=['xlsx', 'xls'],
            help="Upload an Excel file containing 'New' and 'Old' sheets"
        )
        
        if uploaded_file is not None:
            # Display file info
            file_details = {
                "Filename": uploaded_file.name,
                "FileType": uploaded_file.type,
                "FileSize": f"{uploaded_file.size / 1024:.2f} KB"
            }
            
            st.success(f"✅ File uploaded: **{uploaded_file.name}**")
            
            with st.expander("📄 File Details"):
                for key, value in file_details.items():
                    st.text(f"{key}: {value}")
    
    with col2:
        st.header("ℹ️ Information")
        st.markdown("""
        <div class="info-box">
        <strong>Required Excel Format:</strong><br>
        • File must contain Old & New sheet named-as compulsory<br>
        • Sheet named "New" with panel requirements<br>
        • Sheet named "Old" with inventory data<br>
        • The QTY must be separated to each single rows<br>
        • Must have Columns: Spec, WL, WR, CODE, LL, LR, QTY, UNIT, etc.
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div class="info-box">
        <strong>Operation Modes:</strong><br>
        • <strong>REUSE:</strong> Match panels as-is or with alternatives<br>
        • <strong>MODIFY:</strong> Cut/modify panels to fit requirements<br>
        • <strong>Both:</strong> Perform both operations
        </div>
        """, unsafe_allow_html=True)
    
    # Process button and logic
    if uploaded_file is not None:
        st.markdown("---")
        
        col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 1])
        
        with col_btn1:
            process_button = st.button("🚀 Process File", type="primary", use_container_width=True)
        
        with col_btn2:
            st.markdown("""
                <style>
                .stop-button button {
                    background-color: #dc3545 !important;
                    color: white !important;
                }
                .stop-button button:hover {
                    background-color: #c82333 !important;
                }
                </style>
            """, unsafe_allow_html=True)
            stop_button = st.button("⏹️ Stop Process", use_container_width=True, key="stop_btn")
        
        with col_btn3:
            if 'output_file_path' in st.session_state and os.path.exists(st.session_state.output_file_path):
                with open(st.session_state.output_file_path, 'rb') as f:
                    st.download_button(
                        label="📥 Download Results",
                        data=f.read(),
                        file_name=os.path.basename(st.session_state.output_file_path),
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
        
        if stop_button:
            st.session_state.stop_processing = True
            st.warning("⏹️ Processing stopped by user.")
        
        if process_button:
            st.session_state.stop_processing = False
            # Map UI operation mode to function parameter
            if operation_mode == "REUSE Only":
                op_mode = "REUSE Only"
            elif operation_mode == "MODIFY Only":
                op_mode = "MODIFY Only"
            else:  # Both
                op_mode = "Both"
            
            # Create temporary file for input
            with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp_input:
                tmp_input.write(uploaded_file.getvalue())
                tmp_input_path = tmp_input.name
            
            # Create temporary file for output
            with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp_output:
                tmp_output_path = tmp_output.name
            
            try:
                # Progress bar
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                def progress_callback(percent, message):
                    if st.session_state.get('stop_processing', False):
                        raise Exception("Processing stopped by user")
                    progress_bar.progress(percent / 100)
                    status_text.text(f"⏳ {message}")
                
                # Process the file
                status_text.text("🔄 Processing file...")
                process_excel(
                    tmp_input_path,
                    tmp_output_path,
                    progress_callback=progress_callback,
                    tolerance=tolerance,
                    cut_mode=cut_mode,
                    operation_mode=op_mode
                )
                
                # Store output file path in session state
                st.session_state.output_file_path = tmp_output_path
                
                # Success message
                st.success("✅ Processing completed successfully!")
                status_text.text("✅ Processing complete!")
                progress_bar.progress(100)
                
                # Show summary
                st.balloons()
                
                # Auto-download option
                with open(tmp_output_path, 'rb') as f:
                    st.download_button(
                        label="📥 Download Processed File",
                        data=f.read(),
                        file_name=f"processed_{uploaded_file.name}",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
                
            except Exception as e:
                st.error(f"❌ Error processing file: {str(e)}")
                st.exception(e)
            finally:
                # Clean up input temp file
                try:
                    os.unlink(tmp_input_path)
                except:
                    pass
    
    # Footer
    st.markdown("---")
    st.markdown(
        "<div style='text-align: center; color: #666; padding: 1rem;'>"
        "Reuse Modify Tool v2.0 | Develop By H_M-ode Loop"
        "</div>",
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    main()
