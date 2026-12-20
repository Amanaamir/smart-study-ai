"""
SmartStudy AI — a compact, exhibition-ready Streamlit study companion.
Run: streamlit run app.py
Set GROQ_API_KEY in Streamlit secrets or environment for live AI.
Without a key or when Groq fails, the app automatically uses Demo AI.
"""
import os
import json
import re
import sqlite3
import hashlib
import secrets
import time
import streamlit as st
from dotenv import load_dotenv

load_dotenv()  # Optional local .env support; never commit the .env file.

st.set_page_config(
    page_title="SmartStudy AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Theme and responsive styling ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');
:root { color-scheme: dark; }
.stApp {
  background: linear-gradient(135deg,#0F172A 0%,#1E1B4B 58%,#312E81 100%);
  color:#FFFFFF; font-family:'DM Sans',sans-serif;
}
.block-container {max-width:1180px; padding-top:1.1rem; padding-bottom:3rem;}
h1,h2,h3 {font-family:'Space Grotesk',sans-serif!important; color:#fff!important;}
p,li,label,.stMarkdown {color:#CBD5E1;}
[data-testid="stHeader"] {background:transparent;}
.navbar {
 display:flex; align-items:center; justify-content:space-between; gap:1rem;
 padding: .65rem 0 1.1rem; border-bottom:1px solid #ffffff20; margin-bottom:2.2rem;
}
.brand {font:700 1.25rem 'Space Grotesk'; color:#fff; letter-spacing:-.4px;}
.brand span {color:#22D3EE;}
.navlinks {color:#CBD5E1; font-size:.92rem;}
.hero {padding:1.8rem 0 1.2rem;}
.eyebrow {color:#22D3EE; font-weight:700; letter-spacing:2px; font-size:.75rem;}
.hero h1 {font-size:clamp(2.35rem,6vw,4.6rem); line-height:1.04; margin:.6rem 0;}
.hero p {font-size:1.08rem; color:#CBD5E1; max-width:650px;}
.glass {
 background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.14);
 border-radius:18px; padding:1.15rem; box-shadow:0 14px 38px rgba(0,0,0,.16);
 backdrop-filter:blur(12px);
}
.tool-card {
 background:rgba(255,255,255,.075); border:1px solid rgba(255,255,255,.13);
 border-radius:16px; padding:1rem; min-height:115px; transition:all .2s ease;
}
.tool-card:hover {transform:translateY(-5px); border-color:#22D3EE; box-shadow:0 12px 28px #0003;}
.tool-card .emoji {font-size:1.5rem;}
.tool-card h3 {font-size:1.05rem!important; margin:.45rem 0 .15rem;}
.tool-card p {font-size:.84rem; margin:0; color:#CBD5E1;}
.stButton>button {
 border-radius:12px!important; border:1px solid #ffffff22!important;
 background:linear-gradient(110deg,#7C3AED,#6D28D9)!important;
 color:white!important; font-weight:700!important; padding:.65rem 1rem!important;
 transition:all .18s ease!important;
}
.stButton>button:hover {background:linear-gradient(110deg,#A855F7,#7C3AED)!important; transform:translateY(-2px);}
.stTextInput input,.stTextArea textarea,.stRadio div[role=radiogroup] {border-radius:12px!important;}
div[data-baseweb="select"]>div {background:#ffffff12; border-color:#ffffff30; border-radius:12px;}
[data-testid="stProgressBar"]>div>div {background:linear-gradient(90deg,#22D3EE,#A855F7);}
.demo-banner {
 background:rgba(245,158,11,.14); color:#FCD34D; border:1px solid #F59E0B77;
 padding:.7rem 1rem; border-radius:12px; margin:.6rem 0 1rem; font-size:.88rem;
}
.live-banner {
 background:rgba(34,197,94,.12); color:#86EFAC; border:1px solid #22C55E66;
 padding:.65rem 1rem; border-radius:12px; margin:.6rem 0 1rem; font-size:.88rem;
}
.answer {background:#ffffff0d;border:1px solid #ffffff1c;border-radius:14px;padding:1rem;margin:.55rem 0;}
.keypoint {border-left:3px solid #22D3EE;padding:.45rem .8rem;margin:.45rem 0;background:#ffffff09;border-radius:0 10px 10px 0;}
div[data-testid="stExpander"] {background:#ffffff09;border:1px solid #ffffff20;border-radius:14px;}
.footer {text-align:center;color:#94A3B8;font-size:.82rem;border-top:1px solid #ffffff20;padding:1.5rem 0;margin-top:3rem;}
/* Floating Streamlit popover button: fixed in place, with subtle breathing animation */
div[data-testid="stPopover"] {
 position:fixed!important; right:22px!important; top:16px!important; bottom:auto!important; z-index:9999!important;
}
div[data-testid="stPopover"] > button {
 width:46px!important;height:46px!important;border-radius:50%!important;
 padding:0!important;font-size:21px!important;
 background:linear-gradient(135deg,#7C3AED,#A855F7)!important;
 border:1px solid #ffffff66!important;
 box-shadow:0 0 0 0 rgba(168,85,247,.45),0 8px 28px rgba(0,0,0,.35)!important;
 animation:floatPulse 3s ease-in-out infinite;
}
div[data-testid="stPopover"] > button:hover {
 box-shadow:0 0 0 10px rgba(168,85,247,.14),0 0 32px #A855F7!important;
}
@keyframes floatPulse {
 0%,100% {transform:translateY(0);box-shadow:0 0 0 0 rgba(168,85,247,.45),0 8px 28px #0005;}
 50% {transform:translateY(-5px);box-shadow:0 0 0 9px rgba(168,85,247,.08),0 8px 34px #A855F755;}
}
@media(max-width:700px){
 .block-container{padding-left:1rem;padding-right:1rem;}
 .navbar{align-items:flex-start;flex-direction:column;}
 div[data-testid="stPopover"]{right:16px!important;top:12px!important;bottom:auto!important;}
 div[data-testid="stPopover"] > button{width:42px!important;height:42px!important;font-size:19px!important;}
}
</style>
""", unsafe_allow_html=True)

# Light theme overrides; dark remains the default exhibition palette.
if st.session_state.get("theme", "Dark") == "Light":
    st.markdown("""
    <style>
    :root { color-scheme: light; }
    .stApp {background:linear-gradient(135deg,#F8FAFC 0%,#F3E8FF 58%,#EDE9FE 100%); color:#1E293B;}
    h1,h2,h3 {color:#1E1B4B!important;}
    p,li,label,.stMarkdown {color:#334155;}
    .brand {color:#1E1B4B;}
    .hero p,.tool-card p {color:#475569;}
    .glass,.tool-card {background:rgba(255,255,255,.82);border-color:#C4B5FD;box-shadow:0 12px 32px rgba(76,29,149,.08);}
    .tool-card:hover {border-color:#7C3AED;box-shadow:0 12px 28px rgba(124,58,237,.14);}
    .navbar {border-color:#7C3AED30;}
    .navlinks {color:#475569;}
    .stTextInput input,.stTextArea textarea {background:#fff!important;color:#1E293B!important;}
    div[data-baseweb="select"]>div {background:#fff;border-color:#C4B5FD;}
    [data-testid="stExpander"] {background:#fff;border-color:#DDD6FE;}
    .answer,.keypoint {background:#fff;border-color:#DDD6FE;color:#334155;}
    .footer {color:#64748B;border-color:#7C3AED30;}
    [data-testid="stSidebar"] {background:#F5F3FF;border-right:1px solid #DDD6FE;}
    [data-testid="stSidebar"] * {color:#312E81;}
    </style>
    """, unsafe_allow_html=True)

# ---------- AI provider with automatic Demo Mode fallback ----------
MODEL = "llama-3.3-70b-versatile"

def get_api_key():
    """Read the key from Streamlit secrets first, then environment variables."""
    try:
        key = st.secrets.get("GROQ_API_KEY", "")
        if key:
            return key
    except Exception:
        pass
    return os.environ.get("GROQ_API_KEY", "")

def demo_content(topic, level, tool, days=3, question=""):
    """Reliable local sample content: the exhibition still works without internet/API."""
    topic = topic.strip() or "effective learning"
    level_note = {
        "Easy": "Use simple language, everyday comparisons, and beginner-friendly steps.",
        "Medium": "Include core concepts, useful detail, and a practical example.",
        "Hard": "Include deeper mechanisms, nuanced distinctions, and an application challenge.",
    }.get(level, "Explain clearly and accurately.")

    if tool == "Summary":
        return (
            f"## {topic}: quick summary\n\n"
            f"{topic} can be understood by identifying its main idea, how its parts connect, "
            f"and where it is useful. Start with the definition, connect the key principles, "
            f"then test your understanding with an example. {level_note}\n\n"
            f"### 5 key points\n"
            f"1. Define **{topic}** in one clear sentence.\n"
            f"2. Identify its main components or principles.\n"
            f"3. Understand how those components work together.\n"
            f"4. Connect the idea to a real-world example.\n"
            f"5. Review the concept and verify details using your textbook."
        )
    if tool == "Quiz":
        return json.dumps({"questions":[
            {"q":f"Which is the best first step when studying {topic}?",
             "options":["Memorise random facts","Understand the core definition","Skip examples","Study without a goal"],"answer":1,
             "why":"A clear definition gives you a foundation for the details."},
            {"q":f"What helps explain {topic} most effectively?",
             "options":["A relevant example","Unrelated facts","Guessing","Avoiding practice"],"answer":0,
             "why":"Examples connect abstract ideas to something understandable."},
            {"q":f"After learning {topic}, what should you do?",
             "options":["Never review it","Test your understanding","Ignore mistakes","Only reread once"],"answer":1,
             "why":"Active recall reveals what you understand and what needs revision."},
            {"q":f"Which is a strong way to organise {topic}?",
             "options":["A concept map","A random word list","No notes","Copying without thinking"],"answer":0,
             "why":"A concept map shows relationships between important ideas."},
            {"q":f"How should you verify facts about {topic}?",
             "options":["Trust every post","Check your textbook or trusted source","Avoid references","Use guesses"],"answer":1,
             "why":"Cross-checking helps prevent inaccurate or incomplete learning."}
        ]})
    if tool == "Flashcards":
        return json.dumps({"cards":[
            {"front":f"What is {topic}?","back":f"Write a concise definition of {topic} in your own words."},
            {"front":f"What are the key parts of {topic}?","back":"List the main components or principles and briefly define each."},
            {"front":f"How does {topic} work?","back":"Explain the process in a few logical steps."},
            {"front":f"Give one example of {topic}.","back":"Choose a real-world or textbook example and explain why it fits."},
            {"front":f"Why is {topic} important?","back":"Connect its purpose to an application, outcome, or broader concept."}
        ]})
    if tool == "Study Plan":
        return "\n".join(
            f"**Day {d}:** " + [
                f"Preview {topic}; write down what you already know.",
                f"Study the main concepts of {topic}; make concise notes.",
                f"Practise examples and explain {topic} without looking.",
                f"Create a concept map and identify weak areas.",
                f"Complete a short self-test; correct mistakes.",
                f"Review key points and teach the topic aloud.",
                f"Do a final recall session and verify facts in your book."
            ][(d-1) % 7]
            for d in range(1, days+1)
        )
    return f"For {topic}: {question or 'Start by defining the concept, then connect it to an example.'} Keep your answer focused and verify important details with your course material."

def ask_groq(prompt):
    """Return (text, used_demo). Every API failure safely falls back to Demo Mode."""
    key = get_api_key()
    if not key:
        return None
    try:
        from groq import Groq
        client = Groq(api_key=key, timeout=20.0, max_retries=1)
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role":"system","content":"You are SmartStudy AI, a careful university study tutor. Be clear, structured, accurate, and concise. Encourage students to verify facts with their textbook."},
                {"role":"user","content":prompt},
            ],
            temperature=0.55,
            max_tokens=1800,
        )
        return response.choices[0].message.content
    except Exception:
        return None

def generate(topic, level, tool, days=3, question=""):
    """Try live Groq first; if anything goes wrong, return a useful demo result."""
    topic = topic.strip()
    if not topic:
        return None, True
    instructions = {
        "Summary": f"Create a short, student-friendly summary of '{topic}' at {level} level, followed by exactly 5 key points. Use Markdown.",
        "Quiz": f"Create exactly 5 multiple-choice questions about '{topic}' at {level} level. Return ONLY valid JSON with key questions; each item has q, options (4 strings), answer (zero-based integer), why.",
        "Flashcards": f"Create exactly 5 useful flashcards about '{topic}' at {level} level. Return ONLY valid JSON with key cards; each item has front and back.",
        "Study Plan": f"Create a practical {days}-day study plan for '{topic}' at {level} level. Give a distinct achievable task for each day.",
        "Ask": f"Answer this student question about '{topic}' at {level} level in 1-2 concise sentences: {question}",
    }
    live = ask_groq(instructions[tool])
    if live:
        return live, False
    return demo_content(topic, level, tool, days, question), True

# ---------- Simple login and sign-up ----------
AUTH_DB = "smartstudy_users.db"

def init_auth_db():
    with sqlite3.connect(AUTH_DB) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, full_name TEXT NOT NULL, salt TEXT NOT NULL, password_hash TEXT NOT NULL)")

def password_digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 180000).hex()

def register_user(full_name, username, password):
    salt = secrets.token_hex(16)
    try:
        with sqlite3.connect(AUTH_DB) as conn:
            conn.execute("INSERT INTO users VALUES (?, ?, ?, ?)",
                         (username.lower(), full_name.strip(), salt, password_digest(password, salt)))
        return True
    except sqlite3.IntegrityError:
        return False

def verify_user(username, password):
    with sqlite3.connect(AUTH_DB) as conn:
        row = conn.execute("SELECT salt, password_hash, full_name FROM users WHERE username=?",
                           (username.lower().strip(),)).fetchone()
    return row if row and secrets.compare_digest(password_digest(password, row[0]), row[1]) else None

init_auth_db()
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "auth_view" not in st.session_state:
    st.session_state.auth_view = "Login"

if not st.session_state.logged_in:
    st.markdown('<div style="max-width:520px;margin:7vh auto 1rem;text-align:center"><div style="font-size:2.6rem">🎓</div><div class="brand" style="font-size:2rem">SmartStudy <span>AI</span></div><p>Learn Faster. Revise Smarter.</p></div>', unsafe_allow_html=True)
    left, center, right = st.columns([1, 2, 1])
    with center:
        with st.container(border=True):
            st.markdown(f"### {'Welcome back' if st.session_state.auth_view == 'Login' else 'Create your account'}")
            st.caption("Your personal AI-powered study companion")
            if st.session_state.auth_view == "Login":
                with st.form("login_form"):
                    username = st.text_input("Username", placeholder="Enter your username")
                    password = st.text_input("Password", type="password", placeholder="Enter your password")
                    submitted = st.form_submit_button("Login", use_container_width=True)
                if submitted:
                    user = verify_user(username, password)
                    if user:
                        st.session_state.logged_in = True
                        st.session_state.full_name = user[2]
                        st.rerun()
                    else:
                        st.error("Incorrect username or password. Please try again.")
                if st.button("New here? Create an account", use_container_width=True):
                    st.session_state.auth_view = "Sign Up"
                    st.rerun()
            else:
                with st.form("signup_form"):
                    full_name = st.text_input("Full name", placeholder="Your name")
                    new_username = st.text_input("Username", placeholder="Choose a username")
                    new_password = st.text_input("Password", type="password", placeholder="At least 6 characters")
                    confirm_password = st.text_input("Confirm password", type="password")
                    submitted = st.form_submit_button("Create account", use_container_width=True)
                if submitted:
                    if not full_name.strip() or not new_username.strip() or not new_password:
                        st.warning("Please complete all fields.")
                    elif not re.fullmatch(r"[A-Za-z0-9_.-]{3,24}", new_username.strip()):
                        st.warning("Username must be 3–24 characters: letters, numbers, dots, _ or -.")
                    elif len(new_password) < 6:
                        st.warning("Use a password with at least 6 characters.")
                    elif new_password != confirm_password:
                        st.warning("Your passwords do not match.")
                    elif register_user(full_name, new_username, new_password):
                        # Automatically sign the student in after successful registration.
                        st.session_state.logged_in = True
                        st.session_state.full_name = full_name.strip()
                        st.session_state.auth_view = "Login"
                        st.session_state.just_registered = True
                        st.rerun()
                    else:
                        st.error("That username is already taken.")
                if st.button("Already have an account? Login", use_container_width=True):
                    st.session_state.auth_view = "Login"
                    st.rerun()
    st.markdown('<div class="footer">Built with Streamlit + AI · Your learning starts here.</div>', unsafe_allow_html=True)
    st.stop()

if st.session_state.pop("just_registered", False):
    st.toast("Your account is ready. Welcome to SmartStudy AI!", icon="🎓")

# ---------- General-purpose floating assistant ----------
def answer_anything(question):
    """General-purpose assistant; does not require a study topic."""
    key = get_api_key()
    if key:
        try:
            from groq import Groq
            client = Groq(api_key=key, timeout=20.0, max_retries=1)
            response = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role":"system","content":"You are SmartStudy AI, a helpful general-purpose assistant. Answer questions across subjects and everyday topics clearly and responsibly. For complex topics, explain step by step. If uncertain, say so. Keep the first answer concise but useful."},
                    {"role":"user","content":question},
                ], temperature=0.6, max_tokens=900,
            )
            return response.choices[0].message.content, False
        except Exception:
            pass
    return ("I'm in Demo Mode, so I can't generate a live answer right now. I can still help you structure this question: identify the main idea, break it into smaller parts, check reliable sources, and compare the evidence. Connect the Groq API for a full answer to any topic.", True)

# ---------- Session state ----------
defaults = {
    "active_tool":"Summary", "topic":"", "level":"Medium",
    "quiz_data":None, "quiz_answers":{}, "quiz_result":None,
    "flashcards":None, "flipped":set(), "outputs":{}, "menu_open":False, "show_how":False, "theme":"Dark",
    "progress": {"generated": 0, "quizzes": 0, "focus_minutes": 0},
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

def run_tool(tool):
    topic = st.session_state.topic.strip()
    if not topic:
        st.warning("Enter a topic first, then choose a study tool.")
        return
    days = st.session_state.get("days", 3)
    result, demo = generate(topic, st.session_state.level, tool, days)
    st.session_state.outputs[tool] = {"text":result, "demo":demo}
    st.session_state.progress["generated"] = st.session_state.progress.get("generated", 0) + 1
    if tool == "Quiz":
        try:
            parsed = json.loads(result)
            if not isinstance(parsed.get("questions"), list) or len(parsed["questions"]) != 5:
                raise ValueError("Quiz format")
            st.session_state.quiz_data = parsed["questions"]
            st.session_state.quiz_answers = {}
            st.session_state.quiz_result = None
        except Exception:
            # A malformed live response must not break the exhibition.
            fallback = demo_content(topic, st.session_state.level, "Quiz")
            st.session_state.quiz_data = json.loads(fallback)["questions"]
            st.session_state.outputs[tool] = {"text":fallback,"demo":True}
            st.session_state.quiz_answers = {}
            st.session_state.quiz_result = None
    if tool == "Flashcards":
        try:
            st.session_state.flashcards = json.loads(result)["cards"]
            st.session_state.flipped = set()
        except Exception:
            st.session_state.flashcards = json.loads(
                demo_content(topic, st.session_state.level, "Flashcards")
            )["cards"]
            st.session_state.outputs[tool] = {"text":result,"demo":True}

# ---------- Left navigation toolbar ----------
menu_items = [
    "Dashboard", "AI Study Assistant", "Notes & PDF Tools",
    "Quizzes & Flashcards", "Study Planner", "Focus Mode",
    "Video Recommendations", "My Progress", "Settings"
]
if st.session_state.get("left_toolbar_choice") not in menu_items:
    st.session_state.left_toolbar_choice = "Dashboard"
with st.sidebar:
    st.markdown("### 🎓 SmartStudy AI")
    st.caption("YOUR STUDY SPACE")
    sidebar_choice = st.radio("MENU", menu_items, key="left_toolbar_choice")
    st.markdown("---")
    if sidebar_choice == "Settings":
        st.markdown("**Appearance**")
        st.radio("Choose theme", ["Dark", "Light"], key="theme", horizontal=True)
        st.caption("Your theme applies across the dashboard.")

# ---------- Top navigation ----------
nav_left, nav_right = st.columns([5, 1])
with nav_left:
    st.markdown('<div class="brand" style="padding:.55rem 0 1rem">🎓 SmartStudy <span>AI</span></div>', unsafe_allow_html=True)
with nav_right:
    if st.button("☰ Menu", key="hamburger_menu", use_container_width=True):
        st.session_state.menu_open = not st.session_state.get("menu_open", False)
if st.session_state.get("menu_open", False):
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        if st.button("⌂ Dashboard", use_container_width=True):
            st.session_state.left_toolbar_choice = "Dashboard"
            st.session_state.menu_open = False
            st.rerun()
    with m2:
        if st.button("How it works", use_container_width=True):
            st.session_state.show_how = not st.session_state.get("show_how", False)
    with m3:
        if st.button("Live Demo", use_container_width=True):
            st.session_state.topic = "Photosynthesis"
            st.session_state.left_toolbar_choice = "Dashboard"
            st.session_state.active_tool = "Summary"
            run_tool("Summary")
            st.session_state.menu_open = False
            st.rerun()
    with m4:
        if st.button("Log out", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.auth_view = "Login"
            st.rerun()
if st.session_state.get("show_how", False):
    st.info("Choose a tool from the left menu. Enter a topic to create study material, or open the floating AI assistant to ask general questions.")

st.markdown(f'<div class="hero"><div class="eyebrow">YOUR PERSONAL AI STUDY COMPANION</div><h1>{sidebar_choice if sidebar_choice != "Dashboard" else "Learn Faster."}<br><span style="color:#22D3EE">Revise Smarter.</span></h1><p>One focused workspace for learning, practice, planning, and progress.</p></div>', unsafe_allow_html=True)

# Shared topic and level controls for study tools
if sidebar_choice in ["Dashboard", "AI Study Assistant", "Notes & PDF Tools", "Quizzes & Flashcards", "Study Planner", "Video Recommendations"]:
    c1, c2 = st.columns([3, 1])
    with c1:
        st.text_input("What are you studying today?", key="topic", placeholder="e.g. Photosynthesis, Python, Cell Biology")
    with c2:
        st.selectbox("Learning level", ["Easy", "Medium", "Hard"], key="level")

if sidebar_choice == "Dashboard":
    st.markdown("### Your study tools")
    cards = [
        ("📝", "Summary", "Understand a topic quickly"),
        ("🎯", "Quiz", "Check your understanding"),
        ("🗂️", "Flashcards", "Practise active recall"),
        ("📅", "Study Plan", "Organise your revision"),
    ]
    cols = st.columns(4)
    for col, (emoji, name, desc) in zip(cols, cards):
        with col:
            st.markdown(f'<div class="tool-card"><div class="emoji">{emoji}</div><h3>{name}</h3><p>{desc}</p></div>', unsafe_allow_html=True)
            if st.button(f"Open {name}", key=f"dashboard_{name}", use_container_width=True):
                st.session_state.active_tool = name
                st.session_state.left_toolbar_choice = "Quizzes & Flashcards" if name in ["Quiz", "Flashcards"] else "Study Planner" if name == "Study Plan" else "Dashboard"
                if name != "Study Plan": run_tool(name)
                st.rerun()
    st.markdown('<div class="glass"><h3>Quick start</h3><p>Enter a topic above, then use the menu to create notes, practise a quiz, plan your week, or ask the AI assistant.</p></div>', unsafe_allow_html=True)

elif sidebar_choice == "AI Study Assistant":
    st.markdown("### Ask anything")
    st.caption("Get explanations, study tips, recommendations, and help across subjects.")
    with st.form("assistant_page_form"):
        q = st.text_area("Your question", placeholder="Explain a difficult concept, recommend a study method, or ask anything...")
        submitted = st.form_submit_button("Ask AI", use_container_width=True)
    if submitted:
        if not q.strip(): st.warning("Please type a question first.")
        else:
            with st.spinner("SmartStudy AI is thinking..."):
                answer, demo = answer_anything(q.strip())
            if demo: st.markdown('<div class="demo-banner">Demo Mode: live AI is unavailable right now.</div>', unsafe_allow_html=True)
            else: st.markdown('<div class="live-banner">Live AI Mode · Powered by Groq</div>', unsafe_allow_html=True)
            st.markdown(answer)

elif sidebar_choice == "Notes & PDF Tools":
    st.markdown("### Turn your notes into clear study material")
    uploaded = st.file_uploader("Upload a PDF", type=["pdf"], help="Text-based PDFs work best.")
    if uploaded:
        try:
            from pypdf import PdfReader
            reader = PdfReader(uploaded)
            extracted = "\n".join((page.extract_text() or "") for page in reader.pages)
            if not extracted.strip(): st.warning("I couldn't extract selectable text. This PDF may be scanned or image-only.")
            else:
                st.success(f"Extracted text from {len(reader.pages)} page(s).")
                with st.expander("Preview extracted text"): st.text(extracted[:6000])
                if st.button("✨ Summarise my PDF", use_container_width=True):
                    with st.spinner("Creating your notes..."):
                        answer = ask_groq("Create clear study notes from this source. Include a short summary, headings, and key points. Do not invent facts. Source:\n" + extracted[:18000])
                    if answer: st.markdown(answer)
                    else: st.warning("Live AI is unavailable. Please try again when your Groq connection is available.")
        except ImportError: st.error("PDF support is not installed. Update requirements.txt with the provided version.")
        except Exception as e: st.error(f"I couldn't read this PDF: {e}")

elif sidebar_choice == "Quizzes & Flashcards":
    st.markdown("### Practise and remember")
    choice = st.radio("Choose a practice tool", ["Quiz", "Flashcards"], horizontal=True, key="practice_choice")
    st.session_state.active_tool = choice
    if st.button(f"Generate {choice}", use_container_width=True): run_tool(choice)
    output = st.session_state.outputs.get(choice)
    if output:
        if output["demo"]: st.markdown('<div class="demo-banner">Demo Mode: sample practice content</div>', unsafe_allow_html=True)
        else: st.markdown('<div class="live-banner">Live AI Mode · Powered by Groq</div>', unsafe_allow_html=True)
        if choice == "Quiz":
            questions = st.session_state.quiz_data or []
            if questions:
                with st.form("quiz_form"):
                    selected = {}
                    for i, item in enumerate(questions):
                        st.markdown(f"**{i+1}. {item['q']}**")
                        selected[i] = st.radio(f"Answer {i+1}", item["options"], key=f"quiz_{i}_{hash(st.session_state.topic)}", index=None, label_visibility="collapsed")
                    submitted = st.form_submit_button("Check My Quiz", use_container_width=True)
                if submitted:
                    score = sum(1 for i, item in enumerate(questions) if selected[i] in item["options"] and item["options"].index(selected[i]) == int(item["answer"]))
                    st.session_state.quiz_answers = {i: (item["options"].index(selected[i]) if selected[i] in item["options"] else -1) for i, item in enumerate(questions)}
                    st.session_state.quiz_result = score
                    st.session_state.progress["quizzes"] += 1
                if st.session_state.quiz_result is not None:
                    score = st.session_state.quiz_result
                    st.markdown(f"### Your score: {score}/5")
                    st.progress(score/5)
                    for i, item in enumerate(questions):
                        correct = int(item["answer"]); chosen = st.session_state.quiz_answers.get(i, -1)
                        if chosen == correct: st.success(f"Q{i+1}: Correct — {item['options'][correct]}")
                        else: st.error(f"Q{i+1}: Correct answer: {item['options'][correct]}")
                        st.caption(item.get("why", "Review this concept in your notes."))
                    if score == 5: st.balloons()
        else:
            for i, card in enumerate(st.session_state.flashcards or []):
                with st.expander(f"🗂️ Card {i+1} · {card['front']}"): st.markdown(f"**Answer:** {card['back']}")

elif sidebar_choice == "Study Planner":
    st.markdown("### Build a realistic revision plan")
    days = st.slider("How many days do you have?", 1, 7, 3, key="planner_days")
    if st.button("Create my study plan", use_container_width=True):
        result, demo = generate(st.session_state.topic, st.session_state.level, "Study Plan", days)
        if result:
            st.session_state.outputs["Study Plan"] = {"text": result, "demo": demo}
            st.session_state.progress["generated"] += 1
        else: st.warning("Enter a topic first.")
    plan = st.session_state.outputs.get("Study Plan")
    if plan:
        if plan["demo"]: st.markdown('<div class="demo-banner">Demo Mode · Sample plan</div>', unsafe_allow_html=True)
        st.markdown(plan["text"])

elif sidebar_choice == "Focus Mode":
    st.markdown("### ⏱️ Focus session")
    st.caption("Choose a focus block, work without distractions, then record your completed session.")
    minutes = st.select_slider("Focus duration", options=[15, 20, 25, 30, 45, 60], value=25, format_func=lambda x: f"{x} minutes")
    st.markdown(f'<div class="glass" style="text-align:center"><div class="eyebrow">YOUR NEXT FOCUS BLOCK</div><div style="font-size:3rem;font-weight:800;color:#22D3EE">{minutes}:00</div><p>Keep this page open and use your device clock or timer while you focus.</p></div>', unsafe_allow_html=True)
    if st.button("Mark focus session complete", use_container_width=True):
        st.session_state.progress["focus_minutes"] += minutes
        st.success(f"Great work! {minutes} focused minutes added to your progress.")

elif sidebar_choice == "Video Recommendations":
    st.markdown("### 🎬 Find learning videos")
    st.caption("Open a YouTube search for your topic. Search results update on YouTube, so links are not made-up individual videos.")
    if st.session_state.topic.strip():
        import urllib.parse
        query = urllib.parse.quote_plus(st.session_state.topic.strip() + " explained for students")
        st.link_button("Search YouTube for learning videos ↗", f"https://www.youtube.com/results?search_query={query}", use_container_width=True)
        st.info("Tip: choose videos from trusted educators or universities and check the upload date and description.")
    else: st.info("Enter a topic above to get relevant video search results.")

elif sidebar_choice == "My Progress":
    st.markdown("### 📊 Your learning progress")
    a,b,c = st.columns(3)
    a.metric("Study outputs", st.session_state.progress["generated"])
    b.metric("Quizzes completed", st.session_state.progress["quizzes"])
    c.metric("Focus minutes", st.session_state.progress["focus_minutes"])
    st.caption("Progress is tracked in this active session. It resets when the app session is cleared.")

elif sidebar_choice == "Settings":
    st.markdown('<div class="glass"><div class="eyebrow">PREFERENCES</div><h2>Settings</h2><p>Choose Light or Dark appearance from the left menu. Your account and API key remain separate from the theme setting.</p></div>', unsafe_allow_html=True)

# Count generated tool output for progress (avoid counting every rerun).
if sidebar_choice == "Dashboard" and st.session_state.get("active_tool") in st.session_state.outputs:
    pass

# ---------- Floating AI assistant: compact popup ----------
with st.popover("🤖", help="Ask SmartStudy AI anything"):
    st.markdown("### ✨ Ask AI Anything")
    st.caption("Ask about study topics, recommendations, writing, science, or everyday questions.")
    with st.form("floating_ai_form", clear_on_submit=False):
        general_question = st.text_area("Your question", key="general_ai_question", placeholder="What would you like to know?", height=100)
        ask_clicked = st.form_submit_button("Ask SmartStudy AI", use_container_width=True)
    if ask_clicked:
        if not general_question.strip(): st.warning("Type a question first.")
        else:
            with st.spinner("Thinking..."): general_answer, general_demo = answer_anything(general_question.strip())
            if general_demo: st.markdown('<div class="demo-banner">Demo Mode: live AI is unavailable right now.</div>', unsafe_allow_html=True)
            else: st.markdown('<div class="live-banner">Live AI Mode · Powered by Groq</div>', unsafe_allow_html=True)
            st.markdown(general_answer)

st.markdown('<div class="footer">Built with Streamlit + AI · Verify important facts from your book.</div>', unsafe_allow_html=True)
