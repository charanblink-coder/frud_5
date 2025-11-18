import streamlit as st
import pandas as pd
import joblib
import numpy as np
import os
import re
import time
from datetime import datetime

# ------------------------------------
# CONFIG & CSS (FORCED DARK GLASS THEME)
# ------------------------------------
st.set_page_config(page_title="Credit Fraud Detection", page_icon="💳", layout="wide")

def load_custom_css():
    st.markdown("""
    <style>
        /* 1. FORCE BACKGROUND - Overrides default Streamlit Theme */
        [data-testid="stAppViewContainer"] {
            background: radial-gradient(circle at top left, #1e293b, #0f172a) !important;
            background-color: #0f172a !important;
        }
        
        /* 2. GLOBAL TEXT COLOR */
        h1, h2, h3, h4, h5, h6, p, label, span, div {
            color: #f8fafc !important;
            font-family: 'Segoe UI', sans-serif;
        }

        /* 3. GLASS CONTAINERS (Login & Forms) */
        .glass-container {
            background: rgba(255, 255, 255, 0.05);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 15px;
            padding: 30px;
            box-shadow: 0 4px 30px rgba(0, 0, 0, 0.1);
            margin-bottom: 20px;
        }

        /* 4. INPUT FIELDS - Force White Background for Visibility */
        div[data-testid="stTextInput"] input, div[data-testid="stNumberInput"] input {
            background-color: #ffffff !important;
            color: #000000 !important; /* Black text inside inputs */
            border-radius: 8px !important;
            border: 1px solid #ccc !important;
        }
        /* Label above inputs */
        div[data-testid="stTextInput"] label, div[data-testid="stNumberInput"] label {
            color: #cbd5e1 !important; /* Light grey label */
        }

        /* 5. BIG SELECTION BLOCKS (THE "CARDS") */
        /* Targets the buttons specifically inside the selection columns */
        div[data-testid="column"] .stButton button {
            height: 300px !important;
            width: 100% !important;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            background: rgba(255, 255, 255, 0.05) !important; /* Transparent */
            border: 1px solid rgba(255, 255, 255, 0.2) !important;
            border-radius: 20px !important;
            backdrop-filter: blur(10px) !important;
            transition: transform 0.3s, border 0.3s;
        }
        
        div[data-testid="column"] .stButton button:hover {
            border-color: #3b82f6 !important;
            transform: scale(1.02);
            background: rgba(255, 255, 255, 0.1) !important;
        }

        /* 6. STANDARD BUTTONS (Login/Back) */
        .stButton button {
            background-color: #2563eb;
            color: white !important;
            border: none;
            border-radius: 8px;
        }

        /* 7. TABS */
        .stTabs [data-baseweb="tab-list"] {
            background-color: rgba(255, 255, 255, 0.05);
            border-radius: 10px;
            padding: 5px;
        }
        .stTabs [data-baseweb="tab"] {
            color: #94a3b8 !important;
        }
        .stTabs [aria-selected="true"] {
            background-color: rgba(255, 255, 255, 0.1) !important;
            color: #ffffff !important;
            border-radius: 5px;
        }
        
        /* Navbar Style */
        .nav-bar {
            background: rgba(255, 255, 255, 0.05);
            padding: 15px;
            border-radius: 15px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 30px;
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
    </style>
    """, unsafe_allow_html=True)

# ------------------------------------
# HELPER: RERUN & MOCKING
# ------------------------------------
def safe_rerun():
    if hasattr(st, "rerun"): st.rerun()
    else: st.experimental_rerun()

def show_splash_screen():
    if "splash_shown" not in st.session_state:
        splash = st.empty()
        with splash.container():
            st.markdown("""
            <div style="height: 80vh; display: flex; flex-direction: column; justify-content: center; align-items: center;">
                <h1 style="font-size: 5rem;">🛡️</h1>
                <h1 style="font-size: 3rem;">SECURE GATEWAY</h1>
                <p>Initializing...</p>
            </div>
            """, unsafe_allow_html=True)
            time.sleep(2)
        splash.empty()
        st.session_state["splash_shown"] = True

def is_valid_luhn(card_number):
    card_number = re.sub(r'\D', '', card_number)
    if not card_number: return False
    n_digits = len(card_number)
    n_sum = 0
    is_second = False
    for i in range(n_digits - 1, -1, -1):
        d = int(card_number[i])
        if is_second: d = d * 2
        n_sum += d // 10
        n_sum += d % 10
        is_second = not is_second
    return n_sum % 10 == 0

def validate_expiry(expiry_str):
    try:
        if not re.match(r"^(0[1-9]|1[0-2])\/\d{2}$", expiry_str): return False, "Format MM/YY"
        exp_month, exp_year = map(int, expiry_str.split('/'))
        exp_year += 2000
        current_date = datetime.now()
        exp_date = datetime(exp_year, exp_month, 1)
        if exp_date < datetime(current_date.year, current_date.month, 1): return False, "Expired"
        return True, "Valid"
    except: return False, "Invalid Date"

class MockModel:
    def predict(self, data): return np.random.choice([0, 1], size=len(data), p=[0.95, 0.05])
    def predict_proba(self, data):
        n = len(data)
        p1 = np.random.uniform(0, 1, n)
        p0 = 1 - p1
        return np.column_stack((p0, p1))

# ------------------------------------
# 1. AUTHENTICATION PAGE
# ------------------------------------
def auth_page():
    c1, c2, c3 = st.columns([1, 1.2, 1])
    
    with c2:
        st.markdown("<br>", unsafe_allow_html=True)
        # Glass Container
        st.markdown('<div class="glass-container">', unsafe_allow_html=True)
        
        st.markdown("""
        <div style="text-align: center; margin-bottom: 20px;">
            <div style="font-size: 3rem;">💳</div>
            <h2>SYSTEM LOGIN</h2>
            <p style="color: #94a3b8 !important;">Authorized Access Only</p>
        </div>
        """, unsafe_allow_html=True)

        tab_login, tab_signup = st.tabs(["🔐 ACCESS", "📝 REGISTER"])

        with tab_login:
            st.markdown("<br>", unsafe_allow_html=True)
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="Enter ID")
                password = st.text_input("Password", type="password", placeholder="Enter Key")
                st.markdown("<br>", unsafe_allow_html=True)
                submitted = st.form_submit_button("AUTHENTICATE", use_container_width=True)

                if submitted:
                    users = st.session_state.get("users", {"admin": "1234"})
                    if username in users and users[username] == password:
                        st.session_state["logged_in"] = True
                        st.session_state["current_user"] = username
                        st.session_state["app_mode"] = "selection"
                        safe_rerun()
                    else:
                        st.error("⛔ Access Denied")

        with tab_signup:
            st.markdown("<br>", unsafe_allow_html=True)
            with st.form("signup_form"):
                email = st.text_input("Email")
                new_user = st.text_input("New Username")
                new_pass = st.text_input("New Password", type="password")
                confirm_pass = st.text_input("Confirm Password", type="password")
                st.markdown("<br>", unsafe_allow_html=True)
                register = st.form_submit_button("CREATE ID", use_container_width=True)

                if register:
                    if not email or not new_user or not new_pass: st.error("Missing fields")
                    elif new_pass != confirm_pass: st.error("Mismatch passwords")
                    elif "users" in st.session_state and new_user in st.session_state["users"]: st.error("Taken")
                    else:
                        if "users" not in st.session_state: st.session_state["users"] = {"admin": "1234"}
                        st.session_state["users"][new_user] = new_pass
                        st.success("✅ Created. Please Login.")

        st.markdown('</div>', unsafe_allow_html=True)

# ------------------------------------
# 2. SELECTION PAGE (Big Transparent Blocks)
# ------------------------------------
def selection_page():
    # Navbar
    st.markdown(f"""
    <div class="nav-bar">
        <div style="font-size: 1.2rem; font-weight: bold;">🛡️ FRAUD DETECTION SYSTEM</div>
        <div>User: <b>{st.session_state.get('current_user', 'Admin')}</b></div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<h3 style='text-align: center; margin-bottom: 40px;'>SELECT OPERATION MODE</h3>", unsafe_allow_html=True)

    # Custom Style just for this page's buttons
    st.markdown("""
    <style>
    /* Specific override for the two main buttons to make them HUGE blocks */
    div[data-testid="column"] .stButton button p {
        font-size: 24px !important;
        font-weight: bold !important;
    }
    </style>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="large")

    with col1:
        # Block 1
        if st.button("⚡\n\nREAL-TIME SCAN\n\nManual Checks", use_container_width=True):
            st.session_state["app_mode"] = "manual"
            safe_rerun()

    with col2:
        # Block 2
        if st.button("📂\n\nBATCH UPLOAD\n\nCSV Analysis", use_container_width=True):
            st.session_state["app_mode"] = "batch"
            safe_rerun()

    st.markdown("<br><br>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 0.5, 1])
    with c2:
        if st.button("🔒 LOGOUT", use_container_width=True):
            st.session_state["logged_in"] = False
            safe_rerun()

# ------------------------------------
# 3. MANUAL CHECK
# ------------------------------------
def instant_check_page(model, model_columns):
    st.markdown('<div class="nav-bar"><div>⚡ REAL-TIME SCANNER</div></div>', unsafe_allow_html=True)
    
    if st.button("⬅️ RETURN TO MENU"):
        st.session_state["app_mode"] = "selection"
        safe_rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="glass-container">', unsafe_allow_html=True)
    
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### 💳 Card Info")
        card_number = st.text_input("Card Number", max_chars=19)
        card_name = st.text_input("Holder Name")
        expiry = st.text_input("Expiry (MM/YY)", max_chars=5)
        cvv = st.text_input("CVV", type="password", max_chars=4)
    with c2:
        st.markdown("#### 💸 Transaction")
        amount = st.number_input("Amount ($)", value=100.0)
        time_val = st.number_input("Time (sec)", value=0)
    
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("SCAN NOW", use_container_width=True):
        with st.spinner("Scanning..."): time.sleep(1)
        
        errors = []
        if not is_valid_luhn(card_number): errors.append("Invalid Luhn Check")
        valid_date, msg = validate_expiry(expiry)
        if not valid_date: errors.append(msg)
        
        if errors:
            for e in errors: st.error(e)
        else:
            # AI Logic
            data = pd.DataFrame([{"Amount": amount, "Time_Hour": 0}]) # Simplified for mock
            # Align cols
            df_proc = pd.DataFrame(columns=model_columns)
            for c in model_columns: df_proc.loc[0, c] = 0
            df_proc["Amount"] = amount
            
            pred = model.predict(df_proc)[0]
            prob = model.predict_proba(df_proc)[0][1]
            
            if pred == 1:
                st.error(f"🚨 FRAUD DETECTED (Risk: {prob:.2%})")
            else:
                st.success(f"✅ SAFE (Risk: {prob:.2%})")
                st.balloons()

    st.markdown('</div>', unsafe_allow_html=True)

# ------------------------------------
# 4. BATCH CHECK
# ------------------------------------
def batch_upload_page(model, model_columns):
    st.markdown('<div class="nav-bar"><div>📂 BATCH ANALYSIS</div></div>', unsafe_allow_html=True)
    
    if st.button("⬅️ RETURN TO MENU"):
        st.session_state["app_mode"] = "selection"
        safe_rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="glass-container">', unsafe_allow_html=True)
    
    uploaded_file = st.file_uploader("Upload CSV", type=["csv"])
    if uploaded_file:
        data = pd.read_csv(uploaded_file)
        st.dataframe(data.head(), use_container_width=True)
        if st.button("RUN ANALYSIS", use_container_width=True):
            st.success("Analysis Complete (Mock)")
            st.balloons()
            
    st.markdown('</div>', unsafe_allow_html=True)

# ------------------------------------
# MAIN
# ------------------------------------
def main():
    load_custom_css()
    show_splash_screen()
    
    if "logged_in" not in st.session_state: st.session_state["logged_in"] = False
    if "app_mode" not in st.session_state: st.session_state["app_mode"] = "selection"
    if "users" not in st.session_state: st.session_state["users"] = {"admin": "1234"}

    try:
        model = joblib.load("fraud_model.joblib")
        model_columns = joblib.load("model_columns.joblib")
    except:
        model = MockModel()
        model_columns = ["Amount", "Time_Hour"]

    if not st.session_state["logged_in"]:
        auth_page()
    else:
        if st.session_state["app_mode"] == "selection": selection_page()
        elif st.session_state["app_mode"] == "manual": instant_check_page(model, model_columns)
        elif st.session_state["app_mode"] == "batch": batch_upload_page(model, model_columns)

if __name__ == "__main__":
    main()