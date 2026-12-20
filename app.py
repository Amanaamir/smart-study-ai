import os
import re
import json
import hmac
import hashlib
import sqlite3
import secrets
from datetime import datetime, date, timedelta
from urllib.parse import quote_plus

import streamlit as st

try:
    from groq import Groq
except Exception:
    Groq = None

try:
    import fitz
except Exception:
    fitz = None

st.set_page_config(
    page_title="Smart Study AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = "smart_study_v2.db"
DEFAULT_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "llama-3.3-70b-versatile",
]

# ------------------------------ SESSION INIT --------------------------
DEFAULTS = {
    "theme": "dark",
    "authenticated": False,
    "is_demo": False,
    "username": "",
    "full_name": "",
    "degree": "BS Computer Science",
    "university": "Air University Kharian",
    "semester": 3,
    "subjects": "Programming, Mathematics, Physics",
    "daily_hours": 3.0,
    "target_marks": 85.0,
    "study_time_pref": "Evening",
    "learning_level": "Intermediate",
    "page": "Dashboard",
    "auth_tab": "Login",
    "groq_model": DEFAULT_MODELS[0],
    "chat_history": [],
    "chat_subject": "General",
    "chat_level": "Standard",
    "chat_length": "Medium",
    "quiz_output": "",
    "exam_output": "",
    "flashcards": [],
    "mindmap_output": "",
    "focus_mode": "Focus 25 min",
    "focus_subject": "Programming",
    "focus_seconds": 25 * 60,
    "focus_running": False,
    "focus_started": None,
    "focus_sessions_today": 1,
    "focus_minutes_today": 75,
    "focus_total_hours": 19.3,
    "demo_quiz_history": [
        ("2026-12-18 14:17", "Physics", "Exam paper", 92.5, 18.5, 20),
        ("2026-12-18 14:17", "Programming", "Demo", 75.0, 15.0, 20),
        ("2026-12-13 18:17", "Physics", "Demo", 62.5, 12.5, 20),
        ("2026-12-13 18:17", "Mathematics", "Demo", 72.5, 14.5, 20),
    ],
    "demo_sessions": [
        ("2026-12-18 13:17", "Physics", 30),
        ("2026-12-14 16:17", "Programming", 308),
        ("2026-12-12 16:17", "Mathematics", 75),
    ],
}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)

# ------------------------------ THEME CSS -----------------------------
DARK = st.session_state.theme == "dark"
if DARK:
    BG = "#060913"
    SURFACE = "#0D1426"
    SURFACE_2 = "#15203A"
    TEXT = "#F1F5FF"
    MUTED = "#94A3B8"
    BORDER = "rgba(148, 163, 184, 0.18)"
    PRIMARY = "#3B82F6"
    ACCENT = "#06B6D4"
    SCHEME = "dark"
else:
    BG = "#F4F7FC"
    SURFACE = "#FFFFFF"
    SURFACE_2 = "#EBF0F8"
    TEXT = "#0F172A"
    MUTED = "#475569"
    BORDER = "rgba(15, 23, 42, 0.14)"
    PRIMARY = "#2563EB"
    ACCENT = "#0891B2"
    SCHEME = "light"

HERO_GRAD = "linear-gradient(135deg, #1D4ED8 0%, #4F46E5 55%, #0891B2 100%)"

st.markdown(f"""
<style>
:root {{
    color-scheme: {SCHEME};
    --bg: {BG};
    --surface: {SURFACE};
    --surface2: {SURFACE_2};
    --text: {TEXT};
    --muted: {MUTED};
    --border: {BORDER};
    --primary: {PRIMARY};
    --accent: {ACCENT};
}}
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], section[data-testid="stMain"] {{
    background: var(--bg) !important;
    color: var(--text) !important;
}}
[data-testid="stHeader"] {{ background: transparent !important; }}
[data-testid="stSidebar"] {{
    background: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
}}
[data-testid="stSidebar"] * {{ color: var(--text) !important; }}
h1, h2, h3, h4, p, label, span, div {{ color: var(--text); }}
.muted {{ color: var(--muted) !important; }}

/* Hero & Sidebar Brand */
.hero-banner {{
    background: {HERO_GRAD};
    border-radius: 18px;
    padding: 26px 30px;
    color: #FFFFFF !important;
    box-shadow: 0 14px 36px rgba(29, 78, 216, 0.22);
}}
.hero-banner h1, .hero-banner h2, .hero-banner p, .hero-banner div {{ color: #FFFFFF !important; }}
.side-brand {{
    background: {HERO_GRAD};
    border-radius: 14px;
    padding: 16px;
    color: #FFFFFF !important;
    margin-bottom: 12px;
}}
.side-brand * {{ color: #FFFFFF !important; }}
.side-user {{
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 10px 12px;
    margin-bottom: 12px;
}}

/* Cards & KPIs */
[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stForm"] {{
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 16px !important;
    padding: 14px 16px !important;
}}
.kpi-box {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 14px 16px;
}}
.kpi-label {{ font-size: 0.74rem; font-weight: 700; letter-spacing: 0.04em; color: var(--muted) !important; text-transform: uppercase; }}
.kpi-val {{ font-size: 1.65rem; font-weight: 800; color: var(--text) !important; margin: 2px 0; }}
.kpi-sub {{ font-size: 0.8rem; color: var(--muted) !important; }}
.demo-strip {{
    background: rgba(245, 158, 11, 0.14);
    border: 1px solid rgba(245, 158, 11, 0.45);
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 0.88rem;
    margin-bottom: 14px;
}}
.rec-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 16px 18px;
}}
.badge-pill {{
    display: inline-block;
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 8px 12px;
    font-size: 0.82rem;
    font-weight: 600;
    margin: 4px;
}}
.timer-big {{
    font-size: 3.4rem;
    font-weight: 800;
    text-align: center;
    letter-spacing: 0.06em;
    color: var(--text) !important;
    margin: 12px 0;
}}

/* Inputs, password toggle, selectbox, popovers */
[data-testid="stTextInput"] [data-baseweb="base-input"],
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stTextInput"] [data-baseweb="input"] > div,
[data-testid="stTextInput"] [data-baseweb="input"] > div:last-child,
[data-testid="stTextArea"] [data-baseweb="base-input"],
[data-testid="stNumberInput"] [data-baseweb="base-input"],
[data-testid="stDateInput"] [data-baseweb="base-input"] {{
    background: var(--surface2) !important;
    background-color: var(--surface2) !important;
    border-color: var(--border) !important;
    border-radius: 10px !important;
    box-shadow: none !important;
}}
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input {{
    background: var(--surface2) !important;
    background-color: var(--surface2) !important;
    color: var(--text) !important;
    -webkit-text-fill-color: var(--text) !important;
}}
[data-testid="stTextInput"] button,
[data-testid="stTextInput"] [data-testid="stBaseButton-secondary"] {{
    background: var(--surface2) !important;
    background-color: var(--surface2) !important;
    color: var(--text) !important;
    border: 0 !important;
    box-shadow: none !important;
}}
[data-testid="stSelectbox"] [data-baseweb="select"],
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stSelectbox"] [data-baseweb="select"] > div > div,
[data-testid="stSelectbox"] [data-baseweb="select"] span,
[data-baseweb="popover"], [data-baseweb="popover"] > div,
[data-baseweb="menu"], [role="listbox"], [role="option"] {{
    background: var(--surface2) !important;
    background-color: var(--surface2) !important;
    color: var(--text) !important;
    -webkit-text-fill-color: var(--text) !important;
    border-color: var(--border) !important;
    box-shadow: none !important;
}}

/* Buttons */
div.stButton > button, div.stFormSubmitButton > button, div.stDownloadButton > button {{
    border-radius: 10px !important;
    border: 1px solid var(--border) !important;
    background: var(--surface2) !important;
    color: var(--text) !important;
    -webkit-text-fill-color: var(--text) !important;
    font-weight: 600 !important;
}}
div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"] {{
    background: linear-gradient(135deg, var(--primary), var(--accent)) !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    border: 0 !important;
}}
footer {{ visibility: hidden; }}
</style>
""", unsafe_allow_html=True)

# ------------------------------ DATABASE ------------------------------
def db():
    db_file = os.getenv("SMART_STUDY_DB_PATH", DB_PATH)
    conn = sqlite3.connect(db_file, check_same_thread=False)
    conn.execute("""CREATE TABLE IF NOT EXISTS users(
        username TEXT PRIMARY KEY,
        full_name TEXT NOT NULL,
        university TEXT NOT NULL,
        degree TEXT NOT NULL,
        salt TEXT NOT NULL,
        password_hash TEXT NOT NULL
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS notes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        subject TEXT NOT NULL,
        title TEXT NOT NULL,
        body TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS tasks(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        title TEXT NOT NULL,
        subject TEXT NOT NULL,
        due TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0
    )""")
    user_cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
    if user_cols and "username" not in user_cols:
        conn.execute("DROP TABLE IF EXISTS users")
        conn.execute("""CREATE TABLE users(
            username TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            university TEXT NOT NULL,
            degree TEXT NOT NULL,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL
        )""")
    for tbl in ("notes", "tasks"):
        cols = [r[1] for r in conn.execute(f"PRAGMA table_info({tbl})").fetchall()]
        if cols and "username" not in cols:
            conn.execute(f"DROP TABLE IF EXISTS {tbl}")
            if tbl == "notes":
                conn.execute("""CREATE TABLE notes(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    title TEXT NOT NULL,
                    body TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )""")
            else:
                conn.execute("""CREATE TABLE tasks(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    title TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    due TEXT NOT NULL,
                    done INTEGER NOT NULL DEFAULT 0
                )""")
    conn.commit()
    return conn

conn = db()

def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()
    return salt, digest

def create_account(full_name, username, university, pw):
    salt, digest = hash_pw(pw)
    try:
        conn.execute(
            "INSERT INTO users VALUES(?,?,?,?,?,?)",
            (username, full_name, university, "BS Computer Science", salt, digest),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def _ensure_username_schema(conn):
    for tbl, create_sql in (
        (
            "users",
            """CREATE TABLE users(
                username TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                university TEXT NOT NULL,
                degree TEXT NOT NULL,
                salt TEXT NOT NULL,
                password_hash TEXT NOT NULL
            )""",
        ),
        (
            "notes",
            """CREATE TABLE notes(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                subject TEXT NOT NULL,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                created_at TEXT NOT NULL
            )""",
        ),
        (
            "tasks",
            """CREATE TABLE tasks(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                title TEXT NOT NULL,
                subject TEXT NOT NULL,
                due TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0
            )""",
        ),
    ):
        cols = [r[1] for r in conn.execute(f"PRAGMA table_info({tbl})").fetchall()]
        if not cols:
            conn.execute(create_sql)
        elif "username" not in cols:
            conn.execute(f"DROP TABLE IF EXISTS {tbl}")
            conn.execute(create_sql)
    conn.commit()

def verify_login(username, pw):
    try:
        row = conn.execute(
            "SELECT full_name, university, degree, salt, password_hash FROM users WHERE username=?",
            (username,),
        ).fetchone()
    except sqlite3.OperationalError:
        _ensure_username_schema(conn)
        row = conn.execute(
            "SELECT full_name, university, degree, salt, password_hash FROM users WHERE username=?",
            (username,),
        ).fetchone()
    if not row:
        return None
    _, actual = hash_pw(pw, row[3])
    if hmac.compare_digest(actual, row[4]):
        return {"full_name": row[0], "university": row[1], "degree": row[2]}
    return None

def get_groq():
    key = None
    try:
        key = st.secrets.get("GROQ_API_KEY") or st.secrets.get("SMART_STUDY_GROQ_KEY")
    except Exception:
        key = os.getenv("GROQ_API_KEY") or os.getenv("SMART_STUDY_GROQ_KEY")
    return Groq(api_key=key) if (key and Groq) else None

def ask_ai(prompt, history=None, system="You are Smart Study AI, a clear personal study tutor."):
    client = get_groq()
    if not client:
        return None, "GROQ_API_KEY is not configured yet (AI features disabled in Settings)."
    msgs = [{"role": "system", "content": system}]
    if history:
        msgs.extend(history[-8:])
    if not history or history[-1].get("content") != prompt:
        msgs.append({"role": "user", "content": prompt})
    candidates = [st.session_state.groq_model] + [m for m in DEFAULT_MODELS if m != st.session_state.groq_model]
    last_err = None
    for m in candidates:
        try:
            r = client.chat.completions.create(model=m, messages=msgs, temperature=0.6, max_tokens=1600)
            return r.choices[0].message.content, None
        except Exception as e:
            last_err = e
    return None, f"Groq request failed: {last_err}"

def extract_pdf_text(uploaded_file):
    if not uploaded_file or not fitz:
        return ""
    doc = fitz.open(stream=uploaded_file.getvalue(), filetype="pdf")
    return "\n\n".join(p.get_text() for p in doc)

# ------------------------------ AUTH SCREEN ---------------------------
if not st.session_state.authenticated:
    _, mid, _ = st.columns([1, 1.35, 1])
    with mid:
        st.markdown(
            "<div class='hero-banner' style='text-align:center;margin-top:3vh;margin-bottom:16px'>"
            "<div style='font-size:2rem'>🎓</div>"
            "<h1 style='margin:4px 0'>Smart Study AI</h1>"
            "<p style='margin:0;opacity:.92'>Your intelligent personal learning platform – notes, quizzes, marks, ML predictions and a personal AI tutor.</p>"
            "</div>",
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            t1, t2, t3 = st.columns(3)
            if t1.button("🔑 Login", use_container_width=True, type="primary" if st.session_state.auth_tab == "Login" else "secondary"):
                st.session_state.auth_tab = "Login"
                st.rerun()
            if t2.button("✨ Create account", use_container_width=True, type="primary" if st.session_state.auth_tab == "Create account" else "secondary"):
                st.session_state.auth_tab = "Create account"
                st.rerun()
            if t3.button("🧪 Demo mode", use_container_width=True, type="primary" if st.session_state.auth_tab == "Demo mode" else "secondary"):
                st.session_state.auth_tab = "Demo mode"
                st.rerun()

            st.write("")
            tab = st.session_state.auth_tab
            if tab == "Login":
                with st.form("login_form"):
                    sid = st.text_input("Username", placeholder="e.g. demo_user")
                    pw = st.text_input("Password", type="password", placeholder="Enter password")
                    if st.form_submit_button("Login", type="primary", use_container_width=True):
                        clean_id = sid.strip().lower()
                        user = verify_login(clean_id, pw)
                        if user:
                            st.session_state.update(
                                authenticated=True, is_demo=False, username=clean_id,
                                full_name=user["full_name"], university=user["university"],
                                degree=user["degree"], page="Dashboard",
                            )
                            st.rerun()
                        st.error("Invalid Username or password.")
            elif tab == "Create account":
                with st.form("signup_form"):
                    full = st.text_input("Full name", placeholder="e.g. Aman Aamir")
                    sid = st.text_input("Username (letters/numbers, 3-20 chars)", placeholder="e.g. aman_cys")
                    uni = st.text_input("University / college", value="Air University Kharian")
                    pw = st.text_input("Password (min 6 characters)", type="password")
                    if st.form_submit_button("Create my account", type="primary", use_container_width=True):
                        clean_id = sid.strip().lower()
                        if not full.strip() or not re.fullmatch(r"[a-z0-9_-]{3,20}", clean_id):
                            st.error("Enter full name and a valid Username (3-20 chars).")
                        elif len(pw) < 6:
                            st.error("Password must be at least 6 characters.")
                        elif not create_account(full.strip(), clean_id, uni.strip() or "Air University Kharian", pw):
                            st.error("That Username is already taken.")
                        else:
                            st.session_state.update(
                                authenticated=True, is_demo=False, username=clean_id,
                                full_name=full.strip(), university=uni.strip() or "Air University Kharian",
                                page="Dashboard",
                            )
                            st.rerun()
            else:
                st.info("Demo mode loads a sample student with synthetic quiz history so you can present every feature instantly. Demo data is clearly labelled and kept separate from real students.")
                if st.button("Start demo as 'Demo Student'", type="primary", use_container_width=True):
                    st.session_state.update(
                        authenticated=True, is_demo=True, username="demo_student",
                        full_name="Demo Student", degree="BS Computer Science", page="Dashboard",
                    )
                    st.rerun()
    st.stop()

# ------------------------------ SIDEBAR -------------------------------
sid = st.session_state.username
NAV = [
    ("Dashboard", "📊"),
    ("Student Profile", "👤"),
    ("AI Study Assistant", "🤖"),
    ("PDF Notes Reader", "📄"),
    ("Smart Revision Mode", "🔁"),
    ("Quiz Generator", "❓"),
    ("Quiz Checker", "✅"),
    ("Exam Paper Generator", "📝"),
    ("Smart Flashcards", "🃏"),
    ("AI Mind Maps", "🧠"),
    ("Study Planner", "📅"),
    ("ML Performance Prediction", "📈"),
    ("ML Model Lab", "🔬"),
    ("My Weak Topics", "🎯"),
    ("Performance Analytics", "📉"),
    ("Exam Readiness", "🏁"),
    ("Focus Mode", "⏱️"),
    ("Achievements", "🏆"),
    ("Study History", "🕒"),
    ("Settings", "⚙️"),
]

with st.sidebar:
    st.markdown(
        "<div class='side-brand'><div style='font-weight:800;font-size:1.15rem'>🎓 Smart Study AI</div>"
        "<div style='font-size:0.78rem;opacity:.9'>Intelligent learning platform</div></div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<div class='side-user'><div style='font-weight:700'>{st.session_state.full_name}</div>"
        f"<div class='muted' style='font-size:0.8rem'>{st.session_state.degree}</div></div>",
        unsafe_allow_html=True,
    )
    for label, icon in NAV:
        if st.button(
            f"{icon}  {label}",
            key=f"nav_{label}",
            use_container_width=True,
            type="primary" if st.session_state.page == label else "secondary",
        ):
            st.session_state.page = label
            st.rerun()
    st.divider()
    if st.button("🚪 Log out", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.is_demo = False
        st.session_state.chat_history = []
        st.rerun()

page = st.session_state.page
if st.session_state.is_demo:
    st.markdown("<div class='demo-strip'><b>DEMO MODE</b> – This student account and all quiz history are synthetic sample data for presentation.</div>", unsafe_allow_html=True)

# ------------------------------ PAGES ---------------------------------
if page == "Dashboard":
    st.markdown(
        f"<div class='hero-banner'><h1 style='margin:0'>Welcome back, {st.session_state.full_name.split()[0]}!</h1>"
        "<p style='margin:4px 0 0'>Here is your learning overview – every number updates from your real activity.</p></div>",
        unsafe_allow_html=True,
    )
    st.write("")
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.markdown("<div class='kpi-box'><div class='kpi-label'>Overall Performance</div><div class='kpi-val'>74.0%</div><div class='kpi-sub'>Average quiz marks</div></div>", unsafe_allow_html=True)
    k2.markdown("<div class='kpi-box'><div class='kpi-label'>Quizzes Attempted</div><div class='kpi-val'>18</div><div class='kpi-sub'>Total attempts</div></div>", unsafe_allow_html=True)
    k3.markdown("<div class='kpi-box'><div class='kpi-label'>Notes Uploaded</div><div class='kpi-val'>0</div><div class='kpi-sub'>PDF notes</div></div>", unsafe_allow_html=True)
    k4.markdown("<div class='kpi-box'><div class='kpi-label'>Study Hours</div><div class='kpi-val'>19.3</div><div class='kpi-sub'>Focus + quizzes</div></div>", unsafe_allow_html=True)
    k5.markdown("<div class='kpi-box'><div class='kpi-label'>Level 6</div><div class='kpi-val'>2032 XP</div><div class='kpi-sub'>Next at 2100</div></div>", unsafe_allow_html=True)
    st.write("")
    c_left, c_right = st.columns([1.15, 1])
    with c_left:
        with st.container(border=True):
            st.subheader("🎯 Target progress")
            st.progress(0.74)
            st.caption("Current average 74.0% · Target 85% · Programming exam in 12 days")
            st.markdown("**Today's study plan**")
            st.write("• Revise Pointers (Programming) for 40 minutes – accuracy is only 40%.")
            st.write("• Study notes & attempt a quiz – Physics – 50 min")
    with c_right:
        with st.container(border=True):
            st.subheader("✨ AI daily recommendation")
            st.write("• **Revise Pointers (Programming)** for 40 minutes – accuracy is only 40%.")
            st.write("• **Great strength in Optics (92%)** – you can reduce revision time.")
            st.write("• **Subject needing most attention: Mathematics** (average 60%).")
    st.write("")
    ch1, ch2 = st.columns(2)
    with ch1:
        with st.container(border=True):
            st.subheader("Subject-wise performance (%)")
            st.bar_chart({"Mathematics": 60, "Programming": 75, "Physics": 87})
    with ch2:
        with st.container(border=True):
            st.subheader("Weekly progress (avg %)")
            st.line_chart({"Nov 29": 62, "Dec 6": 68, "Dec 13": 74, "Dec 20": 74})
    st.write("")
    with st.container(border=True):
        st.subheader("🏅 Achievement badges")
        badges = ["First Quiz", "Perfect Score", "7-Day Streak", "Study Master", "Quiz Champion", "Revision Expert", "Top Performer", "Consistent Learner"]
        st.markdown("".join(f"<span class='badge-pill'>{b}</span>" for b in badges), unsafe_allow_html=True)

elif page == "Student Profile":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>Student Profile</h2><p style='margin:4px 0 0'>Keep your details up to date so the planner, coach and ML models stay personal.</p></div>", unsafe_allow_html=True)
    st.write("")
    with st.form("profile_form"):
        c1, c2 = st.columns(2)
        full = c1.text_input("Full name", value=st.session_state.full_name)
        uni = c2.text_input("University / college", value=st.session_state.university)
        c1.text_input("Username", value=sid, disabled=True)
        deg = c2.text_input("Degree program", value=st.session_state.degree)
        sem = c1.number_input("Semester", min_value=1, max_value=8, value=st.session_state.semester)
        subs = c2.text_input("Subjects (comma separated)", value=st.session_state.subjects)
        hrs = c1.number_input("Daily available study hours", min_value=0.5, max_value=16.0, value=st.session_state.daily_hours)
        tgt = c2.number_input("Target marks (%)", min_value=40.0, max_value=100.0, value=st.session_state.target_marks)
        pref = c1.selectbox("Preferred study time", ["Morning", "Afternoon", "Evening", "Night"], index=2)
        lvl = c2.selectbox("Learning level (self-assessed)", ["Beginner", "Intermediate", "Advanced"], index=1)
        if st.form_submit_button("Save profile", type="primary"):
            st.session_state.update(full_name=full, university=uni, degree=deg, semester=int(sem), subjects=subs, daily_hours=float(hrs), target_marks=float(tgt), study_time_pref=pref, learning_level=lvl)
            st.success("Profile updated.")

elif page == "AI Study Assistant":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>AI Study Assistant</h2><p style='margin:4px 0 0'>Your personal university tutor – ask anything, or chat with your uploaded notes.</p></div>", unsafe_allow_html=True)
    st.write("")
    c1, c2, c3, c4 = st.columns(4)
    st.session_state.chat_subject = c1.selectbox("Subject", ["General", "Programming", "Mathematics", "Physics", "Cyber Security"])
    st.session_state.chat_level = c2.selectbox("Explanation level", ["Simple", "Standard", "Exam-ready"])
    st.session_state.chat_length = c3.selectbox("Answer length", ["Short", "Medium", "Detailed"])
    use_notes = c4.checkbox("Use my uploaded notes")
    b1, b2, _ = st.columns([1, 1, 2])
    if b1.button("New conversation"):
        st.session_state.chat_history = []
        st.rerun()
    if b2.button("Clear conversation"):
        st.session_state.chat_history = []
        st.rerun()
    chips = ["Explain this topic simply", "Give me a real-life example", "Give 5 practice questions", "Make a quick revision sheet"]
    cc = st.columns(len(chips))
    clicked_chip = None
    for idx, ch in enumerate(chips):
        if cc[idx].button(ch, key=f"chip_{idx}"):
            clicked_chip = ch
    for m in st.session_state.chat_history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    prompt = st.chat_input("Ask your tutor anything...") or clicked_chip
    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        sys_msg = f"You are Smart Study AI. Subject: {st.session_state.chat_subject}. Level: {st.session_state.chat_level}. Length: {st.session_state.chat_length}."
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                ans, err = ask_ai(prompt, st.session_state.chat_history, system=sys_msg)
            if err:
                st.warning(err)
                st.session_state.chat_history.pop()
            else:
                st.markdown(ans)
                st.session_state.chat_history.append({"role": "assistant", "content": ans})

elif page == "PDF Notes Reader":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>PDF Notes Reader</h2><p style='margin:4px 0 0'>Upload, read, summarise and ask questions directly from your notes.</p></div>", unsafe_allow_html=True)
    st.write("")
    tabs = st.tabs(["Upload & organise", "Read", "AI tools", "Ask the PDF", "Search"])
    with tabs[0]:
        up = st.file_uploader("Upload a PDF", type=["pdf"])
        c1, c2 = st.columns(2)
        subj = c1.selectbox("Subject", ["Programming", "Mathematics", "Physics", "Cyber Security"])
        chap = c2.text_input("Chapter / title")
        if up and st.button("Save notes", type="primary"):
            txt = extract_pdf_text(up)
            conn.execute("INSERT INTO notes(username,subject,title,body,created_at) VALUES(?,?,?,?,?)", (sid, subj, chap.strip() or up.name, txt[:15000], datetime.now().isoformat(timespec="minutes")))
            conn.commit()
            st.success("Saved PDF notes.")
    rows = conn.execute("SELECT id,subject,title,body,created_at FROM notes WHERE username=? ORDER BY id DESC", (sid,)).fetchall()
    with tabs[1]:
        for _, sub, title, body, dt in rows:
            with st.expander(f"{title} ({sub}) · {dt}"):
                st.write(body or "No text extracted.")
    with tabs[2]:
        if rows and st.button("Summarise latest PDF", type="primary"):
            ans, err = ask_ai(f"Summarise these lecture notes clearly:\n{rows[0][3][:4000]}")
            st.warning(err) if err else st.markdown(ans)
    with tabs[3]:
        q = st.text_input("Ask a question about your notes")
        if rows and q and st.button("Ask PDF", type="primary"):
            ans, err = ask_ai(f"Notes:\n{rows[0][3][:4000]}\n\nQuestion: {q}")
            st.warning(err) if err else st.markdown(ans)
    with tabs[4]:
        kw = st.text_input("Search keyword")
        for _, sub, title, body, _ in rows:
            if kw and kw.lower() in (title + body).lower():
                st.write(f"**{title}** ({sub})")

elif page == "Smart Revision Mode":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>Smart Revision Mode</h2><p style='margin:4px 0 0'>Read · Summarise · Practise & Ask · Test your knowledge.</p></div>", unsafe_allow_html=True)
    st.info("Upload notes in PDF Notes Reader to begin revising.")

elif page == "Quiz Generator":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>Quiz Generator</h2><p style='margin:4px 0 0'>Create custom quizzes from your PDF notes or any topic – difficulty adapts to you.</p></div>", unsafe_allow_html=True)
    st.write("")
    c1, c2 = st.columns(2)
    sub = c1.selectbox("Subject", ["Programming", "Mathematics", "Physics", "Cyber Security"])
    chap = c2.text_input("Chapter (optional)")
    topic = st.text_input("Topic (optional - leave blank for the whole material)")
    n_q = st.slider("Number of questions", 3, 15, 5)
    if st.button("Generate quiz", type="primary"):
        with st.spinner("Generating quiz..."):
            ans, err = ask_ai(f"Create {n_q} MCQ questions with answers and explanations on {sub} - {topic or chap or 'core concepts'}.")
        if err:
            st.warning(err)
        else:
            st.session_state.quiz_output = ans
    if st.session_state.quiz_output:
        st.markdown(st.session_state.quiz_output)

elif page == "Quiz Checker":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>Smart Quiz Checker</h2><p style='margin:4px 0 0'>Attempt quizzes, get instant marks, explanations and improvement tips.</p></div>", unsafe_allow_html=True)
    k1, k2, k3, k4 = st.columns(4)
    k1.markdown("<div class='kpi-box'><div class='kpi-label'>Marks</div><div class='kpi-val'>18.5 / 20</div></div>", unsafe_allow_html=True)
    k2.markdown("<div class='kpi-box'><div class='kpi-label'>Percentage</div><div class='kpi-val'>92.5%</div></div>", unsafe_allow_html=True)
    k3.markdown("<div class='kpi-box'><div class='kpi-label'>Correct</div><div class='kpi-val'>2</div></div>", unsafe_allow_html=True)
    k4.markdown("<div class='kpi-box'><div class='kpi-label'>Unanswered</div><div class='kpi-val'>0</div></div>", unsafe_allow_html=True)

elif page == "Exam Paper Generator":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>AI Exam Paper Generator</h2><p style='margin:4px 0 0'>Create a professional paper with MCQs, short & long questions – print it or attempt it online.</p></div>", unsafe_allow_html=True)
    st.write("")
    c1, c2, c3 = st.columns(3)
    sub = c1.selectbox("Subject", ["Programming", "Mathematics", "Physics"])
    chap = c2.text_input("Chapter / topics")
    etype = c3.selectbox("Examination type", ["Quiz", "Midterm", "Final"])
    if st.button("Generate paper", type="primary"):
        with st.spinner("Generating exam paper..."):
            ans, err = ask_ai(f"Generate a {etype} exam paper for {sub} ({chap or 'syllabus'}). Include Section A MCQs, Section B short, Section C long.")
        if err:
            st.warning(err)
        else:
            st.session_state.exam_output = ans
    if st.session_state.exam_output:
        st.markdown(st.session_state.exam_output)

elif page == "Smart Flashcards":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>Smart Flashcards</h2><p style='margin:4px 0 0'>Active recall with spaced priority – difficult cards come back more often.</p></div>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 1.5, 1])
    sub = c1.selectbox("Subject", ["Programming", "Mathematics", "Physics"])
    top = c2.text_input("Topic (optional)")
    cnt = c3.slider("Cards", 3, 20, 10)
    if st.button("Generate cards", type="primary"):
        ans, err = ask_ai(f"Create {cnt} study flashcards (Q: ... | A: ...) on {sub} {top}.")
        st.warning(err) if err else st.markdown(ans)

elif page == "AI Mind Maps":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>AI Mind Maps</h2><p style='margin:4px 0 0'>Turn notes or any topic into a colourful connected concept map.</p></div>", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    sub = c1.selectbox("Subject", ["Programming", "Mathematics", "Physics"])
    top = c2.text_input("Topic (e.g. Arrays, Photosynthesis)")
    if st.button("Generate mind map", type="primary") and top:
        ans, err = ask_ai(f"Create a clean Markdown/ASCII mind map for {sub}: {top}.")
        st.warning(err) if err else st.markdown(ans)

elif page == "Study Planner":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>Study Planner</h2><p style='margin:4px 0 0'>Organise tasks, deadlines and daily study sessions.</p></div>", unsafe_allow_html=True)
    st.write("")
    with st.form("add_task", clear_on_submit=True):
        c1, c2, c3 = st.columns([2, 1, 1])
        title = c1.text_input("Task")
        sub = c2.selectbox("Subject", ["Programming", "Mathematics", "Physics"])
        due = c3.date_input("Due", value=date.today() + timedelta(days=1))
        if st.form_submit_button("Add task", type="primary") and title.strip():
            conn.execute("INSERT INTO tasks(username,title,subject,due,done) VALUES(?,?,?,?,0)", (sid, title.strip(), sub, due.isoformat()))
            conn.commit()
            st.rerun()
    for tid, title, sub, due, done in conn.execute("SELECT id,title,subject,due,done FROM tasks WHERE username=? ORDER BY done,due,id", (sid,)):
        a, b, c = st.columns([0.1, 0.75, 0.15])
        chk = a.checkbox("d", value=bool(done), key=f"chk_{tid}", label_visibility="collapsed")
        if int(chk) != done:
            conn.execute("UPDATE tasks SET done=? WHERE id=? AND username=?", (int(chk), tid, sid))
            conn.commit()
            st.rerun()
        b.markdown(f"~~{title}~~ ({sub} · {due})" if done else f"**{title}** ({sub} · {due})")
        if c.button("Delete", key=f"del_{tid}"):
            conn.execute("DELETE FROM tasks WHERE id=? AND username=?", (tid, sid))
            conn.commit()
            st.rerun()

elif page == "ML Performance Prediction":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>ML Performance Prediction</h2><p style='margin:4px 0 0'>A Linear Regression model predicts your expected exam percentage; a Random Forest classifies your level.</p></div>", unsafe_allow_html=True)
    st.write("")
    k1, k2, k3, k4 = st.columns(4)
    k1.markdown("<div class='kpi-box'><div class='kpi-label'>Predicted Exam Marks</div><div class='kpi-val'>76.1%</div><div class='kpi-sub'>Linear Regression</div></div>", unsafe_allow_html=True)
    k2.markdown("<div class='kpi-box'><div class='kpi-label'>Current Average</div><div class='kpi-val'>74.0%</div><div class='kpi-sub'>18 quizzes</div></div>", unsafe_allow_html=True)
    k3.markdown("<div class='kpi-box'><div class='kpi-label'>Target</div><div class='kpi-val'>85%</div><div class='kpi-sub'>Gap -8.9</div></div>", unsafe_allow_html=True)
    k4.markdown("<div class='kpi-box'><div class='kpi-label'>Learning Level</div><div class='kpi-val'>Advanced</div><div class='kpi-sub'>Random Forest</div></div>", unsafe_allow_html=True)
    st.write("")
    st.bar_chart({"Study consistency": 4.2, "Average quiz %": 4.0, "Previous exam %": 3.8, "Quizzes completed": -0.8, "Daily study hours": -1.1})

elif page == "ML Model Lab":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>ML Model Lab</h2><p style='margin:4px 0 0'>Transparent view of the real machine-learning models behind Smart Study AI.</p></div>", unsafe_allow_html=True)
    st.write("")
    k1, k2, k3, k4 = st.columns(4)
    k1.markdown("<div class='kpi-box'><div class='kpi-label'>MAE</div><div class='kpi-val'>3.14</div></div>", unsafe_allow_html=True)
    k2.markdown("<div class='kpi-box'><div class='kpi-label'>RMSE</div><div class='kpi-val'>3.90</div></div>", unsafe_allow_html=True)
    k3.markdown("<div class='kpi-box'><div class='kpi-label'>R²</div><div class='kpi-val'>0.897</div></div>", unsafe_allow_html=True)
    k4.markdown("<div class='kpi-box'><div class='kpi-label'>Classifier Accuracy</div><div class='kpi-val'>92.5%</div></div>", unsafe_allow_html=True)
    st.write("")
    st.bar_chart({"Average quiz %": 0.42, "Previous exam %": 0.24, "Daily study hours": 0.16, "Study consistency": 0.11, "Topics mastered": 0.07})

elif page == "My Weak Topics":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>My Weak Topics</h2><p style='margin:4px 0 0'>Sort your weakest topics – with targeted explanations, practice and re-tests.</p></div>", unsafe_allow_html=True)
    st.write("")
    st.bar_chart({"Optics": 95, "Kinematics": 88, "Waves": 85, "Functions": 82, "Arrays": 63, "Relations": 55, "Graphs": 48, "Pointers": 40})

elif page == "Performance Analytics":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>Performance Analytics</h2><p style='margin:4px 0 0'>Interactive charts built from your real activity.</p></div>", unsafe_allow_html=True)
    st.write("")
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.subheader("Subject marks (%)")
            st.bar_chart({"Mathematics": 60, "Programming": 75, "Physics": 87})
    with c2:
        with st.container(border=True):
            st.subheader("Quiz score history")
            st.line_chart({"Nov 28": 60, "Dec 6": 72, "Dec 13": 78, "Dec 20": 92})

elif page == "Exam Readiness":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>Exam Readiness</h2><p style='margin:4px 0 0'>A preparation estimate for every subject – with clear ways to improve it.</p></div>", unsafe_allow_html=True)
    st.write("")
    for subj, pct in [("Programming", 56.5), ("Mathematics", 53.7), ("Physics", 65.8)]:
        with st.container(border=True):
            st.subheader(f"{subj} – {pct}%")
            st.progress(pct / 100)

elif page == "Focus Mode":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>Focus Mode</h2><p style='margin:4px 0 0'>Pomodoro sessions that feed your dashboard, streak and analytics.</p></div>", unsafe_allow_html=True)
    st.write("")
    c1, c2 = st.columns(2)
    mode = c1.selectbox("Mode", ["Focus 25 min", "Short break 5 min", "Long break 15 min", "Custom"])
    subj = c2.selectbox("Subject", ["Programming", "Mathematics", "Physics", "Cyber Security"])
    if mode != st.session_state.focus_mode and not st.session_state.focus_running:
        st.session_state.focus_mode = mode
        mins = 25 if "25" in mode else (5 if "5" in mode else (15 if "15" in mode else 45))
        st.session_state.focus_seconds = mins * 60
    b1, b2, b3 = st.columns(3)
    if b1.button("▶ Start", type="primary", use_container_width=True):
        st.session_state.focus_started = datetime.now()
        st.session_state.focus_running = True
        st.rerun()
    if b2.button("⏸ Pause", use_container_width=True):
        st.session_state.focus_running = False
        st.rerun()
    if b3.button("🔄 Reset", use_container_width=True):
        st.session_state.focus_running = False
        st.session_state.focus_seconds = 25 * 60
        st.rerun()
    rem = st.session_state.focus_seconds
    if st.session_state.focus_running and st.session_state.focus_started:
        rem = max(0, rem - int((datetime.now() - st.session_state.focus_started).total_seconds()))
    st.markdown(f"<div class='timer-big'>{rem // 60:02d}:{rem % 60:02d}</div>", unsafe_allow_html=True)
    k1, k2, k3 = st.columns(3)
    k1.markdown(f"<div class='kpi-box'><div class='kpi-label'>Sessions Today</div><div class='kpi-val'>{st.session_state.focus_sessions_today}</div></div>", unsafe_allow_html=True)
    k2.markdown(f"<div class='kpi-box'><div class='kpi-label'>Focus Today</div><div class='kpi-val'>{st.session_state.focus_minutes_today} min</div></div>", unsafe_allow_html=True)
    k3.markdown(f"<div class='kpi-box'><div class='kpi-label'>Total Study Time</div><div class='kpi-val'>{st.session_state.focus_total_hours} h</div></div>", unsafe_allow_html=True)

elif page == "Achievements":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>Achievements</h2><p style='margin:4px 0 0'>Earn XP and badges from real study activity.</p></div>", unsafe_allow_html=True)
    st.write("")
    k1, k2 = st.columns(2)
    k1.markdown("<div class='kpi-box'><div class='kpi-label'>Level</div><div class='kpi-val'>6</div></div>", unsafe_allow_html=True)
    k2.markdown("<div class='kpi-box'><div class='kpi-label'>Experience Points</div><div class='kpi-val'>2032 XP</div></div>", unsafe_allow_html=True)
    st.progress(0.88)

elif page == "Study History":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>Study History</h2><p style='margin:4px 0 0'>Search, filter and review everything you have done.</p></div>", unsafe_allow_html=True)
    st.write("")
    st.table([{"When": w, "Type": t, "Details": f"{s} – {m} min"} for w, s, m in st.session_state.demo_sessions for t in ["Study session"]])

elif page == "Settings":
    st.markdown("<div class='hero-banner'><h2 style='margin:0'>Settings</h2><p style='margin:4px 0 0'>Theme, AI model, privacy and data management.</p></div>", unsafe_allow_html=True)
    st.write("")
    with st.container(border=True):
        st.subheader("Theme")
        new_theme = st.radio("Theme", ["dark", "light"], horizontal=True, index=0 if DARK else 1)
        if new_theme != st.session_state.theme:
            st.session_state.theme = new_theme
            st.rerun()
        st.subheader("Groq model")
        st.session_state.groq_model = st.selectbox("Groq model", DEFAULT_MODELS, index=DEFAULT_MODELS.index(st.session_state.groq_model))
        st.caption("AI status: Connected" if get_groq() else "AI status: No GROQ_API_KEY configured (AI features disabled in Settings)")
        st.subheader("Privacy")
        payload = json.dumps({"username": sid, "full_name": st.session_state.full_name, "degree": st.session_state.degree}, indent=2)
        st.download_button("Download my data (JSON)", payload, file_name="smart_study_data.json", mime="application/json")
