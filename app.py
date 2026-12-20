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
import streamlit as st
from dotenv import load_dotenv

load_dotenv()  # Optional local .env support; never commit the .env file.

st.set_page_config(
    page_title="SmartStudy AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed",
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
 position:fixed!important; right:26px!important; top:18px!important; bottom:auto!important; z-index:9999!important;
}
div[data-testid="stPopover"] > button {
 width:62px!important;height:62px!important;border-radius:50%!important;
 padding:0!important;font-size:27px!important;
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
 div[data-testid="stPopover"] > button{width:55px!important;height:55px!important;}
}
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
                        st.success("Account created! Please log in.")
                        st.session_state.auth_view = "Login"
                        st.rerun()
                    else:
                        st.error("That username is already taken.")
                if st.button("Already have an account? Login", use_container_width=True):
                    st.session_state.auth_view = "Login"
                    st.rerun()
    st.markdown('<div class="footer">Built with Streamlit + AI · Your learning starts here.</div>', unsafe_allow_html=True)
    st.stop()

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
    "flashcards":None, "flipped":set(), "outputs":{}, "menu_open":False, "show_how":False,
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

# ---------- Navbar and hamburger menu ----------
nav_left, nav_right = st.columns([5, 1])
with nav_left:
    st.markdown('<div class="brand" style="padding:.55rem 0 1rem">🎓 SmartStudy <span>AI</span></div>', unsafe_allow_html=True)
with nav_right:
    if st.button("☰ Menu", key="hamburger_menu", use_container_width=True):
        st.session_state.menu_open = not st.session_state.get("menu_open", False)
if st.session_state.get("menu_open", False):
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        if st.button("⌂ Home", use_container_width=True):
            st.session_state.menu_open = False
            st.rerun()
    with m2:
        if st.button("How it works", use_container_width=True):
            st.session_state.show_how = not st.session_state.get("show_how", False)
    with m3:
        if st.button("Live Demo", use_container_width=True):
            st.session_state.topic = "Photosynthesis"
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
    st.info("Enter a topic, choose a learning level, then open Summary, Quiz, Flashcards or Study Plan. The floating AI assistant can answer general questions too.")

st.markdown("""
<div class="hero">
 <div class="eyebrow">YOUR PERSONAL AI STUDY COMPANION</div>
 <h1>Learn Faster.<br><span style="color:#22D3EE">Revise Smarter.</span></h1>
 <p>Turn any university topic into clear notes, quick quizzes, memory cards, and a study plan — all in one place.</p>
</div>
""", unsafe_allow_html=True)

with st.container():
    c1, c2 = st.columns([3,1])
    with c1:
        topic = st.text_input("What are you studying today?", key="topic",
                              placeholder="Enter Topic... e.g. Photosynthesis, Python, Cell Biology")
    with c2:
        level = st.selectbox("Learning level", ["Easy","Medium","Hard"], index=1, key="level")

st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

# Four compact tool cards, one active tool displayed below.
tools = [
    ("Summary","📝","Understand the topic quickly"),
    ("Quiz","🎯","Test what you know"),
    ("Flashcards","🗂️","Remember key ideas"),
    ("Study Plan","📅","Build a focused routine"),
]
cols = st.columns(4)
for col, (name, emoji, desc) in zip(cols, tools):
    with col:
        st.markdown(f'<div class="tool-card"><div class="emoji">{emoji}</div><h3>{name}</h3><p>{desc}</p></div>', unsafe_allow_html=True)
        if st.button(f"Open {name}", key=f"open_{name}", use_container_width=True):
            st.session_state.active_tool = name
            run_tool(name)

st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
active = st.session_state.active_tool
st.markdown(f'<div class="glass"><div class="eyebrow">STUDY TOOL</div><h2 style="margin:.35rem 0 1rem">{active}</h2>', unsafe_allow_html=True)

if active == "Study Plan":
    days = st.slider("Plan length (days)", min_value=1, max_value=7, value=3, key="days")
else:
    days = st.session_state.get("days",3)

if st.button(f"✨ Generate {active}", key="generate_active", use_container_width=True):
    run_tool(active)

output = st.session_state.outputs.get(active)
if output:
    if output["demo"]:
        st.markdown('<div class="demo-banner">⚠️ Demo Mode: Showing sample AI output - Connect API for live AI</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="live-banner">✦ Live AI Mode · Powered by Groq</div>', unsafe_allow_html=True)

    if active == "Summary":
        st.markdown(output["text"])
    elif active == "Quiz":
        questions = st.session_state.quiz_data or []
        if questions:
            st.caption("Choose one answer for each question, then check your result.")
            with st.form("quiz_form"):
                selected = {}
                for i, q in enumerate(questions):
                    st.markdown(f"**{i+1}. {q['q']}**")
                    selected[i] = st.radio(
                        f"Answer {i+1}", q["options"], key=f"quiz_{i}_{hash(st.session_state.topic)}",
                        index=None, label_visibility="collapsed"
                    )
                submitted = st.form_submit_button("Check My Quiz", use_container_width=True)
            if submitted:
                score = 0
                answers = {}
                for i, q in enumerate(questions):
                    chosen = selected[i]
                    chosen_index = q["options"].index(chosen) if chosen in q["options"] else -1
                    answers[i] = chosen_index
                    if chosen_index == int(q["answer"]):
                        score += 1
                st.session_state.quiz_answers = answers
                st.session_state.quiz_result = score
            if st.session_state.quiz_result is not None:
                score = st.session_state.quiz_result
                st.markdown(f"### Your score: {score}/5")
                st.progress(score/5)
                for i, q in enumerate(questions):
                    correct = int(q["answer"])
                    chosen = st.session_state.quiz_answers.get(i,-1)
                    if chosen == correct:
                        st.success(f"Q{i+1}: Correct — {q['options'][correct]}")
                    else:
                        st.error(f"Q{i+1}: Not quite. Correct answer: {q['options'][correct]}")
                    st.caption(q.get("why","Review this concept in your notes."))
                if score == 5:
                    st.balloons()
    elif active == "Flashcards":
        cards = st.session_state.flashcards or []
        st.caption("Tap a card to reveal its answer.")
        for i, card in enumerate(cards):
            with st.expander(f"🗂️ Card {i+1} · {card['front']}"):
                st.markdown(f"**Answer:** {card['back']}")
    elif active == "Study Plan":
        st.markdown(output["text"])
else:
    st.markdown("<p>Enter a topic, then select a tool above to create your study material.</p>", unsafe_allow_html=True)

st.markdown("</div>", unsafe_allow_html=True)

# ---------- Floating AI helper: general-purpose chat ----------
with st.popover("🤖", help="Ask SmartStudy AI anything"):
    st.markdown("### ✨ Ask AI Anything")
    st.caption("Ask about study topics, technology, writing, science, or everyday questions.")
    with st.form("floating_ai_form", clear_on_submit=False):
        general_question = st.text_area("Your question", key="general_ai_question",
                                        placeholder="What would you like to know?", height=100)
        ask_clicked = st.form_submit_button("Ask SmartStudy AI", use_container_width=True)
    if ask_clicked:
        if not general_question.strip():
            st.warning("Type a question first.")
        else:
            with st.spinner("Thinking..."):
                general_answer, general_demo = answer_anything(general_question.strip())
            if general_demo:
                st.markdown('<div class="demo-banner">⚠️ Demo Mode: Showing sample AI output - Connect API for live AI</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="live-banner">✦ Live AI Mode · Powered by Groq</div>', unsafe_allow_html=True)
            st.markdown(general_answer)

st.markdown("""
<div class="footer">
 Built with Streamlit + AI &nbsp;·&nbsp; Verify important facts from your book.
</div>
""", unsafe_allow_html=True)
