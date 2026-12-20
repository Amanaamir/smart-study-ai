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
MODEL_NAME = "openai/gpt-oss-120b"

# ------------------------------ SESSION INIT --------------------------
for key, default in {
    "theme": "Light",
    "authenticated": False,
    "username": "",
    "full_name": "",
    "page": "Dashboard",
    "chat_history": [],
    "focus_seconds": 25 * 60,
    "focus_running": False,
    "quiz_result": None,
    "auth_mode": "Login",
}.items():
    st.session_state.setdefault(key, default)

# ------------------------------ THEME ---------------------------------
DARK = st.session_state.theme == "Dark"
if DARK:
    C = {
        "scheme": "dark",
        "bg": "#090D1B",
        "surface": "#11182B",
        "surface2": "#18233E",
        "text": "#F3F6FF",
        "muted": "#9AA8C7",
        "border": "rgba(151,170,220,.22)",
        "primary": "#8B7CFF",
        "accent": "#39D8E8",
        "hero": "linear-gradient(120deg, #171D3A 0%, #29245B 55%, #123D54 100%)",
        "shadow": "0 18px 48px rgba(0,0,0,.32)",
    }
else:
    C = {
        "scheme": "light",
        "bg": "#F6F8FC",
        "surface": "#FFFFFF",
        "surface2": "#EEF2FA",
        "text": "#182036",
        "muted": "#5C6886",
        "border": "rgba(24,32,54,.14)",
        "primary": "#5B4DF0",
        "accent": "#0891B2",
        "hero": "linear-gradient(120deg, #4F46E5 0%, #6D5CE7 55%, #0891B2 100%)",
        "shadow": "0 14px 36px rgba(24,32,54,.08)",
    }

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');

:root {{
    color-scheme: {C['scheme']};
    --bg: {C['bg']};
    --surface: {C['surface']};
    --surface2: {C['surface2']};
    --text: {C['text']};
    --muted: {C['muted']};
    --border: {C['border']};
    --primary: {C['primary']};
    --accent: {C['accent']};
    --hero: {C['hero']};
    --shadow: {C['shadow']};
}}

html, body, [class*="css"] {{
    font-family: 'DM Sans', sans-serif;
    color-scheme: {C['scheme']};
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

[data-testid="stSidebar"] * {{
    color: var(--text) !important;
}}

h1, h2, h3, h4, p, label, li, span, div {{
    color: var(--text);
}}

h1, h2, h3, h4 {{
    font-family: 'Manrope', sans-serif !important;
    letter-spacing: -0.03em;
}}

.muted, [data-testid="stCaptionContainer"] p, .stCaption {{
    color: var(--muted) !important;
}}

/* Containers & forms */
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stForm"] {{
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 20px !important;
    padding: 14px 16px !important;
    box-shadow: var(--shadow) !important;
}}

/* Text inputs, password eye toggle, date input, textareas */
[data-testid="stTextInput"] [data-baseweb="base-input"],
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stTextArea"] [data-baseweb="base-input"],
[data-testid="stDateInput"] [data-baseweb="base-input"],
[data-testid="stDateInput"] [data-baseweb="input"] {{
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
}}

[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stDateInput"] input,
[data-testid="stNumberInput"] input {{
    background: var(--surface2) !important;
    color: var(--text) !important;
    -webkit-text-fill-color: var(--text) !important;
    border: 0 !important;
}}

[data-testid="stTextInput"] button,
[data-testid="stTextInput"] [data-testid="InputInstructions"],
[data-testid="stTextInput"] div[role="button"] {{
    background: var(--surface2) !important;
    color: var(--text) !important;
    border: 0 !important;
}}

[data-testid="stTextInput"] svg,
[data-testid="stDateInput"] svg,
[data-baseweb="select"] svg {{
    fill: var(--text) !important;
    color: var(--text) !important;
}}

.stApp input::placeholder, .stApp textarea::placeholder {{
    color: var(--muted) !important;
    -webkit-text-fill-color: var(--muted) !important;
    opacity: .85;
}}

/* Selectbox & dropdown popovers */
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stSelectbox"] [data-baseweb="select"] span,
[data-baseweb="select"] > div,
[data-baseweb="select"] span,
[data-baseweb="popover"],
[data-baseweb="popover"] > div,
[data-baseweb="menu"],
[role="listbox"],
[role="option"] {{
    background: var(--surface2) !important;
    color: var(--text) !important;
    -webkit-text-fill-color: var(--text) !important;
    border-color: var(--border) !important;
}}

[role="option"]:hover {{
    background: var(--surface) !important;
}}

/* Radio buttons */
[data-testid="stRadio"] label, [data-testid="stRadio"] span {{
    color: var(--text) !important;
}}

/* Buttons */
div.stButton > button, div.stDownloadButton > button, div.stFormSubmitButton > button {{
    border-radius: 12px !important;
    border: 1px solid var(--border) !important;
    background: var(--surface2) !important;
    color: var(--text) !important;
    font-weight: 700 !important;
    transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease !important;
}}

div.stButton > button:hover, div.stDownloadButton > button:hover, div.stFormSubmitButton > button:hover {{
    transform: translateY(-2px) !important;
    border-color: var(--primary) !important;
    box-shadow: 0 8px 20px rgba(91,77,240,.16) !important;
}}

div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"] {{
    background: linear-gradient(120deg, var(--primary), var(--accent)) !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    border: 0 !important;
}}

/* Hero & KPIs */
.hero-card {{
    background: var(--hero);
    border-radius: 24px;
    padding: 28px 32px;
    color: #FFFFFF !important;
    box-shadow: var(--shadow);
}}

.hero-card h1, .hero-card p {{
    color: #FFFFFF !important;
}}

.kpi-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 18px;
    padding: 18px 20px;
    box-shadow: var(--shadow);
}}

.kpi-num {{
    font-family: 'Manrope', sans-serif;
    font-size: 1.9rem;
    font-weight: 800;
    color: var(--text);
}}

/* Tabs, Expanders, Metrics, Chat, File Uploader */
.stTabs [data-baseweb="tab-list"] {{
    gap: 8px;
    border-bottom: 1px solid var(--border);
}}

.stTabs [data-baseweb="tab"] {{
    color: var(--muted) !important;
}}

.stTabs [aria-selected="true"] {{
    color: var(--primary) !important;
    font-weight: 700 !important;
}}

[data-testid="stExpander"],
[data-testid="stExpander"] summary,
[data-testid="stExpander"] details,
div[data-testid="stMetric"],
[data-testid="stChatMessage"],
[data-testid="stAlert"],
[data-testid="stFileUploader"] section {{
    background: var(--surface) !important;
    color: var(--text) !important;
    border-color: var(--border) !important;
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
        username TEXT NOT NULL,
        title TEXT NOT NULL,
        body TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS tasks(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        task TEXT NOT NULL,
        due TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0
    )""")

    # Migrate legacy tables missing username/done columns safely
    note_cols = [r[1] for r in conn.execute("PRAGMA table_info(notes)").fetchall()]
    if note_cols and "username" not in note_cols:
        conn.execute("ALTER TABLE notes ADD COLUMN username TEXT NOT NULL DEFAULT ''")
    task_cols = [r[1] for r in conn.execute("PRAGMA table_info(tasks)").fetchall()]
    if task_cols:
        if "username" not in task_cols:
            conn.execute("ALTER TABLE tasks ADD COLUMN username TEXT NOT NULL DEFAULT ''")
        if "done" not in task_cols:
            conn.execute("ALTER TABLE tasks ADD COLUMN done INTEGER NOT NULL DEFAULT 0")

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

def get_groq_client():
    key = None
    try:
        key = st.secrets.get("GROQ_API_KEY") or st.secrets.get("SMART_STUDY_GROQ_KEY")
    except Exception:
        key = os.getenv("GROQ_API_KEY") or os.getenv("SMART_STUDY_GROQ_KEY")
    if not key or Groq is None:
        return None
    return Groq(api_key=key)

def ask_ai(prompt, history=None, system="You are Smart Study AI, a clear, accurate study coach."):
    client = get_groq_client()
    if client is None:
        return None, "AI is not connected yet. Add GROQ_API_KEY in Streamlit Secrets."
    msgs = [{"role": "system", "content": system}]
    if history:
        msgs.extend(history[-10:])
    if not history or history[-1].get("content") != prompt:
        msgs.append({"role": "user", "content": prompt})
    models_to_try = [MODEL_NAME, "openai/gpt-oss-20b"]
    last_err = None
    for model_id in models_to_try:
        try:
            res = client.chat.completions.create(
                model=model_id,
                messages=msgs,
                temperature=0.65,
                max_tokens=1800,
            )
            return res.choices[0].message.content, None
        except Exception as exc:
            last_err = exc
    return None, f"Groq request failed: {last_err}"

# ------------------------------ AUTH SCREEN ---------------------------
if not st.session_state.authenticated:
    _, col, _ = st.columns([1, 1.15, 1])
    with col:
        st.markdown(
            "<div style='text-align:center;margin:4vh 0 18px'>"
            "<h2 style='margin:0'>✦ Smart Study AI</h2>"
            "<p class='muted' style='margin:6px 0 0'>Your calm, organised space to learn better.</p>"
            "</div>",
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            mode = st.radio(
                "Mode",
                ["Login", "Create account"],
                horizontal=True,
                label_visibility="collapsed",
                index=0 if st.session_state.auth_mode == "Login" else 1,
            )
            st.session_state.auth_mode = mode

            if mode == "Login":
                st.markdown("### Welcome back")
                with st.form("login_form"):
                    username = st.text_input("Username", placeholder="Your username")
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
                        st.error("Invalid username or password.")
            else:
                st.markdown("### Create your account")
                with st.form("signup_form"):
                    full_name = st.text_input("Full name", placeholder="e.g. Aman Aamir")
                    username = st.text_input("Username", placeholder="e.g. aman_cys")
                    password = st.text_input("Password", type="password", placeholder="At least 8 characters")
                    confirm = st.text_input("Confirm password", type="password", placeholder="Repeat password")
                    submitted = st.form_submit_button("Create account & enter →", type="primary", use_container_width=True)
                if submitted:
                    clean_user = username.strip().lower()
                    if not full_name.strip() or not re.fullmatch(r"[a-z0-9_.-]{3,24}", clean_user):
                        st.error("Enter your name and a valid username (3–24 chars).")
                    elif len(password) < 8 or password != confirm:
                        st.error("Passwords must match and be at least 8 characters.")
                    elif not create_user(full_name.strip(), clean_user, password):
                        st.error("That username is already taken.")
                    else:
                        st.session_state.authenticated = True
                        st.session_state.username = clean_user
                        st.session_state.full_name = full_name.strip()
                        st.session_state.page = "Dashboard"
                        st.rerun()

            theme_choice = st.selectbox(
                "Appearance",
                ["Light", "Dark"],
                index=0 if not DARK else 1,
                key="auth_theme",
            )
            if theme_choice != st.session_state.theme:
                st.session_state.theme = theme_choice
                st.rerun()
    st.stop()

# ------------------------------ SIDEBAR -------------------------------
username = st.session_state.username

with st.sidebar:
    st.markdown("### ✦ Smart Study AI")
    st.caption(f"Signed in as @{username}")
    pages = [
        "Dashboard",
        "AI Study Assistant",
        "Notes & PDF Tools",
        "Quizzes & Flashcards",
        "Study Planner",
        "Focus Mode",
        "Video Recommendations",
        "Settings",
    ]
    for p in pages:
        if st.button(
            p,
            key=f"nav_{p}",
            use_container_width=True,
            type="primary" if st.session_state.page == p else "secondary",
        ):
            st.session_state.page = p
            st.rerun()
    st.divider()
    theme_choice = st.selectbox(
        "Appearance",
        ["Light", "Dark"],
        index=0 if not DARK else 1,
        key="side_theme",
    )
    if theme_choice != st.session_state.theme:
        st.session_state.theme = theme_choice
        st.rerun()
    if st.button("Log out", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.chat_history = []
        st.rerun()

page = st.session_state.page

# ------------------------------ PAGES ---------------------------------
if page == "Dashboard":
    first_name = st.session_state.full_name.split()[0] if st.session_state.full_name else username
    st.markdown(
        f"<div class='hero-card'><h1 style='margin:0 0 6px'>Welcome, {first_name} 👋</h1>"
        "<p style='margin:0'>Pick up where you left off in your study workspace.</p></div>",
        unsafe_allow_html=True,
    )
    st.write("")
    n_cnt = conn.execute("SELECT COUNT(*) FROM notes WHERE username=?", (username,)).fetchone()[0]
    t_cnt = conn.execute("SELECT COUNT(*) FROM tasks WHERE username=?", (username,)).fetchone()[0]
    d_cnt = conn.execute("SELECT COUNT(*) FROM tasks WHERE username=? AND done=1", (username,)).fetchone()[0]
    c1, c2, c3 = st.columns(3)
    c1.markdown(f"<div class='kpi-card'><div class='kpi-num'>{n_cnt}</div><span class='muted'>Saved notes</span></div>", unsafe_allow_html=True)
    c2.markdown(f"<div class='kpi-card'><div class='kpi-num'>{t_cnt}</div><span class='muted'>Planner tasks</span></div>", unsafe_allow_html=True)
    c3.markdown(f"<div class='kpi-card'><div class='kpi-num'>{d_cnt}</div><span class='muted'>Completed</span></div>", unsafe_allow_html=True)

elif page == "AI Study Assistant":
    st.header("AI Study Assistant")
    for m in st.session_state.chat_history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    if prompt := st.chat_input("Ask anything..."):
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                ans, err = ask_ai(prompt, st.session_state.chat_history)
            if err:
                st.warning(err)
                st.session_state.chat_history.pop()
            else:
                st.markdown(ans)
                st.session_state.chat_history.append({"role": "assistant", "content": ans})
    if st.session_state.chat_history and st.button("Clear chat"):
        st.session_state.chat_history = []
        st.rerun()

elif page == "Notes & PDF Tools":
    st.header("Notes & PDF Tools")
    t1, t2 = st.tabs(["Notes", "PDF Extractor"])
    with t1:
        with st.form("note_form", clear_on_submit=True):
            title = st.text_input("Title")
            body = st.text_area("Content", height=160)
            if st.form_submit_button("Save note", type="primary") and title.strip() and body.strip():
                conn.execute(
                    "INSERT INTO notes(username,title,body,created_at) VALUES(?,?,?,?)",
                    (username, title.strip(), body.strip(), datetime.now().isoformat(timespec="minutes")),
                )
                conn.commit()
                st.rerun()
        for nid, title, body, dt in conn.execute(
            "SELECT id,title,body,created_at FROM notes WHERE username=? ORDER BY id DESC", (username,)
        ):
            with st.expander(f"{title} · {dt}"):
                st.write(body)
                if st.button("Delete", key=f"dn_{nid}"):
                    conn.execute("DELETE FROM notes WHERE id=? AND username=?", (nid, username))
                    conn.commit()
                    st.rerun()
    with t2:
        up = st.file_uploader("Upload PDF", type=["pdf"])
        if up and fitz:
            text = "\n\n".join(p.get_text() for p in fitz.open(stream=up.getvalue(), filetype="pdf"))
            st.text_area("Extracted text", text, height=260)

elif page == "Quizzes & Flashcards":
    st.header("Quizzes & Flashcards")
    topic = st.text_input("Topic")
    if st.button("Generate quiz", type="primary") and topic.strip():
        with st.spinner("Creating quiz..."):
            quiz, err = ask_ai(f"Create 5 MCQ questions with answers and short explanations on {topic}.")
        if err:
            st.warning(err)
        else:
            st.session_state.quiz_result = quiz
    if st.session_state.quiz_result:
        st.markdown(st.session_state.quiz_result)

elif page == "Study Planner":
    st.header("Study Planner")
    with st.form("task_form", clear_on_submit=True):
        task = st.text_input("Task")
        due = st.date_input("Due", value=date.today() + timedelta(days=1))
        if st.form_submit_button("Add", type="primary") and task.strip():
            conn.execute("INSERT INTO tasks(username,task,due) VALUES(?,?,?)", (username, task.strip(), due.isoformat()))
            conn.commit()
            st.rerun()
    for tid, txt, due, done in conn.execute(
        "SELECT id,task,due,done FROM tasks WHERE username=? ORDER BY done,due,id", (username,)
    ):
        col1, col2, col3 = st.columns([0.1, 0.75, 0.15])
        chk = col1.checkbox("done", value=bool(done), key=f"t_{tid}", label_visibility="collapsed")
        if int(chk) != done:
            conn.execute("UPDATE tasks SET done=? WHERE id=? AND username=?", (int(chk), tid, username))
            conn.commit()
            st.rerun()
        col2.markdown(f"~~{txt}~~ ({due})" if done else f"**{txt}** ({due})")
        if col3.button("Delete", key=f"td_{tid}"):
            conn.execute("DELETE FROM tasks WHERE id=? AND username=?", (tid, username))
            conn.commit()
            st.rerun()

elif page == "Focus Mode":
    st.header("Focus Mode")
    mins = st.select_slider("Minutes", [15, 25, 45, 60], value=25)
    if st.button("Start session", type="primary"):
        st.session_state.focus_seconds = mins * 60
        st.session_state.focus_started = datetime.now()
        st.session_state.focus_running = True
        st.rerun()
    if st.session_state.focus_running:
        rem = max(0, st.session_state.focus_seconds - int((datetime.now() - st.session_state.focus_started).total_seconds()))
        st.metric("Remaining", f"{rem // 60:02d}:{rem % 60:02d}")
        if st.button("Stop"):
            st.session_state.focus_running = False
            st.rerun()

elif page == "Video Recommendations":
    st.header("Video Recommendations")
    q = st.text_input("Topic")
    if q.strip():
        st.link_button("Search YouTube", "https://www.youtube.com/results?search_query=" + quote_plus(q + " tutorial"))

elif page == "Settings":
    st.header("Settings")
    st.write(f"Name: **{st.session_state.full_name}** (@{username})")
    st.write("Groq AI:", "Connected" if get_groq_client() else "Missing GROQ_API_KEY")
