import hashlib
import html
import json
import os
import re
import secrets
import sqlite3
import urllib.parse
import urllib.request
from collections import defaultdict
from contextlib import closing
from datetime import date, datetime, timedelta
from io import BytesIO

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="SmartStudy AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB = os.environ.get("SMARTSTUDY_DB", "smartstudy_users.db")
PRIMARY_MODEL = "openai/gpt-oss-120b"
FALLBACK_MODEL = "llama-3.1-8b-instant"

ACCENT_PALETTES = {
    "Blue": ("#4f46e5", "#0ea5e9", "rgba(79,70,229,.28)"),
    "Cyan": ("#0891b2", "#22d3ee", "rgba(8,145,178,.28)"),
    "Purple": ("#7c3aed", "#c026d3", "rgba(124,58,237,.28)"),
    "Pink": ("#db2777", "#f472b6", "rgba(219,39,119,.28)"),
}

DARK_VARS = """
--bg:#080d1f;
--bg2:#141c3d;
--card:#151d42;
--border:rgba(255,255,255,.16);
--text:#f4f6ff;
--muted:#bdc7ee;
--inp:#0e1636;
--side1:#0a1026;
--side2:#141c3d;
--shadow:0 12px 34px rgba(0,0,0,.42);
--hero:linear-gradient(115deg,#4338ca 0%,#2563eb 56%,#0891b2 100%);
--hero-text:#ffffff;
--hero-sub:rgba(255,255,255,.92);
--ok-bg:rgba(16,185,129,.16);
--ok-b:rgba(52,211,153,.45);
--ok-t:#6ee7b7;
--warn-bg:rgba(245,158,11,.16);
--warn-b:rgba(251,191,36,.45);
--warn-t:#fcd34d;
--scheme:dark;
"""

LIGHT_VARS = """
--bg:#f4f7fc;
--bg2:#ffffff;
--card:#ffffff;
--border:#d7e1ef;
--text:#132036;
--muted:#5a6b82;
--inp:#ffffff;
--side1:#eef3fa;
--side2:#e5ecf7;
--shadow:0 8px 24px rgba(19,32,54,.06);
--hero:linear-gradient(115deg,#dceeff 0%,#e7f0ff 55%,#dff7fc 100%);
--hero-text:#102038;
--hero-sub:#3b5270;
--ok-bg:#ecfdf5;
--ok-b:#a7f3d0;
--ok-t:#065f46;
--warn-bg:#fffbeb;
--warn-b:#fde68a;
--warn-t:#92400e;
--scheme:light;
"""

BASE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  __VARS__
  --ac1: __AC1__;
  --ac2: __AC2__;
  --ac-glow: __AC_GLOW__;
}

html, body, .stApp, [class*="css"] {
  font-family: 'Inter', system-ui, -apple-system, sans-serif;
  color-scheme: var(--scheme);
}

.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background: var(--bg);
  color: var(--text);
}

[data-testid="stHeader"], [data-testid="stToolbar"] {
  background: transparent;
}

.block-container {
  max-width: 1400px;
  padding-top: 1.25rem;
  padding-bottom: 4.5rem;
}

h1, h2, h3, h4, h5, h6 {
  color: var(--text) !important;
  letter-spacing: -0.02em;
}
[data-testid="stMain"] h1 { font-size: 2.05rem !important; font-weight: 800 !important; line-height: 1.18 !important; }
[data-testid="stMain"] h2 { font-size: 1.48rem !important; font-weight: 700 !important; }
[data-testid="stMain"] h3 { font-size: 1.18rem !important; font-weight: 700 !important; }

p, li, label, .stMarkdown, [data-testid="stMarkdownContainer"] {
  color: var(--text);
}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] *, .muted {
  color: var(--muted) !important;
}
a { color: var(--ac1); }
hr { border-color: var(--border) !important; }

/* Sidebar */
[data-testid="stSidebar"], [data-testid="stSidebar"] > div {
  background: linear-gradient(180deg, var(--side1), var(--side2)) !important;
  border-right: 1px solid var(--border) !important;
}
.brand { font-size: 1.32rem; font-weight: 800; color: var(--text); letter-spacing: -0.02em; }
.brand span { color: var(--ac2); }
.sidebar-label {
  font-size: 0.68rem;
  letter-spacing: 0.14em;
  font-weight: 800;
  color: var(--muted);
  margin: 1rem 0 0.45rem;
}
.profile-chip {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 11px 13px;
  margin: 12px 0;
  box-shadow: var(--shadow);
}
.profile-chip small { color: var(--muted); display: block; margin-top: 2px; }

[data-testid="stSidebar"] .stButton > button {
  position: relative;
  width: 100%;
  min-height: 2.6rem;
  justify-content: flex-start;
  text-align: left;
  padding: 0.55rem 0.8rem 0.55rem 2.15rem !important;
  margin: 0.12rem 0;
  border-radius: 12px !important;
  background: transparent !important;
  border: 1px solid transparent !important;
  color: var(--text) !important;
  font-weight: 600 !important;
  font-size: 0.9rem !important;
  transition: all 0.18s ease !important;
}
[data-testid="stSidebar"] .stButton > button::before {
  content: "";
  position: absolute;
  left: 11px;
  top: 50%;
  transform: translateY(-50%);
  width: 11px;
  height: 11px;
  border-radius: 50%;
  border: 1.5px solid var(--muted);
  background: transparent;
}
[data-testid="stSidebar"] .stButton > button:not([kind="primary"]):hover {
  background: var(--card) !important;
  border-color: var(--border) !important;
  transform: translateX(3px);
}
[data-testid="stSidebar"] .stButton > button[kind="primary"] {
  background: linear-gradient(105deg, var(--ac1), var(--ac2)) !important;
  color: #ffffff !important;
  border-color: transparent !important;
  box-shadow: 0 8px 22px var(--ac-glow) !important;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"]::before {
  background: #ffffff;
  border-color: #ffffff;
}

/* Buttons */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button, .stLinkButton > a {
  border-radius: 12px !important;
  background: linear-gradient(105deg, var(--ac1), var(--ac2)) !important;
  color: #ffffff !important;
  border: none !important;
  font-weight: 700 !important;
  box-shadow: 0 6px 18px var(--ac-glow) !important;
  transition: transform 0.18s ease, filter 0.18s ease !important;
}
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover, .stLinkButton > a:hover {
  filter: brightness(1.06);
  transform: translateY(-1px);
}

/* Inputs, selects, popovers, alerts */
.stTextInput input, .stTextArea textarea, .stNumberInput input,
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"],
div[data-baseweb="select"] > div {
  background: var(--inp) !important;
  color: var(--text) !important;
  -webkit-text-fill-color: var(--text) !important;
  border-color: var(--border) !important;
  border-radius: 12px !important;
}
[data-baseweb="popover"], [data-baseweb="popover"] > div, [data-baseweb="menu"], [role="listbox"],
[data-testid="stPopover"] [data-testid="stPopoverContent"] {
  background: var(--card) !important;
  color: var(--text) !important;
  border: 1px solid var(--border) !important;
}
[role="option"], [role="menuitem"], [data-baseweb="menu"] li {
  background: var(--card) !important;
  color: var(--text) !important;
}
[role="option"]:hover, [role="menuitem"]:hover, [data-baseweb="menu"] li:hover {
  background: rgba(124, 92, 255, 0.14) !important;
}
[data-testid="stExpander"], [data-testid="stForm"], [data-testid="stVerticalBlockBorderWrapper"] > div {
  background: var(--card) !important;
  border-color: var(--border) !important;
  border-radius: 16px !important;
}
[data-testid="stMetric"], [data-testid="stMetric"] > div {
  background: var(--card) !important;
  border: 1px solid var(--border) !important;
  border-radius: 16px !important;
}
[data-testid="stMetricLabel"], [data-testid="stMetricValue"], [data-testid="stMetricDelta"] {
  color: var(--text) !important;
}
[data-testid="stAlert"] {
  background: var(--card) !important;
  color: var(--text) !important;
  border: 1px solid var(--border) !important;
  border-radius: 14px !important;
}
[data-testid="stChatMessage"] {
  background: var(--card) !important;
  border: 1px solid var(--border) !important;
  border-radius: 16px !important;
}
[data-testid="stBottom"], [data-testid="stBottom"] > div {
  background: transparent !important;
}
[data-testid="stChatInput"] textarea {
  background: var(--inp) !important;
  color: var(--text) !important;
  -webkit-text-fill-color: var(--text) !important;
  border: 1px solid var(--border) !important;
  border-radius: 14px !important;
}
[data-testid="stFileUploader"] section {
  background: var(--inp) !important;
  border: 1.5px dashed var(--border) !important;
  border-radius: 16px !important;
}
[data-testid="stFileUploader"] * { color: var(--text) !important; }
[data-testid="stProgressBar"] > div > div {
  background: linear-gradient(90deg, var(--ac1), var(--ac2)) !important;
}

/* Cards */
.glass {
  background: var(--hero);
  border: 1px solid var(--border);
  border-radius: 20px;
  padding: 1.35rem 1.55rem;
  box-shadow: var(--shadow);
  margin-bottom: 1rem;
}
.glass h1, .glass h2, .glass h3 { color: var(--hero-text) !important; margin: 0.25rem 0 0.35rem !important; }
.glass p { color: var(--hero-sub) !important; margin: 0 !important; }

.panel, .tool-tile {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 18px;
  padding: 1.1rem 1.25rem;
  box-shadow: var(--shadow);
}
.tool-tile { min-height: 120px; }

.ss-metric-card {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 18px;
  padding: 16px;
  min-height: 116px;
  display: flex;
  align-items: center;
  gap: 14px;
  box-shadow: var(--shadow);
  margin-bottom: 10px;
}
.ss-metric-icon {
  width: 56px;
  height: 56px;
  min-width: 56px;
  border-radius: 15px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 26px;
  background: linear-gradient(135deg, var(--ac1), var(--ac2));
  color: #ffffff;
}
.ss-metric-label { font-size: 11.5px; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); }
.ss-metric-value { font-size: 23px; font-weight: 800; color: var(--text); line-height: 1.15; margin-top: 2px; }
.ss-metric-note { font-size: 12.5px; color: var(--muted); margin-top: 3px; }

.ss-badge-card {
  border-radius: 16px;
  padding: 14px 8px;
  text-align: center;
  min-height: 108px;
  background: var(--side1);
  border: 1px solid var(--border);
}
.ss-badge-card.unlocked {
  background: var(--card);
  border-color: var(--ac1);
}
.ss-badge-icon { font-size: 26px; margin-bottom: 6px; filter: grayscale(1); opacity: 0.45; }
.ss-badge-card.unlocked .ss-badge-icon { filter: none; opacity: 1; }
.ss-badge-name { font-size: 12px; font-weight: 700; color: var(--text); }
.ss-badge-state { font-size: 10.5px; color: var(--muted); margin-top: 4px; }

.successbox { background: var(--ok-bg); border: 1px solid var(--ok-b); color: var(--ok-t); border-radius: 13px; padding: 12px; margin: 0.5rem 0; }
.warnbox { background: var(--warn-bg); border: 1px solid var(--warn-b); color: var(--warn-t); border-radius: 13px; padding: 12px; margin: 0.5rem 0; }

.footer {
  text-align: center;
  color: var(--muted);
  border-top: 1px solid var(--border);
  padding: 1.4rem;
  margin-top: 3rem;
  font-size: 0.84rem;
}

/* Floating AI shortcut */
div[data-testid="stPopover"] {
  position: fixed !important;
  right: 22px !important;
  top: 76px !important;
  z-index: 99999 !important;
  width: 54px !important;
}
div[data-testid="stPopover"] > button {
  width: 54px !important;
  height: 54px !important;
  min-width: 54px !important;
  border-radius: 50% !important;
  padding: 0 !important;
  font-size: 22px !important;
  background: linear-gradient(135deg, var(--ac1), var(--ac2)) !important;
  color: #ffffff !important;
  border: 1px solid rgba(255, 255, 255, 0.55) !important;
}
</style>
"""


def esc(val) -> str:
    return html.escape(str(val or ""))


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB, check_same_thread=False, timeout=20)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(get_conn()) as c:
        c.execute(
            "CREATE TABLE IF NOT EXISTS users("
            "username TEXT PRIMARY KEY, full_name TEXT NOT NULL, salt TEXT NOT NULL, password_hash TEXT NOT NULL)"
        )
        c.execute(
            "CREATE TABLE IF NOT EXISTS study_sessions("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, session_date TEXT NOT NULL, "
            "minutes INTEGER NOT NULL, subject TEXT NOT NULL DEFAULT 'General')"
        )
        c.execute(
            "CREATE TABLE IF NOT EXISTS quiz_results("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, topic TEXT NOT NULL, "
            "score INTEGER NOT NULL, total INTEGER NOT NULL, result_date TEXT NOT NULL)"
        )
        c.execute(
            """CREATE TABLE IF NOT EXISTS user_pictures(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                filename TEXT NOT NULL,
                mime_type TEXT NOT NULL,
                image_data BLOB,
                image_url TEXT,
                source_url TEXT,
                artist TEXT,
                license TEXT,
                content_hash TEXT NOT NULL,
                added_at TEXT NOT NULL,
                UNIQUE(username, content_hash)
            )"""
        )
        c.commit()


def digest(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 180_000).hex()


def signup(full_name: str, username: str, password: str) -> bool:
    salt = secrets.token_hex(16)
    try:
        with closing(get_conn()) as c:
            c.execute(
                "INSERT INTO users VALUES(?,?,?,?)",
                (username.lower().strip(), full_name.strip(), salt, digest(password, salt)),
            )
            c.commit()
        return True
    except sqlite3.IntegrityError:
        return False


def login(username: str, password: str):
    with closing(get_conn()) as c:
        row = c.execute(
            "SELECT salt, password_hash, full_name FROM users WHERE username=?",
            (username.lower().strip(),),
        ).fetchone()
    if row and secrets.compare_digest(digest(password, row["salt"]), row["password_hash"]):
        return (row["salt"], row["password_hash"], row["full_name"])
    return None


def delete_account_data(username: str) -> None:
    u = username.strip().lower()
    with closing(get_conn()) as c:
        for tbl in ("study_sessions", "quiz_results", "user_pictures"):
            c.execute(f"DELETE FROM {tbl} WHERE username=?", (u,))
        c.execute("DELETE FROM users WHERE username=?", (u,))
        c.commit()
    load_progress.clear()
    load_user_pictures.clear()


@st.cache_data(ttl=15, show_spinner=False)
def load_progress(username: str):
    with closing(get_conn()) as c:
        study = [
            tuple(r)
            for r in c.execute(
                "SELECT session_date, minutes, subject FROM study_sessions WHERE username=? ORDER BY session_date",
                (username,),
            ).fetchall()
        ]
        quizzes = [
            tuple(r)
            for r in c.execute(
                "SELECT topic, score, total, result_date FROM quiz_results WHERE username=? ORDER BY result_date",
                (username,),
            ).fetchall()
        ]
    return study, quizzes


def save_study_session(username: str, minutes: int, subject: str) -> None:
    with closing(get_conn()) as c:
        c.execute(
            "INSERT INTO study_sessions(username, session_date, minutes, subject) VALUES(?,?,?,?)",
            (username, date.today().isoformat(), int(minutes), (subject or "General").strip()),
        )
        c.commit()
    load_progress.clear()


def save_quiz_result(username: str, item: dict) -> None:
    with closing(get_conn()) as c:
        c.execute(
            "INSERT INTO quiz_results(username, topic, score, total, result_date) VALUES(?,?,?,?,?)",
            (
                username,
                item.get("topic", "Quiz"),
                int(item["score"]),
                int(item["total"]),
                item.get("date", date.today().isoformat()),
            ),
        )
        c.commit()
    load_progress.clear()


@st.cache_data(ttl=30, show_spinner=False)
def load_user_pictures(username: str):
    with closing(get_conn()) as c:
        return [
            tuple(r)
            for r in c.execute(
                """SELECT id, filename, mime_type, image_data, image_url, source_url, artist, license, added_at
                   FROM user_pictures WHERE username=? ORDER BY id DESC""",
                (username,),
            ).fetchall()
        ]


def save_user_picture(
    username: str,
    filename: str,
    mime_type: str,
    image_data=None,
    image_url=None,
    source_url=None,
    artist="User upload",
    license_name="User-provided image",
) -> bool:
    payload = image_data if image_data is not None else (image_url or "").encode("utf-8")
    fingerprint = hashlib.sha256(payload).hexdigest()
    with closing(get_conn()) as c:
        cur = c.execute(
            """INSERT OR IGNORE INTO user_pictures
               (username, filename, mime_type, image_data, image_url, source_url, artist, license, content_hash, added_at)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (
                username,
                filename,
                mime_type,
                image_data,
                image_url,
                source_url,
                artist,
                license_name,
                fingerprint,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        c.commit()
        added = cur.rowcount == 1
    if added:
        load_user_pictures.clear()
    return added


def delete_user_picture(username: str, picture_id: int) -> bool:
    with closing(get_conn()) as c:
        cur = c.execute(
            "DELETE FROM user_pictures WHERE id=? AND username=?",
            (int(picture_id), username),
        )
        c.commit()
        removed = cur.rowcount == 1
    if removed:
        load_user_pictures.clear()
    return removed


# -------------------- Session state & CSS --------------------
init_db()
defaults = {
    "logged": False,
    "auth_mode": "Login",
    "theme": "Light",
    "accent_choice": "Blue",
    "page": "Dashboard",
    "assignments": [],
    "study_minutes": 0,
    "activities": 0,
    "quiz_history": [],
    "chat_history": [],
    "flashcards": [],
    "last_topic": "",
    "streak_days": [],
    "study_sessions": [],
    "uploaded_pdf_names": set(),
}
for k, v in defaults.items():
    st.session_state.setdefault(k, v)

st.session_state.setdefault("theme_widget", st.session_state.theme)


def apply_theme_choice() -> None:
    st.session_state.theme = st.session_state.theme_widget


def apply_accent_choice() -> None:
    dot_map = {"🔵 Blue": "Blue", "🩵 Cyan": "Cyan", "🟣 Purple": "Purple", "🩷 Pink": "Pink"}
    st.session_state.accent_choice = dot_map.get(st.session_state.accent_dot_widget, "Blue")


ac1, ac2, ac_glow = ACCENT_PALETTES.get(st.session_state.accent_choice, ACCENT_PALETTES["Blue"])
theme_vars = LIGHT_VARS if st.session_state.theme == "Light" else DARK_VARS
css = (
    BASE_CSS.replace("__VARS__", theme_vars)
    .replace("__AC1__", ac1)
    .replace("__AC2__", ac2)
    .replace("__AC_GLOW__", ac_glow)
)
st.markdown(css, unsafe_allow_html=True)


# -------------------- AI helpers --------------------
def api_key() -> str:
    try:
        k = st.secrets.get("GROQ_API_KEY", "")
        if k:
            return str(k)
    except Exception:
        pass
    return os.environ.get("GROQ_API_KEY", "")


@st.cache_resource
def _groq_client(key: str):
    from groq import Groq
    return Groq(api_key=key, timeout=40, max_retries=1)


def ai_conversation(history, system="You are SmartStudy AI, a helpful university tutor. Be clear, structured, and honest about uncertainty."):
    key = api_key()
    if not key:
        return None
    messages = [{"role": "system", "content": system}] + [
        {"role": role, "content": content} for role, content in history[-20:]
    ]
    for model in (PRIMARY_MODEL, FALLBACK_MODEL):
        try:
            res = _groq_client(key).chat.completions.create(
                model=model, messages=messages, temperature=0.45, max_tokens=3000
            )
            return res.choices[0].message.content
        except Exception as e:
            st.session_state.last_ai_error = str(e)[:240]
    return None


def ai(prompt: str, system="You are SmartStudy AI, a careful and encouraging university tutor."):
    return ai_conversation([("user", prompt)], system=system)


def ai_or_demo(prompt: str, demo: str, system=None):
    out = ai(prompt, system) if system else ai(prompt)
    return (out, False) if out else (demo, True)


def safe_json(raw):
    if not raw:
        return None
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.I)
    try:
        return json.loads(cleaned)
    except Exception:
        m = re.search(r"\{.*\}", cleaned, re.S)
        if m:
            try:
                return json.loads(m.group())
            except Exception:
                return None
    return None


def status_banner(demo: bool) -> None:
    if demo:
        st.markdown(
            '<div class="warnbox">🟡 Demo Mode: live Groq AI is unavailable. Set <b>GROQ_API_KEY</b> in secrets or <code>.env</code> for live generation.</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown('<div class="successbox">🟢 Live AI · Powered by Groq</div>', unsafe_allow_html=True)


# -------------------- Auth gate --------------------
if not st.session_state.logged:
    st.markdown(
        '<div style="max-width:560px;margin:5vh auto 1rem;text-align:center">'
        '<div style="font-size:3rem">🎓</div>'
        '<div class="brand" style="font-size:2.2rem">SmartStudy <span>AI</span></div>'
        '<p class="muted">Your personal AI-powered university study space</p></div>',
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 1.5, 1])
    with mid:
        with st.container(border=True):
            st.markdown("### " + ("Welcome back" if st.session_state.auth_mode == "Login" else "Create your student account"))
            if st.session_state.auth_mode == "Login":
                with st.form("login_form"):
                    u = st.text_input("Username")
                    p = st.text_input("Password", type="password")
                    if st.form_submit_button("Login", use_container_width=True):
                        r = login(u, p)
                        if r:
                            st.session_state.logged = True
                            st.session_state.full_name = r[2]
                            st.session_state.username = u.lower().strip()
                            st.rerun()
                        else:
                            st.error("Incorrect username or password.")
                if st.button("New student? Create an account", use_container_width=True):
                    st.session_state.auth_mode = "Sign Up"
                    st.rerun()
            else:
                with st.form("signup_form"):
                    n = st.text_input("Full name")
                    u = st.text_input("Choose username")
                    p = st.text_input("Password", type="password")
                    p2 = st.text_input("Confirm password", type="password")
                    if st.form_submit_button("Create account", use_container_width=True):
                        if not n.strip() or not u.strip() or not p:
                            st.warning("Complete all fields.")
                        elif not re.fullmatch(r"[A-Za-z0-9_.-]{3,24}", u.strip()):
                            st.warning("Username must be 3–24 letters, numbers, dots, _ or -.")
                        elif len(p) < 6:
                            st.warning("Use at least 6 characters for your password.")
                        elif p != p2:
                            st.warning("Passwords do not match.")
                        elif signup(n, u, p):
                            st.session_state.logged = True
                            st.session_state.full_name = n.strip()
                            st.session_state.username = u.lower().strip()
                            st.rerun()
                        else:
                            st.error("That username is already taken.")
                if st.button("Already registered? Login", use_container_width=True):
                    st.session_state.auth_mode = "Login"
                    st.rerun()
    st.markdown('<div class="footer">Built with Streamlit + AI</div>', unsafe_allow_html=True)
    st.stop()


# -------------------- Shared helpers --------------------
def record_activity() -> None:
    st.session_state.activities += 1
    d = date.today().isoformat()
    if d not in st.session_state.streak_days:
        st.session_state.streak_days.append(d)


def compute_streak(study_rows, quiz_rows) -> int:
    days = {str(r[0]) for r in study_rows} | {str(r[3]) for r in quiz_rows} | set(st.session_state.streak_days)
    cur = date.today()
    if cur.isoformat() not in days:
        cur -= timedelta(days=1)
    n = 0
    while cur.isoformat() in days:
        n += 1
        cur -= timedelta(days=1)
    return n


def page_header(title: str, subtitle: str, icon: str = "✨") -> None:
    st.markdown(
        f'<div class="glass"><h1>{icon} {esc(title)}</h1><p>{esc(subtitle)}</p></div>',
        unsafe_allow_html=True,
    )


def topic_controls(key: str = "topic"):
    a, b = st.columns([3, 1])
    with a:
        t = st.text_input("Topic / subject", key=key, placeholder="e.g. Cell biology, Python functions, calculus")
    with b:
        l = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], key=f"{key}_level")
    st.session_state.last_topic = t
    return t, l


def demo_summary(topic: str) -> str:
    return (
        f"## {topic}\n\n"
        f"**Overview:** Start with the core definition of {topic}, identify its key components, and map how they interact.\n\n"
        "### Key points\n- Core definition and scope\n- Essential terms and formulas\n- Step-by-step workflow\n- Worked example and common pitfalls"
    )


@st.cache_data(ttl=900, show_spinner=False)
def search_commons_images(query: str, limit: int = 8):
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "iiurlwidth": 700,
    }
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "SmartStudyAI/1.0 (educational image search)"})
    with urllib.request.urlopen(req, timeout=18) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    out = []
    for item in payload.get("query", {}).get("pages", {}).values():
        info = (item.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        img_url = info.get("thumburl") or info.get("url")
        if not img_url:
            continue
        def plain(k, default="Not specified"):
            v = re.sub(r"<[^>]+>", "", str(meta.get(k, {}).get("value", default))).strip()
            return v or default
        out.append({
            "title": item.get("title", "Educational image").replace("File:", ""),
            "image": img_url,
            "page": info.get("descriptionurl", "https://commons.wikimedia.org/"),
            "artist": plain("Artist", "Author not listed"),
            "license": plain("LicenseShortName", "Check source page"),
        })
    return out


def render_topic_diagram(markdown_text: str, title: str, style: str = "Mind map") -> BytesIO:
    import matplotlib.pyplot as plt
    import networkx as nx

    lines = [ln.rstrip() for ln in (markdown_text or "").splitlines() if ln.strip()]
    root = title.strip() or "Main topic"
    g = nx.DiGraph()
    g.add_node(0, label=root[:58], depth=0)
    stack = [(0, -1)]
    nid = 1
    for raw in lines:
        s = raw.strip()
        if s.startswith("#"):
            cand = s.lstrip("#").strip()
            if cand and len(cand) < 90:
                root = cand
            continue
        m = re.match(r"^(\s*)(?:[-*+]|\d+[.)])\s+(.+)$", raw)
        if not m:
            continue
        indent = len(m.group(1).replace("\t", "    "))
        label = re.sub(r"\*\*|__|`|\*", "", m.group(2).strip())
        if not label:
            continue
        depth = max(1, indent // 2 + 1)
        while len(stack) > 1 and stack[-1][1] >= depth:
            stack.pop()
        g.add_node(nid, label=label[:58], depth=depth)
        g.add_edge(stack[-1][0], nid)
        stack.append((nid, depth))
        nid += 1
    g.nodes[0]["label"] = root[:58]
    if g.number_of_nodes() == 1:
        for i, lbl in enumerate(["Definition", "Key concepts", "Examples", "Applications", "Revision"], 1):
            g.add_node(i, label=lbl, depth=1)
            g.add_edge(0, i)

    is_light = st.session_state.theme == "Light"
    bg_col = "#f4f7fc" if is_light else "#121936"
    fig, ax = plt.subplots(figsize=(12, max(6, min(10, g.number_of_nodes() * 0.34))))
    fig.patch.set_facecolor(bg_col)
    ax.set_facecolor(bg_col)

    if style == "Flowchart":
        pos = nx.multipartite_layout(g, subset_key="depth", align="vertical", scale=2)
    else:
        pos = nx.spring_layout(g, seed=17, k=1.25, iterations=120)

    nx.draw_networkx_edges(g, pos, ax=ax, edge_color=ac1, width=1.6, arrows=True, arrowsize=15, alpha=0.85)
    for depth in sorted({d["depth"] for _, d in g.nodes(data=True)}):
        nodes = [n for n, d in g.nodes(data=True) if d["depth"] == depth]
        fill = ac1 if depth == 0 else ("#dbeafe" if is_light else "#263369")
        nx.draw_networkx_nodes(
            g, pos, nodelist=nodes,
            node_shape="s" if style == "Flowchart" else "o",
            node_color=fill, edgecolors=ac2, linewidths=1.5,
            node_size=2500 if depth == 0 else 1850, ax=ax,
        )
    labels = {n: d["label"] for n, d in g.nodes(data=True)}
    text_colors = {n: ("#ffffff" if d["depth"] == 0 or not is_light else "#132036") for n, d in g.nodes(data=True)}
    for n, (x, y) in pos.items():
        ax.text(x, y, labels[n], fontsize=8, fontweight="bold", ha="center", va="center", color=text_colors[n])
    ax.set_title(title, fontsize=15, fontweight="bold", color="#132036" if is_light else "#f4f6ff", pad=16)
    ax.axis("off")
    fig.tight_layout()
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=190, bbox_inches="tight", facecolor=bg_col)
    plt.close(fig)
    buf.seek(0)
    return buf


def chart_style(ax) -> None:
    is_light = st.session_state.theme == "Light"
    ax.set_facecolor("#ffffff" if is_light else "#151d42")
    ax.tick_params(colors="#475569" if is_light else "#cbd5e1", labelsize=8.5)
    for sp in ax.spines.values():
        sp.set_color("#d7e1ef" if is_light else "#334175")
    ax.grid(axis="y", alpha=0.25)


# -------------------- Sidebar --------------------
menu_items = [
    ("🏠", "Dashboard"),
    ("🤖", "AI Study Assistant"),
    ("📝", "Assignment Helper"),
    ("📚", "AI Notes Generator"),
    ("📄", "PDF Notes Reader"),
    ("🗺️", "AI Mind Maps"),
    ("🖼️", "Add Pictures"),
    ("🎬", "Video Recommendations"),
    ("📝", "Practice & Exams"),
    ("✅", "Quiz Checker"),
    ("🧠", "Smart Revision Mode"),
    ("🃏", "Smart Flashcards"),
    ("📅", "Study Planner"),
    ("⏱️", "Focus Mode"),
]
all_pages = [label for _, label in menu_items] + ["Student Profile", "My Performance & Analytics", "Settings"]
if st.session_state.page not in all_pages:
    st.session_state.page = "Dashboard"

with st.sidebar:
    st.markdown('<div class="brand">🎓 SmartStudy <span>AI</span></div>', unsafe_allow_html=True)
    st.caption("Intelligent learning platform")
    st.markdown(
        f'<div class="profile-chip"><b>👩‍🎓 {esc(st.session_state.full_name)}</b>'
        f'<small>@{esc(st.session_state.username)} · University Student</small></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="sidebar-label">MENU</div>', unsafe_allow_html=True)
    for icon, label in menu_items:
        if st.button(
            f"{icon}  {label}",
            key=f"nav_{label}",
            use_container_width=True,
            type="primary" if st.session_state.page == label else "secondary",
        ):
            st.session_state.page = label
            st.rerun()
    if st.button(
        "📊  My Progress",
        key="nav_progress",
        use_container_width=True,
        type="primary" if st.session_state.page == "My Performance & Analytics" else "secondary",
    ):
        st.session_state.page = "My Performance & Analytics"
        st.rerun()
    if st.button(
        "👤  Student Profile",
        key="nav_profile",
        use_container_width=True,
        type="primary" if st.session_state.page == "Student Profile" else "secondary",
    ):
        st.session_state.page = "Student Profile"
        st.rerun()
    st.divider()
    if st.button(
        "⚙️  Settings",
        key="nav_settings",
        use_container_width=True,
        type="primary" if st.session_state.page == "Settings" else "secondary",
    ):
        st.session_state.page = "Settings"
        st.rerun()
    if st.button("↪ Log out", key="sidebar_logout", use_container_width=True):
        st.session_state.logged = False
        st.session_state.auth_mode = "Login"
        st.rerun()

page = st.session_state.page
if page in ("Question Bank", "Quiz Generator", "Exam Paper Generator"):
    page = "Practice & Exams"
    st.session_state.page = page

# -------------------- Pages --------------------
if page == "Dashboard":
    first_name = st.session_state.full_name.split()[0]
    page_header(f"Welcome back, {first_name}!", "Your learning overview — every number updates from your recorded activity.", "🏠")

    study_rows, quiz_rows = load_progress(st.session_state.username)
    total_minutes = sum(int(r[1]) for r in study_rows)
    valid_quizzes = [r for r in quiz_rows if int(r[2]) > 0]
    avg_pct = (100 * sum(int(r[1]) for r in valid_quizzes) / sum(int(r[2]) for r in valid_quizzes)) if valid_quizzes else None
    active_streak = compute_streak(study_rows, quiz_rows)

    subject_scores = defaultdict(list)
    for topic_v, score_v, total_v, _ in valid_quizzes:
        subject_scores[str(topic_v)].append(100 * int(score_v) / int(total_v))
    subj_avg = {k: sum(v) / len(v) for k, v in subject_scores.items()}
    strongest = max(subj_avg, key=subj_avg.get) if subj_avg else "—"
    weakest = min(subj_avg, key=subj_avg.get) if subj_avg else "—"

    notes_count = len(st.session_state.uploaded_pdf_names)
    xp = len(study_rows) * 5 + len(quiz_rows) * 10
    level = xp // 60 + 1
    xp_to_next = 60 - (xp % 60)

    metric_cards = [
        ("📊", "Overall performance", f"{avg_pct:.1f}%" if avg_pct is not None else "—", "average quiz marks"),
        ("📝", "Quizzes attempted", str(len(quiz_rows)), "total attempts"),
        ("📄", "Notes uploaded", str(notes_count), "PDF notes · this session"),
        ("⏱️", "Study hours", f"{total_minutes / 60:.1f}", "focus + quizzes"),
        ("🔥", "Study streak", f"{active_streak} days", "consecutive active days"),
        ("💪", "Strongest subject", strongest, "best average quiz score"),
        ("🎯", "Weakest subject", weakest, "area to practise next"),
        ("🏅", f"Level {level}", f"{xp} XP", f"next at {xp + xp_to_next} XP"),
    ]
    for start in (0, 4):
        cols = st.columns(4)
        for col, (ic, lbl, val, note) in zip(cols, metric_cards[start : start + 4]):
            col.markdown(
                f'<div class="ss-metric-card"><div class="ss-metric-icon">{ic}</div>'
                f'<div><div class="ss-metric-label">{esc(lbl)}</div>'
                f'<div class="ss-metric-value">{esc(val)}</div>'
                f'<div class="ss-metric-note">{esc(note)}</div></div></div>',
                unsafe_allow_html=True,
            )

    st.markdown("### 🎯 Target progress")
    cur_avg = avg_pct if avg_pct is not None else 0.0
    st.caption(f"Current average {cur_avg:.1f}% · target 80%")
    st.progress(min(cur_avg / 80.0, 1.0))

    st.markdown("### 🤖 AI daily recommendation")
    if not quiz_rows and not notes_count:
        rec = "Upload notes in **PDF Notes Reader**, revise them, then test yourself in **Practice & Exams**."
    elif weakest != "—" and weakest != strongest:
        rec = f"Give **{weakest}** extra attention today — review one concept, then run a short quiz."
    else:
        rec = "Keep your momentum: revise one topic, use active recall, and log a focus session."
    st.info(rec)

    c_left, c_right = st.columns(2)
    with c_left:
        st.markdown("### 📅 Today's study plan")
        if st.session_state.assignments:
            for item in st.session_state.assignments:
                mark = "✅" if item.get("done") else "⬜"
                st.write(f"{mark} **{item.get('subject', 'General')}** — {item.get('title', 'Assignment')}")
        else:
            st.caption("No tasks added yet. Add assignments below or open Study Planner.")
    with c_right:
        st.markdown("### 🕘 Recent quiz results")
        if quiz_rows:
            for topic_v, score_v, total_v, d_v in reversed(quiz_rows[-5:]):
                pct = round(100 * int(score_v) / int(total_v)) if int(total_v) else 0
                st.write(f"**{topic_v}** · {score_v}/{total_v} ({pct}%) · {d_v}")
        else:
            st.caption("No quizzes recorded yet.")

    st.markdown("### 🏅 Achievement badges")
    badges = [
        ("🎯", "First Quiz", len(quiz_rows) >= 1),
        ("💯", "Perfect Score", any(int(r[1]) == int(r[2]) and int(r[2]) > 0 for r in valid_quizzes)),
        ("🔥", "7-Day Streak", active_streak >= 7),
        ("📚", "Study Master", total_minutes >= 600),
        ("🏆", "Quiz Champion", len(quiz_rows) >= 10),
        ("🧠", "Revision Expert", notes_count >= 1 and len(quiz_rows) >= 1),
        ("⭐", "Top Performer", avg_pct is not None and avg_pct >= 90),
        ("📅", "Consistent Learner", active_streak >= 3),
    ]
    bcols = st.columns(8)
    for col, (ic, name, ok) in zip(bcols, badges):
        col.markdown(
            f'<div class="ss-badge-card {"unlocked" if ok else ""}">'
            f'<div class="ss-badge-icon">{ic}</div>'
            f'<div class="ss-badge-name">{esc(name)}</div>'
            f'<div class="ss-badge-state">{"Unlocked" if ok else "Locked"}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("### 📝 Assignments")
    for i, a in enumerate(st.session_state.assignments):
        l, r = st.columns([5, 1])
        l.markdown(f"**{esc(a['subject'])}** · {esc(a['title'])}  \n<small class='muted'>{esc(a.get('due') or 'No due date')}</small>", unsafe_allow_html=True)
        if a.get("done"):
            r.caption("Completed")
        elif r.button("Done", key=f"dash_done_{i}"):
            st.session_state.assignments[i]["done"] = True
            record_activity()
            st.rerun()
    with st.expander("＋ Add an assignment"):
        with st.form("add_assignment"):
            sub = st.text_input("Subject")
            title = st.text_input("Assignment title")
            due = st.text_input("Due date (optional)", placeholder="e.g. 24 December")
            if st.form_submit_button("Add assignment"):
                if sub.strip() and title.strip():
                    st.session_state.assignments.append(
                        {"subject": sub.strip(), "title": title.strip(), "due": due.strip() or "Not set", "done": False}
                    )
                    st.rerun()
                else:
                    st.warning("Enter both a subject and assignment title.")

elif page == "Student Profile":
    page_header("Student Profile", "Manage your learning identity and study preferences.", "👤")
    with st.container(border=True):
        st.text_input("Full name", value=st.session_state.full_name, disabled=True)
        st.text_input("Username", value=st.session_state.username, disabled=True)
        st.info("Passwords are stored as salted PBKDF2 hashes in SQLite.")
    study_rows, quiz_rows = load_progress(st.session_state.username)
    x, y, z = st.columns(3)
    x.metric("Activities", st.session_state.activities)
    y.metric("Quiz attempts", len(quiz_rows))
    z.metric("Focus minutes", sum(int(r[1]) for r in study_rows))

elif page == "Add Pictures":
    page_header("Add Pictures", "Build your study picture library with uploads and attributed Wikimedia Commons images.", "🖼️")
    q = st.text_input("Search educational pictures", placeholder="e.g. cell structure, network topology")
    if st.button("Search pictures", use_container_width=True):
        if not q.strip():
            st.warning("Enter a search phrase first.")
        else:
            try:
                with st.spinner("Searching Wikimedia Commons..."):
                    st.session_state.pic_results = search_commons_images(q.strip(), limit=10)
            except Exception as e:
                st.warning(f"Picture search failed: {e}")
    for i, item in enumerate(st.session_state.get("pic_results") or []):
        with st.container(border=True):
            c1, c2 = st.columns([1, 2])
            c1.image(item["image"], caption=item["title"], use_container_width=True)
            c2.markdown(f"**{esc(item['title'])}**")
            c2.caption(f"Author: {item['artist']} · Licence: {item['license']}")
            c2.markdown(f"[Source page]({item['page']})")
            if c2.button("＋ Add to my pictures", key=f"add_pic_{i}"):
                if save_user_picture(
                    st.session_state.username, item["title"], "image/remote",
                    image_url=item["image"], source_url=item["page"],
                    artist=item["artist"], license_name=item["license"],
                ):
                    st.success("Added to library.")
                    st.rerun()
                else:
                    st.info("Already in your library.")

    st.divider()
    uploads = st.file_uploader("Upload pictures", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True)
    if uploads and st.button("Save uploaded pictures", use_container_width=True):
        saved = 0
        for f in uploads:
            raw = f.getvalue()
            if raw and len(raw) <= 10 * 1024 * 1024 and (f.type or "").startswith("image/"):
                if save_user_picture(st.session_state.username, f.name, f.type, image_data=raw):
                    saved += 1
        st.success(f"Saved {saved} picture(s).")
        st.rerun()

    st.divider()
    saved_pics = load_user_pictures(st.session_state.username)
    cols = st.columns(2)
    for idx, pic in enumerate(saved_pics):
        pid, fname, _, img_data, img_url, src_url, artist, lic, added = pic
        with cols[idx % 2]:
            with st.container(border=True):
                if img_data:
                    st.image(bytes(img_data), caption=fname, use_container_width=True)
                elif img_url:
                    st.image(img_url, caption=fname, use_container_width=True)
                st.caption(f"Author: {artist or '—'} · Licence: {lic or '—'} · {added or ''}")
                if src_url:
                    st.markdown(f"[Source]({src_url})")
                if st.button("Remove", key=f"del_pic_{pid}"):
                    delete_user_picture(st.session_state.username, pid)
                    st.rerun()

elif page == "AI Study Assistant":
    page_header("AI Study Assistant", "Ask questions, debug code, or work through concepts with context.", "🤖")
    if st.button("＋ New chat", key="new_chat"):
        st.session_state.chat_history = []
        st.rerun()
    for who, msg in st.session_state.chat_history:
        with st.chat_message(who, avatar="🧑‍🎓" if who == "user" else "🤖"):
            st.markdown(msg)
    prompt = st.chat_input("Message SmartStudy AI...")
    if prompt:
        st.session_state.chat_history.append(("user", prompt.strip()))
        with st.spinner("Thinking..."):
            ans = ai_conversation(st.session_state.chat_history)
        st.session_state.chat_history.append(
            ("assistant", ans or "Live AI is unavailable right now. Check GROQ_API_KEY and try again.")
        )
        st.rerun()

elif page == "AI Notes Generator":
    page_header("AI Notes Generator", "Generate structured notes from a topic or pasted lecture text.", "📚")
    mode = st.radio("Source", ["A topic", "My pasted text"], horizontal=True)
    if mode == "A topic":
        topic, level = topic_controls("notes_topic")
        source = ""
    else:
        topic = "Pasted lecture material"
        level = st.selectbox("Level", ["Easy", "Medium", "Advanced"], key="pasted_lvl")
        source = st.text_area("Paste lecture notes", height=180)
    if st.button("Generate study notes", use_container_width=True):
        if (mode == "A topic" and not topic.strip()) or (mode == "My pasted text" and not source.strip()):
            st.warning("Provide a topic or text first.")
        else:
            with st.spinner("Generating notes..."):
                out, demo = ai_or_demo(
                    f"Create structured university notes on {topic} ({level}). Include headings, key terms, examples, and 5 review questions.\n{source[:18000]}",
                    demo_summary(topic),
                )
            status_banner(demo)
            st.markdown(out)
            record_activity()

elif page == "PDF Notes Reader":
    page_header("PDF Notes Reader", "Extract text from PDFs and generate summaries, definitions, or practice questions.", "📄")
    uploaded = st.file_uploader("Upload a text-based PDF", type=["pdf"])
    if uploaded:
        st.session_state.uploaded_pdf_names.add(uploaded.name)
        try:
            from pypdf import PdfReader
            reader = PdfReader(uploaded)
            text = "\n".join(pg.extract_text() or "" for pg in reader.pages)
            if not text.strip():
                st.warning("No selectable text found (scanned PDFs need OCR).")
            else:
                st.success(f"Read {len(reader.pages)} pages · {len(text):,} characters.")
                with st.expander("Preview text"):
                    st.text(text[:6000])
                action = st.selectbox("Output", ["Concise summary", "Detailed notes", "Key definitions", "Practice questions"])
                if st.button("Generate from PDF", use_container_width=True):
                    with st.spinner("Reading PDF..."):
                        out, demo = ai_or_demo(f"Task: {action}. Use ONLY this PDF text:\n{text[:22000]}", demo_summary(uploaded.name))
                    status_banner(demo)
                    st.markdown(out)
                    record_activity()
        except Exception as e:
            st.error(f"Could not read PDF: {e}")

elif page == "Assignment Helper":
    page_header("Assignment Helper", "Break down prompts, build outlines, and improve drafts.", "📝")
    with st.form("assign_form"):
        subj = st.text_input("Subject")
        prompt = st.text_area("Assignment brief", height=140)
        task = st.selectbox("Task", ["Explain requirements", "Create outline", "Review my draft", "Suggest key points"])
        if st.form_submit_button("Get guidance", use_container_width=True):
            if not prompt.strip():
                st.warning("Paste the assignment brief first.")
            else:
                with st.spinner("Working..."):
                    out, demo = ai_or_demo(f"Subject: {subj}. Task: {task}.\nBrief:\n{prompt}", demo_summary(subj or "Assignment"))
                status_banner(demo)
                st.markdown(out)
                record_activity()

elif page == "Smart Revision Mode":
    page_header("Smart Revision Mode", "Recap, active recall prompts, and a quick revision sequence.", "🧠")
    topic, level = topic_controls("rev_topic")
    if st.button("Build revision pack", use_container_width=True):
        if not topic.strip():
            st.warning("Enter a topic first.")
        else:
            with st.spinner("Building pack..."):
                out, demo = ai_or_demo(f"Create a {level} revision pack on {topic}: recap, 6 key facts, 5 recall questions, pitfalls.", demo_summary(topic))
            status_banner(demo)
            st.markdown(out)
            record_activity()

elif page == "Practice & Exams":
    page_header("Practice & Exams", "Generate a balanced practice paper with MCQs, short answers, and essays.", "📝")
    with st.form("practice_form"):
        topic = st.text_input("Subject / topic")
        level = st.selectbox("Difficulty", ["Easy", "Balanced", "Challenging"])
        number = st.slider("Questions", 5, 30, 10)
        marks = st.selectbox("Total marks", [20, 30, 50, 75, 100])
        duration = st.selectbox("Duration", ["30 min", "1 hour", "1.5 hours", "2 hours"])
        include_key = st.checkbox("Include answer key", value=True)
        if st.form_submit_button("Generate paper", use_container_width=True):
            if not topic.strip():
                st.warning("Enter a topic first.")
            else:
                with st.spinner("Generating paper..."):
                    out, demo = ai_or_demo(
                        f"Create a {level} exam paper on {topic}, {number} questions, {marks} marks, {duration}. Answer key: {include_key}.",
                        demo_summary(topic),
                    )
                status_banner(demo)
                st.markdown(out)
                record_activity()

elif page == "Quiz Checker":
    page_header("Quiz Checker", "Grade MCQ responses against an answer key and log your score.", "✅")
    with st.form("checker_form"):
        quiz_topic = st.text_input("Subject / topic", placeholder="e.g. Calculus")
        key_txt = st.text_area("Answer key", placeholder="1:A, 2:C, 3:B", height=85)
        ans_txt = st.text_area("Your answers", placeholder="1:B, 2:C, 3:B", height=85)
        if st.form_submit_button("Check answers", use_container_width=True):
            def pairs(s):
                return {int(n): l for n, l in re.findall(r"(?:Q)?\s*(\d+)\s*[:.)-]\s*([A-D])\b", s.upper())}
            corr, sub = pairs(key_txt), pairs(ans_txt)
            if not corr or not sub:
                st.warning("Use the format 1:A, 2:C, 3:B.")
            else:
                common = sorted(set(corr) & set(sub))
                score = sum(corr[q] == sub[q] for q in common)
                st.markdown(f"### Score: {score} / {len(corr)}")
                st.progress(score / len(corr))
                item = {"topic": quiz_topic.strip() or "Answer check", "score": score, "total": len(corr), "date": date.today().isoformat()}
                st.session_state.quiz_history.append(item)
                save_quiz_result(st.session_state.username, item)
                record_activity()

elif page == "Smart Flashcards":
    page_header("Smart Flashcards", "Active-recall cards for terms, definitions, and concepts.", "🃏")
    topic, level = topic_controls("flash_topic")
    n = st.slider("Cards", 5, 20, 8)
    if st.button("Generate flashcards", use_container_width=True):
        if not topic.strip():
            st.warning("Enter a topic first.")
        else:
            raw = ai(f'Return ONLY JSON {{"cards":[{{"front":"...","back":"..."}}]}} with {n} {level} flashcards on {topic}.')
            data = safe_json(raw)
            cards = data.get("cards") if isinstance(data, dict) else None
            demo = False
            if not isinstance(cards, list) or not cards:
                cards = [{"front": f"Key concept {i+1} in {topic}", "back": f"Define and give an example for {topic}."} for i in range(n)]
                demo = True
            st.session_state.flashcards = cards[:n]
            st.session_state.flash_demo = demo
            record_activity()
            st.rerun()
    if st.session_state.flashcards:
        status_banner(st.session_state.get("flash_demo", True))
        for i, card in enumerate(st.session_state.flashcards):
            with st.expander(f"🃏 {i+1}. {card.get('front', 'Card')}"):
                st.markdown(card.get("back", ""))

elif page == "AI Mind Maps":
    page_header("AI Mind Maps & Diagrams", "Generate nested outlines and downloadable NetworkX diagrams.", "🗺️")
    topic, level = topic_controls("mind_topic")
    style = st.selectbox("Style", ["Mind map", "Flowchart"])
    if st.button("Generate diagram", use_container_width=True):
        if not topic.strip():
            st.warning("Enter a topic first.")
        else:
            fallback = f"## {topic}\n- Overview\n  - Definition\n- Core parts\n  - Component A\n  - Component B\n- Applications\n  - Example"
            out, demo = ai_or_demo(
                f"Create a {style.lower()} outline on {topic} ({level}) as nested Markdown bullets.",
                fallback,
            )
            st.session_state.mind_out = out
            st.session_state.mind_demo = demo
            st.session_state.mind_title = topic
            st.session_state.mind_style = style
            record_activity()
    if st.session_state.get("mind_out"):
        status_banner(st.session_state.mind_demo)
        st.markdown(st.session_state.mind_out)
        img = render_topic_diagram(st.session_state.mind_out, st.session_state.mind_title, st.session_state.mind_style)
        st.image(img, use_container_width=True)
        st.download_button("⬇️ Download PNG", data=img.getvalue(), file_name="mindmap.png", mime="image/png", use_container_width=True)

elif page == "Study Planner":
    page_header("Study Planner", "Build a day-by-day study schedule around your deadline.", "📅")
    with st.form("plan_form"):
        subj = st.text_input("Subject")
        topics = st.text_area("Topics")
        days = st.slider("Days", 1, 30, 7)
        hours = st.slider("Hours/day", 1, 8, 2)
        if st.form_submit_button("Create plan", use_container_width=True):
            if not subj.strip() or not topics.strip():
                st.warning("Enter subject and topics.")
            else:
                out, demo = ai_or_demo(f"Create a {days}-day plan ({hours}h/day) for {subj}: {topics}", demo_summary(subj))
                status_banner(demo)
                st.markdown(out)
                record_activity()

elif page == "Focus Mode":
    page_header("Focus Mode", "Log completed study blocks to your progress charts.", "⏱️")
    subj = st.text_input("Subject", placeholder="e.g. Computer Science")
    mins = st.select_slider("Session length", [15, 20, 25, 30, 45, 60], value=25)
    st.markdown(
        f'<div class="glass" style="text-align:center"><div style="font-size:3.5rem;font-weight:800">{mins}:00</div>'
        '<p>Record your completed session below to update XP, streak, and charts.</p></div>',
        unsafe_allow_html=True,
    )
    if st.button("Record completed session", use_container_width=True):
        save_study_session(st.session_state.username, mins, subj or "General")
        record_activity()
        st.success(f"Logged {mins} minutes.")

elif page == "Video Recommendations":
    page_header("Video Recommendations", "Open topic-specific YouTube searches.", "🎬")
    topic = st.text_input("Topic", value=st.session_state.last_topic)
    style = st.selectbox("Style", ["Beginner explanation", "University lecture", "Worked examples"])
    if topic.strip():
        q = urllib.parse.quote_plus(f"{topic} {style} educational")
        st.link_button("Search on YouTube ↗", f"https://www.youtube.com/results?search_query={q}", use_container_width=True)

elif page == "My Performance & Analytics":
    import matplotlib.pyplot as plt
    page_header("My Progress", "Study time, quiz trends, and subject breakdowns.", "📊")
    study_rows, quiz_rows = load_progress(st.session_state.username)
    today_d = date.today()
    last7 = [(today_d - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    daily = {d: 0 for d in last7}
    for d_v, m_v, _ in study_rows:
        if d_v in daily:
            daily[d_v] += int(m_v)
    valid_q = [r for r in quiz_rows if int(r[2]) > 0]
    avg_q = (sum(r[1] / r[2] for r in valid_q) / len(valid_q) * 100) if valid_q else None

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Streak", f"{compute_streak(study_rows, quiz_rows)} days")
    c2.metric("Total minutes", sum(int(r[1]) for r in study_rows))
    c3.metric("Quizzes", len(quiz_rows))
    c4.metric("Average score", f"{avg_q:.0f}%" if avg_q is not None else "—")

    is_light = st.session_state.theme == "Light"
    bg_col = "#f4f7fc" if is_light else "#0e1636"
    if any(daily.values()):
        fig, ax = plt.subplots(figsize=(10, 3.0))
        fig.patch.set_facecolor(bg_col)
        ax.bar([datetime.strptime(d, "%Y-%m-%d").strftime("%a") for d in last7], [daily[d] for d in last7], color=ac1)
        ax.set_ylabel("Minutes")
        chart_style(ax)
        fig.tight_layout()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)
    else:
        st.info("Log a focus session to see weekly study activity.")

elif page == "Settings":
    page_header("Settings", "Theme, accent colour, and account controls.", "⚙️")
    st.radio("Appearance", ["Dark", "Light"], key="theme_widget", horizontal=True, on_change=apply_theme_choice)
    dots = ["🔵 Blue", "🩵 Cyan", "🟣 Purple", "🩷 Pink"]
    rev_dot = {"Blue": "🔵 Blue", "Cyan": "🩵 Cyan", "Purple": "🟣 Purple", "Pink": "🩷 Pink"}
    st.session_state.setdefault("accent_dot_widget", rev_dot.get(st.session_state.accent_choice, "🔵 Blue"))
    st.radio("Accent", dots, key="accent_dot_widget", horizontal=True, on_change=apply_accent_choice)

    st.divider()
    with st.expander("Delete my account permanently"):
        with st.form("delete_acct"):
            conf = st.text_input("Type DELETE to confirm")
            if st.form_submit_button("Permanently delete my account", use_container_width=True):
                if conf.strip() != "DELETE":
                    st.error("Type DELETE exactly.")
                else:
                    delete_account_data(st.session_state.username)
                    keep = {"theme", "theme_widget", "accent_choice", "accent_dot_widget"}
                    for k in list(st.session_state.keys()):
                        if k not in keep:
                            del st.session_state[k]
                    st.session_state.logged = False
                    st.session_state.auth_mode = "Login"
                    st.session_state.page = "Dashboard"
                    st.rerun()

with st.popover("🤖", help="Open SmartStudy AI"):
    st.markdown("### SmartStudy AI")
    st.caption("Jump to the full assistant.")
    if st.button("Open AI Study Assistant", key="pop_chat", use_container_width=True):
        st.session_state.page = "AI Study Assistant"
        st.rerun()

st.markdown('<div class="footer">Built with Streamlit + AI · Verify academic facts with course sources.</div>', unsafe_allow_html=True)
