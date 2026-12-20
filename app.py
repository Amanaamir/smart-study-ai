import os
import re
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

DB_PATH = "smart_study.db"
MODEL_NAME = "llama-3.3-70b-versatile"

# ------------------------------ SESSION INIT --------------------------
for key, default in {
    "theme": "Dark",
    "authenticated": False,
    "username": "",
    "full_name": "",
    "page": "Dashboard",
    "chat_history": [],
    "focus_seconds": 25 * 60,
    "focus_running": False,
    "quiz_result": None,
    "login_username": "",
    "auth_mode": "Login",
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ------------------------------ THEME ---------------------------------
DARK = st.session_state.theme == "Dark"
if DARK:
    C = {
        "bg": "#090D1B",
        "surface": "#11182B",
        "surface2": "#17213A",
        "text": "#F3F6FF",
        "muted": "#9AA8C7",
        "border": "rgba(151,170,220,.18)",
        "primary": "#8B7CFF",
        "accent": "#39D8E8",
        "input": "#0D1426",
        "shadow": "0 18px 55px rgba(0,0,0,.32)",
        "hero": "linear-gradient(120deg, #171D3A 0%, #29245B 55%, #123D54 100%)",
    }
else:
    C = {
        "bg": "#F4F6FC",
        "surface": "#FFFFFF",
        "surface2": "#EEF1FA",
        "text": "#1D243B",
        "muted": "#5C6784",
        "border": "rgba(58,75,125,.16)",
        "primary": "#6757E8",
        "accent": "#079FB4",
        "input": "#FFFFFF",
        "shadow": "0 16px 42px rgba(40,52,100,.10)",
        "hero": "linear-gradient(120deg, #4F46E5 0%, #6D5CE7 55%, #0891B2 100%)",
    }

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');

:root {{
    --bg: {C['bg']};
    --surface: {C['surface']};
    --surface2: {C['surface2']};
    --text: {C['text']};
    --muted: {C['muted']};
    --border: {C['border']};
    --primary: {C['primary']};
    --accent: {C['accent']};
    --input: {C['input']};
    --shadow: {C['shadow']};
}}

html, body, [class*="css"] {{
    font-family: 'DM Sans', sans-serif;
}}

.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], section[data-testid="stMain"] {{
    background: var(--bg) !important;
    color: var(--text) !important;
}}

[data-testid="stHeader"] {{
    background: transparent !important;
}}

[data-testid="stSidebar"] {{
    background: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
}}

[data-testid="stSidebar"] > div {{
    padding-top: 1.5rem;
}}

h1, h2, h3, h4 {{
    font-family: 'Manrope', sans-serif !important;
    color: var(--text) !important;
    letter-spacing: -0.03em;
}}

p, label, li, .stMarkdown, [data-testid="stMarkdownContainer"] p,
[data-testid="stWidgetLabel"] label, [data-testid="stWidgetLabel"] p {{
    color: var(--text) !important;
}}

small, .muted, [data-testid="stCaptionContainer"] p, .stCaption {{
    color: var(--muted) !important;
}}

.block-container {{
    max-width: 1440px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}}

.hero-card {{
    background: {C['hero']};
    border: 1px solid rgba(255,255,255,.15);
    border-radius: 26px;
    padding: 32px 34px;
    color: #FFFFFF;
    box-shadow: 0 22px 60px rgba(28,24,75,.22);
    position: relative;
    overflow: hidden;
}}

.hero-card:after {{
    content: "";
    position: absolute;
    width: 270px;
    height: 270px;
    border-radius: 50%;
    right: -70px;
    top: -140px;
    background: rgba(70,220,238,.16);
    filter: blur(2px);
}}

.hero-card h1, .hero-card h2, .hero-card p {{
    color: #FFFFFF !important;
}}

.eyebrow {{
    color: #76E6F0 !important;
    text-transform: uppercase;
    letter-spacing: .16em;
    font-size: .72rem;
    font-weight: 800;
    margin-bottom: 10px;
}}

.stat-card, .feature-card, .panel {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 20px 22px;
    box-shadow: var(--shadow);
    transition: transform .22s ease, border-color .22s ease, box-shadow .22s ease;
}}

.stat-card:hover, .feature-card:hover, .panel:hover {{
    transform: translateY(-4px);
    border-color: var(--primary);
    box-shadow: 0 18px 40px rgba(103,87,232,.18);
}}

.stat-number {{
    font-family: 'Manrope', sans-serif;
    font-size: 2rem;
    font-weight: 800;
    color: var(--text);
}}

.stat-label {{
    color: var(--muted);
    font-size: .86rem;
    font-weight: 600;
}}

.feature-icon {{
    width: 44px;
    height: 44px;
    border-radius: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(139,124,255,.16);
    color: var(--primary);
    font-size: 1.35rem;
    margin-bottom: 14px;
}}

.feature-title {{
    font-weight: 800;
    font-size: 1.02rem;
    margin-bottom: 6px;
    color: var(--text);
}}

.feature-desc {{
    color: var(--muted);
    font-size: .86rem;
    line-height: 1.55;
}}

.brand-mark {{
    display: flex;
    align-items: center;
    gap: 10px;
    font-family: 'Manrope', sans-serif;
    font-size: 1.25rem;
    font-weight: 800;
    color: var(--text);
}}

.brand-icon {{
    width: 42px;
    height: 42px;
    display: grid;
    place-items: center;
    border-radius: 14px;
    background: linear-gradient(135deg, var(--primary), var(--accent));
    color: #FFFFFF;
    font-size: 1.3rem;
}}

.menu-group {{
    color: var(--muted);
    font-size: .72rem;
    font-weight: 800;
    letter-spacing: .12em;
    text-transform: uppercase;
    margin: 14px 0 6px 4px;
}}

/* Buttons & Hover effects */
div.stButton > button, div.stDownloadButton > button, div.stFormSubmitButton > button {{
    border-radius: 12px !important;
    border: 1px solid var(--border) !important;
    min-height: 2.75rem !important;
    font-weight: 700 !important;
    transition: all .2s ease !important;
    background: var(--surface2) !important;
    color: var(--text) !important;
}}

div.stButton > button:hover, div.stDownloadButton > button:hover, div.stFormSubmitButton > button:hover {{
    transform: translateY(-2px) !important;
    border-color: var(--primary) !important;
    color: var(--primary) !important;
    box-shadow: 0 8px 22px rgba(100,90,220,.20) !important;
}}

div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"] {{
    background: linear-gradient(100deg, var(--primary), var(--accent)) !important;
    color: #FFFFFF !important;
    border: 0 !important;
}}

div.stButton > button[kind="primary"]:hover, div.stFormSubmitButton > button[kind="primary"]:hover {{
    color: #FFFFFF !important;
    filter: brightness(1.08);
}}

/* Inputs & Selects */
.stTextInput input, .stTextArea textarea, .stNumberInput input, .stDateInput input {{
    background: var(--input) !important;
    color: var(--text) !important;
    -webkit-text-fill-color: var(--text) !important;
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
}}

.stTextInput input:focus, .stTextArea textarea:focus {{
    border-color: var(--primary) !important;
    box-shadow: 0 0 0 2px rgba(139,124,255,.22) !important;
}}

.stApp input::placeholder, .stApp textarea::placeholder {{
    color: var(--muted) !important;
    -webkit-text-fill-color: var(--muted) !important;
    opacity: .8;
}}

[data-baseweb="select"] > div,
[data-baseweb="popover"], [data-baseweb="menu"],
[role="listbox"], [role="option"] {{
    background: var(--surface) !important;
    color: var(--text) !important;
    border-color: var(--border) !important;
    border-radius: 12px !important;
}}

[role="option"]:hover {{
    background: var(--surface2) !important;
}}

/* Tabs, Metrics, Chat, File Uploader */
.stTabs [data-baseweb="tab-list"] {{
    gap: 8px;
    border-bottom: 1px solid var(--border);
}}

.stTabs [data-baseweb="tab"] {{
    color: var(--muted) !important;
    border-radius: 10px 10px 0 0;
    padding: 10px 16px;
}}

.stTabs [aria-selected="true"] {{
    color: var(--primary) !important;
    font-weight: 700 !important;
}}

hr {{ border-color: var(--border) !important; }}

div[data-testid="stMetric"] {{
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    padding: 16px;
    border-radius: 16px;
}}

[data-testid="stMetricLabel"], [data-testid="stMetricValue"], [data-testid="stMetricDelta"] {{
    color: var(--text) !important;
}}

[data-testid="stChatMessage"] {{
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 16px;
    padding: 12px;
    color: var(--text) !important;
}}

[data-testid="stAlert"] {{
    background: var(--surface) !important;
    color: var(--text) !important;
    border: 1px solid var(--border) !important;
    border-radius: 14px;
}}

[data-testid="stFileUploader"] section {{
    background: var(--surface) !important;
    border-color: var(--border) !important;
}}

.stProgress > div > div > div > div {{
    background: linear-gradient(90deg, var(--primary), var(--accent));
}}

.auth-panel {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 26px;
    padding: 30px;
    box-shadow: var(--shadow);
    color: var(--text);
}}

.sidebar-note {{
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 13px;
    color: var(--muted);
    font-size: .82rem;
}}

footer {{ visibility: hidden; }}
</style>
""", unsafe_allow_html=True)

# ------------------------------ DATABASE ------------------------------
def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)

    existing = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
    ).fetchone()
    if existing:
        columns = [row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()]
        required = ["username", "full_name", "salt", "password_hash"]
        if columns != required:
            backup_name = "users_legacy"
            suffix = 1
            while conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                (backup_name,)
            ).fetchone():
                suffix += 1
                backup_name = f"users_legacy_{suffix}"
            conn.execute(f'ALTER TABLE users RENAME TO "{backup_name}"')

    conn.execute("""CREATE TABLE IF NOT EXISTS users(
        username TEXT PRIMARY KEY,
        full_name TEXT NOT NULL,
        salt TEXT NOT NULL,
        password_hash TEXT NOT NULL
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS notes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        title TEXT,
        body TEXT,
        created_at TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS tasks(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        task TEXT,
        due TEXT,
        done INTEGER DEFAULT 0
    )""")
    conn.commit()
    return conn

conn = db()

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()
    return salt, digest

def verify_password(password, salt, expected):
    _, actual = hash_password(password, salt)
    return hmac.compare_digest(actual, expected)

def create_user(full_name, username, password):
    salt, digest = hash_password(password)
    try:
        conn.execute(
            "INSERT INTO users (username, full_name, salt, password_hash) VALUES(?,?,?,?)",
            (username, full_name, salt, digest)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def login_user(username, password):
    row = conn.execute(
        "SELECT full_name, salt, password_hash FROM users WHERE username=?",
        (username,)
    ).fetchone()
    return row[0] if row and verify_password(password, row[1], row[2]) else None

# ------------------------------ HELPERS -------------------------------
def section_heading(kicker, title, subtitle=""):
    st.markdown(f"<div class='eyebrow'>{kicker}</div><h1 style='margin:0 0 6px 0'>{title}</h1>", unsafe_allow_html=True)
    if subtitle:
        st.markdown(f"<p style='color:var(--muted);margin-top:0'>{subtitle}</p>", unsafe_allow_html=True)

def card(icon, title, desc):
    st.markdown(
        f"""<div class="feature-card">
        <div class="feature-icon">{icon}</div>
        <div class="feature-title">{title}</div>
        <div class="feature-desc">{desc}</div>
        </div>""",
        unsafe_allow_html=True
    )

def get_groq_client():
    key = None
    try:
        key = st.secrets.get("GROQ_API_KEY") or st.secrets.get("SMART_STUDY_GROQ_KEY")
    except Exception:
        key = os.getenv("GROQ_API_KEY") or os.getenv("SMART_STUDY_GROQ_KEY")
    if not key:
        return None
    if Groq is None:
        st.error("The Groq package is missing. Please check requirements.txt.")
        return None
    return Groq(api_key=key)

def ask_ai(prompt, history=None, system="You are Smart Study AI, a friendly, accurate study coach. Explain clearly, use headings and examples when useful, and adapt to a student."):
    client = get_groq_client()
    if client is None:
        return None, "AI is not connected yet. Add GROQ_API_KEY in Streamlit Cloud → Manage app → Settings → Secrets, then save."
    messages = [{"role": "system", "content": system}]
    if history:
        messages.extend(history[-10:])
    if not history or history[-1].get("content") != prompt:
        messages.append({"role": "user", "content": prompt})
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            temperature=0.65,
            max_tokens=1800,
        )
        return response.choices[0].message.content, None
    except Exception as exc:
        return None, f"Groq request failed: {exc}"

def youtube_search(query):
    return "https://www.youtube.com/results?search_query=" + quote_plus(query)

# ------------------------------ AUTH SCREEN ---------------------------
if not st.session_state.authenticated:
    st.markdown(
        "<div style='max-width:460px;margin:5vh auto 0 auto;text-align:center'>"
        "<div class='brand-mark' style='justify-content:center;font-size:1.5rem'>"
        "<div class='brand-icon'>✦</div> Smart Study AI</div>"
        "<div style='color:var(--muted);margin:10px 0 24px'>Your calm, organised space to learn better.</div>"
        "</div>",
        unsafe_allow_html=True,
    )
    _, auth_col, _ = st.columns([1, 1.35, 1])
    with auth_col:
        st.markdown("<div class='auth-panel'>", unsafe_allow_html=True)
        mode = st.radio(
            "Authentication mode",
            ["Login", "Create account"],
            horizontal=True,
            label_visibility="collapsed",
            index=0 if st.session_state.auth_mode == "Login" else 1,
        )
        st.session_state.auth_mode = mode

        if mode == "Login":
            st.markdown("### Welcome back")
            st.caption("Sign in to continue your study journey.")
            with st.form("login_form"):
                username = st.text_input("Username", value=st.session_state.login_username, placeholder="Your username")
                password = st.text_input("Password", type="password", placeholder="Your password")
                submitted = st.form_submit_button("Log in →", type="primary", use_container_width=True)
            if submitted:
                name = login_user(username.strip().lower(), password)
                if name:
                    st.session_state.authenticated = True
                    st.session_state.username = username.strip().lower()
                    st.session_state.full_name = name
                    st.session_state.page = "Dashboard"
                    st.rerun()
                else:
                    st.error("That username or password doesn't match. Please try again.")
        else:
            st.markdown("### Create your account")
            st.caption("A few details and your study space is ready.")
            with st.form("signup_form"):
                full_name = st.text_input("Full name", placeholder="e.g. Alex Morgan")
                username = st.text_input("Choose a username", placeholder="e.g. alex_studies")
                password = st.text_input("Create password", type="password", placeholder="At least 8 characters")
                confirm = st.text_input("Confirm password", type="password", placeholder="Type it again")
                submitted = st.form_submit_button("Create account →", type="primary", use_container_width=True)
            if submitted:
                clean_user = username.strip().lower()
                if not full_name.strip() or not clean_user or not re.fullmatch(r"[a-z0-9_.-]{3,24}", clean_user):
                    st.error("Enter your name and a username of 3–24 letters, numbers, dots, _ or -.")
                elif len(password) < 8:
                    st.error("Use a password with at least 8 characters.")
                elif password != confirm:
                    st.error("Your passwords don't match.")
                elif not create_user(full_name.strip(), clean_user, password):
                    st.error("That username is already taken. Try another.")
                else:
                    st.session_state.login_username = clean_user
                    st.session_state.auth_mode = "Login"
                    st.success("Account created! Please log in.")
                    st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)
        st.write("")
        theme_choice = st.selectbox("Appearance", ["Dark", "Light"], index=0 if DARK else 1, key="auth_theme")
        if theme_choice != st.session_state.theme:
            st.session_state.theme = theme_choice
            st.rerun()
    st.stop()

# ------------------------------ SIDEBAR MENU --------------------------
with st.sidebar:
    st.markdown("<div class='brand-mark'><div class='brand-icon'>✦</div> Smart Study AI</div>", unsafe_allow_html=True)
    st.caption("YOUR INTELLIGENT STUDY SPACE")

    menu_groups = [
        ("Overview", [
            ("Dashboard", "⌂"),
            ("My Progress", "↗"),
        ]),
        ("Study Tools", [
            ("AI Study Assistant", "✧"),
            ("Notes & PDF Tools", "▤"),
            ("Quizzes & Flashcards", "▣"),
            ("Video Recommendations", "▷"),
        ]),
        ("Planning", [
            ("Study Planner", "▦"),
            ("Focus Mode", "◷"),
        ]),
        ("Account", [
            ("Settings", "⚙"),
        ]),
    ]

    for group_name, items in menu_groups:
        st.markdown(f"<div class='menu-group'>{group_name}</div>", unsafe_allow_html=True)
        for page_name, symbol in items:
            if st.button(
                f"{symbol}   {page_name}",
                key=f"nav_{page_name}",
                use_container_width=True,
                type="primary" if st.session_state.page == page_name else "secondary",
            ):
                st.session_state.page = page_name
                st.rerun()

    st.markdown("---")
    theme_choice = st.selectbox("Appearance", ["Dark", "Light"], index=0 if DARK else 1, key="sidebar_theme")
    if theme_choice != st.session_state.theme:
        st.session_state.theme = theme_choice
        st.rerun()

    st.markdown(
        f"<div class='sidebar-note'>Signed in as<br>"
        f"<b style='color:var(--text)'>{st.session_state.full_name}</b><br>"
        f"<span>@{st.session_state.username}</span></div>",
        unsafe_allow_html=True,
    )
    st.write("")
    if st.button("Log out", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.chat_history = []
        st.rerun()

page = st.session_state.page
username = st.session_state.username

# ------------------------------ DASHBOARD -----------------------------
if page == "Dashboard":
    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    st.markdown(
        f"""<div class="hero-card">
        <div class="eyebrow">YOUR LEARNING, IN ONE PLACE</div>
        <h1 style="font-size:2.45rem;margin-bottom:8px">{greeting}, {st.session_state.full_name.split()[0]} 👋</h1>
        <p style="font-size:1.02rem;opacity:.9;margin-bottom:0">Small steps every day lead to big results. What would you like to work on?</p>
        </div>""",
        unsafe_allow_html=True,
    )
    st.write("")

    notes_count = conn.execute("SELECT COUNT(*) FROM notes WHERE username=?", (username,)).fetchone()[0]
    tasks_total = conn.execute("SELECT COUNT(*) FROM tasks WHERE username=?", (username,)).fetchone()[0]
    tasks_done = conn.execute("SELECT COUNT(*) FROM tasks WHERE username=? AND done=1", (username,)).fetchone()[0]

    a, b, c, d = st.columns(4)
    for col, number, label in [
        (a, notes_count, "Saved notes"),
        (b, tasks_total, "Planner tasks"),
        (c, tasks_done, "Tasks completed"),
        (d, "AI", "Study companion"),
    ]:
        with col:
            st.markdown(
                f"<div class='stat-card'><div class='stat-number'>{number}</div>"
                f"<div class='stat-label'>{label}</div></div>",
                unsafe_allow_html=True,
            )

    st.write("")
    section_heading("QUICK ACCESS", "Your study toolkit", "Choose a space and get started.")
    grid = st.columns(3, gap="medium")
    features = [
        ("✧", "AI Study Assistant", "Ask questions, simplify difficult topics and get step-by-step explanations."),
        ("▤", "Notes & PDF Tools", "Keep your notes organised and extract text from PDFs."),
        ("▣", "Quizzes & Flashcards", "Practise what you learn and check your understanding."),
        ("▦", "Study Planner", "Turn your goals into a manageable study plan."),
        ("◷", "Focus Mode", "Set a focus session and take intentional breaks."),
        ("▷", "Video Recommendations", "Find helpful learning videos on YouTube."),
    ]
    for i, (ic, title, desc) in enumerate(features):
        with grid[i % 3]:
            card(ic, title, desc)
            if st.button(f"Open {title} →", key=f"open_{i}", use_container_width=True):
                st.session_state.page = title
                st.rerun()
            st.write("")

# ------------------------------ AI CHAT -------------------------------
elif page == "AI Study Assistant":
    section_heading(
        "YOUR AI COMPANION",
        "Let's make learning easier",
        "Ask anything you're studying. You can ask for examples, summaries, explanations or a study plan.",
    )
    st.markdown(
        "<div class='panel'><b>✦ Study tip</b><br>"
        "<span class='muted'>Try: “Explain photosynthesis like I'm 15, then give me 3 practice questions.”</span></div>",
        unsafe_allow_html=True,
    )
    st.write("")

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"], avatar="🎓" if message["role"] == "assistant" else "🙂"):
            st.markdown(message["content"])

    prompt = st.chat_input("Ask your study buddy anything...")
    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="🙂"):
            st.markdown(prompt)
        with st.chat_message("assistant", avatar="🎓"):
            with st.spinner("Thinking through that with you..."):
                answer, error = ask_ai(prompt, history=st.session_state.chat_history)
            if error:
                st.warning(error)
                st.session_state.chat_history.pop()
            else:
                st.markdown(answer)
                st.session_state.chat_history.append({"role": "assistant", "content": answer})

    if st.session_state.chat_history and st.button("Clear conversation"):
        st.session_state.chat_history = []
        st.rerun()

# ------------------------------ NOTES ---------------------------------
elif page == "Notes & PDF Tools":
    section_heading("KEEP IT TOGETHER", "Notes & PDF Tools", "Save your key ideas and turn PDF material into study-friendly text.")
    tab1, tab2 = st.tabs(["✎ Create a note", "⇧ Extract from PDF"])
    with tab1:
        with st.form("note_form", clear_on_submit=True):
            title = st.text_input("Note title", placeholder="e.g. Biology — Cell structure")
            body = st.text_area("Your notes", height=190, placeholder="Write your key points here...")
            save = st.form_submit_button("Save note", type="primary")
        if save:
            if title.strip() and body.strip():
                conn.execute(
                    "INSERT INTO notes(username,title,body,created_at) VALUES(?,?,?,?)",
                    (username, title.strip(), body.strip(), datetime.now().isoformat(timespec="minutes")),
                )
                conn.commit()
                st.success("Your note has been saved.")
            else:
                st.error("Add a title and some note content first.")
    with tab2:
        uploaded = st.file_uploader("Upload a PDF", type=["pdf"])
        if uploaded:
            if fitz is None:
                st.error("PDF support is unavailable. Check that PyMuPDF is installed.")
            else:
                try:
                    doc = fitz.open(stream=uploaded.getvalue(), filetype="pdf")
                    extracted = "\n\n".join(p.get_text() for p in doc)
                    st.text_area("Extracted text", extracted, height=280)
                    st.download_button("Download extracted text", extracted, file_name="extracted_notes.txt")
                except Exception as exc:
                    st.error(f"Couldn't read that PDF: {exc}")

    st.divider()
    st.subheader("Your saved notes")
    rows = conn.execute(
        "SELECT id,title,body,created_at FROM notes WHERE username=? ORDER BY id DESC",
        (username,),
    ).fetchall()
    if not rows:
        st.info("Your saved notes will appear here.")
    for note_id, title, body, created in rows:
        with st.expander(f"📘 {title}  ·  {created}"):
            st.write(body)
            if st.button("Delete note", key=f"delnote_{note_id}"):
                conn.execute("DELETE FROM notes WHERE id=? AND username=?", (note_id, username))
                conn.commit()
                st.rerun()

# ------------------------------ QUIZ ----------------------------------
elif page == "Quizzes & Flashcards":
    section_heading("PRACTISE & REMEMBER", "Quizzes & Flashcards", "Generate practice questions with AI or make a quick set of flashcards.")
    t1, t2 = st.tabs(["AI quiz", "Flashcards"])
    with t1:
        topic = st.text_input("What topic are you revising?", placeholder="e.g. The human digestive system")
        level = st.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"])
        count = st.slider("Number of questions", 3, 10, 5)
        if st.button("Generate my quiz ✦", type="primary"):
            if not topic.strip():
                st.warning("Enter a topic first.")
            else:
                with st.spinner("Creating your quiz..."):
                    quiz, error = ask_ai(
                        f"Create {count} multiple-choice questions at {level} level about {topic}. Give four options A-D and clearly mark the correct answer with a short explanation. Format neatly.",
                        system="You are an expert educational quiz creator.",
                    )
                if error:
                    st.warning(error)
                else:
                    st.session_state.quiz_result = quiz
        if st.session_state.quiz_result:
            st.markdown(st.session_state.quiz_result)
    with t2:
        st.caption("Create your own quick revision cards.")
        front = st.text_input("Question / front", key="flash_front")
        back = st.text_area("Answer / back", key="flash_back")
        if st.button("Show flashcard", type="primary"):
            if front.strip() and back.strip():
                st.session_state.flashcard = (front.strip(), back.strip())
            else:
                st.warning("Fill in both sides.")
        if "flashcard" in st.session_state:
            q, a = st.session_state.flashcard
            st.markdown(
                f"<div class='hero-card'><div class='eyebrow'>FLASHCARD</div>"
                f"<h2>{q}</h2><p>Think of your answer, then reveal it below.</p></div>",
                unsafe_allow_html=True,
            )
            if st.button("Reveal answer"):
                st.info(a)

# ------------------------------ PLANNER -------------------------------
elif page == "Study Planner":
    section_heading("MAKE A PLAN", "Study Planner", "Add tasks, set due dates and keep your next steps clear.")
    with st.form("task_form", clear_on_submit=True):
        task = st.text_input("Task", placeholder="e.g. Revise chapter 4")
        due = st.date_input("Due date", value=date.today() + timedelta(days=1))
        add = st.form_submit_button("Add task", type="primary")
    if add:
        if task.strip():
            conn.execute(
                "INSERT INTO tasks(username,task,due) VALUES(?,?,?)",
                (username, task.strip(), due.isoformat()),
            )
            conn.commit()
            st.success("Task added to your planner.")
        else:
            st.error("Write a task before adding it.")

    rows = conn.execute(
        "SELECT id,task,due,done FROM tasks WHERE username=? ORDER BY done,due,id",
        (username,),
    ).fetchall()
    if not rows:
        st.info("Your planner is clear. Add your first task above.")
    for task_id, task_text, due_date, done in rows:
        col1, col2, col3 = st.columns([0.08, 0.72, 0.2])
        with col1:
            checked = st.checkbox("Done", value=bool(done), key=f"task_{task_id}", label_visibility="collapsed")
            if int(checked) != done:
                conn.execute("UPDATE tasks SET done=? WHERE id=? AND username=?", (int(checked), task_id, username))
                conn.commit()
                st.rerun()
        with col2:
            st.markdown(f"~~{task_text}~~" if done else f"**{task_text}**")
            st.caption(f"Due {due_date}")
        with col3:
            if st.button("Delete", key=f"taskdel_{task_id}"):
                conn.execute("DELETE FROM tasks WHERE id=? AND username=?", (task_id, username))
                conn.commit()
                st.rerun()

# ------------------------------ FOCUS ---------------------------------
elif page == "Focus Mode":
    section_heading("PROTECT YOUR ATTENTION", "Focus Mode", "A little focused time can make a big difference.")
    col1, col2 = st.columns([1.15, 1])
    with col1:
        st.markdown(
            "<div class='hero-card'><div class='eyebrow'>FOCUS SESSION</div>"
            "<h1 style='font-size:2.5rem'>One thing at a time.</h1>"
            "<p>Put distractions aside and give your next task your full attention.</p></div>",
            unsafe_allow_html=True,
        )
        minutes = st.select_slider("Session length", options=[15, 20, 25, 30, 45, 60], value=25)
        if st.button("Start a focus session", type="primary", use_container_width=True):
            st.session_state.focus_seconds = minutes * 60
            st.session_state.focus_started = datetime.now()
            st.session_state.focus_running = True
            st.rerun()
        if st.session_state.focus_running:
            elapsed = int((datetime.now() - st.session_state.focus_started).total_seconds())
            remaining = max(0, st.session_state.focus_seconds - elapsed)
            st.markdown(
                f"<div class='stat-card'><div class='stat-label'>TIME REMAINING</div>"
                f"<div class='stat-number'>{remaining // 60:02d}:{remaining % 60:02d}</div></div>",
                unsafe_allow_html=True,
            )
            st.progress(1 - remaining / st.session_state.focus_seconds if st.session_state.focus_seconds else 1)
            if remaining == 0:
                st.success("Session complete! Take a short break.")
                st.session_state.focus_running = False
            else:
                st.caption("The timer updates when the page reruns. Press refresh or another control to update it.")
            if st.button("End session"):
                st.session_state.focus_running = False
                st.rerun()
    with col2:
        card("☕", "Take mindful breaks", "Stand up, stretch, hydrate and rest your eyes between sessions.")
        st.write("")
        card("✦", "Set one clear goal", "Decide what “done” looks like before you begin.")

# ------------------------------ VIDEOS --------------------------------
elif page == "Video Recommendations":
    section_heading("LEARN VISUALLY", "Video Recommendations", "Search YouTube for lessons, explainers and revision videos.")
    topic = st.text_input("What do you want to learn?", placeholder="e.g. quadratic equations, organic chemistry, Python basics")
    kind = st.selectbox("Video type", ["Beginner tutorials", "Quick revision", "Full lectures", "Practice problems"])
    if st.button("Find learning videos →", type="primary"):
        if topic.strip():
            query = f"{topic} {kind} educational"
            st.markdown(f"### Results for: {topic}")
            st.link_button("Open YouTube search ↗", youtube_search(query), use_container_width=True)
            st.caption("YouTube search results are live and may vary. Choose a video that matches your syllabus.")
        else:
            st.warning("Enter a topic to search.")

# ------------------------------ PROGRESS ------------------------------
elif page == "My Progress":
    section_heading("YOUR LEARNING JOURNEY", "My Progress", "A simple snapshot of the work you've saved in this app.")
    total_notes = conn.execute("SELECT COUNT(*) FROM notes WHERE username=?", (username,)).fetchone()[0]
    total_tasks = conn.execute("SELECT COUNT(*) FROM tasks WHERE username=?", (username,)).fetchone()[0]
    complete = conn.execute("SELECT COUNT(*) FROM tasks WHERE username=? AND done=1", (username,)).fetchone()[0]
    a, b, c = st.columns(3)
    a.metric("Notes saved", total_notes)
    b.metric("Tasks created", total_tasks)
    c.metric("Tasks completed", complete)
    if total_tasks:
        st.subheader("Planner completion")
        st.progress(complete / total_tasks)
        st.caption(f"{complete} of {total_tasks} tasks completed")
    else:
        st.info("Add tasks in Study Planner to start tracking your progress.")

# ------------------------------ SETTINGS ------------------------------
elif page == "Settings":
    section_heading("MAKE IT YOURS", "Settings", "Manage your appearance and account session.")
    st.subheader("Appearance")
    choice = st.radio("Choose your theme", ["Dark", "Light"], horizontal=True, index=0 if DARK else 1)
    if choice != st.session_state.theme:
        st.session_state.theme = choice
        st.rerun()
    st.divider()
    st.subheader("Account")
    st.write(f"**Name:** {st.session_state.full_name}")
    st.write(f"**Username:** @{username}")
    st.caption("Your password is stored as a salted PBKDF2 hash, not as plain text.")
    st.divider()
    st.subheader("AI connection")
    if get_groq_client() is None:
        st.warning("Groq is not connected yet. Add your API key in Streamlit Cloud Secrets to enable AI features.")
    else:
        st.success("Groq API key detected. AI features are ready to use.")
    st.caption(f"Configured model: {MODEL_NAME}")

st.markdown(
    "<div style='text-align:center;color:var(--muted);padding:32px 0 8px;font-size:.8rem'>"
    "Made for curious minds · Smart Study AI</div>",
    unsafe_allow_html=True,
)
