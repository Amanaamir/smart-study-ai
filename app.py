import os
import re
import json
import time
import hmac
import hashlib
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

try:
    from groq import Groq
except ImportError:
    Groq = None


# -------------------------------------------------------------------
# Smart Study AI — Your Intelligent Student Companion
# -------------------------------------------------------------------
APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "smart_study.db"
ASSET_DIR = APP_DIR / "assets"
ASSET_DIR.mkdir(exist_ok=True)
BOT_IMAGE = ASSET_DIR / "study_bot.png"
DEFAULT_MODEL = "openai/gpt-oss-120b"

st.set_page_config(
    page_title="Smart Study AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# A compact, consistent theme. Streamlit's own theme can also be set in
# .streamlit/config.toml if desired.
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp { background: linear-gradient(135deg, #0b1020 0%, #11152b 55%, #17132d 100%); color: #f4f6ff; }
    [data-testid="stSidebar"] { background: #10162a; border-right: 1px solid #273252; }
    h1, h2, h3 { font-family: 'Space Grotesk', sans-serif; color: #f4f6ff; }
    .hero { padding: 1.4rem 1.6rem; border: 1px solid #2d3b60; border-radius: 20px;
            background: linear-gradient(120deg, rgba(33,48,88,.95), rgba(38,28,75,.92)); }
    .muted { color: #aab5d1; }
    .mini-card { background: #171f38; border: 1px solid #2a385b; border-radius: 16px;
                 padding: 1rem 1.1rem; min-height: 110px; }
    .mini-card .number { font-size: 1.8rem; font-weight: 700; color: #72e3ee; }
    .mini-card .caption { color: #aab5d1; font-size: .9rem; }
    div.stButton > button { border-radius: 11px; border: 1px solid #43547d; }
    div.stButton > button[kind="primary"] { background: #35bfd0; color: #071321; border: 0; font-weight: 700; }
    div[data-testid="stMetric"] { background: #171f38; border: 1px solid #2a385b; padding: 14px; border-radius: 14px; }
    .stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] { border-radius: 10px; }
    .stTabs [data-baseweb="tab"] { color: #cbd5ef; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ------------------------------- Database -------------------------------
def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY, display_name TEXT NOT NULL,
            salt TEXT NOT NULL, password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL,
            task TEXT NOT NULL, due_date TEXT, priority TEXT DEFAULT 'Medium',
            done INTEGER DEFAULT 0, created_at TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL,
            activity_type TEXT NOT NULL, details TEXT, minutes INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS user_settings (
            username TEXT PRIMARY KEY, appearance TEXT DEFAULT 'Dark'
        )""")


def hash_password(password, salt=None):
    salt_bytes = bytes.fromhex(salt) if salt else os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, 200_000)
    return salt_bytes.hex(), digest.hex()


def verify_password(password, salt, expected_hash):
    _, candidate = hash_password(password, salt)
    return hmac.compare_digest(candidate, expected_hash)


def create_account(username, display_name, password):
    salt, password_hash = hash_password(password)
    try:
        with db() as conn:
            conn.execute(
                "INSERT INTO users(username, display_name, salt, password_hash, created_at) VALUES(?,?,?,?,?)",
                (username.lower().strip(), display_name.strip(), salt, password_hash, datetime.now().isoformat()),
            )
            conn.execute("INSERT OR IGNORE INTO user_settings(username) VALUES(?)", (username.lower().strip(),))
        return True, "Account created. You can now log in."
    except sqlite3.IntegrityError:
        return False, "That username is already taken."


def login_user(username, password):
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE username=?", (username.lower().strip(),)).fetchone()
    if row and verify_password(password, row["salt"], row["password_hash"]):
        return row["display_name"]
    return None


def current_user():
    return st.session_state.get("username")


def log_activity(kind, details="", minutes=0):
    user = current_user()
    if not user:
        return
    with db() as conn:
        conn.execute(
            "INSERT INTO activity(username, activity_type, details, minutes, created_at) VALUES(?,?,?,?,?)",
            (user, kind, details[:500], int(minutes), datetime.now().isoformat()),
        )


def get_activity():
    with db() as conn:
        return pd.read_sql_query(
            "SELECT activity_type, details, minutes, created_at FROM activity WHERE username=? ORDER BY created_at DESC",
            conn, params=(current_user(),)
        )


def get_tasks():
    with db() as conn:
        return pd.read_sql_query(
            "SELECT id, task, due_date, priority, done FROM tasks WHERE username=? ORDER BY done, due_date",
            conn, params=(current_user(),)
        )


def add_task(task, due_date, priority):
    with db() as conn:
        conn.execute(
            "INSERT INTO tasks(username, task, due_date, priority, created_at) VALUES(?,?,?,?,?)",
            (current_user(), task.strip(), str(due_date), priority, datetime.now().isoformat()),
        )


def set_task_done(task_id, done):
    with db() as conn:
        conn.execute("UPDATE tasks SET done=? WHERE id=? AND username=?", (int(done), task_id, current_user()))


def get_appearance():
    with db() as conn:
        row = conn.execute("SELECT appearance FROM user_settings WHERE username=?", (current_user(),)).fetchone()
    return row["appearance"] if row else "Dark"


def save_appearance(value):
    with db() as conn:
        conn.execute(
            "INSERT INTO user_settings(username, appearance) VALUES(?,?) "
            "ON CONFLICT(username) DO UPDATE SET appearance=excluded.appearance",
            (current_user(), value),
        )


init_db()


# ------------------------------- AI helpers -------------------------------
def get_api_key():
    try:
        return st.secrets.get("GROQ_API_KEY") or st.secrets.get("SMART_STUDY_GROQ_KEY") or os.getenv("GROQ_API_KEY")
    except Exception:
        return os.getenv("GROQ_API_KEY")


def ai_response(system_prompt, user_prompt, temperature=0.4):
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError(
            "Groq API key is not configured. Add GROQ_API_KEY to Streamlit Cloud → App settings → Secrets."
        )
    if Groq is None:
        raise RuntimeError("The Groq package is missing. Add groq to requirements.txt and redeploy.")
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=DEFAULT_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
    )
    return response.choices[0].message.content.strip()


def safe_ai(system_prompt, user_prompt, temperature=0.4):
    try:
        return ai_response(system_prompt, user_prompt, temperature)
    except Exception as exc:
        st.error(f"AI request could not be completed: {exc}")
        return None


def extract_pdf_text(uploaded_file):
    if fitz is None:
        raise RuntimeError("PDF support is unavailable. Install PyMuPDF.")
    doc = fitz.open(stream=uploaded_file.read(), filetype="pdf")
    text = "\n".join(page.get_text() for page in doc)
    doc.close()
    if not text.strip():
        raise ValueError("No selectable text was found in this PDF. It may be a scanned document.")
    return text[:30000]


# ------------------------------- Session / login -------------------------------
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []
if "notes_text" not in st.session_state:
    st.session_state.notes_text = ""
if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
if "flashcards" not in st.session_state:
    st.session_state.flashcards = None


def login_screen():
    left, center, right = st.columns([1, 1.25, 1])
    with center:
        st.markdown("<div style='height:7vh'></div>", unsafe_allow_html=True)
        st.markdown("<div class='hero'>", unsafe_allow_html=True)
        st.markdown("<h1 style='text-align:center'>🎓 Smart Study AI</h1>", unsafe_allow_html=True)
        st.markdown("<p class='muted' style='text-align:center'>Your intelligent student companion</p>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        login_tab, signup_tab = st.tabs(["Login", "Create account"])
        with login_tab:
            with st.form("login_form"):
                username = st.text_input("Username", key="login_username")
                password = st.text_input("Password", type="password", key="login_password")
                submitted = st.form_submit_button("Login", type="primary", use_container_width=True)
            if submitted:
                if not username.strip() or not password:
                    st.warning("Please enter both username and password.")
                else:
                    display_name = login_user(username, password)
                    if display_name:
                        st.session_state.authenticated = True
                        st.session_state.username = username.lower().strip()
                        st.session_state.display_name = display_name
                        st.rerun()
                    else:
                        st.error("Incorrect username or password.")
        with signup_tab:
            with st.form("signup_form"):
                display_name = st.text_input("Your name")
                new_username = st.text_input("Choose a username")
                new_password = st.text_input("Create password", type="password")
                confirm_password = st.text_input("Confirm password", type="password")
                submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)
            if submitted:
                if not display_name.strip() or not new_username.strip() or not new_password:
                    st.warning("Please complete all fields.")
                elif len(new_username.strip()) < 3:
                    st.warning("Username must contain at least 3 characters.")
                elif len(new_password) < 8:
                    st.warning("Use a password with at least 8 characters.")
                elif new_password != confirm_password:
                    st.error("The passwords do not match.")
                elif not re.fullmatch(r"[A-Za-z0-9_.-]+", new_username.strip()):
                    st.warning("Username can use letters, numbers, dots, dashes and underscores.")
                else:
                    ok, message = create_account(new_username, display_name, new_password)
                    (st.success if ok else st.error)(message)
        st.caption("Your password is stored as a secure hash, not plain text.")


if not st.session_state.authenticated:
    login_screen()
    st.stop()


# ------------------------------- Sidebar navigation -------------------------------
NAV_ITEMS = [
    "Dashboard",
    "AI Study Assistant",
    "Notes & PDF Tools",
    "Quizzes & Flashcards",
    "Study Planner",
    "Focus Mode",
    "Video Recommendations",
    "My Progress",
    "Settings",
]

with st.sidebar:
    st.markdown("## 🎓 Smart Study AI")
    st.caption(f"Welcome, {st.session_state.display_name}")
    page = st.radio("MENU", NAV_ITEMS, label_visibility="collapsed")
    st.divider()
    st.caption("Study smarter, one step at a time.")


# ------------------------------- Page: Dashboard -------------------------------
def dashboard():
    top1, top2 = st.columns([4, 1])
    with top1:
        st.markdown(
            f"""<div class="hero">
            <h1>Welcome back, {st.session_state.display_name.split()[0]} 👋</h1>
            <p class="muted">Your learning space is ready. What would you like to work on today?</p>
            </div>""",
            unsafe_allow_html=True,
        )
    with top2:
        if BOT_IMAGE.exists():
            st.image(str(BOT_IMAGE), use_container_width=True)
        else:
            st.markdown("<div style='font-size:5rem;text-align:center;padding:10px'>🤖</div>", unsafe_allow_html=True)
        if st.button("Chat with Study Bot", use_container_width=True, type="primary"):
            st.session_state.chat_open = True
            st.session_state.chat_messages = st.session_state.chat_messages or [
                {"role": "assistant", "content": "Hi! I'm your Study Bot. What are you learning today?"}
            ]
            st.session_state["page_override"] = "AI Study Assistant"
            st.rerun()

    activity = get_activity()
    tasks = get_tasks()
    total_minutes = int(activity["minutes"].sum()) if not activity.empty else 0
    completed = int(tasks["done"].sum()) if not tasks.empty else 0
    pending = int((tasks["done"] == 0).sum()) if not tasks.empty else 0
    st.markdown("### Your study snapshot")
    c1, c2, c3 = st.columns(3)
    c1.metric("Study minutes", total_minutes)
    c2.metric("Tasks completed", completed)
    c3.metric("Tasks remaining", pending)

    st.markdown("### Quick access")
    q1, q2, q3 = st.columns(3)
    with q1:
        st.markdown("<div class='mini-card'><h3>✨ AI Assistant</h3><p class='muted'>Ask questions and understand difficult topics.</p></div>", unsafe_allow_html=True)
        if st.button("Open AI Assistant", key="quick_ai", use_container_width=True):
            st.session_state["page_override"] = "AI Study Assistant"
            st.rerun()
    with q2:
        st.markdown("<div class='mini-card'><h3>📝 Notes & PDFs</h3><p class='muted'>Summarise notes and extract PDF text.</p></div>", unsafe_allow_html=True)
        if st.button("Open Notes & PDF Tools", key="quick_notes", use_container_width=True):
            st.session_state["page_override"] = "Notes & PDF Tools"
            st.rerun()
    with q3:
        st.markdown("<div class='mini-card'><h3>📅 Study Planner</h3><p class='muted'>Organise your upcoming study tasks.</p></div>", unsafe_allow_html=True)
        if st.button("Open Study Planner", key="quick_plan", use_container_width=True):
            st.session_state["page_override"] = "Study Planner"
            st.rerun()
    st.markdown("### Today's motivation")
    st.info("Small, consistent study sessions can make a big difference. Pick one task and begin.")


# ------------------------------- Page: AI assistant -------------------------------
def ai_assistant():
    st.title("🤖 AI Study Assistant")
    st.caption("Ask for explanations, examples, summaries, or help planning your learning.")
    if st.button("Clear chat"):
        st.session_state.chat_messages = []
        st.rerun()
    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    prompt = st.chat_input("Ask your Study Bot a question...")
    if prompt:
        st.session_state.chat_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                answer = safe_ai(
                    "You are Smart Study AI, a friendly and accurate study tutor. Explain clearly at a student's level. Use headings or steps when helpful. If unsure, say so.",
                    prompt,
                )
                if answer:
                    st.markdown(answer)
                    st.session_state.chat_messages.append({"role": "assistant", "content": answer})


# ------------------------------- Page: Notes / PDF -------------------------------
def notes_tools():
    st.title("📝 Notes & PDF Tools")
    st.caption("Paste your notes or upload a PDF to make revision easier.")
    tab1, tab2 = st.tabs(["Paste notes", "Upload PDF"])
    with tab1:
        text_value = st.text_area("Your study notes", value=st.session_state.notes_text, height=220, placeholder="Paste your chapter notes here...")
        st.session_state.notes_text = text_value
        if st.button("Summarise my notes", type="primary"):
            if len(text_value.strip()) < 30:
                st.warning("Please enter a little more text first.")
            else:
                with st.spinner("Creating a clear summary..."):
                    result = safe_ai(
                        "You are an expert study-note assistant. Create an accurate, student-friendly summary with key concepts, definitions, and a short revision checklist. Do not add facts that are not in the notes.",
                        text_value[:20000],
                    )
                if result:
                    st.markdown("### Summary")
                    st.markdown(result)
                    log_activity("Notes summary", "Summarised pasted notes")
    with tab2:
        pdf = st.file_uploader("Choose a PDF file", type=["pdf"])
        if pdf and st.button("Extract PDF text", type="primary"):
            try:
                extracted = extract_pdf_text(pdf)
                st.session_state.notes_text = extracted
                st.success("Text extracted. You can now use the Paste notes tab to summarise it.")
                st.text_area("Extracted text", extracted, height=250, key="pdf_extracted_display")
            except Exception as exc:
                st.error(f"Could not read this PDF: {exc}")


# ------------------------------- Page: Quiz / flashcards -------------------------------
def quizzes_flashcards():
    st.title("🧠 Quizzes & Flashcards")
    source = st.session_state.notes_text
    if not source:
        source = st.text_area("Paste a topic or notes to practise", height=160, placeholder="Example: Photosynthesis is the process...")
    else:
        st.success("Using the notes currently saved in Notes & PDF Tools.")
        with st.expander("View current study text"):
            st.write(source[:5000])
    tab1, tab2 = st.tabs(["Quiz generator", "Flashcard maker"])
    with tab1:
        count = st.slider("Number of questions", 3, 10, 5)
        if st.button("Generate quiz", type="primary"):
            if len(source.strip()) < 30:
                st.warning("Add some notes or a topic first.")
            else:
                raw = safe_ai(
                    "Create a multiple-choice quiz based only on the supplied study material. Return ONLY valid JSON in this exact format: "
                    '{"questions":[{"question":"...","options":["A","B","C","D"],"answer":"exact option text","explanation":"..."}]}. '
                    "Make exactly the requested number of questions.",
                    f"Number of questions: {count}\n\nStudy material:\n{source[:18000]}",
                    temperature=0.2,
                )
                if raw:
                    try:
                        cleaned = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
                        st.session_state.quiz_data = json.loads(cleaned)["questions"]
                    except Exception:
                        st.error("The AI returned an unexpected format. Please try generating the quiz again.")
        quiz = st.session_state.quiz_data
        if quiz:
            with st.form("quiz_form"):
                answers = {}
                for i, item in enumerate(quiz):
                    st.markdown(f"**{i+1}. {item['question']}**")
                    options = item.get("options", [])
                    answers[i] = st.radio("Choose one", options, key=f"quiz_{i}", index=None, label_visibility="collapsed")
                submitted = st.form_submit_button("Check my answers", type="primary")
            if submitted:
                score = 0
                for i, item in enumerate(quiz):
                    correct = answers.get(i) == item.get("answer")
                    score += int(correct)
                    st.markdown(f"**Question {i+1}:** {'✅ Correct' if correct else '❌ Not quite'}")
                    st.caption(f"Correct answer: {item.get('answer', 'Not available')}. {item.get('explanation', '')}")
                st.success(f"You scored {score} out of {len(quiz)}.")
                log_activity("Quiz", f"Scored {score}/{len(quiz)}")
    with tab2:
        if st.button("Create flashcards", type="primary"):
            if len(source.strip()) < 30:
                st.warning("Add some notes or a topic first.")
            else:
                raw = safe_ai(
                    "Create 6 concise study flashcards based only on the supplied material. Return ONLY valid JSON: "
                    '{"cards":[{"front":"question or term","back":"short answer"}]}.',
                    source[:18000],
                    temperature=0.2,
                )
                if raw:
                    try:
                        cleaned = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
                        st.session_state.flashcards = json.loads(cleaned)["cards"]
                    except Exception:
                        st.error("The AI returned an unexpected format. Please try again.")
        if st.session_state.flashcards:
            for i, card in enumerate(st.session_state.flashcards):
                with st.expander(f"Card {i+1}: {card.get('front', '')}"):
                    st.write(card.get("back", ""))


# ------------------------------- Page: Planner -------------------------------
def study_planner():
    st.title("📅 Study Planner")
    st.caption("Add your tasks and tick them off as you finish.")
    with st.form("add_task_form", clear_on_submit=True):
        task = st.text_input("Study task", placeholder="e.g. Revise Chapter 3")
        col1, col2 = st.columns(2)
        due = col1.date_input("Due date", value=date.today())
        priority = col2.selectbox("Priority", ["Low", "Medium", "High"], index=1)
        submitted = st.form_submit_button("Add task", type="primary")
    if submitted:
        if not task.strip():
            st.warning("Please enter a task.")
        else:
            add_task(task, due, priority)
            st.success("Task added.")
            st.rerun()
    tasks = get_tasks()
    st.markdown("### Your tasks")
    if tasks.empty:
        st.info("No tasks yet. Add your first study task above.")
    else:
        for _, row in tasks.iterrows():
            col1, col2, col3 = st.columns([0.12, 3, 1])
            checked = col1.checkbox("Done", value=bool(row["done"]), key=f"task_{row['id']}", label_visibility="collapsed")
            if checked != bool(row["done"]):
                set_task_done(int(row["id"]), checked)
                st.rerun()
            col2.markdown(f"**{row['task']}**  \n<small class='muted'>Due: {row['due_date'] or 'Not set'} · Priority: {row['priority']}</small>", unsafe_allow_html=True)
            col3.caption("Completed" if row["done"] else "In progress")


# ------------------------------- Page: Focus mode -------------------------------
def focus_mode():
    st.title("⏱️ Focus Mode")
    st.caption("Use a simple Pomodoro-style session: focus, take a break, and repeat.")
    mode = st.radio("Session type", ["Focus", "Short break", "Long break"], horizontal=True)
    durations = {"Focus": 25, "Short break": 5, "Long break": 15}
    minutes = st.number_input("Duration (minutes)", min_value=1, max_value=120, value=durations[mode])
    st.markdown(f"<div class='hero'><h1 style='text-align:center'>{int(minutes):02d}:00</h1><p class='muted' style='text-align:center'>{mode} session</p></div>", unsafe_allow_html=True)
    st.info("Keep this page open while you study. Use the Start button to begin the countdown.")
    if "focus_started_at" not in st.session_state:
        st.session_state.focus_started_at = None
    if st.button("Start focus session", type="primary"):
        st.session_state.focus_started_at = time.time()
        st.session_state.focus_length = int(minutes) * 60
        st.rerun()
    if st.session_state.focus_started_at:
        elapsed = time.time() - st.session_state.focus_started_at
        remaining = max(0, int(st.session_state.focus_length - elapsed))
        st.subheader(f"Time remaining: {remaining // 60:02d}:{remaining % 60:02d}")
        if remaining == 0:
            st.success("Session complete! Great work.")
            if not st.session_state.get("focus_logged", False):
                log_activity("Focus session", mode, int(st.session_state.focus_length / 60))
                st.session_state.focus_logged = True
            st.session_state.focus_started_at = None
            st.session_state.focus_logged = False
        else:
            st.progress(1 - remaining / st.session_state.focus_length)
            st.caption("The countdown updates when the page reruns. Click Refresh timer to update it.")
            if st.button("Refresh timer"):
                st.rerun()
            if st.button("Stop session"):
                st.session_state.focus_started_at = None
                st.session_state.focus_logged = False
                st.rerun()


# ------------------------------- Page: Video recommendations -------------------------------
def video_recommendations():
    st.title("▶️ Video Recommendations")
    st.caption("Find helpful YouTube lessons by subject and topic.")
    subject = st.text_input("Subject", placeholder="e.g. Biology")
    topic = st.text_input("Topic", placeholder="e.g. Cell division")
    level = st.selectbox("Your level", ["Beginner", "Intermediate", "Advanced"])
    if st.button("Find videos", type="primary"):
        if not subject.strip() or not topic.strip():
            st.warning("Enter both a subject and a topic.")
        else:
            from urllib.parse import quote_plus
            query = quote_plus(f"{subject} {topic} {level} lesson explained")
            url = f"https://www.youtube.com/results?search_query={query}"
            st.markdown(f"### YouTube results for {subject}: {topic}")
            st.link_button("Open recommended YouTube search", url, use_container_width=True)
            st.caption("This opens live YouTube search results rather than inventing video titles.")
            log_activity("Video search", f"{subject}: {topic}")


# ------------------------------- Page: Progress -------------------------------
def my_progress():
    st.title("📈 My Progress")
    activity = get_activity()
    tasks = get_tasks()
    total_minutes = int(activity["minutes"].sum()) if not activity.empty else 0
    completed = int(tasks["done"].sum()) if not tasks.empty else 0
    st.metric("Total focus minutes recorded", total_minutes)
    st.metric("Tasks completed", completed)
    if activity.empty:
        st.info("Your study activity will appear here after you use Focus Mode, quizzes, notes, or video search.")
    else:
        chart_data = activity.copy()
        chart_data["day"] = pd.to_datetime(chart_data["created_at"]).dt.date.astype(str)
        daily = chart_data.groupby("day", as_index=False)["minutes"].sum()
        st.markdown("### Study time by day")
        fig = px.bar(daily, x="day", y="minutes", labels={"day": "Date", "minutes": "Study minutes"})
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#e8edff")
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("### Recent activity")
        display = activity[["activity_type", "details", "minutes", "created_at"]].copy()
        display.columns = ["Activity", "Details", "Minutes", "Date and time"]
        st.dataframe(display, use_container_width=True, hide_index=True)


# ------------------------------- Page: Settings -------------------------------
def settings():
    st.title("⚙️ Settings")
    st.caption("Manage your profile, appearance, password, and Study Bot image.")
    with st.form("profile_form"):
        new_name = st.text_input("Student name", value=st.session_state.display_name)
        save_profile = st.form_submit_button("Save profile")
    if save_profile:
        if not new_name.strip():
            st.warning("Name cannot be empty.")
        else:
            with db() as conn:
                conn.execute("UPDATE users SET display_name=? WHERE username=?", (new_name.strip(), current_user()))
            st.session_state.display_name = new_name.strip()
            st.success("Profile updated.")

    st.divider()
    st.markdown("### Appearance")
    appearance = st.selectbox("Theme preference", ["Dark", "Light"], index=0 if get_appearance() == "Dark" else 1)
    if st.button("Save appearance"):
        save_appearance(appearance)
        st.success("Preference saved. The app currently uses its default dark styling; light-theme styling can be added in a future update.")

    st.divider()
    st.markdown("### Change password")
    with st.form("password_form"):
        old = st.text_input("Current password", type="password")
        new = st.text_input("New password", type="password")
        confirm = st.text_input("Confirm new password", type="password")
        change = st.form_submit_button("Change password")
    if change:
        with db() as conn:
            row = conn.execute("SELECT salt, password_hash FROM users WHERE username=?", (current_user(),)).fetchone()
            if not row or not verify_password(old, row["salt"], row["password_hash"]):
                st.error("Current password is incorrect.")
            elif len(new) < 8:
                st.warning("New password must be at least 8 characters.")
            elif new != confirm:
                st.error("The new passwords do not match.")
            else:
                salt, password_hash = hash_password(new)
                conn.execute("UPDATE users SET salt=?, password_hash=? WHERE username=?", (salt, password_hash, current_user()))
                st.success("Password changed successfully.")

    st.divider()
    st.markdown("### Study Bot image")
    st.write("Upload your preferred robot picture. It will appear on the Dashboard.")
    image_file = st.file_uploader("Upload a PNG image", type=["png"], key="bot_upload")
    if image_file and st.button("Save Study Bot image"):
        BOT_IMAGE.write_bytes(image_file.getvalue())
        st.success("Study Bot image saved.")
        st.rerun()
    if BOT_IMAGE.exists():
        st.image(str(BOT_IMAGE), width=180)

    st.divider()
    if st.button("Log out"):
        st.session_state.authenticated = False
        st.session_state.pop("username", None)
        st.session_state.pop("display_name", None)
        st.session_state.chat_messages = []
        st.rerun()


# ------------------------------- Render selected page -------------------------------
if st.session_state.get("page_override"):
    page = st.session_state.pop("page_override")

pages = {
    "Dashboard": dashboard,
    "AI Study Assistant": ai_assistant,
    "Notes & PDF Tools": notes_tools,
    "Quizzes & Flashcards": quizzes_flashcards,
    "Study Planner": study_planner,
    "Focus Mode": focus_mode,
    "Video Recommendations": video_recommendations,
    "My Progress": my_progress,
    "Settings": settings,
}
pages[page]()

st.markdown("<div style='height:25px'></div><p class='muted' style='text-align:center;font-size:.8rem'>Smart Study AI · Learn with clarity. Grow with confidence.</p>", unsafe_allow_html=True)
