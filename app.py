"""
Smart Study AI - Intelligent Personal Learning Platform
University ICT Final Project

Stack : Streamlit (UI) | Groq API (AI) | scikit-learn (real ML) | SQLite (records)
        PyMuPDF (PDF) | Plotly (charts) | ReportLab (PDF export)

Sections of this file
  1. Setup & database          6. Quiz generation / attempt / grading
  2. Styling (CSS)             7. Machine-learning module (scikit-learn)
  3. AI helpers (Groq)         8. Planner, readiness, achievements
  4. PDF helpers               9. Pages (one function per sidebar item)
  5. Student data & stats     10. Main app / navigation

Secrets (Streamlit Cloud -> App settings -> Secrets):
    GROQ_API_KEY = "gsk_xxx"
    ADMIN_PASSWORD = "optional-admin-password"   # only for full DB backup
"""
import importlib, subprocess, sys

# Safety net: if Streamlit Cloud did not install a package from requirements.txt, install it now.
for _mod, _pip in [("pandas", "pandas"), ("numpy", "numpy"), ("plotly", "plotly"), ("fitz", "PyMuPDF"),
                   ("sklearn", "scikit-learn"), ("reportlab", "reportlab"), ("groq", "groq")]:
    try:
        importlib.import_module(_mod)
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", _pip])

import streamlit as st
import streamlit.components.v1 as components
import sqlite3, json, os, io, re, hashlib, secrets, math, random, time, uuid, html
from contextlib import closing
from datetime import datetime, date, timedelta
from xml.sax.saxutils import escape as xml_escape

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import fitz  # PyMuPDF
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, accuracy_score, confusion_matrix
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

st.set_page_config(page_title="Smart Study AI", page_icon="🎓", layout="wide",
                   initial_sidebar_state="expanded")

APP_NAME = "Smart Study AI"
DB_PATH = os.environ.get("SSAI_DB", "smart_study_ai.db")
DEFAULT_MODEL = "openai/gpt-oss-120b"
FALLBACK_MODEL = "openai/gpt-oss-20b"
MODEL_CHOICES = [DEFAULT_MODEL, FALLBACK_MODEL]
LEVELS = ["Beginner", "Intermediate", "Advanced"]
KIND_NAMES = {"quiz": "Quiz", "revision-test": "Revision test", "exam": "Exam paper",
              "weak-retest": "Weak-topic retest", "demo": "Demo"}
QTYPE_LABELS = {"mcq": "Multiple choice", "tf": "True / False", "fill": "Fill in the blanks",
                "short": "Short answer", "long": "Long answer"}


# =====================================================================
# 1. DATABASE
# =====================================================================
SCHEMA = """
CREATE TABLE IF NOT EXISTS students(sid TEXT PRIMARY KEY, name TEXT, pw_hash TEXT, salt TEXT,
  university TEXT, program TEXT, semester TEXT, subjects TEXT, study_hours REAL DEFAULT 2,
  target REAL DEFAULT 80, pref_time TEXT DEFAULT 'Evening', level TEXT DEFAULT 'Intermediate',
  photo BLOB, is_demo INTEGER DEFAULT 0, created TEXT);
CREATE TABLE IF NOT EXISTS exams(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, subject TEXT, exam_date TEXT);
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, subject TEXT, chapter TEXT,
  filename TEXT, pages TEXT, pdf BLOB, created TEXT);
CREATE TABLE IF NOT EXISTS topics(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, note_id INTEGER,
  subject TEXT, topic TEXT, done INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS quizzes(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, subject TEXT, topic TEXT,
  qtype TEXT, difficulty TEXT, total_marks REAL, questions TEXT, kind TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, quiz_id INTEGER, subject TEXT,
  kind TEXT, score REAL, total REAL, pct REAL, correct INTEGER, wrong INTEGER, unanswered INTEGER,
  seconds INTEGER, answers TEXT, results TEXT, feedback TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS topic_perf(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, attempt_id INTEGER,
  subject TEXT, topic TEXT, got REAL, total REAL, question TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, subject TEXT,
  minutes REAL, created TEXT);
CREATE TABLE IF NOT EXISTS plans(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, subject TEXT, task TEXT,
  day TEXT, start TEXT, minutes INTEGER, done INTEGER DEFAULT 0, auto INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS achievements(sid TEXT, key TEXT, created TEXT, PRIMARY KEY(sid, key));
CREATE TABLE IF NOT EXISTS predictions(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, predicted REAL,
  current_avg REAL, target REAL, level TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS chats(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, conv TEXT, role TEXT,
  content TEXT, subject TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS flashcards(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, subject TEXT, topic TEXT,
  front TEXT, back TEXT, status TEXT DEFAULT 'new', hard INTEGER DEFAULT 0, created TEXT);
CREATE TABLE IF NOT EXISTS papers(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, title TEXT, subject TEXT,
  data TEXT, created TEXT);
"""


def _conn():
    c = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=20)
    c.row_factory = sqlite3.Row
    return c


def ex(sql, params=()):
    """Run an INSERT/UPDATE/DELETE. Returns last row id (or None on error)."""
    try:
        with closing(_conn()) as c:
            cur = c.execute(sql, params)
            c.commit()
            return cur.lastrowid
    except sqlite3.Error as e:
        st.error(f"Database error: {e}")
        return None


def qall(sql, params=()):
    try:
        with closing(_conn()) as c:
            return [dict(r) for r in c.execute(sql, params).fetchall()]
    except sqlite3.Error as e:
        st.error(f"Database error: {e}")
        return []


def qone(sql, params=()):
    r = qall(sql, params)
    return r[0] if r else None


def qdf(sql, params=()):
    return pd.DataFrame(qall(sql, params))


THEME_TOML = """[theme]
base = "dark"
primaryColor = "#7c5cff"
backgroundColor = "#080d1f"
secondaryBackgroundColor = "#141c3d"
textColor = "#f4f6ff"
font = "sans serif"
"""


def ensure_theme_config():
    """Create .streamlit/config.toml (dark base theme) if missing; applies from the next app restart."""
    try:
        if not os.path.exists(".streamlit/config.toml"):
            os.makedirs(".streamlit", exist_ok=True)
            with open(".streamlit/config.toml", "w") as f:
                f.write(THEME_TOML)
    except Exception:
        pass


@st.cache_resource
def init_db():
    ensure_theme_config()
    with closing(_conn()) as c:
        c.executescript(SCHEMA)
        c.commit()
    return True


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def today():
    return date.today()


def hash_pw(pw, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt_hex), 120_000).hex()


def get_student(sid):
    return qone("SELECT * FROM students WHERE sid=?", (sid,))


def subj_list(s):
    subs = [x.strip() for x in (s.get("subjects") or "").split(",") if x.strip()]
    return subs or ["General"]


def esc(t):
    return html.escape(str(t))


# =====================================================================
# 2. STYLING
# =====================================================================
DARK_VARS = """--bg:#080d1f;--bg2:#141c3d;--card:rgba(255,255,255,.07);--card-solid:#151d42;--border:rgba(255,255,255,.17);
--text:#f4f6ff;--muted:#bdc7ee;--inp:#0e1636;--side1:#0a1026;--side2:#1a1547;--shadow:0 12px 34px rgba(0,0,0,.45);
--accent:#9a8cff;--ok-t:#6ee7a0;--warn-t:#fcd34d;--bad-t:#fca5a5;--info-t:#93c5fd;--drop:#101a40;--drop-b:#9a8cff;"""
LIGHT_VARS = """--bg:#f0f3ff;--bg2:#ffffff;--card:#ffffff;--card-solid:#ffffff;--border:rgba(25,35,90,.2);
--text:#0f1735;--muted:#46517c;--inp:#ffffff;--side1:#ffffff;--side2:#e8e5ff;--shadow:0 12px 34px rgba(60,70,150,.14);
--accent:#5b3df5;--ok-t:#15803d;--warn-t:#a16207;--bad-t:#b91c1c;--info-t:#1d4ed8;--drop:#f5f3ff;--drop-b:#6d4aff;"""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root{__VARS__ --p1:#7c5cff;--p2:#3b82f6;--p3:#22d3ee;}
html,body,.stApp,[class*="css"]{font-family:'Inter',system-ui,sans-serif;}
.stApp{background:radial-gradient(1100px 600px at 8% -8%,rgba(124,92,255,.30),transparent 60%),
 radial-gradient(900px 520px at 100% 0%,rgba(34,211,238,.16),transparent 55%),var(--bg);color:var(--text);}
header[data-testid="stHeader"]{background:transparent;}
header[data-testid="stHeader"] *{color:var(--text)!important;}
.block-container{padding-top:1.3rem;padding-bottom:3rem;max-width:1250px;}
.stApp p,.stApp li,.stApp label,.stApp .stMarkdown,.stApp span,.stApp small,.stApp td,.stApp th{color:var(--text);}
h1,h2,h3,h4,h5,h6{color:var(--text)!important;letter-spacing:-.015em;}
h4{border-left:4px solid var(--accent);padding-left:10px;}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] *{color:var(--muted)!important;}
[data-testid="stWidgetLabel"],[data-testid="stWidgetLabel"] *{color:var(--text)!important;font-weight:600;}
a{color:var(--accent)!important;}
code{color:var(--text)!important;background:rgba(124,92,255,.18)!important;border-radius:6px;}
::placeholder{color:var(--muted)!important;opacity:.85!important;}
::-webkit-scrollbar{width:10px;height:10px}::-webkit-scrollbar-thumb{background:rgba(124,92,255,.5);border-radius:8px}
/* sidebar */
[data-testid="stSidebar"]{background:linear-gradient(185deg,var(--side1),var(--side2));border-right:1px solid var(--border);}
[data-testid="stSidebar"] *{color:var(--text);}
[data-testid="stSidebar"] div[role="radiogroup"]{gap:3px;}
[data-testid="stSidebar"] div[role="radiogroup"] label{padding:10px 14px;border-radius:12px;border:1px solid transparent;
 transition:all .2s ease;cursor:pointer;width:100%;}
[data-testid="stSidebar"] div[role="radiogroup"] label:hover{background:rgba(124,92,255,.2);transform:translateX(3px);}
[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child{display:none;}
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked){
 background:linear-gradient(90deg,#6d4aff,#3b82f6);border-color:transparent;box-shadow:0 6px 20px rgba(109,74,255,.45);}
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) *{color:#fff!important;}
[data-testid="stSidebar"] div[role="radiogroup"] label p{font-weight:600;font-size:.93rem;margin:0;}
.brand{display:flex;align-items:center;gap:12px;padding:6px 4px 14px 4px;}
.brand b{font-size:1.2rem;font-weight:800;color:var(--text)!important;}
.brand small{display:block;color:var(--muted)!important;font-size:.72rem;}
/* hero */
.hero{position:relative;overflow:hidden;border-radius:22px;padding:26px 30px;margin-bottom:18px;color:#fff;
 background:linear-gradient(120deg,#4b30d4 0%,#2f6fe6 58%,#0b93b8 100%);box-shadow:0 18px 50px rgba(75,48,212,.4);
 animation:fadeUp .6s ease both;}
.hero:before{content:"";position:absolute;right:-60px;top:-70px;width:260px;height:260px;border-radius:50%;background:rgba(255,255,255,.13);}
.hero:after{content:"";position:absolute;right:120px;bottom:-90px;width:200px;height:200px;border-radius:50%;background:rgba(255,255,255,.08);}
.hero h1,.hero p,.hero span{color:#fff!important;margin:0;position:relative;z-index:1;border:0;padding:0;}
.hero h1{font-size:1.85rem;font-weight:800;text-shadow:0 2px 10px rgba(0,0,0,.25);}
.hero p{opacity:.95;margin-top:6px;font-size:1rem;}
/* cards */
.kpi{display:flex;gap:14px;align-items:center;background:var(--card-solid);border:1px solid var(--border);
 border-radius:18px;padding:16px 18px;box-shadow:var(--shadow);transition:transform .2s ease,border-color .2s ease;
 animation:fadeUp .5s ease both;margin-bottom:10px;}
.kpi:hover{transform:translateY(-3px);border-color:var(--accent);}
.kpi-i{font-size:1.7rem;width:52px;height:52px;border-radius:14px;display:flex;align-items:center;justify-content:center;
 background:linear-gradient(135deg,#6d4aff,#22b8d6);flex:0 0 52px;box-shadow:0 6px 16px rgba(109,74,255,.4);}
.kpi-l{font-size:.74rem;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;font-weight:700;}
.kpi-v{font-size:1.45rem;font-weight:800;line-height:1.15;color:var(--text);}
.kpi-s{font-size:.76rem;color:var(--muted);}
.panel{background:var(--card-solid);border:1px solid var(--border);border-radius:18px;padding:18px 20px;
 box-shadow:var(--shadow);margin-bottom:14px;animation:fadeUp .5s ease both;}
.pill{display:inline-block;padding:4px 12px;border-radius:999px;font-size:.78rem;font-weight:700;margin-right:6px;border:1px solid currentColor;}
.pill.ok{background:rgba(34,197,94,.16);color:var(--ok-t)!important;}
.pill.warn{background:rgba(245,158,11,.16);color:var(--warn-t)!important;}
.pill.bad{background:rgba(239,68,68,.16);color:var(--bad-t)!important;}
.pill.info{background:rgba(59,130,246,.16);color:var(--info-t)!important;}
.badge{display:inline-flex;flex-direction:column;align-items:center;width:116px;padding:12px 6px;margin:5px;
 border-radius:16px;border:1px solid var(--border);background:var(--card-solid);text-align:center;}
.badge.on{border-color:#f59e0b;background:linear-gradient(160deg,rgba(245,158,11,.25),rgba(124,92,255,.2));box-shadow:0 6px 18px rgba(245,158,11,.25);}
.badge.off{opacity:.55;filter:grayscale(.7);}
.badge .ic{font-size:1.9rem;}.badge .nm{font-size:.76rem;font-weight:700;margin-top:3px;color:var(--text);}
.flash{min-height:230px;display:flex;align-items:center;justify-content:center;text-align:center;padding:28px;
 border-radius:22px;font-size:1.35rem;font-weight:700;border:1px solid var(--border);box-shadow:var(--shadow);color:#fff;
 background:linear-gradient(145deg,#5b3df5,#2f6fe6);}
.flash.back{background:linear-gradient(145deg,#0b8aa8,#15803d);}
.timer{font-size:4.6rem;font-weight:800;text-align:center;letter-spacing:.04em;color:var(--accent)!important;}
.demo-banner{padding:10px 16px;border-radius:14px;background:rgba(245,158,11,.16);border:1px solid rgba(245,158,11,.6);
 margin-bottom:14px;font-weight:600;color:var(--text);}
/* inputs */
.stTextInput input,.stTextArea textarea,.stNumberInput input,.stDateInput input,.stTimeInput input{
 background:var(--inp)!important;color:var(--text)!important;-webkit-text-fill-color:var(--text)!important;
 border:1.5px solid var(--border)!important;border-radius:12px!important;}
.stTextInput input:focus,.stTextArea textarea:focus,.stNumberInput input:focus{border-color:var(--accent)!important;box-shadow:0 0 0 3px rgba(124,92,255,.28)!important;}
[data-testid="stNumberInput"] button{background:var(--inp)!important;color:var(--text)!important;border:1px solid var(--border)!important;}
[data-testid="stNumberInput"] button *{color:var(--text)!important;}
div[data-baseweb="select"]>div,div[data-baseweb="base-input"]{background:var(--inp)!important;color:var(--text)!important;border:1.5px solid var(--border)!important;border-radius:12px!important;}
div[data-baseweb="select"] *,div[data-baseweb="tag"] *{color:var(--text)!important;}
div[data-baseweb="tag"]{background:rgba(124,92,255,.35)!important;}
div[data-baseweb="select"] svg{fill:var(--text)!important;}
[data-baseweb="popover"],[data-baseweb="popover"] > div{background:var(--card-solid)!important;}
[data-baseweb="popover"] ul,[data-baseweb="popover"] div[role="listbox"],[data-baseweb="menu"]{background:var(--card-solid)!important;}
[data-baseweb="popover"] li,[data-baseweb="popover"] li *,[data-baseweb="popover"] [role="option"]{color:var(--text)!important;background:transparent!important;}
[data-baseweb="popover"] li:hover,[data-baseweb="popover"] [role="option"]:hover,[data-baseweb="popover"] [aria-selected="true"]{background:rgba(124,92,255,.3)!important;}
[data-baseweb="calendar"],[data-baseweb="calendar"] *{background:var(--card-solid)!important;color:var(--text)!important;}
[data-baseweb="calendar"] [aria-selected="true"],[data-baseweb="calendar"] [aria-selected="true"] *{background:#6d4aff!important;color:#fff!important;}
[data-testid="stCheckbox"] label *,[data-testid="stRadio"] label *{color:var(--text)!important;}
[data-testid="stSlider"] *{color:var(--text);}
[data-testid="stSlider"] [role="slider"]{background:var(--accent)!important;}
[data-testid="stTickBarMin"],[data-testid="stTickBarMax"]{color:var(--muted)!important;}
/* FILE UPLOADER */
[data-testid="stFileUploader"] section,[data-testid="stFileUploaderDropzone"]{background:var(--drop)!important;
 border:2px dashed var(--drop-b)!important;border-radius:18px!important;padding:22px!important;transition:all .2s ease;}
[data-testid="stFileUploaderDropzone"]:hover{background:rgba(124,92,255,.18)!important;border-style:solid!important;
 box-shadow:0 0 0 4px rgba(124,92,255,.22);}
[data-testid="stFileUploaderDropzone"] *{color:var(--text)!important;}
[data-testid="stFileUploaderDropzone"] small{color:var(--muted)!important;}
[data-testid="stFileUploaderDropzone"] svg{fill:var(--accent)!important;color:var(--accent)!important;}
[data-testid="stFileUploaderDropzone"] button{background:linear-gradient(90deg,#6d4aff,#3b82f6)!important;border:0!important;
 border-radius:12px!important;font-weight:700!important;padding:.5rem 1.1rem!important;box-shadow:0 6px 16px rgba(79,70,229,.4);}
[data-testid="stFileUploaderDropzone"] button,[data-testid="stFileUploaderDropzone"] button *{color:#fff!important;}
[data-testid="stFileUploaderFile"],[data-testid="stFileUploaderFile"] *{color:var(--text)!important;}
[data-testid="stFileUploaderFile"]{background:var(--card-solid);border:1px solid var(--border);border-radius:12px;padding:6px 10px;margin-top:6px;}
[data-testid="stFileUploaderFile"] svg{fill:var(--accent)!important;}
/* buttons */
.stButton>button,.stFormSubmitButton>button,.stDownloadButton>button{border:0;border-radius:12px;padding:.55rem 1.2rem;font-weight:700;
 color:#fff!important;background:linear-gradient(90deg,#6d4aff,#3b82f6);box-shadow:0 6px 18px rgba(79,70,229,.38);transition:all .18s ease;}
.stButton>button *,.stFormSubmitButton>button *,.stDownloadButton>button *{color:#fff!important;}
.stButton>button:hover,.stFormSubmitButton>button:hover,.stDownloadButton>button:hover{transform:translateY(-2px);
 box-shadow:0 10px 26px rgba(79,70,229,.55);filter:brightness(1.1);}
.stButton>button:disabled{opacity:.45;box-shadow:none;}
[data-testid="stPopover"]>button,[data-testid="stPopoverButton"]{background:var(--card-solid)!important;border:1.5px solid var(--border)!important;box-shadow:none!important;}
[data-testid="stPopover"]>button *{color:var(--text)!important;}
/* tabs / expanders / misc */
.stTabs [data-baseweb="tab-list"]{gap:6px;border-bottom:1px solid var(--border);}
.stTabs [data-baseweb="tab"]{border-radius:12px 12px 0 0;padding:8px 16px;font-weight:600;}
.stTabs [data-baseweb="tab"] *{color:var(--muted)!important;}
.stTabs [aria-selected="true"]{background:rgba(124,92,255,.25);}
.stTabs [aria-selected="true"] *{color:var(--text)!important;}
.stTabs [data-baseweb="tab-highlight"]{background:var(--accent)!important;}
[data-testid="stExpander"]{border:1px solid var(--border)!important;border-radius:14px!important;background:var(--card-solid);}
[data-testid="stExpander"] summary *{color:var(--text)!important;font-weight:600;}
[data-testid="stMetric"]{background:var(--card-solid);border:1px solid var(--border);border-radius:16px;padding:12px 16px;}
[data-testid="stAlert"]{border-radius:14px;}
[data-testid="stAlert"] *{color:var(--text)!important;}
[data-testid="stForm"]{border:1px solid var(--border);border-radius:18px;background:var(--card);}
.stProgress>div>div>div>div{background:linear-gradient(90deg,#7c5cff,#22d3ee);}
.stProgress [data-testid="stMarkdownContainer"] p{color:var(--text)!important;}
[data-testid="stChatMessage"]{background:var(--card-solid);border:1px solid var(--border);border-radius:16px;}
[data-testid="stChatInput"]{background:var(--inp)!important;border:1.5px solid var(--border);border-radius:16px;}
[data-testid="stChatInput"] textarea{color:var(--text)!important;-webkit-text-fill-color:var(--text)!important;background:transparent!important;}
[data-testid="stBottom"]>div,[data-testid="stBottomBlockContainer"]{background:transparent!important;}
[data-testid="stToast"],[data-testid="stToast"] *{color:var(--text)!important;}
[data-testid="stToast"]{background:var(--card-solid)!important;border:1px solid var(--border);}
[data-testid="stDataFrame"],[data-testid="stDataEditor"]{border:1px solid var(--border);border-radius:14px;overflow:hidden;}
[data-testid="stImage"] img{border-radius:14px;}
@keyframes fadeUp{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
@media(max-width:768px){.hero{padding:18px}.hero h1{font-size:1.35rem}.kpi{padding:12px}.kpi-v{font-size:1.15rem}
 .timer{font-size:3rem}.block-container{padding:1rem .7rem}.flash{font-size:1.05rem;min-height:170px}}
</style>
"""

LOGO = ("""<svg width="46" height="46" viewBox="0 0 64 64"><defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#7c5cff"/><stop offset="1" stop-color="#22d3ee"/></linearGradient></defs>
<rect width="64" height="64" rx="16" fill="url(#lg)"/><path d="M10 26 32 15l22 11-22 11z" fill="#fff"/>
<path d="M19 33v10c0 4 6.5 8 13 8s13-4 13-8V33l-13 6z" fill="#fff" opacity=".88"/>
<circle cx="54" cy="29" r="2.6" fill="#fff"/><path d="M54 31v10" stroke="#fff" stroke-width="2"/></svg>""")


def inject_css():
    want = st.session_state.get("theme", "dark")
    vars_ = DARK_VARS if want == "dark" else LIGHT_VARS
    css = CSS.replace("__VARS__", vars_)
    # Tables are drawn on a canvas that follows Streamlit's own base theme; invert them if it differs from ours
    try:
        base = st.context.theme.type
    except Exception:
        base = None
    if base in ("light", "dark") and base != want:
        css = css.replace("</style>", '[data-testid="stDataFrame"],[data-testid="stDataEditor"]{filter:invert(1) hue-rotate(180deg);}</style>')
    st.markdown(css, unsafe_allow_html=True)


def hero(title, sub, icon=""):
    st.markdown(f'<div class="hero"><h1>{icon} {esc(title)}</h1><p>{esc(sub)}</p></div>', unsafe_allow_html=True)


def kpi_html(icon, label, value, sub=""):
    return (f'<div class="kpi"><div class="kpi-i">{icon}</div><div><div class="kpi-l">{esc(label)}</div>'
            f'<div class="kpi-v">{esc(value)}</div><div class="kpi-s">{esc(sub)}</div></div></div>')


def kpis(items):
    cols = st.columns(len(items))
    for col, it in zip(cols, items):
        col.markdown(kpi_html(*it), unsafe_allow_html=True)


def panel(title, body_html):
    st.markdown(f'<div class="panel"><h4>{title}</h4>{body_html}</div>', unsafe_allow_html=True)


def style_fig(fig, h=360):
    light = st.session_state.get("theme", "dark") == "light"
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=45, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#0f1735" if light else "#f4f6ff"),
                      colorway=["#7c5cff", "#22d3ee", "#3b82f6", "#f59e0b", "#22c55e", "#ef4444", "#ec4899"])
    fig.update_xaxes(gridcolor="rgba(128,138,190,.18)")
    fig.update_yaxes(gridcolor="rgba(128,138,190,.18)")
    return fig


def goto(page):
    """Navigate to a sidebar page (applied at the top of the next run)."""
    st.session_state["_goto"] = page
    st.rerun()


# =====================================================================
# 3. AI HELPERS (GROQ)
# =====================================================================
def get_key():
    try:
        k = st.secrets["GROQ_API_KEY"]
    except Exception:
        k = os.environ.get("GROQ_API_KEY", "")
    return k or ""


@st.cache_resource
def _client(key):
    from groq import Groq
    return Groq(api_key=key)


def ai_chat(messages, json_mode=False, temperature=0.4, max_tokens=2500):
    """Call Groq. Returns (text, error). Never raises."""
    key = get_key()
    if not key:
        return None, ("Groq API key is missing. Add GROQ_API_KEY in Streamlit Secrets "
                      "(App settings -> Secrets) and restart the app.")
    try:
        configured_model = st.secrets.get("GROQ_MODEL", os.environ.get("GROQ_MODEL", DEFAULT_MODEL))
    except Exception:
        configured_model = os.environ.get("GROQ_MODEL", DEFAULT_MODEL)
    models = [st.session_state.get("model", configured_model), FALLBACK_MODEL]
    last = ""
    for m in dict.fromkeys(models):
        for attempt in range(2):
            try:
                kw = dict(model=m, messages=messages, temperature=temperature, max_tokens=max_tokens)
                if json_mode:
                    kw["response_format"] = {"type": "json_object"}
                r = _client(key).chat.completions.create(**kw)
                return r.choices[0].message.content, None
            except Exception as e:  # network, auth, rate-limit, model errors
                last = str(e)
                low = last.lower()
                if "429" in last or "rate" in low:
                    time.sleep(2 * (attempt + 1))
                    continue
                if "401" in last or "invalid api key" in low:
                    return None, "The Groq API key is invalid. Please check your Streamlit Secrets."
                break
    if "429" in last or "rate" in last.lower():
        return None, "The AI service is busy (rate limit). Please wait about a minute and try again."
    return None, f"The AI service could not answer right now. ({last[:160]})"


def parse_json(text):
    if not text:
        return None
    t = text.strip()
    t = re.sub(r"^```(?:json)?|```$", "", t, flags=re.M).strip()
    try:
        return json.loads(t)
    except Exception:
        a, b = t.find("{"), t.rfind("}")
        if a != -1 and b > a:
            try:
                return json.loads(t[a:b + 1])
            except Exception:
                return None
    return None


def ai_json(system, user, max_tokens=3500, temperature=0.4):
    """Ask for structured JSON. Returns (obj, error). Retries once on bad JSON."""
    sys_msg = system + " Respond with ONE valid JSON object only. No markdown, no commentary."
    for _ in range(2):
        txt, err = ai_chat([{"role": "system", "content": sys_msg}, {"role": "user", "content": user}],
                           json_mode=True, temperature=temperature, max_tokens=max_tokens)
        if err:
            return None, err
        obj = parse_json(txt)
        if isinstance(obj, dict):
            return obj, None
    return None, "The AI returned an invalid response. Please try again."


def ai_text(system, user, max_tokens=1500, temperature=0.4):
    return ai_chat([{"role": "system", "content": system}, {"role": "user", "content": user}],
                   temperature=temperature, max_tokens=max_tokens)


NOTES_SYSTEM = ("You are a friendly university tutor. Use ONLY the study notes provided. Mention the page "
                "number like (p. 5) when you use a fact. If the answer is not in the notes, clearly say "
                "'This is not covered in the uploaded notes' instead of inventing information.")


# =====================================================================
# 4. PDF HELPERS
# =====================================================================
STOP = set("the a an of and or to in is are for on with as by what how why explain give me from this that these "
           "those about notes pdf page please tell can you".split())


def tok(t):
    return [w for w in re.findall(r"[a-zA-Z]{3,}", t.lower()) if w not in STOP]


def extract_pdf(data):
    """Return list of page texts. Raises ValueError with a friendly message."""
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception:
        raise ValueError("This file could not be opened as a PDF. It may be corrupted or password protected.")
    if doc.page_count == 0:
        raise ValueError("The PDF has no pages.")
    return [p.get_text("text").strip() for p in doc]


@st.cache_data(show_spinner=False, max_entries=40)
def render_page(note_id, page_no, zoom=1.5):
    row = qone("SELECT pdf FROM notes WHERE id=?", (note_id,))
    if not row or not row["pdf"]:
        return None
    doc = fitz.open(stream=row["pdf"], filetype="pdf")
    pix = doc[page_no].get_pixmap(matrix=fitz.Matrix(zoom, zoom))
    return pix.tobytes("png")


def sample_text(pages, lo=0, hi=None, budget=9000):
    hi = len(pages) if hi is None else hi
    idx = [i for i in range(lo, hi) if pages[i].strip()]
    if not idx:
        return ""
    per = max(350, budget // len(idx))
    out, used = [], 0
    for i in idx:
        t = pages[i][:per]
        if used + len(t) > budget:
            break
        out.append(f"[Page {i + 1}]\n{t}")
        used += len(t)
    return "\n\n".join(out)


def retrieve(pages, query, budget=9000, per_page=2800):
    """Tiny keyword retriever: choose the pages most relevant to the question."""
    n = len(pages)
    if n == 0:
        return ""
    forced = [int(x) - 1 for x in re.findall(r"page\s*(\d+)", query.lower()) if 0 < int(x) <= n]
    qt = set(tok(query))
    scores = []
    for p in pages:
        w = tok(p)
        scores.append(sum(1 for x in w if x in qt) / (len(w) ** 0.3 + 1) if w else 0)
    if not forced and max(scores) == 0:
        return sample_text(pages, budget=budget)
    order = forced + [i for i in sorted(range(n), key=lambda i: -scores[i]) if i not in forced and scores[i] > 0]
    chosen, used = [], 0
    for i in order:
        t = pages[i][:per_page]
        if not t.strip():
            continue
        if used + len(t) > budget:
            break
        chosen.append(i)
        used += len(t)
    chosen.sort()
    return "\n\n".join(f"[Page {i + 1}]\n{pages[i][:per_page]}" for i in chosen)


def list_notes(sid):
    return qall("SELECT id,subject,chapter,filename,created,LENGTH(pdf) size FROM notes WHERE sid=? ORDER BY id DESC", (sid,))


def load_note(note_id, sid):
    r = qone("SELECT id,subject,chapter,filename,pages,created FROM notes WHERE id=? AND sid=?", (note_id, sid))
    if r:
        try:
            r["pages"] = json.loads(r["pages"])
        except Exception:
            r["pages"] = []
    return r


def note_selector(sid, key, label="Choose notes", subject=None, allow_none=False, default_id=None):
    notes = list_notes(sid)
    if subject:
        notes = [n for n in notes if n["subject"] == subject] or notes
    if not notes:
        return None
    opts = {f"{n['subject']} · {n['chapter'] or 'No chapter'} · {n['filename']}": n["id"] for n in notes}
    labels = (["— None —"] if allow_none else []) + list(opts)
    idx = 0
    if default_id:
        for i, (lab, nid) in enumerate(opts.items()):
            if nid == default_id:
                idx = i + (1 if allow_none else 0)
    ch = st.selectbox(label, labels, index=idx, key=key)
    return None if ch == "— None —" else load_note(opts[ch], sid)


# =====================================================================
# 5. STUDENT DATA & STATS
# =====================================================================
def attempts_df(sid):
    df = qdf("SELECT * FROM attempts WHERE sid=? ORDER BY created", (sid,))
    if not df.empty:
        df["created"] = pd.to_datetime(df["created"])
    return df


def topic_label(p):
    if p >= 80:
        return "Strong"
    if p >= 65:
        return "Good"
    if p >= 50:
        return "Needs improvement"
    return "Weak"


def topic_table(sid, subject=None):
    sql = "SELECT subject,topic,SUM(got) got,SUM(total) total,COUNT(DISTINCT attempt_id) n FROM topic_perf WHERE sid=?"
    p = [sid]
    if subject:
        sql += " AND subject=?"
        p.append(subject)
    df = qdf(sql + " GROUP BY subject,topic", tuple(p))
    if df.empty:
        return pd.DataFrame(columns=["subject", "topic", "got", "total", "n", "pct", "label"])
    df = df[df["total"] > 0].copy()
    df["pct"] = (df["got"] / df["total"] * 100).round(1)
    df["label"] = df["pct"].apply(topic_label)
    return df.sort_values("pct").reset_index(drop=True)


def topic_trend(sid, subject, topic):
    rows = qall("SELECT attempt_id,SUM(got) g,SUM(total) t,MIN(created) c FROM topic_perf "
                "WHERE sid=? AND subject=? AND topic=? GROUP BY attempt_id ORDER BY c", (sid, subject, topic))
    return [(r["c"], round(r["g"] / r["t"] * 100, 1)) for r in rows if r["t"]]


def active_days(sid):
    rows = qall("SELECT substr(created,1,10) d FROM attempts WHERE sid=? UNION SELECT substr(created,1,10) FROM sessions WHERE sid=? "
                "UNION SELECT substr(created,1,10) FROM notes WHERE sid=? UNION SELECT substr(created,1,10) FROM flashcards WHERE sid=?",
                (sid, sid, sid, sid))
    return {r["d"] for r in rows if r["d"]}


def streak_of(days):
    d = today()
    if d.isoformat() not in days:
        d -= timedelta(days=1)
    n = 0
    while d.isoformat() in days:
        n += 1
        d -= timedelta(days=1)
    return n


def consistency(sid):
    days = active_days(sid)
    return sum(1 for i in range(14) if (today() - timedelta(days=i)).isoformat() in days) / 14


def get_stats(sid):
    a = attempts_df(sid)
    sess = qone("SELECT COALESCE(SUM(minutes),0) m FROM sessions WHERE sid=?", (sid,))["m"]
    att_min = float(a["seconds"].sum()) / 60 if not a.empty else 0
    notes = qone("SELECT COUNT(*) c FROM notes WHERE sid=?", (sid,))["c"]
    days = active_days(sid)
    S = {"a": a, "n_att": len(a), "avg": float(a["pct"].mean()) if not a.empty else 0.0, "notes": notes,
         "minutes": sess + att_min, "hours": (sess + att_min) / 60, "streak": streak_of(days), "days": days,
         "subj": pd.DataFrame(columns=["subject", "pct"]), "strong": None, "weak": None}
    if not a.empty:
        sj = a.groupby("subject")["pct"].mean().round(1).reset_index().sort_values("pct")
        S["subj"] = sj
        S["strong"], S["weak"] = sj.iloc[-1]["subject"], sj.iloc[0]["subject"]
    return S


def exam_list(sid):
    out = []
    for r in qall("SELECT subject,exam_date FROM exams WHERE sid=? ORDER BY exam_date", (sid,)):
        try:
            d = datetime.strptime(r["exam_date"], "%Y-%m-%d").date()
            out.append({"subject": r["subject"], "date": d, "days": (d - today()).days})
        except Exception:
            pass
    return out


def next_exam(sid):
    up = [e for e in exam_list(sid) if e["days"] >= 0]
    return up[0] if up else None


# ---------- Achievements & XP ----------
def badge_defs(sid, S=None):
    S = S or get_stats(sid)
    a = S["a"]
    learned = qone("SELECT COUNT(*) c FROM flashcards WHERE sid=? AND status='learned'", (sid,))["c"]
    days7 = sum(1 for i in range(7) if (today() - timedelta(days=i)).isoformat() in S["days"])
    return [
        ("first_quiz", "First Quiz", "🎯", "Complete your first quiz", S["n_att"] >= 1),
        ("perfect", "Perfect Score", "💯", "Score 100% in a quiz", (not a.empty and a["pct"].max() >= 99.9)),
        ("streak7", "7-Day Streak", "🔥", "Study 7 days in a row", S["streak"] >= 7),
        ("study_master", "Study Master", "📚", "Study for 10 hours", S["hours"] >= 10),
        ("quiz_champ", "Quiz Champion", "🏆", "Complete 10 quizzes", S["n_att"] >= 10),
        ("revision", "Revision Expert", "🧠", "Learn 20 flashcards", learned >= 20),
        ("top", "Top Performer", "⭐", "Average 80%+ over 3+ quizzes", (S["n_att"] >= 3 and S["avg"] >= 80)),
        ("consistent", "Consistent Learner", "📅", "Be active 5 of the last 7 days", days7 >= 5),
    ]


def check_achievements(sid):
    new = []
    have = {r["key"] for r in qall("SELECT key FROM achievements WHERE sid=?", (sid,))}
    for key, name, icon, desc, ok in badge_defs(sid):
        if ok and key not in have:
            ex("INSERT OR IGNORE INTO achievements(sid,key,created) VALUES(?,?,?)", (sid, key, now()))
            new.append(f"{icon} {name}")
    return new


def xp_info(sid, S=None):
    S = S or get_stats(sid)
    a = S["a"]
    learned = qone("SELECT COUNT(*) c FROM flashcards WHERE sid=? AND status='learned'", (sid,))["c"]
    tasks = qone("SELECT COUNT(*) c FROM plans WHERE sid=? AND done=1", (sid,))["c"]
    badges = qone("SELECT COUNT(*) c FROM achievements WHERE sid=?", (sid,))["c"]
    xp = int(len(a) * 20 + (a["pct"].sum() / 5 if not a.empty else 0) + S["minutes"] + S["notes"] * 10
             + learned * 3 + tasks * 5 + badges * 50)
    lvl = int(math.sqrt(xp / 60)) + 1
    lo, hi = 60 * (lvl - 1) ** 2, 60 * lvl ** 2
    return {"xp": xp, "level": lvl, "progress": (xp - lo) / max(1, hi - lo), "next": hi}


def after_activity(sid):
    """Called after every graded attempt: updates plan, badges."""
    try:
        refresh_plan(sid)
    except Exception:
        pass
    for b in check_achievements(sid):
        st.toast(f"New badge unlocked: {b}", icon="🏅")


# =====================================================================
# 6. QUIZ GENERATION, ATTEMPT, GRADING
# =====================================================================
TYPE_DESC = {"mcq": "multiple-choice (exactly 4 options)", "tf": "true/false statements",
             "fill": "fill-in-the-blank (use ____ in the question)", "short": "short-answer (2-4 sentence answers)",
             "long": "long-answer / essay (detailed answers)"}
TYPE_WEIGHT = {"mcq": 1, "tf": 1, "fill": 1, "short": 2, "long": 4}


def distribute(total, weights):
    """Split an integer total into integer parts (>=1) proportional to weights."""
    n = len(weights)
    total = max(int(total), n)
    s = sum(weights)
    raw = [total * w / s for w in weights]
    base = [max(1, int(r)) for r in raw]
    guard = 0
    while sum(base) != total and guard < 5000:
        guard += 1
        if sum(base) < total:
            k = max(range(n), key=lambda i: raw[i] - base[i])
            base[k] += 1
        else:
            cand = [i for i in range(n) if base[i] > 1]
            if not cand:
                break
            k = max(cand, key=lambda i: base[i] - raw[i])
            base[k] -= 1
    return base


def normalize_questions(raw, total_marks):
    """Validate AI output and fix marks so that they add up to total_marks."""
    good = []
    for q in raw or []:
        if not isinstance(q, dict):
            continue
        t = str(q.get("type", "")).lower().strip()
        t = {"multiple choice": "mcq", "true/false": "tf", "truefalse": "tf", "fill": "fill",
             "short answer": "short", "long answer": "long"}.get(t, t)
        text, ans = str(q.get("question", "")).strip(), str(q.get("answer", "")).strip()
        if t not in TYPE_DESC or not text or not ans:
            continue
        item = {"type": t, "question": text, "answer": ans, "topic": str(q.get("topic") or "General").strip()[:60],
                "explanation": str(q.get("explanation") or "").strip(), "rubric": str(q.get("rubric") or "").strip()}
        if t == "mcq":
            opts = q.get("options")
            if not isinstance(opts, list) or len(opts) < 4:
                continue
            opts = [re.sub(r"^[A-Da-d][\).:]\s*", "", str(o)).strip() for o in opts[:4]]
            a0 = ans.strip()
            if a0[:1].upper() in "ABCD" and (len(a0) == 1 or a0[1:2] in ").: "):
                letter = a0[:1].upper()
            elif a0 in opts:
                letter = "ABCD"[opts.index(a0)]
            else:
                continue
            item["options"], item["answer"] = opts, letter
        elif t == "tf":
            low = ans.lower()
            if low.startswith("t"):
                item["answer"] = "True"
            elif low.startswith("f"):
                item["answer"] = "False"
            else:
                continue
        good.append(item)
    if not good:
        return []
    marks = distribute(total_marks, [TYPE_WEIGHT[q["type"]] for q in good])
    for q, m in zip(good, marks):
        q["marks"] = m
    return good


def gen_questions(subject, topic, context, qtype, n, difficulty, total_marks, extra=""):
    if qtype == "mixed":
        kinds = ["mcq", "tf", "fill", "short", "long"][: min(5, max(1, n))]
        counts = {k: n // len(kinds) + (1 if i < n % len(kinds) else 0) for i, k in enumerate(kinds)}
        spec = ", ".join(f"{c} x {TYPE_DESC[k]}" for k, c in counts.items() if c)
    else:
        spec = f"{n} x {TYPE_DESC[qtype]}"
    source = (f"Use ONLY this study material (do not invent facts outside it):\n{context}" if context
              else f"Use accurate, standard university-level knowledge of {subject}.")
    system = ("You are an expert university examiner who writes accurate, non-repetitive questions with correct "
              "answers.")
    user = f"""Subject: {subject}
Topic focus: {topic or 'whole material'}
Difficulty: {difficulty}
Create exactly: {spec}
{extra}
{source}

JSON format:
{{"questions":[{{"type":"mcq|tf|fill|short|long","question":"...","options":["..","..","..",".."],
"answer":"mcq: a single letter A-D; tf: True or False; fill: the missing word(s) (use | between acceptable variants); short/long: a model answer",
"topic":"specific sub-topic name (1-4 words)","explanation":"1-2 sentences why the answer is correct",
"rubric":"short/long only: key points that earn marks"}}]}}
Include "options" only for mcq. Make wrong MCQ options plausible. Every question must be answerable."""
    obj, err = ai_json(system, user, max_tokens=3800)
    if err:
        return None, err
    qs = normalize_questions(obj.get("questions"), total_marks)
    if len(qs) < max(1, n // 2):
        return None, "The AI could not produce enough valid questions. Please try again or reduce the number."
    return qs, None


def create_quiz(sid, subject, topic, context, qtype, n, difficulty, total, kind="quiz", extra=""):
    qs, err = gen_questions(subject, topic, context, qtype, n, difficulty, total, extra)
    if err:
        return None, err
    qid = ex("INSERT INTO quizzes(sid,subject,topic,qtype,difficulty,total_marks,questions,kind,created) "
             "VALUES(?,?,?,?,?,?,?,?,?)", (sid, subject, topic, qtype, difficulty, sum(q["marks"] for q in qs),
                                           json.dumps(qs), kind, now()))
    return qid, None


def start_quiz(sid, qid, kind, limit_min=0):
    row = qone("SELECT * FROM quizzes WHERE id=? AND sid=?", (qid, sid))
    if not row:
        st.error("Quiz not found.")
        return
    st.session_state.active_quiz = {"quiz_id": qid, "questions": json.loads(row["questions"]), "subject": row["subject"],
                                    "kind": kind, "start": time.time(), "limit": limit_min, "uid": uuid.uuid4().hex[:6]}
    st.session_state.pop("last_attempt", None)
    goto("✅ Quiz Checker")


def norm_text(t):
    return re.sub(r"[^a-z0-9 ]", "", str(t).lower()).strip()


def heuristic_score(q, ans):
    ref = set(tok(q["answer"] + " " + q.get("rubric", "")))
    got = set(tok(ans))
    return round(q["marks"] * (len(ref & got) / len(ref) if ref else 0) * 2) / 2


def grade_quiz(questions, answers):
    """Objective questions are graded by Python, descriptive ones by Groq AI (marked 'ai')."""
    results, desc = [], []
    for i, q in enumerate(questions):
        a = (answers.get(i) or "").strip()
        r = {"i": i, "type": q["type"], "question": q["question"], "marks": q["marks"], "got": 0.0, "answer": a,
             "correct": q["answer"], "explanation": q.get("explanation", ""), "topic": q.get("topic", "General"),
             "status": "unanswered", "feedback": "", "ai": False}
        if q["type"] == "mcq":
            r["correct"] = f"{q['answer']}. {q['options']['ABCD'.index(q['answer'])]}"
        if a:
            if q["type"] in ("mcq", "tf"):
                r["got"] = float(q["marks"]) if a.lower() == q["answer"].lower() else 0.0
            elif q["type"] == "fill":
                variants = [norm_text(v) for v in q["answer"].split("|")]
                r["got"] = float(q["marks"]) if norm_text(a) in variants else 0.0
            else:
                desc.append((i, q, a))
        results.append(r)
    if desc:
        payload = [{"i": i, "question": q["question"], "model_answer": q["answer"], "rubric": q.get("rubric", ""),
                    "max_marks": q["marks"], "student_answer": a[:1500]} for i, q, a in desc]
        obj, err = ai_json("You are a fair and consistent university examiner. Mark each student answer against the "
                           "model answer and rubric. Award partial credit in steps of 0.5. Never exceed max_marks.",
                           'Return {"results":[{"i":0,"marks":0,"feedback":"one helpful sentence"}]} for:\n'
                           + json.dumps(payload), max_tokens=1800, temperature=0.1)
        by_i = {}
        if not err:
            for x in obj.get("results", []):
                try:
                    by_i[int(x["i"])] = x
                except Exception:
                    pass
        for i, q, a in desc:
            if i in by_i:
                try:
                    m = max(0.0, min(float(q["marks"]), float(by_i[i].get("marks", 0))))
                except Exception:
                    m = heuristic_score(q, a)
                results[i]["got"] = round(m * 2) / 2
                results[i]["feedback"] = str(by_i[i].get("feedback", ""))
            else:
                results[i]["got"] = heuristic_score(q, a)
                results[i]["feedback"] = "AI marking was unavailable; estimated by keyword matching."
            results[i]["ai"] = True
    for r in results:
        if r["status"] != "unanswered" or r["answer"]:
            r["status"] = "correct" if r["got"] >= r["marks"] else ("partial" if r["got"] > 0 else "wrong")
        if r["status"] == "unanswered":
            r["status"] = "unanswered"
    return results


def overall_feedback(results, pct):
    weak = {}
    for r in results:
        if r["got"] < r["marks"]:
            weak.setdefault(r["topic"], [0, 0])
            weak[r["topic"]][0] += r["got"]
            weak[r["topic"]][1] += r["marks"]
    wk = sorted(weak.items(), key=lambda kv: kv[1][0] / max(1, kv[1][1]))[:3]
    if pct >= 85:
        msg = "Excellent work! You have a strong grasp of this material."
    elif pct >= 65:
        msg = "Good job. You understand the basics; polish the details to reach the top band."
    elif pct >= 50:
        msg = "You are getting there. Focus on the topics below and retry soon."
    else:
        msg = "This needs more preparation. Revise the notes, practise flashcards and retake an easier quiz."
    if wk:
        msg += " Topics to revise: " + ", ".join(t for t, _ in wk) + "."
    return msg


def save_attempt(sid, aq, results, seconds):
    total = sum(r["marks"] for r in results)
    score = sum(r["got"] for r in results)
    pct = round(score / total * 100, 1) if total else 0
    correct = sum(1 for r in results if r["status"] == "correct")
    unans = sum(1 for r in results if r["status"] == "unanswered")
    fb = overall_feedback(results, pct)
    aid = ex("INSERT INTO attempts(sid,quiz_id,subject,kind,score,total,pct,correct,wrong,unanswered,seconds,answers,"
             "results,feedback,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
             (sid, aq["quiz_id"], aq["subject"], aq["kind"], score, total, pct, correct,
              len(results) - correct - unans, unans, int(seconds),
              json.dumps({r["i"]: r["answer"] for r in results}), json.dumps(results), fb, now()))
    for r in results:
        ex("INSERT INTO topic_perf(sid,attempt_id,subject,topic,got,total,question,created) VALUES(?,?,?,?,?,?,?,?)",
           (sid, aid, aq["subject"], r["topic"], r["got"], r["marks"], r["question"], now()))
    after_activity(sid)
    return aid


def countdown_js(seconds_left):
    components.html(f"""<div style="font-family:Inter,sans-serif;font-size:20px;font-weight:700;color:#fff;
    background:linear-gradient(90deg,#6d4aff,#3b82f6);padding:10px 18px;border-radius:12px;display:inline-block">
    ⏱ Time left: <span id="t"></span></div><script>let s={int(seconds_left)};
    function f(){{let m=Math.floor(s/60),x=s%60;document.getElementById('t').innerText=(m<10?'0':'')+m+':'+(x<10?'0':'')+x;
    if(s>0){{s--;setTimeout(f,1000)}}else{{document.getElementById('t').innerText='TIME UP - submit now!'}}}}f();</script>""",
                    height=62)


def show_result(att):
    res = json.loads(att["results"])
    kpis([("🎯", "Marks", f"{att['score']:g} / {att['total']:g}", "obtained / total"),
          ("📈", "Percentage", f"{att['pct']:.1f}%", topic_label(att["pct"]).replace("Needs improvement", "Keep going")),
          ("✅", "Correct", att["correct"], f"{att['wrong']} incorrect"),
          ("⏳", "Unanswered", att["unanswered"], f"time {int(att['seconds'] // 60)}m {int(att['seconds'] % 60)}s")])
    st.progress(min(1.0, att["pct"] / 100))
    st.info("💬 " + (att.get("feedback") or ""))
    if any(r.get("ai") for r in res):
        st.caption("Marks for short/long answers are AI-estimated and may differ slightly from a teacher's marking.")
    wk = {}
    for r in res:
        wk.setdefault(r["topic"], [0, 0])
        wk[r["topic"]][0] += r["got"]
        wk[r["topic"]][1] += r["marks"]
    weak = [t for t, (g, m) in wk.items() if m and g / m < 0.6]
    if weak:
        st.warning("Weak topics in this attempt: " + ", ".join(weak))
    icon = {"correct": "✅", "partial": "🟡", "wrong": "❌", "unanswered": "⚪"}
    for r in res:
        with st.expander(f"{icon[r['status']]} Q{r['i'] + 1} · {r['got']:g}/{r['marks']} marks · {r['topic']}"):
            st.markdown(f"**{r['question']}**")
            st.markdown(f"**Your answer:** {r['answer'] or '_not answered_'}")
            st.markdown(f"**Correct answer:** {r['correct']}")
            if r.get("feedback"):
                st.markdown(f"**AI feedback:** {r['feedback']}")
            if r.get("explanation") and r["status"] != "correct":
                st.markdown(f"**Why:** {r['explanation']}")


def attempt_ui(sid):
    aq = st.session_state.get("active_quiz")
    qs = aq["questions"]
    total = sum(q["marks"] for q in qs)
    st.markdown(f"### 📝 {esc(aq['subject'])} · {len(qs)} questions · {total} marks")
    left = None
    if aq["limit"]:
        left = max(0, aq["limit"] * 60 - (time.time() - aq["start"]))
        countdown_js(left)
    written = st.checkbox("Write answers in your own words (AI marking)", value=False, key=f"written_{aq['uid']}")
    with st.form(f"qf_{aq['uid']}"):
        for i, q in enumerate(qs):
            st.markdown(f"**Q{i + 1}.** {q['question']}  \n<span class='pill info'>{QTYPE_LABELS[q['type']]} · {q['marks']} marks</span>",
                        unsafe_allow_html=True)
            k = f"ans_{aq['uid']}_{i}"
            if written:
                if q["type"] == "mcq":
                    for j, opt in enumerate(q["options"]):
                        st.caption(f"{'ABCD'[j]}. {opt}")
                st.text_area("Your answer", key=k, height=120, label_visibility="collapsed")
            elif q["type"] == "mcq":
                st.radio("Select one", [f"{'ABCD'[j]}. {o}" for j, o in enumerate(q["options"])], index=None, key=k,
                         label_visibility="collapsed")
            elif q["type"] == "tf":
                st.radio("Select", ["True", "False"], index=None, key=k, label_visibility="collapsed")
            elif q["type"] == "fill":
                st.text_input("Your answer", key=k, label_visibility="collapsed")
            else:
                st.text_area("Your answer", key=k, height=120 if q["type"] == "short" else 200,
                             label_visibility="collapsed")
            st.divider()
        go_ = st.form_submit_button("✅ Submit quiz")
    c1, c2 = st.columns([1, 5])
    if c1.button("Cancel quiz"):
        st.session_state.pop("active_quiz", None)
        st.rerun()
    if go_:
        answers = {}
        for i, q in enumerate(qs):
            v = st.session_state.get(f"ans_{aq['uid']}_{i}")
            if v and q["type"] == "mcq" and not written:
                v = v[0]
            answers[i] = v or ""
        if not any(answers.values()):
            st.warning("You have not answered any question yet. Answer at least one before submitting.")
            return
        with st.spinner("Checking your answers…"):
            marking_qs = []
            for q in qs:
                if written and q["type"] in ("mcq", "tf", "fill"):
                    q = dict(q)
                    if q["type"] == "mcq":
                        q["answer"] = q["answer"] + ". " + q["options"]["ABCD".index(q["answer"])]
                    q["type"] = "short"
                marking_qs.append(q)
            res = grade_quiz(marking_qs, answers)
            secs = time.time() - aq["start"]
            aid = save_attempt(sid, aq, res, secs)
        if aq["limit"] and secs > aq["limit"] * 60 + 5:
            st.toast("Time limit was exceeded; result still recorded.", icon="⏱")
        st.session_state.last_attempt = aid
        st.session_state.pop("active_quiz", None)
        st.rerun()


# =====================================================================
# 7. MACHINE LEARNING (scikit-learn)
# =====================================================================
FEATURES = ["avg_quiz", "prev_exam", "study_hours", "quizzes", "consistency", "topics"]
FEATURE_NAMES = {"avg_quiz": "Average quiz %", "prev_exam": "Previous exam/test %", "study_hours": "Daily study hours",
                 "quizzes": "Quizzes completed", "consistency": "Study consistency (0-1)", "topics": "Topics mastered"}


@st.cache_resource(show_spinner="Training machine-learning models…")
def train_models():
    """Train on a SYNTHETIC demonstration dataset (clearly labelled in the UI).
    Real student records are only used as *inputs* for prediction, never as fake training rows."""
    rng = np.random.default_rng(42)
    n = 700
    avg = rng.normal(65, 16, n).clip(15, 100)
    prev = (avg + rng.normal(0, 8, n)).clip(10, 100)
    hrs = rng.uniform(0.5, 6, n)
    quizzes = rng.integers(1, 45, n)
    cons = rng.uniform(0, 1, n)
    topics = rng.integers(0, 40, n)
    df = pd.DataFrame(dict(avg_quiz=avg, prev_exam=prev, study_hours=hrs, quizzes=quizzes, consistency=cons, topics=topics))
    exam = (0.40 * avg + 0.25 * prev + 3.0 * hrs + 0.10 * quizzes + 8 * cons + 0.12 * topics + 6
            + rng.normal(0, 4, n)).clip(0, 100)
    skill = 0.45 * avg + 0.25 * prev + 2.5 * hrs + 8 * cons + 0.10 * topics + rng.normal(0, 4, n)
    level = np.where(skill < 52, 0, np.where(skill < 66, 1, 2))
    df["exam_pct"], df["level"] = exam, level
    Xtr, Xte, ytr, yte, ltr, lte = train_test_split(df[FEATURES], exam, level, test_size=0.2, random_state=42)
    reg = LinearRegression().fit(Xtr, ytr)
    pred = reg.predict(Xte)
    clf = RandomForestClassifier(n_estimators=160, max_depth=6, random_state=42).fit(Xtr, ltr)
    lp = clf.predict(Xte)
    return {"reg": reg, "clf": clf, "df": df, "means": Xtr.mean(), "yte": np.asarray(yte), "pred": pred,
            "mae": mean_absolute_error(yte, pred), "rmse": math.sqrt(mean_squared_error(yte, pred)),
            "r2": r2_score(yte, pred), "acc": accuracy_score(lte, lp), "cm": confusion_matrix(lte, lp, labels=[0, 1, 2]),
            "imp": dict(zip(FEATURES, clf.feature_importances_)), "ntrain": len(Xtr), "ntest": len(Xte)}


def student_features(sid, s):
    a = attempts_df(sid)
    avg = float(a["pct"].mean()) if not a.empty else 0.0
    ex_a = a[a["kind"] == "exam"] if not a.empty else a
    prev = float(ex_a["pct"].mean()) if not ex_a.empty else avg
    done = qone("SELECT COUNT(*) c FROM topics WHERE sid=? AND done=1", (sid,))["c"]
    tt = topic_table(sid)
    strong = int((tt["pct"] >= 70).sum()) if not tt.empty else 0
    return {"avg_quiz": round(avg, 1), "prev_exam": round(prev, 1), "study_hours": float(s["study_hours"] or 0),
            "quizzes": len(a), "consistency": round(consistency(sid), 2), "topics": done + strong}


def ml_predict(feat):
    M = train_models()
    X = pd.DataFrame([feat])[FEATURES]
    p = float(np.clip(M["reg"].predict(X)[0], 0, 100))
    proba = M["clf"].predict_proba(X)[0]
    lvl = LEVELS[int(M["clf"].predict(X)[0])]
    return p, lvl, dict(zip(LEVELS, proba))


def ml_level(sid, s):
    a = attempts_df(sid)
    if len(a) < 2:
        return s.get("level") or "Intermediate"
    return ml_predict(student_features(sid, s))[1]


def adaptive_difficulty(sid, s, subject=None, topic=None):
    if topic:
        tt = topic_table(sid, subject)
        row = tt[tt["topic"].str.lower() == topic.lower()] if not tt.empty else tt
        if not row.empty:
            p = row.iloc[0]["pct"]
            return "Easy" if p < 50 else ("Hard" if p >= 80 else "Medium")
    return {"Beginner": "Easy", "Intermediate": "Medium", "Advanced": "Hard"}[ml_level(sid, s)]


# =====================================================================
# 8. PLANNER, COACH, READINESS
# =====================================================================
START_HOUR = {"Morning": 8, "Afternoon": 14, "Evening": 18, "Night": 21}


def refresh_plan(sid, days=7, break_min=None, difficult=None):
    s = get_student(sid)
    if not s:
        return
    break_min = break_min if break_min is not None else st.session_state.get("plan_break", 10)
    difficult = difficult if difficult is not None else st.session_state.get("plan_difficult", [])
    subjects = subj_list(s)
    exams = {e["subject"]: e["days"] for e in exam_list(sid)}
    sj = {r.subject: r.pct for r in get_stats(sid)["subj"].itertuples()}
    tt = topic_table(sid)
    ex("DELETE FROM plans WHERE sid=? AND auto=1 AND done=0 AND day>=?", (sid, today().isoformat()))
    total_min = int((s["study_hours"] or 2) * 60)
    for d in range(days):
        day = today() + timedelta(days=d)
        avail = total_min
        if d == 0:
            avail -= sum(r["minutes"] for r in qall("SELECT minutes FROM plans WHERE sid=? AND day=? AND done=1",
                                                  (sid, day.isoformat())))
        if avail < 20:
            continue
        weights = {}
        for sub in subjects:
            left = exams.get(sub)
            days_left = (left - d) if left is not None else 30
            if left is not None and days_left < 0:
                continue
            w = 1 + (2 * (1 - sj.get(sub, 60) / 100)) + min(3, 7 / max(days_left, 1)) + (0.8 if sub in difficult else 0)
            weights[sub] = w
        if not weights:
            continue
        subs = list(weights)
        mins = distribute(max(avail // 5, len(subs)), [weights[x] for x in subs])
        clock = START_HOUR.get(s["pref_time"], 18) * 60
        for sub, m5 in zip(subs, mins):
            m = m5 * 5
            if m < 15:
                continue
            weak = tt[(tt["subject"] == sub) & (tt["pct"] < 65)] if not tt.empty else tt
            days_left = exams.get(sub)
            if days_left is not None and days_left - d <= 2:
                task = f"Practice exam paper & quick revision – {sub}"
            elif not weak.empty:
                t = weak.iloc[d % len(weak)]
                task = f"Revise {t['topic']} (accuracy {t['pct']:.0f}%) + 5 practice questions"
            else:
                task = f"Study notes & attempt a quiz – {sub}"
            ex("INSERT INTO plans(sid,subject,task,day,start,minutes,done,auto) VALUES(?,?,?,?,?,?,0,1)",
               (sid, sub, task, day.isoformat(), f"{clock // 60 % 24:02d}:{clock % 60:02d}", m))
            clock += m + break_min


def coach_items(sid, s, S=None):
    S = S or get_stats(sid)
    items = []
    if S["n_att"] == 0:
        return ["Upload your notes in **PDF Notes Reader**, revise them, then click **Test My Knowledge** so I can personalise your plan.",
                f"Aim for about {s['study_hours']:g} hours of study today."]
    tt = topic_table(sid)
    if not tt.empty:
        w = tt.iloc[0]
        items.append(f"Revise **{w['topic']}** ({w['subject']}) for 40 minutes – accuracy is only {w['pct']:.0f}%.")
        if len(tt) > 1 and tt.iloc[-1]["pct"] >= 80:
            items.append(f"Great strength in **{tt.iloc[-1]['topic']}** ({tt.iloc[-1]['pct']:.0f}%) – you can reduce revision there.")
    ne = next_exam(sid)
    if ne:
        items.append(f"**{ne['subject']}** exam in **{ne['days']} day(s)** – give it your best study slot today.")
    if S["weak"]:
        items.append(f"Subject needing most attention: **{S['weak']}** (average {S['subj'].iloc[0]['pct']:.0f}%).")
    diff = adaptive_difficulty(sid, s)
    items.append(f"Next quiz: attempt a **{diff.lower()}** level quiz" + (f" on **{tt.iloc[0]['topic']}**." if not tt.empty else "."))
    a = S["a"]
    if len(a) >= 4:
        d = a.tail(3)["pct"].mean() - a.head(len(a) - 3)["pct"].mean()
        items.append("Your recent scores are " + ("**improving** 📈 – keep going!" if d > 2 else
                     "**dropping** – slow down and revise the basics." if d < -2 else "**stable** – push for harder questions."))
    return items


def readiness(sid, subject):
    a = attempts_df(sid)
    a = a[a["subject"] == subject] if not a.empty else a
    tt = topic_table(sid, subject)
    tp = qall("SELECT done FROM topics WHERE sid=? AND subject=?", (sid, subject))
    cards = qall("SELECT status FROM flashcards WHERE sid=? AND subject=?", (sid, subject))
    quiz = float(a["pct"].mean()) if not a.empty else 0
    prac = a[a["kind"].isin(["exam", "revision-test"])]
    comps = {
        "Quiz performance": (quiz, .35),
        "Topics completed": ((sum(x["done"] for x in tp) / len(tp) * 100) if tp else 0, .15),
        "Revision progress": ((sum(1 for c in cards if c["status"] == "learned") / len(cards) * 100) if cards else 0, .10),
        "Weak topics remaining": ((100 - (tt["pct"] < 50).mean() * 100) if not tt.empty else 0, .15),
        "Practice tests": (float(prac["pct"].mean()) if not prac.empty else quiz * 0.8, .15),
        "Study consistency": (consistency(sid) * 100, .10)}
    score = sum(v * w for v, w in comps.values())
    return score, comps, len(a)


def band(score):
    if score < 40:
        return "Needs preparation", "bad"
    if score < 60:
        return "Developing", "warn"
    if score < 80:
        return "Good preparation", "info"
    return "Well prepared", "ok"


# =====================================================================
# PDF EXPORT (ReportLab)
# =====================================================================
def _styles():
    ss = getSampleStyleSheet()
    return (ss, ParagraphStyle("H", parent=ss["Title"], fontSize=18, textColor=colors.HexColor("#3b2fa0")),
            ParagraphStyle("B", parent=ss["BodyText"], fontSize=10.5, leading=14),
            ParagraphStyle("Q", parent=ss["BodyText"], fontSize=10.5, leading=14, spaceBefore=6))


def paper_pdf(paper, mode="paper", university=""):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm)
    ss, H, B, Q = _styles()
    P = lambda t, st_=B: Paragraph(xml_escape(str(t)).replace("\n", "<br/>"), st_)
    qs = paper["questions"]
    title = {"paper": "", "key": " – ANSWER KEY", "scheme": " – MARKING SCHEME"}[mode]
    el = [Paragraph(xml_escape(university or "University / College"), H),
          Paragraph(xml_escape(f"{paper['exam_type']} Examination – {paper['subject']}{title}"), ss["Heading3"])]
    info = [["Student name: ____________________", f"Date: ____________"],
            [f"Total marks: {sum(q['marks'] for q in qs)}", f"Time allowed: {paper['duration']} minutes"]]
    t = Table(info, colWidths=[9 * cm, 8 * cm])
    t.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    el += [t, Spacer(1, 8)]
    if mode == "paper":
        el += [P("General instructions: Attempt all questions. Write neatly. Marks are shown against each question. "
                 "Use of unfair means is strictly prohibited.")]
    names = {"mcq": "Section A: Multiple Choice Questions", "tf": "Section A: True / False", "fill": "Section A: Fill in the blanks",
             "short": "Section B: Short Questions", "long": "Section C: Long Questions"}
    n = 0
    seen = set()
    for typ in ["mcq", "tf", "fill", "short", "long"]:
        grp = [(i, q) for i, q in enumerate(qs) if q["type"] == typ]
        if not grp:
            continue
        el.append(Spacer(1, 8))
        el.append(Paragraph(xml_escape(names[typ]) + f" ({sum(q['marks'] for _, q in grp)} marks)", ss["Heading4"]))
        for _, q in grp:
            n += 1
            el.append(P(f"Q{n}. {q['question']}  [{q['marks']} marks]", Q))
            if q["type"] == "mcq":
                for j, o in enumerate(q["options"]):
                    el.append(P(f"&nbsp;&nbsp;{'ABCD'[j]}. {o}".replace("&nbsp;", " ")))
            if mode == "key":
                ans = q["answer"] if q["type"] != "mcq" else f"{q['answer']}. {q['options']['ABCD'.index(q['answer'])]}"
                el.append(P(f"Answer: {ans}"))
                if q.get("explanation"):
                    el.append(P(f"Explanation: {q['explanation']}"))
            if mode == "scheme":
                el.append(P(f"Marks: {q['marks']}. " + (q.get("rubric") or ("Full marks for the correct answer: " + q["answer"]))))
    doc.build(el)
    return buf.getvalue()


def report_pdf(s, S, pred, tt):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm)
    ss, H, B, _ = _styles()
    el = [Paragraph("Smart Study AI – Progress Report", H),
          Paragraph(xml_escape(f"{s['name']} ({s['sid']}) · {s['university'] or ''} · {s['program'] or ''}"), B),
          Paragraph(f"Generated on {date.today():%d %B %Y}", B), Spacer(1, 10)]
    data = [["Quizzes attempted", S["n_att"]], ["Average score", f"{S['avg']:.1f}%"], ["Study hours", f"{S['hours']:.1f}"],
            ["Study streak (days)", S["streak"]], ["Target marks", f"{s['target']:g}%"]]
    if pred is not None:
        data.append(["ML predicted exam score", f"{pred:.1f}%"])
    t = Table(data, colWidths=[8 * cm, 6 * cm])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .5, colors.grey), ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#ece9ff"))]))
    el += [t, Spacer(1, 12), Paragraph("Subject averages", ss["Heading3"])]
    if not S["subj"].empty:
        t2 = Table([["Subject", "Average %"]] + [[r.subject, f"{r.pct:.1f}"] for r in S["subj"].itertuples()], colWidths=[8 * cm, 4 * cm])
        t2.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .5, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ece9ff"))]))
        el.append(t2)
    el += [Spacer(1, 12), Paragraph("Topic performance", ss["Heading3"])]
    if not tt.empty:
        t3 = Table([["Subject", "Topic", "Accuracy %", "Status"]] + [[r.subject, r.topic, f"{r.pct:.0f}", r.label] for r in tt.itertuples()][:25],
                   colWidths=[4 * cm, 5.5 * cm, 3 * cm, 4 * cm])
        t3.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .5, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ece9ff")),
                                ("FONTSIZE", (0, 0), (-1, -1), 9)]))
        el.append(t3)
    doc.build(el)
    return buf.getvalue()


# =====================================================================
# 9. PAGES
# =====================================================================
def auth_page():
    c1, c2, c3 = st.columns([1, 2.2, 1])
    with c2:
        st.markdown(f'<div style="text-align:center;margin-top:10px">{LOGO}</div>', unsafe_allow_html=True)
        hero("Smart Study AI", "Your intelligent personal learning platform – notes, quizzes, marks, ML predictions and a personal AI tutor.", "🎓")
        t1, t2, t3 = st.tabs(["🔑 Login", "🆕 Create account", "🎬 Demo mode"])
        with t1:
            with st.form("login"):
                sid = st.text_input("Student ID")
                pw = st.text_input("Password", type="password")
                if st.form_submit_button("Login"):
                    r = get_student(sid.strip())
                    if r and r["pw_hash"] and hash_pw(pw, r["salt"]) == r["pw_hash"] and not r["is_demo"]:
                        st.session_state.sid = r["sid"]
                        st.rerun()
                    else:
                        st.error("Wrong Student ID or password.")
        with t2:
            with st.form("signup"):
                name = st.text_input("Full name")
                sid = st.text_input("Student ID (letters/numbers, 3-20 chars)")
                uni = st.text_input("University / college", value="Air University Kharian")
                pw = st.text_input("Password (min 6 characters)", type="password")
                if st.form_submit_button("Create my account"):
                    sid = sid.strip()
                    if not name.strip() or not re.fullmatch(r"[A-Za-z0-9_-]{3,20}", sid):
                        st.error("Please enter your name and a valid Student ID.")
                    elif len(pw) < 6:
                        st.error("Password must be at least 6 characters.")
                    elif get_student(sid):
                        st.error("This Student ID already exists.")
                    else:
                        salt = secrets.token_hex(16)
                        ex("INSERT INTO students(sid,name,pw_hash,salt,university,subjects,created) VALUES(?,?,?,?,?,?,?)",
                           (sid, name.strip(), hash_pw(pw, salt), salt, uni.strip(), "Programming, Mathematics", now()))
                        st.session_state.sid = sid
                        st.rerun()
        with t3:
            st.info("Demo mode loads a sample student with **synthetic** quiz history so you can present every feature instantly. "
                    "Demo data is clearly labelled and kept separate from real students.")
            if st.button("🚀 Start demo as 'Demo Student'"):
                create_demo()
                st.session_state.sid = "DEMO"
                st.rerun()


def create_demo():
    sid = "DEMO"
    if get_student(sid):
        return
    ex("INSERT INTO students(sid,name,pw_hash,salt,university,program,semester,subjects,study_hours,target,pref_time,level,is_demo,created) "
       "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,1,?)", (sid, "Demo Student", "", "", "Air University Kharian", "BS Computer Science", "3",
                                                 "Programming, Mathematics, Physics", 3, 85, "Evening", "Intermediate", now()))
    rng = random.Random(7)
    topics = {"Programming": ["Variables", "Functions", "Arrays", "Loops", "Pointers"],
              "Mathematics": ["Sets", "Logic", "Relations", "Functions", "Graphs"],
              "Physics": ["Kinematics", "Forces", "Energy", "Waves", "Optics"]}
    skill = {"Variables": 88, "Functions": 75, "Arrays": 48, "Loops": 62, "Pointers": 40, "Sets": 78, "Logic": 70,
             "Relations": 55, "Graphs": 45, "Kinematics": 82, "Forces": 66, "Energy": 72, "Waves": 52, "Optics": 90}
    for i in range(18):
        day = datetime.now() - timedelta(days=20 - i, hours=rng.randint(0, 5))
        subj = list(topics)[i % 3]
        res, got_t, tot_t = [], 0, 0
        for j, tp in enumerate(rng.sample(topics[subj], 4)):
            p = max(5, min(100, rng.gauss(skill[tp] + i * 0.9, 12)))
            got = round(5 * p / 100 * 2) / 2
            res.append({"i": j, "type": "short", "question": f"Demo question on {tp}", "marks": 5, "got": got, "answer": "demo",
                        "correct": "demo", "explanation": "", "topic": tp, "status": "correct" if got >= 5 else ("partial" if got > 0 else "wrong"),
                        "feedback": "", "ai": False})
            got_t += got
            tot_t += 5
        pct = round(got_t / tot_t * 100, 1)
        aid = ex("INSERT INTO attempts(sid,quiz_id,subject,kind,score,total,pct,correct,wrong,unanswered,seconds,answers,results,feedback,created) "
                 "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (sid, None, subj, "exam" if i % 6 == 5 else "demo", got_t, tot_t, pct,
                                                           sum(r["status"] == "correct" for r in res), sum(r["status"] != "correct" for r in res), 0,
                                                           rng.randint(300, 900), "{}", json.dumps(res), overall_feedback(res, pct), day.strftime("%Y-%m-%d %H:%M:%S")))
        for r in res:
            ex("INSERT INTO topic_perf(sid,attempt_id,subject,topic,got,total,question,created) VALUES(?,?,?,?,?,?,?,?)",
               (sid, aid, subj, r["topic"], r["got"], r["marks"], r["question"], day.strftime("%Y-%m-%d %H:%M:%S")))
    for i in range(14):
        day = datetime.now() - timedelta(days=13 - i)
        ex("INSERT INTO sessions(sid,subject,minutes,created) VALUES(?,?,?,?)",
           (sid, rng.choice(list(topics)), rng.choice([25, 50, 75, 100]), day.strftime("%Y-%m-%d %H:%M:%S")))
    for k, (sub, d) in enumerate([("Programming", 12), ("Mathematics", 20), ("Physics", 30)]):
        ex("INSERT INTO exams(sid,subject,exam_date) VALUES(?,?,?)", (sid, sub, (today() + timedelta(days=d)).isoformat()))
    check_achievements(sid)
    refresh_plan(sid)


# ---------------------------------------------------------------- Dashboard
def daily_recommendation(sid, s, S):
    key = f"rec_{sid}_{today()}_{S['n_att']}"
    if key in st.session_state:
        return st.session_state[key]
    tt = topic_table(sid)
    text = None
    if get_key() and S["n_att"] > 0:
        ne = next_exam(sid)
        summary = {"learning_level": ml_level(sid, s), "average_percent": round(S["avg"], 1), "target": s["target"],
                   "weak_topics": tt.head(3)[["subject", "topic", "pct"]].to_dict("records") if not tt.empty else [],
                   "strong_topics": tt.tail(2)[["topic", "pct"]].to_dict("records") if not tt.empty else [],
                   "nearest_exam": {"subject": ne["subject"], "days_left": ne["days"]} if ne else None,
                   "daily_study_hours": s["study_hours"], "streak_days": S["streak"]}
        text, err = ai_text("You are a motivating AI study coach. Reply in 4 short bullet points (max 90 words), specific and practical. "
                            "Use the data; avoid generic advice.", json.dumps(summary), max_tokens=300)
        if err:
            text = None
    if not text:
        text = "\n".join("- " + i for i in coach_items(sid, s, S))
    st.session_state[key] = text
    return text


def page_dashboard(s):
    sid = s["sid"]
    S = get_stats(sid)
    X = xp_info(sid, S)
    hero(f"Welcome back, {s['name'].split()[0]}!", "Here is your learning overview – every number updates from your real activity.", "🏠")
    if s["is_demo"]:
        st.markdown('<div class="demo-banner">🎬 DEMO MODE – this student and all quiz history are synthetic sample data for presentation.</div>',
                    unsafe_allow_html=True)
    kpis([("📊", "Overall performance", f"{S['avg']:.1f}%" if S["n_att"] else "—", "average quiz marks"),
          ("📝", "Quizzes attempted", S["n_att"], "total attempts"),
          ("📄", "Notes uploaded", S["notes"], "PDF notes"),
          ("⏱", "Study hours", f"{S['hours']:.1f}", "focus + quizzes")])
    kpis([("🔥", "Study streak", f"{S['streak']} days", "consecutive active days"),
          ("💪", "Strongest subject", S["strong"] or "—", ""),
          ("🎯", "Weakest subject", S["weak"] or "—", ""),
          ("🏅", f"Level {X['level']}", f"{X['xp']} XP", "next at " + str(X["next"]))])
    c1, c2 = st.columns([1, 1])
    with c1:
        tgt = float(s["target"] or 80)
        prog = min(1.0, S["avg"] / tgt) if tgt else 0
        st.markdown('<div class="panel"><h4>🎯 Target progress</h4>', unsafe_allow_html=True)
        st.progress(prog)
        st.caption(f"Current average {S['avg']:.1f}% · target {tgt:g}%")
        ne = next_exam(sid)
        if ne:
            st.markdown(f"⏳ **{ne['subject']}** exam in **{ne['days']} days** ({ne['date']:%d %b %Y})")
        else:
            st.caption("Add upcoming exams in Student Profile to see a countdown.")
        st.progress(X["progress"], text=f"Progress to level {X['level'] + 1}")
        st.markdown("</div>", unsafe_allow_html=True)
    with c2:
        with st.spinner("Your AI coach is thinking…"):
            rec = daily_recommendation(sid, s, S)
        st.markdown('<div class="panel"><h4>🤖 AI daily recommendation</h4>', unsafe_allow_html=True)
        st.markdown(rec)
        st.markdown("</div>", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### 📅 Today's study plan")
        plan = qall("SELECT * FROM plans WHERE sid=? AND day=? ORDER BY start", (sid, today().isoformat()))
        if not plan:
            st.info("No tasks for today. Open **Study Planner** to generate your timetable.")
        for p in plan:
            st.markdown(f"{'✅' if p['done'] else '⬜'} **{p['start']}** · {p['task']} · _{p['minutes']} min_")
    with c2:
        st.markdown("#### 🕘 Recent quiz results")
        if S["n_att"]:
            rc = S["a"].tail(5).iloc[::-1][["created", "subject", "pct", "kind"]].copy()
            rc["created"] = rc["created"].dt.strftime("%d %b %H:%M")
            rc["kind"] = rc["kind"].map(lambda k: KIND_NAMES.get(k, k))
            st.dataframe(rc.rename(columns={"created": "When", "subject": "Subject", "pct": "Score %", "kind": "Type"}),
                         hide_index=True)
        else:
            st.info("No quizzes yet – take your first one!")
    if S["n_att"]:
        c1, c2 = st.columns(2)
        with c1:
            f = px.bar(S["subj"], x="subject", y="pct", color="pct", color_continuous_scale=["#ef4444", "#f59e0b", "#22c55e"],
                       range_color=[0, 100], title="Subject-wise performance (%)")
            f.update_layout(coloraxis_showscale=False)
            st.plotly_chart(style_fig(f, 320))
        with c2:
            w = S["a"].set_index("created")["pct"].resample("W").mean().dropna().reset_index()
            f = px.line(w, x="created", y="pct", markers=True, title="Weekly progress (avg %)")
            st.plotly_chart(style_fig(f, 320))
    st.markdown("#### 🏅 Achievement badges")
    st.markdown("".join(f'<div class="badge {"on" if ok else "off"}"><div class="ic">{ic}</div><div class="nm">{nm}</div></div>'
                        for _, nm, ic, _, ok in badge_defs(sid, S)), unsafe_allow_html=True)


# ---------------------------------------------------------------- Profile
def page_profile(s):
    sid = s["sid"]
    hero("Student Profile", "Keep your details up to date so the planner, coach and ML models stay personal.", "👤")
    c1, c2 = st.columns([1, 2])
    with c1:
        if s["photo"]:
            st.image(s["photo"], width=180)
        else:
            st.markdown(f'<div class="panel" style="text-align:center;font-size:4rem">🎓</div>', unsafe_allow_html=True)
        up = st.file_uploader("Profile picture", type=["png", "jpg", "jpeg"], key="pp")
        if up is not None and st.button("Save picture"):
            if up.size > 2_000_000:
                st.error("Picture must be smaller than 2 MB.")
            else:
                ex("UPDATE students SET photo=? WHERE sid=?", (up.getvalue(), sid))
                st.rerun()
    with c2:
        with st.form("profile"):
            a, b = st.columns(2)
            name = a.text_input("Full name", s["name"] or "")
            a.text_input("Student ID", s["sid"], disabled=True)
            uni = b.text_input("University / college", s["university"] or "")
            prog = b.text_input("Degree program", s["program"] or "")
            sem = a.text_input("Semester", s["semester"] or "")
            subs = b.text_input("Subjects (comma separated)", s["subjects"] or "")
            hrs = a.number_input("Daily available study hours", 0.5, 16.0, float(s["study_hours"] or 2), 0.5)
            tgt = b.number_input("Target marks (%)", 30.0, 100.0, float(s["target"] or 80), 1.0)
            pt = a.selectbox("Preferred study time", list(START_HOUR), index=list(START_HOUR).index(s["pref_time"] or "Evening"))
            lv = b.selectbox("Learning level (self-assessed)", LEVELS, index=LEVELS.index(s["level"] or "Intermediate"))
            if st.form_submit_button("💾 Save profile"):
                if not name.strip():
                    st.error("Name cannot be empty.")
                else:
                    ex("UPDATE students SET name=?,university=?,program=?,semester=?,subjects=?,study_hours=?,target=?,pref_time=?,level=? WHERE sid=?",
                       (name.strip(), uni.strip(), prog.strip(), sem.strip(), subs.strip(), hrs, tgt, pt, lv, sid))
                    refresh_plan(sid)
                    st.success("Profile saved and study plan refreshed.")
                    st.rerun()
    st.markdown("#### 📆 Upcoming examinations")
    rows = exam_list(sid)
    df = pd.DataFrame({"Subject": [r["subject"] for r in rows], "Exam date": pd.to_datetime([r["date"] for r in rows])})
    ed = st.data_editor(df, num_rows="dynamic", key="exam_ed", column_config={"Exam date": st.column_config.DateColumn("Exam date")})
    if st.button("Save examinations"):
        ex("DELETE FROM exams WHERE sid=?", (sid,))
        for r in ed.itertuples():
            if r.Subject and pd.notna(r[2]):
                ex("INSERT INTO exams(sid,subject,exam_date) VALUES(?,?,?)", (sid, str(r.Subject), pd.to_datetime(r[2]).date().isoformat()))
        refresh_plan(sid)
        st.success("Exams saved.")
        st.rerun()


# ---------------------------------------------------------------- Assistant
def speak_button(text, key):
    t = json.dumps(text[:1800])
    components.html(f"""<button onclick="let u=new SpeechSynthesisUtterance({t});speechSynthesis.cancel();speechSynthesis.speak(u)"
    style="border:0;border-radius:10px;padding:6px 14px;background:#4f46e5;color:#fff;font-weight:600;cursor:pointer">🔊 Listen</button>
    <button onclick="speechSynthesis.cancel()" style="border:0;border-radius:10px;padding:6px 14px;background:#475569;color:#fff;cursor:pointer">⏹</button>""",
                    height=44)


def page_assistant(s):
    sid = s["sid"]
    hero("AI Study Assistant", "Your personal university tutor – ask anything, or chat with your uploaded notes.", "🤖")
    st.session_state.setdefault("conv", uuid.uuid4().hex[:8])
    st.session_state.setdefault("chat", [])
    c1, c2, c3, c4 = st.columns(4)
    subject = c1.selectbox("Subject", ["General"] + subj_list(s))
    diff = c2.selectbox("Explanation level", ["Simple (beginner)", "Standard", "Advanced"], index=1)
    length = c3.selectbox("Answer length", ["Short", "Medium", "Detailed"], index=1)
    with c4:
        use_notes = st.checkbox("Use my uploaded notes", value=bool(list_notes(sid)))
    note = note_selector(sid, "chat_note", "Notes to use", None) if use_notes and list_notes(sid) else None
    b1, b2, _ = st.columns([1, 1, 4])
    if b1.button("➕ New conversation"):
        st.session_state.conv, st.session_state.chat = uuid.uuid4().hex[:8], []
        st.rerun()
    if b2.button("🧹 Clear conversation"):
        ex("DELETE FROM chats WHERE sid=? AND conv=?", (sid, st.session_state.conv))
        st.session_state.chat = []
        st.rerun()
    st.caption("💡 Suggested questions")
    sug = ["Explain this topic in simple words", "Give me a real-life example", "Give 5 practice questions with answers",
           "Make a quick revision summary", "What are the most important topics in my notes?"]
    cols = st.columns(len(sug))
    pending = None
    for c, q in zip(cols, sug):
        if c.button(q, key="sug_" + q[:10]):
            pending = q
    for m in st.session_state.chat:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    voice = None
    if hasattr(st, "audio_input"):
        with st.expander("🎙 Ask with your voice"):
            au = st.audio_input("Record your question")
            if au is not None:
                h = hashlib.md5(au.getvalue()).hexdigest()
                if st.session_state.get("last_audio") != h:
                    st.session_state.last_audio = h
                    try:
                        tr = _client(get_key()).audio.transcriptions.create(file=("voice.wav", au.getvalue()),
                                                                           model="whisper-large-v3-turbo")
                        voice = tr.text
                    except Exception:
                        st.warning("Could not transcribe the audio (check API key / microphone).")
    prompt = st.chat_input("Ask your tutor anything…") or pending or voice
    if prompt:
        st.session_state.chat.append({"role": "user", "content": prompt})
        ex("INSERT INTO chats(sid,conv,role,content,subject,created) VALUES(?,?,?,?,?,?)", (sid, st.session_state.conv, "user", prompt, subject, now()))
        with st.chat_message("user"):
            st.markdown(prompt)
        lvl = {"Simple (beginner)": "very simple English with everyday analogies", "Standard": "clear university-level English",
               "Advanced": "in-depth technical detail"}[diff]
        sysmsg = (f"You are a patient personal university tutor for the subject '{subject}'. Explain in {lvl}. "
                  f"Answer length: {length.lower()}. Learner level: {ml_level(sid, s)}. Use step-by-step reasoning for maths/programming, "
                  "format code in markdown code blocks, and end with a one-line tip when helpful.")
        if note:
            ctx = retrieve(note["pages"], prompt)
            sysmsg += "\n\n" + NOTES_SYSTEM + "\n\nNOTES:\n" + ctx
        msgs = [{"role": "system", "content": sysmsg}] + st.session_state.chat[-8:]
        with st.chat_message("assistant"):
            with st.spinner("Thinking…"):
                txt, err = ai_chat(msgs, temperature=0.4, max_tokens={"Short": 400, "Medium": 900, "Detailed": 1800}[length])
            if err:
                st.error(err)
            else:
                st.markdown(txt)
                st.session_state.chat.append({"role": "assistant", "content": txt})
                ex("INSERT INTO chats(sid,conv,role,content,subject,created) VALUES(?,?,?,?,?,?)", (sid, st.session_state.conv, "assistant", txt, subject, now()))
                speak_button(txt, "tts")


# ---------------------------------------------------------------- PDF Notes
AI_TOOLS = {
    "Short summary": "Write a short summary (about 120 words).",
    "Detailed summary": "Write a detailed, well-structured summary with headings.",
    "Important points": "Extract the 10 most important points as a bullet list.",
    "Important definitions": "List the key definitions and terms with clear, concise definitions.",
    "Explain difficult topics simply": "Pick the hardest topics and explain them in very simple English with real-life examples.",
    "Chapter-wise explanation": "Explain the material section by section / chapter by chapter.",
    "Important exam questions": "List 10 likely examination questions (mix of short and long) and mention the page where each answer is found.",
}


def page_pdf(s):
    sid = s["sid"]
    hero("PDF Notes Reader", "Upload, read, summarise and ask questions directly from your notes.", "📄")
    t_up, t_read, t_ai, t_qa, t_search = st.tabs(["⬆️ Upload & organise", "📖 Read", "✨ AI tools", "💬 Ask the PDF", "🔎 Search"])
    with t_up:
        with st.form("upl", clear_on_submit=True):
            f = st.file_uploader("Upload a PDF", type=["pdf"])
            c1, c2 = st.columns(2)
            subj = c1.selectbox("Subject", subj_list(s))
            new_subj = c1.text_input("…or type a new subject")
            chap = c2.text_input("Chapter / title")
            if st.form_submit_button("Save notes"):
                if f is None:
                    st.warning("Please choose a PDF file first.")
                elif not f.name.lower().endswith(".pdf"):
                    st.error("Only PDF files are supported.")
                elif f.size > 25_000_000:
                    st.error("File is too large (max 25 MB).")
                else:
                    try:
                        data = f.getvalue()
                        pages = extract_pdf(data)
                        if sum(len(p) for p in pages) < 50:
                            st.error("No readable text found. This looks like a scanned PDF (images only). Please upload a text-based PDF.")
                        else:
                            subj_final = new_subj.strip() or subj
                            if new_subj.strip() and new_subj.strip() not in subj_list(s):
                                ex("UPDATE students SET subjects=? WHERE sid=?", ((s["subjects"] + ", " + new_subj.strip()).strip(", "), sid))
                            nid = ex("INSERT INTO notes(sid,subject,chapter,filename,pages,pdf,created) VALUES(?,?,?,?,?,?,?)",
                                     (sid, subj_final, chap.strip(), f.name, json.dumps(pages), data, now()))
                            st.success(f"Saved '{f.name}' – {len(pages)} pages, {sum(len(p) for p in pages):,} characters.")
                            st.session_state.cur_note = nid
                            for b in check_achievements(sid):
                                st.toast(b, icon="🏅")
                    except ValueError as e:
                        st.error(str(e))
                    except Exception as e:
                        st.error(f"Could not process this PDF: {e}")
        notes = list_notes(sid)
        if notes:
            st.markdown("#### 📚 Your notes")
            st.dataframe(pd.DataFrame(notes).drop(columns=["id"]).rename(columns=str.title), hide_index=True)
            d = st.selectbox("Delete notes", ["—"] + [f"{n['id']} · {n['filename']}" for n in notes])
            if d != "—" and st.button("🗑 Delete selected notes"):
                nid = int(d.split(" · ")[0])
                for t in ("notes", "topics"):
                    ex(f"DELETE FROM {t} WHERE sid=? AND {'id' if t == 'notes' else 'note_id'}=?", (sid, nid))
                st.rerun()
        else:
            st.info("No notes yet. Upload a PDF above to get started.")
    note = None
    if list_notes(sid):
        with st.sidebar:
            pass
    for tab, name in ((t_read, "read"), (t_ai, "ai"), (t_qa, "qa"), (t_search, "search")):
        with tab:
            if not list_notes(sid):
                st.info("Upload a PDF first.")
                continue
            note = note_selector(sid, f"pdfsel_{name}", "Select notes", default_id=st.session_state.get("cur_note"))
            if not note:
                continue
            pages = note["pages"]
            if name == "read":
                n = len(pages)
                st.session_state.setdefault("pg", 1)
                st.session_state.pg = max(1, min(n, st.session_state.pg))
                c1, c2, c3 = st.columns([1, 2, 1])
                if c1.button("◀ Prev") and st.session_state.pg > 1:
                    st.session_state.pg -= 1
                    st.rerun()
                c2.markdown(f"<div style='text-align:center'><b>Page {st.session_state.pg} / {n}</b></div>", unsafe_allow_html=True)
                if c3.button("Next ▶") and st.session_state.pg < n:
                    st.session_state.pg += 1
                    st.rerun()
                p = st.number_input("Go to page", 1, n, st.session_state.pg, key="pgjump")
                if p != st.session_state.pg:
                    st.session_state.pg = int(p)
                    st.rerun()
                l, r = st.columns(2)
                img = render_page(note["id"], st.session_state.pg - 1)
                if img:
                    l.image(img)
                r.markdown("**Extracted text**")
                r.text_area("text", pages[st.session_state.pg - 1] or "(no text on this page)", height=520, label_visibility="collapsed")
            elif name == "ai":
                tool = st.selectbox("What should the AI do?", list(AI_TOOLS))
                c1, c2 = st.columns(2)
                lo = c1.number_input("From page", 1, len(pages), 1)
                hi = c2.number_input("To page", 1, len(pages), min(len(pages), 15))
                if st.button("✨ Generate", key="gen_ai"):
                    ctx = sample_text(pages, int(lo) - 1, int(hi), 10000)
                    with st.spinner("AI is reading your notes…"):
                        txt, err = ai_text(NOTES_SYSTEM, f"{AI_TOOLS[tool]}\n\nNOTES:\n{ctx}", max_tokens=1700)
                    st.error(err) if err else st.markdown(txt)
                st.markdown("**Create from these notes**")
                c1, c2, c3, c4 = st.columns(4)
                if c1.button("🃏 Flashcards"):
                    st.session_state.cur_note = note["id"]
                    goto("🃏 Smart Flashcards")
                if c2.button("📝 Quiz"):
                    st.session_state.cur_note = note["id"]
                    goto("🧩 Quiz Generator")
                if c3.button("📑 Exam paper"):
                    st.session_state.cur_note = note["id"]
                    goto("📑 Exam Paper Generator")
                if c4.button("🗺 Mind map"):
                    st.session_state.cur_note = note["id"]
                    goto("🗺 AI Mind Maps")
            elif name == "qa":
                st.caption("Try: *Explain page 5 in easy words*, *Summarize chapter 2*, *Create a 20-mark test from these notes*")
                q = st.text_input("Your question about this PDF", key="pdfq")
                if st.button("Ask", key="pdfask") and q.strip():
                    ctx = retrieve(pages, q)
                    with st.spinner("Searching your notes…"):
                        txt, err = ai_text(NOTES_SYSTEM, f"NOTES:\n{ctx}\n\nQUESTION: {q}", max_tokens=1200)
                    st.error(err) if err else st.markdown(txt)
            else:
                kw = st.text_input("Search keyword", key="kw")
                if kw:
                    hits = [(i + 1, p) for i, p in enumerate(pages) if kw.lower() in p.lower()]
                    st.write(f"Found on **{len(hits)}** page(s).")
                    for pg, p in hits[:20]:
                        i = p.lower().find(kw.lower())
                        st.markdown(f"**Page {pg}:** …{p[max(0, i - 80):i + 120].replace(chr(10), ' ')}…")


# ---------------------------------------------------------------- Revision
def page_revision(s):
    sid = s["sid"]
    hero("Smart Revision Mode", "Read → Summarise → Practise → Ask → Test your knowledge.", "🧠")
    if not list_notes(sid):
        st.info("Upload notes in **PDF Notes Reader** to begin revising.")
        return
    c1, c2 = st.columns(2)
    subject = c1.selectbox("Subject", subj_list(s))
    with c2:
        note = note_selector(sid, "rev_note", "Chapter / notes", subject=subject)
    if not note:
        return
    pages = note["pages"]
    tps = qall("SELECT * FROM topics WHERE sid=? AND note_id=?", (sid, note["id"]))
    if tps:
        st.progress(sum(t["done"] for t in tps) / len(tps), text=f"{sum(t['done'] for t in tps)}/{len(tps)} topics completed")
    tabs = st.tabs(["📖 Read", "📝 Summary", "📌 Definitions", "🃏 Flashcards", "💬 Ask tutor", "✅ Topics", "🚀 Test"])
    with tabs[0]:
        pg = st.slider("Page", 1, len(pages), 1, key="rev_pg") if len(pages) > 1 else 1
        st.text_area("Notes text", pages[pg - 1], height=380, label_visibility="collapsed")
    for tab, label, key in ((tabs[1], "Generate summary", "Short summary"), (tabs[2], "Extract definitions", "Important definitions")):
        with tab:
            ck = f"rev_{key}_{note['id']}"
            if st.button(label, key="b_" + ck):
                with st.spinner("AI is working…"):
                    txt, err = ai_text(NOTES_SYSTEM, f"{AI_TOOLS[key]}\n\nNOTES:\n{sample_text(pages, budget=10000)}", max_tokens=1300)
                if err:
                    st.error(err)
                else:
                    st.session_state[ck] = txt
            if ck in st.session_state:
                st.markdown(st.session_state[ck])
    with tabs[3]:
        st.write("Practise flashcards generated from these notes.")
        if st.button("Open flashcards", key="rev_fc"):
            st.session_state.cur_note = note["id"]
            goto("🃏 Smart Flashcards")
    with tabs[4]:
        q = st.text_input("Ask a question about this chapter", key="rev_q")
        if st.button("Ask tutor", key="rev_ask") and q.strip():
            with st.spinner("Thinking…"):
                txt, err = ai_text(NOTES_SYSTEM, f"NOTES:\n{retrieve(pages, q)}\n\nQUESTION: {q}", max_tokens=1000)
            st.error(err) if err else st.markdown(txt)
    with tabs[5]:
        if not tps and st.button("Extract topics with AI"):
            obj, err = ai_json("You extract study topics.", 'Return {"topics":["topic1",...]} with 6-15 short topic names covering these notes:\n'
                               + sample_text(pages, budget=8000), max_tokens=500)
            if err:
                st.error(err)
            else:
                for t in obj.get("topics", [])[:15]:
                    ex("INSERT INTO topics(sid,note_id,subject,topic,done) VALUES(?,?,?,?,0)", (sid, note["id"], note["subject"], str(t)[:60]))
                st.rerun()
        for t in tps:
            v = st.checkbox(t["topic"], value=bool(t["done"]), key=f"tp_{t['id']}")
            if v != bool(t["done"]):
                ex("UPDATE topics SET done=? WHERE id=?", (int(v), t["id"]))
                st.rerun()
        if tps:
            st.caption("Completed topics are used for your readiness score and the revision test.")
    with tabs[6]:
        n = st.slider("Number of questions", 5, 15, 8)
        if st.button("🚀 Test My Knowledge", key="tmk"):
            done = [t["topic"] for t in tps if t["done"]] or [t["topic"] for t in tps]
            topic = ", ".join(done[:8]) if done else "the whole chapter"
            ctx = retrieve(pages, topic, 8000)
            diff = adaptive_difficulty(sid, s, note["subject"])
            with st.spinner("Generating your personalised test…"):
                qid, err = create_quiz(sid, note["subject"], topic, ctx, "mixed", n, diff, n * 2, kind="revision-test")
            if err:
                st.error(err)
            else:
                start_quiz(sid, qid, "revision-test", 0)


# ---------------------------------------------------------------- Quiz generator
def page_quiz_gen(s):
    sid = s["sid"]
    hero("AI Quiz Generator", "Create custom quizzes from your PDF notes or any topic – difficulty adapts to you.", "🧩")
    c1, c2 = st.columns(2)
    subject = c1.selectbox("Subject", subj_list(s))
    chapter = c2.text_input("Chapter (optional)")
    topic = st.text_input("Topic (optional – leave blank for the whole material)")
    use_pdf = st.checkbox("Use an uploaded PDF as the source", value=bool(st.session_state.get("cur_note")))
    note = note_selector(sid, "qg_note", "PDF", default_id=st.session_state.get("cur_note")) if use_pdf and list_notes(sid) else None
    c1, c2, c3 = st.columns(3)
    n = c1.slider("Number of questions", 3, 20, 8)
    qtype = c2.selectbox("Question type", ["mixed", "mcq", "tf", "fill", "short", "long"], format_func=lambda x: "Mixed" if x == "mixed" else QTYPE_LABELS[x])
    diff = c3.selectbox("Difficulty", ["Easy", "Medium", "Hard", "Adaptive"], index=3)
    c1, c2 = st.columns(2)
    total = c1.number_input("Total marks", 5, 100, 20)
    limit = c2.number_input("Time limit (minutes, 0 = none)", 0, 180, 10)
    if diff == "Adaptive":
        eff = adaptive_difficulty(sid, s, subject, topic.strip() or None)
        st.caption(f"🎚 Adaptive difficulty chosen from your ML learning level & topic history: **{eff}**")
    else:
        eff = diff
    if st.button("⚡ Generate quiz", key="gen_quiz"):
        ctx = ""
        if note:
            ctx = retrieve(note["pages"], f"{topic} {chapter}".strip(), 9000) if (topic or chapter) else sample_text(note["pages"], budget=9000)
        with st.spinner("AI is writing your quiz…"):
            qid, err = create_quiz(sid, subject, (topic or chapter).strip(), ctx, qtype, n, eff, int(total))
        if err:
            st.error(err)
        else:
            st.session_state.gen_quiz = {"id": qid, "limit": int(limit)}
            st.success("Quiz ready!")
    g = st.session_state.get("gen_quiz")
    if g:
        row = qone("SELECT * FROM quizzes WHERE id=? AND sid=?", (g["id"], sid))
        if row:
            qs = json.loads(row["questions"])
            st.markdown(f"**{len(qs)} questions · {sum(q['marks'] for q in qs):g} marks · {row['difficulty']}**")
            with st.expander("Preview questions"):
                for i, q in enumerate(qs):
                    st.markdown(f"**{i + 1}.** {q['question']} _({q['marks']} marks, {QTYPE_LABELS[q['type']]})_")
            if st.button("▶ Start attempt now"):
                start_quiz(sid, g["id"], "quiz", g["limit"])


# ---------------------------------------------------------------- Quiz checker
def page_quiz_check(s):
    sid = s["sid"]
    hero("Smart Quiz Checker", "Attempt quizzes, get instant marks, explanations and improvement tips.", "✅")
    if st.session_state.get("active_quiz"):
        attempt_ui(sid)
        return
    with st.expander("📄 Upload a quiz or exam and write answers", expanded=False):
        paper = st.file_uploader("Upload question paper (PDF or TXT)", type=["pdf", "txt"], key="external_paper")
        subject = st.selectbox("Paper subject", subj_list(s), key="external_subject")
        if paper is not None:
            try:
                raw = paper.getvalue()
                content = "\n".join(extract_pdf(raw)) if paper.name.lower().endswith(".pdf") else raw.decode("utf-8", errors="replace")
                if not content.strip():
                    st.warning("No readable text found. Please use a text-based PDF or TXT file.")
                else:
                    digest = hashlib.sha256(raw).hexdigest()
                    if st.button("Extract questions", key="extract_external"):
                        obj, err = ai_json("Extract the questions from this exam. Do not answer them in the question field.",
                            'Return {"questions":[{"question":"full question","answer":"correct model answer","topic":"topic","marks":5}]}. '
                            'Include all questions, preserve wording and marks if given; otherwise use 5 marks. Paper:\n' + content[:18000], max_tokens=3800)
                        if err:
                            st.error(err)
                        else:
                            items = []
                            for q in obj.get("questions", []):
                                if not isinstance(q, dict) or not q.get("question") or not q.get("answer"):
                                    continue
                                try:
                                    marks = max(1, min(100, float(q.get("marks", 5))))
                                except (TypeError, ValueError):
                                    marks = 5
                                items.append(dict(type="short", question=str(q["question"]), answer=str(q["answer"]),
                                                  topic=str(q.get("topic") or subject), marks=marks, rubric="", explanation=""))
                            if items:
                                st.session_state.external_qs = (digest, items)
                            else:
                                st.error("No questions extracted. Try a clearer paper.")
                    saved = st.session_state.get("external_qs")
                    if saved and saved[0] == digest:
                        items = saved[1]
                        with st.form("external_answers_" + digest):
                            answers = {}
                            for i, q in enumerate(items):
                                st.markdown(f"**Q{i+1}. {esc(q['question'])}** · {q['marks']:g} marks")
                                answers[i] = st.text_area("Your answer", key=f"external_{digest}_{i}")
                            submit = st.form_submit_button("Check answers with AI")
                        if submit:
                            if not any(v.strip() for v in answers.values()):
                                st.warning("Write at least one answer first.")
                            else:
                                with st.spinner("AI is checking your answers…"):
                                    results = grade_quiz(items, answers)
                                    aid = save_attempt(sid, {"quiz_id": None, "subject": subject, "kind": "quiz"}, results, 0)
                                st.session_state.last_attempt = aid
                                st.success("Result saved. Dashboard updated.")
                                show_result(qone("SELECT * FROM attempts WHERE id=? AND sid=?", (aid, sid)))
            except (ValueError, UnicodeError) as e:
                st.error(str(e))

    t1, t2, t3 = st.tabs(["📊 Latest result", "📂 Saved quizzes", "⚖️ Compare attempts"])
    with t1:
        aid = st.session_state.get("last_attempt")
        att = qone("SELECT * FROM attempts WHERE id=? AND sid=?", (aid, sid)) if aid else None
        att = att or qone("SELECT * FROM attempts WHERE sid=? ORDER BY id DESC LIMIT 1", (sid,))
        if att:
            st.caption(f"Attempt #{att['id']} · {att['subject']} · {att['created']}")
            show_result(att)
        else:
            st.info("No attempts yet. Generate a quiz in **Quiz Generator**.")
    with t2:
        qz = qall("SELECT id,subject,topic,difficulty,total_marks,kind,created FROM quizzes WHERE sid=? ORDER BY id DESC LIMIT 50", (sid,))
        if not qz:
            st.info("No saved quizzes.")
        else:
            pick = st.selectbox("Choose a quiz", [f"#{q['id']} · {q['subject']} · {q['topic'] or 'general'} · {q['difficulty']} · {q['total_marks']:g} marks" for q in qz])
            lim = st.number_input("Time limit (minutes, 0 = none)", 0, 180, 0, key="sq_lim")
            if st.button("▶ Attempt this quiz"):
                start_quiz(sid, int(pick.split(" · ")[0][1:]), "quiz", int(lim))
    with t3:
        at = qall("SELECT id,subject,pct,correct,wrong,unanswered,seconds,created FROM attempts WHERE sid=? ORDER BY id DESC LIMIT 40", (sid,))
        if len(at) < 2:
            st.info("You need at least two attempts to compare.")
        else:
            lab = {f"#{a['id']} · {a['subject']} · {a['pct']}% · {a['created'][:16]}": a for a in at}
            x = st.selectbox("Attempt A (older)", list(lab), index=min(1, len(lab) - 1))
            y = st.selectbox("Attempt B (newer)", list(lab), index=0)
            A, B = lab[x], lab[y]
            df = pd.DataFrame({"Metric": ["Score %", "Correct", "Wrong", "Unanswered", "Time (s)"],
                               "A": [A["pct"], A["correct"], A["wrong"], A["unanswered"], A["seconds"]],
                               "B": [B["pct"], B["correct"], B["wrong"], B["unanswered"], B["seconds"]]})
            df["Change"] = df["B"] - df["A"]
            st.dataframe(df, hide_index=True)
            d = B["pct"] - A["pct"]
            st.success(f"Improvement: {d:+.1f} percentage points") if d >= 0 else st.warning(f"Score changed by {d:+.1f} points")
            rep = qdf("SELECT topic,COUNT(*) c FROM topic_perf WHERE sid=? AND got<total GROUP BY topic HAVING c>=2 ORDER BY c DESC LIMIT 5", (sid,))
            if not rep.empty:
                st.markdown("**Repeated mistakes:** " + ", ".join(f"{r.topic} ({r.c}×)" for r in rep.itertuples()))


# ---------------------------------------------------------------- Exam paper
def page_exam(s):
    sid = s["sid"]
    hero("AI Exam Paper Generator", "Create a professional paper with MCQs, short and long questions – print it or attempt it online.", "📑")
    c1, c2, c3 = st.columns(3)
    subject = c1.selectbox("Subject", subj_list(s))
    chapter = c2.text_input("Chapter / topics")
    etype = c3.selectbox("Examination type", ["Quiz", "Sessional", "Midterm", "Final", "Practice"])
    use_pdf = st.checkbox("Use uploaded PDF notes", value=bool(st.session_state.get("cur_note")), key="ex_pdf")
    note = note_selector(sid, "ex_note", "PDF", default_id=st.session_state.get("cur_note")) if use_pdf and list_notes(sid) else None
    c1, c2, c3 = st.columns(3)
    total = c1.number_input("Total marks", 10, 200, 50)
    dur = c2.number_input("Duration (minutes)", 10, 240, 60)
    diff = c3.selectbox("Difficulty", ["Easy", "Medium", "Hard", "Adaptive"], index=1)
    c1, c2, c3 = st.columns(3)
    nm = c1.number_input("Section A – MCQs", 0, 30, 10)
    ns = c2.number_input("Section B – short questions", 0, 15, 4)
    nl = c3.number_input("Section C – long questions", 0, 8, 2)
    counts = [("mcq", int(nm), .30), ("short", int(ns), .30), ("long", int(nl), .40)]
    counts = [c for c in counts if c[1] > 0]
    if st.button("⚡ Generate paper", key="gen_paper"):
        if not counts:
            st.warning("Choose at least one question.")
        elif int(total) < sum(c[1] for c in counts):
            st.warning("Total marks must be at least the number of questions.")
        else:
            wsum = sum(c[2] for c in counts)
            sec_marks = distribute(int(total), [c[2] / wsum * 100 for c in counts])
            eff = adaptive_difficulty(sid, s, subject) if diff == "Adaptive" else diff
            ctx = ""
            if note:
                ctx = retrieve(note["pages"], chapter, 9000) if chapter else sample_text(note["pages"], budget=9000)
            allq, err = [], None
            with st.spinner("Writing your exam paper (this takes a few seconds)…"):
                for (t, c, _), m in zip(counts, sec_marks):
                    qs, err = gen_questions(subject, chapter, ctx, t, c, eff, m)
                    if err:
                        break
                    allq += qs
            if err:
                st.error(err)
            else:
                paper = {"subject": subject, "exam_type": etype, "duration": int(dur), "chapter": chapter, "questions": allq}
                pid = ex("INSERT INTO papers(sid,title,subject,data,created) VALUES(?,?,?,?,?)",
                         (sid, f"{etype} – {subject}", subject, json.dumps(paper), now()))
                st.session_state.paper_id = pid
                st.success(f"Paper generated – total marks {sum(q['marks'] for q in allq)}.")
    pid = st.session_state.get("paper_id")
    row = qone("SELECT * FROM papers WHERE id=? AND sid=?", (pid, sid)) if pid else None
    if not row:
        return
    paper = json.loads(row["data"])
    qs = paper["questions"]
    t1, t2, t3, t4 = st.tabs(["👁 Preview", "⬇️ Downloads", "🔑 Answer key & scheme", "🖊 Attempt online"])
    with t1:
        st.markdown(f"### {s['university'] or 'University'} – {paper['exam_type']} – {paper['subject']}")
        st.caption(f"Total marks {sum(q['marks'] for q in qs)} · Time {paper['duration']} min · Name: ________ Date: ________")
        n = 0
        for typ, title in (("mcq", "Section A – MCQs"), ("short", "Section B – Short questions"), ("long", "Section C – Long questions")):
            grp = [q for q in qs if q["type"] == typ]
            if grp:
                st.markdown(f"**{title}** ({sum(q['marks'] for q in grp)} marks)")
                for q in grp:
                    n += 1
                    st.markdown(f"{n}. {q['question']} **[{q['marks']}]**")
                    if typ == "mcq":
                        st.markdown("  \n".join(f"&nbsp;&nbsp;{'ABCD'[j]}. {o}" for j, o in enumerate(q["options"])), unsafe_allow_html=True)
    with t2:
        st.download_button("⬇️ Download paper (PDF)", paper_pdf(paper, "paper", s["university"]), "exam_paper.pdf", "application/pdf")
    with t3:
        st.download_button("⬇️ Download answer key (PDF)", paper_pdf(paper, "key", s["university"]), "answer_key.pdf", "application/pdf")
        st.download_button("⬇️ Download marking scheme (PDF)", paper_pdf(paper, "scheme", s["university"]), "marking_scheme.pdf", "application/pdf")
        for i, q in enumerate(qs):
            ans = q["answer"] if q["type"] != "mcq" else f"{q['answer']}. {q['options']['ABCD'.index(q['answer'])]}"
            with st.expander(f"Q{i + 1} ({q['marks']} marks)"):
                st.markdown(f"**Answer:** {ans}")
                if q.get("rubric"):
                    st.markdown(f"**Marking criteria:** {q['rubric']}")
    with t4:
        st.write("Attempt this paper inside the app; it will be checked automatically.")
        if st.button("🖊 Start online attempt"):
            qid = ex("INSERT INTO quizzes(sid,subject,topic,qtype,difficulty,total_marks,questions,kind,created) VALUES(?,?,?,?,?,?,?,?,?)",
                     (sid, paper["subject"], paper.get("chapter", ""), "paper", "paper", sum(q["marks"] for q in qs), json.dumps(qs), "exam", now()))
            start_quiz(sid, qid, "exam", paper["duration"])


# ---------------------------------------------------------------- Flashcards
def page_flashcards(s):
    sid = s["sid"]
    hero("Smart Flashcards", "Active recall with spaced priority – difficult cards come back more often.", "🃏")
    with st.expander("➕ Generate flashcards", expanded=not qone("SELECT 1 x FROM flashcards WHERE sid=?", (sid,))):
        c1, c2, c3 = st.columns(3)
        subject = c1.selectbox("Subject", subj_list(s), key="fc_sub")
        topic = c2.text_input("Topic (optional)", key="fc_topic")
        n = c3.slider("Cards", 5, 25, 10)
        use = st.checkbox("Use uploaded notes", value=bool(st.session_state.get("cur_note")), key="fc_use")
        note = note_selector(sid, "fc_note", "Notes", default_id=st.session_state.get("cur_note")) if use and list_notes(sid) else None
        if st.button("⚡ Generate cards"):
            ctx = (retrieve(note["pages"], topic, 8000) if topic else sample_text(note["pages"], budget=8000)) if note else ""
            src = f"Study material:\n{ctx}" if ctx else f"Use standard university knowledge of {subject}."
            with st.spinner("Creating flashcards…"):
                obj, err = ai_json("You create precise study flashcards.", f'Create {n} flashcards for "{topic or subject}". {src}\n'
                                   'Return {"cards":[{"front":"question or term","back":"answer or definition","topic":"sub-topic"}]}', max_tokens=2500)
            if err:
                st.error(err)
            else:
                k = 0
                for c in obj.get("cards", []):
                    if c.get("front") and c.get("back"):
                        ex("INSERT INTO flashcards(sid,subject,topic,front,back,created) VALUES(?,?,?,?,?,?)",
                           (sid, subject, str(c.get("topic") or topic or "General")[:60], str(c["front"]), str(c["back"]), now()))
                        k += 1
                st.success(f"Added {k} flashcards.") if k else st.error("No valid cards returned. Try again.")
                st.rerun()
    cards = qall("SELECT * FROM flashcards WHERE sid=?", (sid,))
    if not cards:
        st.info("No flashcards yet.")
        return
    c1, c2, c3 = st.columns(3)
    subj = c1.selectbox("Deck", ["All"] + sorted({c["subject"] for c in cards}))
    flt = c2.selectbox("Show", ["All", "To revise", "New", "Learned"])
    smart = c3.checkbox("Prioritise difficult cards", True)
    deck = [c for c in cards if (subj == "All" or c["subject"] == subj) and
            (flt == "All" or (flt == "To revise" and c["status"] == "revise") or (flt == "New" and c["status"] == "new") or (flt == "Learned" and c["status"] == "learned"))]
    if not deck:
        st.info("No cards match this filter.")
        return
    seed = st.session_state.setdefault("fc_seed", 1)
    rnd = random.Random(seed)
    if smart:
        deck.sort(key=lambda c: (c["status"] == "learned", -c["hard"], rnd.random()))
    else:
        rnd.shuffle(deck) if seed > 1 else None
    idx = min(st.session_state.setdefault("fc_idx", 0), len(deck) - 1)
    card = deck[idx]
    learned = sum(1 for c in cards if c["status"] == "learned")
    st.progress(learned / len(cards), text=f"{learned}/{len(cards)} learned · card {idx + 1} of {len(deck)}")
    shown = st.session_state.get("fc_show", False)
    st.markdown(f'<div class="flash {"back" if shown else ""}">{esc(card["back"] if shown else card["front"])}</div>', unsafe_allow_html=True)
    st.caption(f"{card['subject']} · {card['topic']}")
    b = st.columns(6)
    if b[0].button("◀ Prev"):
        st.session_state.fc_idx, st.session_state.fc_show = max(0, idx - 1), False
        st.rerun()
    if b[1].button("🔄 Reveal"):
        st.session_state.fc_show = not shown
        st.rerun()
    if b[2].button("Next ▶"):
        st.session_state.fc_idx, st.session_state.fc_show = min(len(deck) - 1, idx + 1), False
        st.rerun()
    if b[3].button("✅ Learned"):
        ex("UPDATE flashcards SET status='learned' WHERE id=?", (card["id"],))
        st.session_state.fc_idx, st.session_state.fc_show = min(len(deck) - 1, idx + 1), False
        check_achievements(sid)
        st.rerun()
    if b[4].button("🔁 Revise"):
        ex("UPDATE flashcards SET status='revise',hard=hard+1 WHERE id=?", (card["id"],))
        st.session_state.fc_idx, st.session_state.fc_show = min(len(deck) - 1, idx + 1), False
        st.rerun()
    if b[5].button("🔀 Shuffle"):
        st.session_state.fc_seed, st.session_state.fc_idx, st.session_state.fc_show = random.randint(2, 10 ** 6), 0, False
        st.rerun()


# ---------------------------------------------------------------- Mind map
def mindmap_fig(mm):
    """Readable left-to-right concept tree; labels are inside large boxes."""
    import textwrap
    branches = (mm.get("branches") or [])[:8]
    palette = ["#6750c9", "#087f8c", "#2563a6", "#a35a19", "#9b427c", "#39784a"]
    fig = go.Figure()
    rows = [max(1, len((b.get("children") or [])[:6])) for b in branches]
    total = max(1, sum(rows))
    def label(x, y, text, color, size=17):
        lines = textwrap.wrap(str(text), width=24, break_long_words=True) or ["Topic"]
        safe = "<br>".join(html.escape(t) for t in lines)
        fig.add_annotation(x=x, y=y, text=safe, showarrow=False, xanchor="center", yanchor="middle",
                           bgcolor=color, bordercolor="#b8c9ef", borderwidth=1, borderpad=12,
                           font=dict(size=size, color="#ffffff"), align="center")
    def edge(x1, y1, x2, y2, color):
        mid = (x1 + x2) / 2
        fig.add_trace(go.Scatter(x=[x1, mid, mid, x2], y=[y1, y1, y2, y2], mode="lines",
                                 line=dict(color=color, width=3), hoverinfo="skip", showlegend=False))
    root_y = (total - 1) / 2
    label(0, root_y, mm.get("central", "Topic"), "#4231a2", 20)
    cursor = 0
    for i, branch in enumerate(branches):
        color = palette[i % len(palette)]
        kids = (branch.get("children") or [])[:6]
        y = cursor + (rows[i] - 1) / 2
        edge(0, root_y, 3, y, color)
        label(3, y, branch.get("name", "Branch"), color, 18)
        for j, kid in enumerate(kids):
            name = kid.get("name", "Concept") if isinstance(kid, dict) else kid
            ky = cursor + j
            edge(3, y, 6, ky, color)
            label(6, ky, name, "#243453", 16)
        cursor += rows[i]
    fig.update_xaxes(visible=False, range=[-1.5, 7.5], fixedrange=False)
    fig.update_yaxes(visible=False, range=[total - 0.35, -0.65], fixedrange=False)
    fig = style_fig(fig, max(500, total * 95 + 100))
    fig.update_layout(margin=dict(l=10,r=10,t=20,b=20), dragmode="pan")
    return fig


def page_mindmap(s):
    sid = s["sid"]
    hero("AI Mind Maps", "Turn notes or any topic into a colourful connected concept map.", "🗺")
    c1, c2 = st.columns(2)
    subject = c1.selectbox("Subject", subj_list(s))
    topic = c2.text_input("Topic (e.g. Arrays, Photosynthesis)")
    use = st.checkbox("Use uploaded notes", value=bool(st.session_state.get("cur_note")))
    note = note_selector(sid, "mm_note", "Notes", default_id=st.session_state.get("cur_note")) if use and list_notes(sid) else None
    if st.button("⚡ Generate mind map"):
        if not topic.strip() and not note:
            st.warning("Enter a topic or choose notes.")
        else:
            ctx = (retrieve(note["pages"], topic, 7000) if topic else sample_text(note["pages"], budget=7000)) if note else ""
            with st.spinner("Drawing your mind map…"):
                obj, err = ai_json("You build concise concept maps for students.",
                                   f'Build a mind map for "{topic or subject}" ({subject}). ' + (f"Use ONLY this material:\n{ctx}\n" if ctx else "") +
                                   'Return {"central":"main topic","branches":[{"name":"subtopic","definition":"short definition","children":[{"name":"concept","note":"short note"}]}],'
                                   '"relations":[{"from":"name","to":"name","label":"relationship"}]} with 4-7 branches, 2-5 children each.', max_tokens=2500)
            if err:
                st.error(err)
            else:
                st.session_state.mindmap = obj
    mm = st.session_state.get("mindmap")
    if mm:
        st.plotly_chart(mindmap_fig(mm))
        with st.expander("Outline view"):
            for b in mm.get("branches", []):
                st.markdown(f"**{b.get('name')}** – {b.get('definition', '')}")
                for k in b.get("children", []):
                    st.markdown(f"- {k.get('name') if isinstance(k, dict) else k}: {k.get('note', '') if isinstance(k, dict) else ''}")


# ---------------------------------------------------------------- Planner
def page_planner(s):
    sid = s["sid"]
    hero("Smart Study Planner", "A timetable that gives more time to weak subjects and nearer exams – updated after every quiz.", "📅")
    with st.expander("⚙️ Planner settings", expanded=not qone("SELECT 1 x FROM plans WHERE sid=?", (sid,))):
        c1, c2 = st.columns(2)
        diffs = c1.multiselect("Difficult subjects", subj_list(s), default=[x for x in st.session_state.get("plan_difficult", []) if x in subj_list(s)])
        brk = c2.slider("Break between tasks (min)", 5, 30, st.session_state.get("plan_break", 10))
        st.caption(f"Daily hours: {s['study_hours']:g} · Preferred time: {s['pref_time']} (change in Student Profile)")
        if st.button("🔄 Generate / update plan"):
            st.session_state.plan_difficult, st.session_state.plan_break = diffs, brk
            refresh_plan(sid, 7, brk, diffs)
            st.success("Plan updated using your latest performance.")
            st.rerun()
    plans = qall("SELECT * FROM plans WHERE sid=? AND day>=? ORDER BY day,start", (sid, (today() - timedelta(days=0)).isoformat()))
    if not plans:
        st.info("No plan yet – open the settings above and generate one.")
        return
    tday = [p for p in plans if p["day"] == today().isoformat()]
    week = [p for p in plans if p["day"] < (today() + timedelta(days=7)).isoformat()]
    pct = lambda L: (sum(p["done"] for p in L) / len(L)) if L else 0
    kpis([("✅", "Today's progress", f"{pct(tday) * 100:.0f}%", f"{sum(p['done'] for p in tday)}/{len(tday)} tasks"),
          ("📆", "Week progress", f"{pct(week) * 100:.0f}%", f"{sum(p['done'] for p in week)}/{len(week)} tasks"),
          ("⌛", "Remaining tasks", sum(1 for p in week if not p["done"]), "this week"),
          ("🎯", "Daily goal", f"{int(s['study_hours'] * 60)} min", "from profile")])
    t1, t2, t3 = st.tabs(["Today", "Weekly timetable", "Exam countdown"])
    with t1:
        if not tday:
            st.info("No tasks left for today. 🎉")
        for p in tday:
            c1, c2 = st.columns([5, 1])
            v = c1.checkbox(f"**{p['start']}** · {p['task']} · {p['minutes']} min", value=bool(p["done"]), key=f"pl_{p['id']}")
            if v != bool(p["done"]):
                ex("UPDATE plans SET done=? WHERE id=?", (int(v), p["id"]))
                st.rerun()
            with c2.popover("Reschedule"):
                nd = st.date_input("New day", today() + timedelta(days=1), key=f"rd_{p['id']}")
                if st.button("Move", key=f"mv_{p['id']}"):
                    ex("UPDATE plans SET day=?,auto=0 WHERE id=?", (nd.isoformat(), p["id"]))
                    st.rerun()
    with t2:
        df = pd.DataFrame(week)
        df["Day"] = pd.to_datetime(df["day"]).dt.strftime("%a %d %b")
        df["Task"] = df["start"] + "  " + df["subject"] + " (" + df["minutes"].astype(str) + "m)"
        df["Status"] = df["done"].map({0: "⬜", 1: "✅"})
        st.dataframe(df[["Day", "Task", "Status"]], hide_index=True)
        wk = df.groupby("subject")["minutes"].sum().reset_index()
        st.plotly_chart(style_fig(px.pie(wk, names="subject", values="minutes", hole=.5, title="Time allocation this week"), 320))
    with t3:
        ex_l = exam_list(sid)
        if not ex_l:
            st.info("Add examinations in Student Profile.")
        for e in ex_l:
            st.markdown(f"**{e['subject']}** – {e['date']:%d %b %Y} – " + (f"**{e['days']} days left**" if e["days"] >= 0 else "finished"))
            if e["days"] >= 0:
                st.progress(max(0.02, 1 - min(e["days"], 60) / 60))


# ---------------------------------------------------------------- ML prediction
def page_ml_pred(s):
    sid = s["sid"]
    hero("ML Performance Prediction", "A Linear Regression model predicts your expected exam percentage; a Random Forest classifies your level.", "🔮")
    M = train_models()
    feat = student_features(sid, s)
    n = feat["quizzes"]
    if n < 1:
        st.warning("Not enough data yet: complete at least one quiz so the models have real inputs.")
        return
    p, lvl, proba = ml_predict(feat)
    tgt = float(s["target"] or 80)
    kpis([("🔮", "Predicted exam marks", f"{p:.1f}%", "Linear Regression"), ("📊", "Current average", f"{feat['avg_quiz']:.1f}%", f"{n} quizzes"),
          ("🎯", "Target", f"{tgt:g}%", f"gap {tgt - p:+.1f}"), ("🧭", "Learning level", lvl, "Random Forest")])
    imp = p - feat["avg_quiz"]
    st.markdown(f"**Expected improvement over your current average:** {imp:+.1f} points.")
    contrib = {FEATURE_NAMES[f]: float(M["reg"].coef_[i] * (feat[f] - M["means"][f])) for i, f in enumerate(FEATURES)}
    cdf = pd.DataFrame({"Factor": list(contrib), "Effect (points)": [round(v, 2) for v in contrib.values()]}).sort_values("Effect (points)")
    f = px.bar(cdf, x="Effect (points)", y="Factor", orientation="h", color="Effect (points)", color_continuous_scale=["#ef4444", "#64748b", "#22c55e"],
               title="Why this prediction? (effect vs. an average student)")
    f.update_layout(coloraxis_showscale=False)
    st.plotly_chart(style_fig(f, 340))
    top = cdf.iloc[-1]
    low = cdf.iloc[0]
    st.info(f"Your biggest advantage is **{top['Factor']}** ({top['Effect (points)']:+.1f}); the biggest drag is **{low['Factor']}** ({low['Effect (points)']:+.1f}).")
    st.caption("ℹ️ Models are trained on a **synthetic demonstration dataset** (see ML Model Lab). Your real records are only the inputs to the prediction. "
               "This is an estimate, not a guaranteed result.")
    if st.button("💾 Save this prediction"):
        ex("INSERT INTO predictions(sid,predicted,current_avg,target,level,created) VALUES(?,?,?,?,?,?)", (sid, p, feat["avg_quiz"], tgt, lvl, now()))
        st.success("Saved to your prediction history.")
    hist = qdf("SELECT created,predicted,target FROM predictions WHERE sid=? ORDER BY created", (sid,))
    if not hist.empty:
        st.plotly_chart(style_fig(px.line(hist, x="created", y=["predicted", "target"], markers=True, title="Prediction history"), 300))


def page_ml_lab(s):
    hero("ML Model Lab", "Transparent view of the real machine-learning models behind Smart Study AI.", "🧪")
    M = train_models()
    st.markdown("""**Algorithms used**
- **Linear Regression** – predicts the expected exam percentage from six study features.
- **Random Forest Classifier** – classifies learning level (Beginner / Intermediate / Advanced) and drives adaptive quiz difficulty.
- **Weak-topic detection** – rule-based thresholds on each student's real topic accuracy (Strong ≥80, Good ≥65, Needs improvement ≥50, Weak <50).

**Training data:** a *synthetic demonstration dataset* of 700 students generated with NumPy (fixed seed 42) using a documented formula plus noise. 
It is **not** real student data. Real student records are used only as prediction inputs. **Preprocessing:** value clipping to 0-100, 80/20 train-test split.""")
    st.markdown("**Input features:** " + ", ".join(FEATURE_NAMES.values()))
    with st.expander("Sample of the training dataset"):
        st.dataframe(M["df"].head(15).round(1))
    c1, c2 = st.columns(2)
    kpis([("📉", "MAE", f"{M['mae']:.2f}", "mean absolute error"), ("📐", "RMSE", f"{M['rmse']:.2f}", ""), ("📈", "R²", f"{M['r2']:.3f}", "variance explained"),
          ("🎯", "Classifier accuracy", f"{M['acc'] * 100:.1f}%", f"{M['ntest']} test rows")])
    c1, c2 = st.columns(2)
    with c1:
        f = px.scatter(x=M["yte"], y=M["pred"], labels={"x": "Actual exam %", "y": "Predicted exam %"}, title="Actual vs predicted marks")
        f.add_shape(type="line", x0=0, y0=0, x1=100, y1=100, line=dict(color="#f59e0b", dash="dash"))
        st.plotly_chart(style_fig(f, 380))
    with c2:
        f = px.imshow(M["cm"], text_auto=True, x=LEVELS, y=LEVELS, color_continuous_scale="Purples", labels=dict(x="Predicted", y="Actual"), title="Confusion matrix")
        st.plotly_chart(style_fig(f, 380))
    imp = pd.DataFrame({"Feature": [FEATURE_NAMES[k] for k in M["imp"]], "Importance": list(M["imp"].values())}).sort_values("Importance")
    st.plotly_chart(style_fig(px.bar(imp, x="Importance", y="Feature", orientation="h", title="Random Forest feature importance"), 320))
    coef = pd.DataFrame({"Feature": [FEATURE_NAMES[f] for f in FEATURES], "Coefficient": M["reg"].coef_.round(3)})
    st.markdown("**Linear Regression coefficients**")
    st.dataframe(coef, hide_index=True)
    st.markdown("#### 🎛 Interactive prediction tool (for the teacher)")
    c = st.columns(3)
    feat = {"avg_quiz": c[0].slider("Average quiz %", 0, 100, 65), "prev_exam": c[1].slider("Previous exam %", 0, 100, 65),
            "study_hours": c[2].slider("Daily study hours", 0.0, 8.0, 3.0, 0.5), "quizzes": c[0].slider("Quizzes completed", 0, 60, 15),
            "consistency": c[1].slider("Consistency (0-1)", 0.0, 1.0, 0.5, 0.05), "topics": c[2].slider("Topics mastered", 0, 50, 15)}
    p, lvl, proba = ml_predict(feat)
    kpis([("🔮", "Predicted exam marks", f"{p:.1f}%", ""), ("🧭", "Predicted level", lvl, "")])
    st.bar_chart(pd.Series(proba, name="probability"))
    st.markdown("**Limitations:** synthetic training data, a simple linear relationship, and only six features. Real deployments need real exam outcomes "
                "for retraining. Predictions are estimates and not guarantees.")


# ---------------------------------------------------------------- Weak topics
def page_weak(s):
    sid = s["sid"]
    hero("My Weak Topics", "Topics where you lose marks – with targeted explanations, practice and re-tests.", "🎯")
    tt = topic_table(sid)
    if tt.empty:
        st.info("Complete a quiz to see your topic strengths and weaknesses.")
        return
    f = px.bar(tt, x="pct", y="topic", color="label", orientation="h", title="Topic accuracy (%)",
               color_discrete_map={"Strong": "#22c55e", "Good": "#3b82f6", "Needs improvement": "#f59e0b", "Weak": "#ef4444"})
    st.plotly_chart(style_fig(f, max(300, 28 * len(tt) + 80)))
    weak = tt[tt["pct"] < 65]
    if weak.empty:
        st.success("No weak topics right now – great work! Try harder quizzes.")
        return
    for r in weak.itertuples():
        with st.expander(f"{'🔴' if r.pct < 50 else '🟠'} {r.topic} · {r.subject} · {r.pct:.0f}%"):
            trend = topic_trend(sid, r.subject, r.topic)
            if len(trend) >= 2:
                d = trend[-1][1] - trend[0][1]
                st.markdown(f"**Improvement since first attempt:** {trend[0][1]:.0f}% → {trend[-1][1]:.0f}% ({d:+.0f} points)")
            miss = qall("SELECT question FROM topic_perf WHERE sid=? AND subject=? AND topic=? AND got<total ORDER BY id DESC LIMIT 5", (sid, r.subject, r.topic))
            if miss:
                st.markdown("**Previous mistakes:**\n" + "\n".join(f"- {m['question']}" for m in miss))
            c1, c2, c3 = st.columns(3)
            if c1.button("💡 Simple explanation", key=f"we_{r.Index}"):
                with st.spinner("Explaining…"):
                    txt, err = ai_text("You are a patient tutor. Explain very simply with a real-life example, plus 3 key definitions.",
                                       f"Explain '{r.topic}' in {r.subject} for a {ml_level(sid, s)} student.", max_tokens=700)
                st.error(err) if err else st.markdown(txt)
            if c2.button("🃏 Make flashcards", key=f"wf_{r.Index}"):
                obj, err = ai_json("You create flashcards.", f'Create 6 flashcards on "{r.topic}" ({r.subject}). Return {{"cards":[{{"front":"","back":"","topic":""}}]}}', max_tokens=1200)
                if err:
                    st.error(err)
                else:
                    for c in obj.get("cards", []):
                        if c.get("front") and c.get("back"):
                            ex("INSERT INTO flashcards(sid,subject,topic,front,back,status,hard,created) VALUES(?,?,?,?,?,'revise',1,?)",
                               (sid, r.subject, r.topic, str(c["front"]), str(c["back"]), now()))
                    st.success("Flashcards added to your deck.")
            if c3.button("🔁 Retake test", key=f"wt_{r.Index}"):
                with st.spinner("Preparing a focused re-test…"):
                    qid, err = create_quiz(sid, r.subject, r.topic, "", "mixed", 6, "Easy" if r.pct < 50 else "Medium", 12, kind="weak-retest",
                                           extra="Start with simpler questions and include helpful explanations.")
                if err:
                    st.error(err)
                else:
                    start_quiz(sid, qid, "weak-retest", 0)


# ---------------------------------------------------------------- Analytics
def page_analytics(s):
    sid = s["sid"]
    hero("Performance Analytics", "Interactive charts built from your real activity.", "📊")
    a = attempts_df(sid)
    if a.empty:
        st.info("No data yet. Take a quiz to unlock analytics.")
        return
    c1, c2, c3 = st.columns(3)
    subs = c1.multiselect("Subject", sorted(a["subject"].unique()), default=sorted(a["subject"].unique()))
    kinds = c2.multiselect("Quiz type", sorted(a["kind"].unique()), default=sorted(a["kind"].unique()), format_func=lambda k: KIND_NAMES.get(k, k))
    dr = c3.date_input("Date range", (a["created"].min().date(), a["created"].max().date()))
    if isinstance(dr, tuple) and len(dr) == 2:
        a = a[(a["created"].dt.date >= dr[0]) & (a["created"].dt.date <= dr[1])]
    a = a[a["subject"].isin(subs) & a["kind"].isin(kinds)]
    if a.empty:
        st.warning("No data for these filters.")
        return
    tot_c, tot_w = int(a["correct"].sum()), int(a["wrong"].sum())
    kpis([("🎯", "Accuracy", f"{tot_c / max(1, tot_c + tot_w + a['unanswered'].sum()) * 100:.1f}%", "correct answers"), ("📝", "Quizzes", len(a), ""),
          ("📈", "Average", f"{a['pct'].mean():.1f}%", ""), ("🏆", "Best", f"{a['pct'].max():.0f}%", "")])
    c1, c2 = st.columns(2)
    sj = a.groupby("subject")["pct"].mean().reset_index()
    c1.plotly_chart(style_fig(px.bar(sj, x="subject", y="pct", title="Subject-wise marks (%)", range_y=[0, 100]), 330))
    c2.plotly_chart(style_fig(px.line(a, x="created", y="pct", color="subject", markers=True, title="Quiz score history"), 330))
    c1, c2 = st.columns(2)
    w = a.set_index("created")["pct"].resample("W").mean().dropna().reset_index()
    c1.plotly_chart(style_fig(px.line(w, x="created", y="pct", markers=True, title="Weekly performance"), 330))
    m = a.set_index("created")["pct"].resample("ME").mean().dropna().reset_index()
    c2.plotly_chart(style_fig(px.bar(m, x="created", y="pct", title="Monthly performance"), 330))
    c1, c2 = st.columns(2)
    cw = pd.DataFrame({"Result": ["Correct", "Incorrect", "Unanswered"], "Count": [tot_c, tot_w, int(a["unanswered"].sum())]})
    c1.plotly_chart(style_fig(px.pie(cw, names="Result", values="Count", hole=.5, title="Correct vs incorrect",
                                     color="Result", color_discrete_map={"Correct": "#22c55e", "Incorrect": "#ef4444", "Unanswered": "#94a3b8"}), 330))
    ses = qdf("SELECT substr(created,1,10) day,SUM(minutes)/60.0 hours FROM sessions WHERE sid=? GROUP BY day", (sid,))
    if not ses.empty:
        c2.plotly_chart(style_fig(px.bar(ses, x="day", y="hours", title="Study hours per day"), 330))
    tt = topic_table(sid)
    if not tt.empty:
        st.plotly_chart(style_fig(px.bar(tt, x="topic", y="pct", color="label", title="Strong vs weak topics",
                                         color_discrete_map={"Strong": "#22c55e", "Good": "#3b82f6", "Needs improvement": "#f59e0b", "Weak": "#ef4444"}), 340))
    a2 = a.copy()
    a2["trend"] = a2["pct"].rolling(3, min_periods=1).mean()
    st.plotly_chart(style_fig(px.line(a2, x="created", y="trend", title="Improvement over time (3-attempt moving average)", markers=True), 320))
    pred = None
    if len(attempts_df(sid)) >= 1:
        pred = ml_predict(student_features(sid, s))[0]
        st.plotly_chart(style_fig(px.bar(pd.DataFrame({"": ["Current avg", "Predicted exam", "Target"], "%": [a["pct"].mean(), pred, s["target"]]}),
                                         x="", y="%", color="", title="Predicted vs target marks", range_y=[0, 100]), 320))
    st.download_button("⬇️ Download performance report (PDF)", report_pdf(s, get_stats(sid), pred, tt), "progress_report.pdf", "application/pdf")


# ---------------------------------------------------------------- Readiness
def page_readiness(s):
    sid = s["sid"]
    hero("Exam Readiness", "A preparation estimate for every subject – with clear ways to improve it.", "🏁")
    st.caption("This is a preparation estimate, **not** a guaranteed examination result.")
    for sub in subj_list(s):
        score, comps, n = readiness(sid, sub)
        label, cls = band(score)
        with st.container():
            c1, c2 = st.columns([1, 2])
            g = go.Figure(go.Indicator(mode="gauge+number", value=score, number={"suffix": "%"}, title={"text": sub},
                                       gauge={"axis": {"range": [0, 100]}, "bar": {"color": "#7c5cff"},
                                              "steps": [{"range": [0, 40], "color": "rgba(239,68,68,.35)"}, {"range": [40, 60], "color": "rgba(245,158,11,.35)"},
                                                        {"range": [60, 80], "color": "rgba(59,130,246,.35)"}, {"range": [80, 100], "color": "rgba(34,197,94,.35)"}]}))
            c1.plotly_chart(style_fig(g, 260), key=f"g_{sub}")
            c1.markdown(f'<span class="pill {cls}">{label}</span>', unsafe_allow_html=True)
            cdf = pd.DataFrame({"Component": list(comps), "Score": [round(v[0], 1) for v in comps.values()], "Weight": [f"{int(v[1] * 100)}%" for v in comps.values()]})
            c2.dataframe(cdf, hide_index=True)
            weakest = min(comps.items(), key=lambda kv: kv[1][0])[0]
            tips = {"Quiz performance": "Attempt more quizzes and review every mistake.", "Topics completed": "Tick off topics in Smart Revision Mode.",
                    "Revision progress": "Practise and mark flashcards as learned.", "Weak topics remaining": "Open My Weak Topics and retake the tests.",
                    "Practice tests": "Take a full exam paper from Exam Paper Generator.", "Study consistency": "Study a little every day to build your streak."}
            c2.info(f"💡 Biggest opportunity: **{weakest}** – {tips[weakest]}")
            if n == 0:
                c2.caption("No quiz data for this subject yet, so the score is low by design.")


# ---------------------------------------------------------------- Focus
def page_focus(s):
    sid = s["sid"]
    hero("Focus Mode", "Pomodoro sessions that feed your dashboard, streak and analytics.", "⏱")
    ss = st.session_state
    ss.setdefault("tm_running", False)
    ss.setdefault("tm_rem", None)
    modes = {"Focus 25 min": 25, "Short break 5 min": 5, "Long break 15 min": 15, "Custom": 0}
    c1, c2, c3 = st.columns(3)
    mode = c1.selectbox("Mode", list(modes), disabled=ss.tm_running)
    mins = modes[mode] or c2.number_input("Custom minutes", 1, 180, 45, disabled=ss.tm_running)
    subject = c3.selectbox("Subject", subj_list(s), disabled=ss.tm_running)
    total = int(mins) * 60
    sig = (mode, int(mins))
    if ss.get("tm_sig") != sig and not ss.tm_running:
        ss.tm_sig, ss.tm_rem = sig, None
    b = st.columns(3)
    if b[0].button("▶ Start", disabled=ss.tm_running):
        ss.tm_end = time.time() + (ss.tm_rem or total)
        ss.tm_running, ss.tm_total, ss.tm_subject, ss.tm_focus = True, total, subject, mode != "Short break 5 min" and mode != "Long break 15 min"
        st.rerun()
    if b[1].button("⏸ Pause", disabled=not ss.tm_running):
        ss.tm_rem, ss.tm_running = max(1, int(ss.tm_end - time.time())), False
        st.rerun()
    if b[2].button("⏹ Reset"):
        ss.tm_running, ss.tm_rem = False, None
        st.rerun()

    @st.fragment(run_every=1 if ss.tm_running else None)
    def clock():
        if ss.tm_running:
            rem = ss.tm_end - time.time()
            if rem <= 0:
                if ss.get("tm_focus"):
                    ex("INSERT INTO sessions(sid,subject,minutes,created) VALUES(?,?,?,?)", (sid, ss.tm_subject, ss.tm_total / 60, now()))
                    check_achievements(sid)
                    st.toast("Focus session complete! 🎉", icon="✅")
                ss.tm_running, ss.tm_rem = False, None
                st.rerun()
                return
        else:
            rem = ss.tm_rem or total
        rem = int(rem)
        st.markdown(f'<div class="timer">{rem // 60:02d}:{rem % 60:02d}</div>', unsafe_allow_html=True)
        st.progress(min(1.0, max(0.0, 1 - rem / max(1, ss.get("tm_total", total) if ss.tm_running else total))))

    clock()
    rows = qall("SELECT COUNT(*) n,COALESCE(SUM(minutes),0) m FROM sessions WHERE sid=? AND substr(created,1,10)=?", (sid, today().isoformat()))[0]
    goal = int(s["study_hours"] * 60)
    kpis([("✅", "Sessions today", rows["n"], ""), ("⏳", "Focus today", f"{rows['m']:.0f} min", f"goal {goal} min"),
          ("📚", "Total study time", f"{get_stats(sid)['minutes'] / 60:.1f} h", "")])
    st.progress(min(1.0, rows["m"] / goal) if goal else 0, text="Daily focus goal")
    with st.expander("Log a session manually"):
        m = st.number_input("Minutes studied", 5, 300, 30, key="man_min")
        if st.button("Save session"):
            ex("INSERT INTO sessions(sid,subject,minutes,created) VALUES(?,?,?,?)", (sid, subject, m, now()))
            st.success("Saved.")
            st.rerun()


# ---------------------------------------------------------------- Achievements
def page_achievements(s):
    sid = s["sid"]
    hero("Achievements", "Earn XP and badges from real study activity.", "🏆")
    S = get_stats(sid)
    check_achievements(sid)
    X = xp_info(sid, S)
    kpis([("⭐", "Level", X["level"], ""), ("✨", "Experience points", X["xp"], f"next level at {X['next']}")])
    st.progress(X["progress"], text="Progress to next level")
    st.markdown("".join(f'<div class="badge {"on" if ok else "off"}"><div class="ic">{ic}</div><div class="nm">{nm}</div>'
                        f'<div style="font-size:.65rem;color:var(--muted)">{ds}</div></div>' for _, nm, ic, ds, ok in badge_defs(sid, S)), unsafe_allow_html=True)
    today_n = lambda t: qone(f"SELECT COUNT(*) c FROM {t} WHERE sid=? AND substr(created,1,10)=?", (sid, today().isoformat()))["c"]
    wk0 = (today() - timedelta(days=6)).isoformat()
    wk_att = qone("SELECT COUNT(*) c,MAX(pct) m FROM attempts WHERE sid=? AND substr(created,1,10)>=?", (sid, wk0))
    wk_min = qone("SELECT COALESCE(SUM(minutes),0) m FROM sessions WHERE sid=? AND substr(created,1,10)>=?", (sid, wk0))["m"]
    st.markdown("#### 📌 Daily challenges")
    for txt, ok in [("Complete 1 quiz today", today_n("attempts") >= 1), ("Finish a 25-min focus session", qone("SELECT COUNT(*) c FROM sessions WHERE sid=? AND substr(created,1,10)=?", (sid, today().isoformat()))["c"] >= 1)]:
        st.markdown(("✅ " if ok else "⬜ ") + txt)
    st.markdown("#### 🗓 Weekly challenges")
    for txt, ok in [("Attempt 5 quizzes this week", wk_att["c"] >= 5), ("Study 5 hours this week", wk_min >= 300), ("Score 80%+ in a quiz", (wk_att["m"] or 0) >= 80)]:
        st.markdown(("✅ " if ok else "⬜ ") + txt)


# ---------------------------------------------------------------- History
def page_history(s):
    sid = s["sid"]
    hero("Study History", "Search, filter and review everything you have done.", "🕘")
    rows = []
    for r in qall("SELECT filename,subject,created FROM notes WHERE sid=?", (sid,)):
        rows.append((r["created"], "Notes uploaded", f"{r['filename']} ({r['subject']})"))
    for r in qall("SELECT subject,topic,difficulty,created FROM quizzes WHERE sid=?", (sid,)):
        rows.append((r["created"], "Quiz generated", f"{r['subject']} · {r['topic'] or 'general'} · {r['difficulty']}"))
    for r in qall("SELECT subject,pct,kind,created FROM attempts WHERE sid=?", (sid,)):
        rows.append((r["created"], "Quiz attempted", f"{r['subject']} · {r['pct']}% · {KIND_NAMES.get(r['kind'], r['kind'])}"))
    for r in qall("SELECT title,created FROM papers WHERE sid=?", (sid,)):
        rows.append((r["created"], "Exam paper", r["title"]))
    for r in qall("SELECT subject,minutes,created FROM sessions WHERE sid=?", (sid,)):
        rows.append((r["created"], "Study session", f"{r['subject']} · {r['minutes']:.0f} min"))
    for r in qall("SELECT task,day FROM plans WHERE sid=? AND done=1", (sid,)):
        rows.append((r["day"], "Plan task completed", r["task"]))
    for r in qall("SELECT key,created FROM achievements WHERE sid=?", (sid,)):
        rows.append((r["created"], "Achievement", r["key"].replace("_", " ").title()))
    for r in qall("SELECT predicted,level,created FROM predictions WHERE sid=?", (sid,)):
        rows.append((r["created"], "ML prediction", f"{r['predicted']:.1f}% · {r['level']}"))
    for r in qall("SELECT conv,MIN(created) c,COUNT(*) n,MIN(subject) sub FROM chats WHERE sid=? GROUP BY conv", (sid,)):
        rows.append((r["c"], "AI conversation", f"{r['sub']} · {r['n']} messages (id {r['conv']})"))
    if not rows:
        st.info("Nothing here yet.")
        return
    df = pd.DataFrame(rows, columns=["When", "Type", "Details"]).sort_values("When", ascending=False)
    c1, c2 = st.columns(2)
    types = c1.multiselect("Type", sorted(df["Type"].unique()), default=sorted(df["Type"].unique()))
    q = c2.text_input("Search")
    df = df[df["Type"].isin(types)]
    if q:
        df = df[df["Details"].str.contains(q, case=False, na=False)]
    st.dataframe(df, hide_index=True)
    convs = qall("SELECT DISTINCT conv FROM chats WHERE sid=?", (sid,))
    if convs:
        with st.expander("💬 Review an AI conversation"):
            c = st.selectbox("Conversation", [x["conv"] for x in convs])
            for m in qall("SELECT role,content FROM chats WHERE sid=? AND conv=? ORDER BY id", (sid, c)):
                st.markdown(f"**{m['role'].title()}:** {m['content']}")


# ---------------------------------------------------------------- Settings
def page_settings(s):
    sid = s["sid"]
    hero("Settings", "Theme, AI model, privacy and data management.", "⚙️")
    th = st.radio("Theme", ["dark", "light"], index=0 if st.session_state.get("theme", "dark") == "dark" else 1, horizontal=True)
    if th != st.session_state.get("theme"):
        st.session_state.theme = th
        st.rerun()
    st.session_state.model = st.selectbox("Groq model", MODEL_CHOICES, index=MODEL_CHOICES.index(st.session_state.get("model", DEFAULT_MODEL)))
    st.markdown("**AI status:** " + ("🟢 API key found" if get_key() else "🔴 No GROQ_API_KEY configured (AI features disabled)"))
    st.markdown("#### 🔒 Privacy")
    st.caption("Your records are stored under your Student ID and every query is filtered by it. Only subject text, your notes excerpts and anonymous "
               "performance numbers are sent to the AI – never your name, ID or password.")
    exp = {"profile": {k: v for k, v in s.items() if k not in ("pw_hash", "salt", "photo")},
           "attempts": qall("SELECT * FROM attempts WHERE sid=?", (sid,)), "sessions": qall("SELECT * FROM sessions WHERE sid=?", (sid,))}
    st.download_button("⬇️ Download my data (JSON)", json.dumps(exp, indent=2, default=str), "my_data.json", "application/json")
    with st.expander("💾 Persistent storage guide"):
        st.markdown("""Streamlit Community Cloud storage is **temporary** – the SQLite file can reset when the app restarts.
For a permanent deployment, move the `students`, `attempts`… tables to a hosted database (Supabase / Neon PostgreSQL or Turso) and keep the same table layout,
or regularly download backups below. Demo for the viva works perfectly with SQLite.""")
    admin = ""
    try:
        admin = st.secrets.get("ADMIN_PASSWORD", "")
    except Exception:
        pass
    if admin:
        with st.expander("🛡 Admin: full database backup"):
            pw = st.text_input("Admin password", type="password")
            if pw and secrets.compare_digest(pw, admin) and os.path.exists(DB_PATH):
                st.download_button("Download full database", open(DB_PATH, "rb").read(), "smart_study_ai_backup.db")
    st.markdown("#### 🗑 Danger zone")
    conf = st.text_input("Type DELETE to erase all your data")
    if st.button("Delete my account") and conf == "DELETE":
        for t in ("exams", "notes", "topics", "quizzes", "attempts", "topic_perf", "sessions", "plans", "achievements", "predictions", "chats", "flashcards", "papers", "students"):
            ex(f"DELETE FROM {t} WHERE sid=?", (sid,))
        st.session_state.clear()
        st.rerun()


# =====================================================================
# 10. MAIN
# =====================================================================
PAGES = {
    "🏠 Dashboard": page_dashboard, "👤 Student Profile": page_profile, "🤖 AI Study Assistant": page_assistant,
    "📄 PDF Notes Reader": page_pdf, "🧠 Smart Revision Mode": page_revision, "🧩 Quiz Generator": page_quiz_gen,
    "✅ Quiz Checker": page_quiz_check, "📑 Exam Paper Generator": page_exam, "🃏 Smart Flashcards": page_flashcards,
    "🗺 AI Mind Maps": page_mindmap, "📅 Study Planner": page_planner, "🔮 ML Performance Prediction": page_ml_pred,
    "🧪 ML Model Lab": page_ml_lab, "🎯 My Weak Topics": page_weak, "📊 Performance Analytics": page_analytics,
    "🏁 Exam Readiness": page_readiness, "⏱ Focus Mode": page_focus, "🏆 Achievements": page_achievements,
    "🕘 Study History": page_history, "⚙️ Settings": page_settings,
}


def main():
    init_db()
    st.session_state.setdefault("theme", "dark")
    inject_css()
    if "sid" not in st.session_state:
        auth_page()
        return
    s = get_student(st.session_state.sid)
    if not s:
        st.session_state.clear()
        st.rerun()
    if "_goto" in st.session_state:
        st.session_state["nav"] = st.session_state.pop("_goto")
    st.session_state.setdefault("nav", "🏠 Dashboard")
    with st.sidebar:
        st.markdown(f'<div class="brand">{LOGO}<div><b>Smart Study AI</b><small>Intelligent learning platform</small></div></div>', unsafe_allow_html=True)
        c1, c2 = st.columns([1, 3])
        if s["photo"]:
            c1.image(s["photo"], width=44)
        else:
            c1.markdown("<div style='font-size:2rem'>🎓</div>", unsafe_allow_html=True)
        c2.markdown(f"**{esc(s['name'])}**  \n<small>{esc(s['program'] or 'Student')}</small>", unsafe_allow_html=True)
        page = st.radio("Navigation", list(PAGES), key="nav", label_visibility="collapsed")
        st.divider()
        if st.button("🚪 Log out"):
            st.session_state.clear()
            st.rerun()
    try:
        PAGES[page](s)
    except Exception as e:  # one broken feature must never crash the whole app
        st.error("Something went wrong on this page, but the rest of the app is fine. Please try again or pick another page.")
        with st.expander("Technical details (for debugging)"):
            st.code(repr(e))


main()
