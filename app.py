import os, re, json, sqlite3, hashlib, secrets, urllib.parse, urllib.request
from contextlib import closing
from datetime import date, datetime, timedelta
from io import BytesIO
from collections import defaultdict
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
st.set_page_config(page_title="SmartStudy AI", page_icon="🎓", layout="wide", initial_sidebar_state="expanded")

DB = os.environ.get("SMARTSTUDY_DB", "smartstudy_users.db")
DEFAULT_MODEL = "openai/gpt-oss-120b"
FALLBACK_MODELS = ["llama-3.1-8b-instant"]
ACCENT_PALETTES = {
    "Blue": ("#4F46E5", "#0EA5E9", "#A5B4FC"),
    "Cyan": ("#0891B2", "#22D3EE", "#67E8F9"),
    "Purple": ("#7C3AED", "#C026D3", "#C4B5FD"),
    "Pink": ("#DB2777", "#F472B6", "#F9A8D4"),
}


# -------------------- Database Layer --------------------
def get_conn():
    conn = sqlite3.connect(DB, timeout=15, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def norm_user(username: str) -> str:
    return (username or "").strip().lower()


def init_db():
    with closing(get_conn()) as c:
        c.execute("CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, full_name TEXT NOT NULL, salt TEXT NOT NULL, password_hash TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS study_sessions(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, session_date TEXT NOT NULL, minutes INTEGER NOT NULL, subject TEXT NOT NULL DEFAULT 'General')")
        c.execute("CREATE TABLE IF NOT EXISTS quiz_results(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, topic TEXT NOT NULL, score INTEGER NOT NULL, total INTEGER NOT NULL, result_date TEXT NOT NULL)")
        c.execute("""CREATE TABLE IF NOT EXISTS assignments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            subject TEXT NOT NULL,
            title TEXT NOT NULL,
            due_date TEXT NOT NULL DEFAULT 'Not set',
            done INTEGER NOT NULL DEFAULT 0
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS user_pictures(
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
        )""")
        c.commit()


def digest(password: str, salt_hex: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 180_000).hex()


def signup(full_name: str, username: str, password: str) -> bool:
    u = norm_user(username)
    salt = secrets.token_hex(16)
    try:
        with closing(get_conn()) as c:
            c.execute("INSERT INTO users(username, full_name, salt, password_hash) VALUES(?,?,?,?)",
                      (u, full_name.strip(), salt, digest(password, salt)))
            c.commit()
        return True
    except sqlite3.IntegrityError:
        return False


def login(username: str, password: str):
    u = norm_user(username)
    with closing(get_conn()) as c:
        row = c.execute("SELECT salt, password_hash, full_name FROM users WHERE username=?", (u,)).fetchone()
    if row and secrets.compare_digest(digest(password, row["salt"]), row["password_hash"]):
        return (row["salt"], row["password_hash"], row["full_name"])
    return None


def delete_account_data(username: str):
    u = norm_user(username)
    with closing(get_conn()) as c:
        for tbl in ("study_sessions", "quiz_results", "assignments", "user_pictures", "users"):
            c.execute(f"DELETE FROM {tbl} WHERE username=?", (u,))
        c.commit()
    load_progress.clear()
    load_assignments.clear()
    load_user_pictures.clear()


def save_study_session(username: str, minutes: int, subject: str):
    u = norm_user(username)
    with closing(get_conn()) as c:
        c.execute("INSERT INTO study_sessions(username, session_date, minutes, subject) VALUES(?,?,?,?)",
                  (u, date.today().isoformat(), int(minutes), (subject or "General").strip() or "General"))
        c.commit()
    load_progress.clear()


def save_quiz_result(username: str, item: dict):
    u = norm_user(username)
    with closing(get_conn()) as c:
        c.execute("INSERT INTO quiz_results(username, topic, score, total, result_date) VALUES(?,?,?,?,?)",
                  (u, item.get("topic", "Quiz"), int(item["score"]), int(item["total"]), item.get("date", date.today().isoformat())))
        c.commit()
    load_progress.clear()


def add_assignment_db(username: str, subject: str, title: str, due_date: str):
    u = norm_user(username)
    with closing(get_conn()) as c:
        c.execute("INSERT INTO assignments(username, subject, title, due_date, done) VALUES(?,?,?,?,0)",
                  (u, subject.strip(), title.strip(), (due_date or "Not set").strip() or "Not set"))
        c.commit()
    load_assignments.clear()


def mark_assignment_done(username: str, assignment_id: int):
    u = norm_user(username)
    with closing(get_conn()) as c:
        c.execute("UPDATE assignments SET done=1 WHERE id=? AND username=?", (int(assignment_id), u))
        c.commit()
    load_assignments.clear()


@st.cache_data(ttl=15, show_spinner=False)
def load_assignments(username: str):
    u = norm_user(username)
    with closing(get_conn()) as c:
        rows = c.execute("SELECT id, subject, title, due_date, done FROM assignments WHERE username=? ORDER BY done ASC, id DESC", (u,)).fetchall()
    return [dict(r) for r in rows]


@st.cache_data(ttl=15, show_spinner=False)
def load_progress(username: str):
    u = norm_user(username)
    with closing(get_conn()) as c:
        study = c.execute("SELECT session_date, minutes, subject FROM study_sessions WHERE username=? ORDER BY session_date", (u,)).fetchall()
        quizzes = c.execute("SELECT topic, score, total, result_date FROM quiz_results WHERE username=? ORDER BY result_date", (u,)).fetchall()
    return [tuple(r) for r in study], [tuple(r) for r in quizzes]


def is_safe_http_url(url: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(url or "")
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def save_user_picture(username, filename, mime_type, image_data=None, image_url=None,
                      source_url=None, artist="User upload", license_name="User-provided image"):
    u = norm_user(username)
    safe_url = image_url if (image_url and is_safe_http_url(image_url)) else None
    safe_src = source_url if (source_url and is_safe_http_url(source_url)) else None
    fingerprint = hashlib.sha256(image_data if image_data is not None else (safe_url or "").encode("utf-8")).hexdigest()
    with closing(get_conn()) as c:
        cur = c.execute("""INSERT OR IGNORE INTO user_pictures
            (username, filename, mime_type, image_data, image_url, source_url, artist, license, content_hash, added_at)
            VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (u, filename, mime_type, image_data, safe_url, safe_src, artist,
             license_name, fingerprint, datetime.now().isoformat(timespec="seconds")))
        c.commit()
        added = cur.rowcount == 1
    if added:
        load_user_pictures.clear()
    return added


@st.cache_data(ttl=30, show_spinner=False)
def load_user_pictures(username: str):
    u = norm_user(username)
    with closing(get_conn()) as c:
        rows = c.execute("""SELECT id, filename, mime_type, image_data, image_url, source_url, artist, license, added_at
            FROM user_pictures WHERE username=? ORDER BY id DESC""", (u,)).fetchall()
    return [tuple(r) for r in rows]


def delete_user_picture(username: str, picture_id: int) -> bool:
    u = norm_user(username)
    with closing(get_conn()) as c:
        cur = c.execute("DELETE FROM user_pictures WHERE id=? AND username=?", (int(picture_id), u))
        c.commit()
        removed = cur.rowcount == 1
    if removed:
        load_user_pictures.clear()
    return removed


# -------------------- AI Service --------------------
def api_key() -> str:
    try:
        k = st.secrets.get("GROQ_API_KEY", "")
        if k:
            return str(k)
    except Exception:
        pass
    return os.environ.get("GROQ_API_KEY", "")


def active_model() -> str:
    return st.session_state.get("ai_model", DEFAULT_MODEL)


def _groq_complete(messages, temperature=0.45, max_tokens=3500):
    key = api_key()
    if not key:
        return None
    from groq import Groq
    client = Groq(api_key=key, timeout=35, max_retries=1)
    candidates = [active_model()] + [m for m in FALLBACK_MODELS if m != active_model()]
    for model_name in candidates:
        try:
            res = client.chat.completions.create(model=model_name, messages=messages, temperature=temperature, max_tokens=max_tokens)
            return res.choices[0].message.content
        except Exception as exc:
            st.session_state.last_ai_error = f"{model_name}: {str(exc)[:200]}"
    return None


def ai(prompt, system="You are SmartStudy AI, a careful and encouraging university tutor. Be accurate, structured, and useful. Do not invent sources or claim certainty when unsure."):
    return _groq_complete([{"role": "system", "content": system}, {"role": "user", "content": prompt}])


def ai_or_demo(prompt, demo, system=None):
    answer = ai(prompt, system) if system else ai(prompt)
    return (answer, False) if answer else (demo, True)


def ai_conversation(history, system="You are SmartStudy AI, a helpful general-purpose assistant and university tutor. Answer clearly, maintain context across turns, and be honest about uncertainty."):
    msgs = [{"role": "system", "content": system}] + [{"role": role, "content": content} for role, content in history[-20:]]
    return _groq_complete(msgs, max_tokens=3500)


def status_banner(demo: bool):
    if demo:
        st.markdown('<div class="warnbox">🟡 Demo Mode: live Groq AI is unavailable. Connect GROQ_API_KEY to enable generated answers.</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="successbox">🟢 Live AI · {active_model()}</div>', unsafe_allow_html=True)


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


# -------------------- Single Theme CSS Builder --------------------
def build_theme_css(theme: str, accent: str) -> str:
    ac1, ac2, ac_soft = ACCENT_PALETTES.get(accent, ACCENT_PALETTES["Blue"])
    is_light = theme == "Light"
    bg = "#F6F8FC" if is_light else "radial-gradient(circle at 15% 10%,#162347 0%,#090D1A 55%,#060913 100%)"
    sidebar_bg = "#EDF1FA" if is_light else "linear-gradient(180deg,#0B1021 0%,#090D1A 100%)"
    surface = "#FFFFFF" if is_light else "#151D3D"
    ink = "#111827" if is_light else "#F8FAFC"
    text = "#334155" if is_light else "#E7ECFA"
    muted = "#64748B" if is_light else "#A7B1CC"
    border = "#D6DFEF" if is_light else "rgba(148,163,184,.22)"
    input_bg = "#FFFFFF" if is_light else "#0D1733"
    hero_grad = "linear-gradient(100deg,#4338CA 0%,#2563EB 55%,#06B6D4 100%)" if is_light else "linear-gradient(110deg,#4A2DD4 0%,#286BE2 57%,#27AFCB 100%)"
    scheme = "light" if is_light else "dark"
    return f"""
    <style>
    :root {{ color-scheme:{scheme}; --ss-ac1:{ac1}; --ss-ac2:{ac2}; --ss-soft:{ac_soft}; }}
    .stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"] {{ background:{bg}; color:{text}; }}
    [data-testid="stSidebar"],[data-testid="stSidebar"]>div {{ background:{sidebar_bg}; border-right:1px solid {border}; }}
    h1,h2,h3,h4,h5,h6 {{ color:{ink}!important; }}
    p,li,label,[data-testid="stMarkdownContainer"] {{ color:{text}; }}
    .muted,.stCaption {{ color:{muted}!important; }}
    .glass {{ background:{hero_grad}; border-radius:20px; padding:1.35rem 1.55rem; color:#FFF; margin-bottom:1rem; }}
    .glass h1,.glass p,.glass span {{ color:#FFF!important; }}
    .panel,.tool-tile,.ss-metric-card,.ss-badge-card {{
      background:{surface}; border:1px solid {border}; border-radius:18px; padding:1rem 1.15rem;
    }}
    .ss-badge-card.unlocked {{ border-color:{ac2}; }}
    .successbox {{ background:#ECFDF5; border:1px solid #A7F3D0; border-radius:12px; padding:10px 14px; color:#065F46; }}
    .warnbox {{ background:#FFFBEB; border:1px solid #FDE68A; border-radius:12px; padding:10px 14px; color:#92400E; }}
    [data-testid="stSidebar"] .stButton>button {{
      width:100%; justify-content:flex-start; text-align:left; border-radius:12px;
      background:{surface}; color:{ink}; border:1px solid {border}; font-weight:650;
    }}
    [data-testid="stSidebar"] .stButton>button[kind="primary"] {{
      background:linear-gradient(105deg,{ac1},{ac2}); color:#FFF; border:none;
    }}
    .stButton>button,.stDownloadButton>button,.stFormSubmitButton>button {{
      background:linear-gradient(105deg,{ac1},{ac2}); color:#FFF; border:none; border-radius:12px; font-weight:700;
    }}
    input,textarea,[data-baseweb="input"] input,[data-baseweb="textarea"] textarea {{
      background:{input_bg}!important; color:{ink}!important; border-color:{border}!important;
    }}
    .footer {{ text-align:center; color:{muted}; border-top:1px solid {border}; padding:1.25rem; margin-top:2.5rem; font-size:.82rem; }}
    </style>
    """


@st.cache_data(ttl=900, show_spinner=False)
def search_commons_images(query: str, limit: int = 8):
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"{query} filetype:bitmap", "gsrnamespace": 6,
        "gsrlimit": limit, "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 700,
    }
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "SmartStudyAI/1.1"})
    with urllib.request.urlopen(req, timeout=18) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    pages = payload.get("query", {}).get("pages", {})
    out = []
    for item in pages.values():
        info = (item.get("imageinfo") or [{}])[0]
        image_url = info.get("thumburl") or info.get("url")
        if not image_url or not is_safe_http_url(image_url):
            continue
        meta = info.get("extmetadata", {})
        artist = re.sub(r"<[^>]+>", "", str(meta.get("Artist", {}).get("value", "Author not listed"))).strip()
        lic = re.sub(r"<[^>]+>", "", str(meta.get("LicenseShortName", {}).get("value", "Check source page"))).strip()
        out.append({
            "title": item.get("title", "Educational image").replace("File:", ""),
            "image": image_url,
            "page": info.get("descriptionurl", "https://commons.wikimedia.org/"),
            "artist": artist or "Author not listed",
            "license": lic or "Check source page",
        })
    return out


# -------------------- Init & Session --------------------
init_db()
defaults = {
    "logged": False, "auth_mode": "Login", "theme": "Light", "accent_choice": "Blue",
    "ai_model": DEFAULT_MODEL, "page": "Dashboard", "activities": 0,
    "quiz_history": [], "chat_history": [], "flashcards": [], "last_topic": "",
    "streak_days": [], "uploaded_pdf_names": set(),
}
for k, v in defaults.items():
    st.session_state.setdefault(k, v)

st.markdown(build_theme_css(st.session_state.theme, st.session_state.accent_choice), unsafe_allow_html=True)

# -------------------- Auth --------------------
if not st.session_state.logged:
    _, mid, _ = st.columns([1, 1.5, 1])
    with mid:
        st.markdown('<div class="glass" style="text-align:center"><h1>🎓 SmartStudy AI</h1><p>Refactored study workspace</p></div>', unsafe_allow_html=True)
        tab_login, tab_signup = st.tabs(["Login", "Sign Up"])
        with tab_login:
            with st.form("login_form"):
                u = st.text_input("Username")
                p = st.text_input("Password", type="password")
                if st.form_submit_button("Login", use_container_width=True):
                    r = login(u, p)
                    if r:
                        st.session_state.logged = True
                        st.session_state.username = norm_user(u)
                        st.session_state.full_name = r[2]
                        st.rerun()
                    else:
                        st.error("Invalid credentials.")
        with tab_signup:
            with st.form("signup_form"):
                n = st.text_input("Full name")
                u = st.text_input("Username")
                p = st.text_input("Password", type="password")
                p2 = st.text_input("Confirm password", type="password")
                if st.form_submit_button("Create account", use_container_width=True):
                    if not n.strip() or not re.fullmatch(r"[A-Za-z0-9_.-]{3,24}", u.strip()) or len(p) < 6 or p != p2:
                        st.warning("Check fields: username 3-24 chars, password 6+ chars and matching.")
                    elif signup(n, u, p):
                        st.session_state.logged = True
                        st.session_state.username = norm_user(u)
                        st.session_state.full_name = n.strip()
                        st.rerun()
                    else:
                        st.error("Username already taken.")
    st.stop()


# -------------------- Navigation --------------------
NAV = ["Dashboard", "AI Study Assistant", "PDF Notes Reader", "Practice & Exams", "Quiz Checker", "Smart Flashcards", "Add Pictures", "My Progress", "Settings"]
with st.sidebar:
    st.markdown(f"### 🎓 SmartStudy AI\n**{st.session_state.full_name}**")
    for item in NAV:
        if st.button(item, key=f"nav_{item}", use_container_width=True, type="primary" if st.session_state.page == item else "secondary"):
            st.session_state.page = item
            st.rerun()
    if st.button("Log out", use_container_width=True):
        st.session_state.logged = False
        st.rerun()

page = st.session_state.page
username = st.session_state.username

if page == "Dashboard":
    st.markdown(f'<div class="glass"><h1>Welcome back, {st.session_state.full_name.split()[0]}!</h1><p>Assignments and progress are persisted in SQLite.</p></div>', unsafe_allow_html=True)
    study_rows, quiz_rows = load_progress(username)
    assign_rows = load_assignments(username)
    mins = sum(int(r[1]) for r in study_rows)
    total_q = sum(int(r[2]) for r in quiz_rows if int(r[2]) > 0)
    avg_pct = (100.0 * sum(int(r[1]) for r in quiz_rows if int(r[2]) > 0) / total_q) if total_q else None
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Focus Time", f"{mins // 60}h {mins % 60}m")
    c2.metric("Quiz Attempts", len(quiz_rows))
    c3.metric("Average Score", f"{avg_pct:.1f}%" if avg_pct is not None else "—")
    c4.metric("PDFs (Session)", len(st.session_state.uploaded_pdf_names))
    st.subheader("Assignments")
    for a in assign_rows:
        col_a, col_b = st.columns([5, 1])
        col_a.write(f"{'✅' if a['done'] else '⬜'} **{a['subject']}** — {a['title']} (Due: {a['due_date']})")
        if not a["done"] and col_b.button("Done", key=f"done_{a['id']}"):
            mark_assignment_done(username, a["id"])
            st.rerun()
    with st.form("new_assign"):
        sub = st.text_input("Subject")
        title = st.text_input("Title")
        due = st.text_input("Due date", value="Not set")
        if st.form_submit_button("Add assignment") and sub.strip() and title.strip():
            add_assignment_db(username, sub, title, due)
            st.rerun()

elif page == "AI Study Assistant":
    st.subheader("AI Study Assistant")
    for role, msg in st.session_state.chat_history:
        with st.chat_message(role):
            st.markdown(msg)
    prompt = st.chat_input("Ask a question...")
    if prompt:
        st.session_state.chat_history.append(("user", prompt))
        reply = ai_conversation(st.session_state.chat_history) or "Demo reply: add GROQ_API_KEY for live answers."
        st.session_state.chat_history.append(("assistant", reply))
        st.rerun()

elif page == "PDF Notes Reader":
    st.subheader("PDF Notes Reader")
    up = st.file_uploader("Upload PDF", type=["pdf"])
    if up:
        st.session_state.uploaded_pdf_names.add(up.name)
        from pypdf import PdfReader
        reader = PdfReader(up)
        pages_txt = [p.extract_text() or "" for p in reader.pages]
        q = st.text_input("Ask a question about this PDF (optional)")
        if st.button("Analyze PDF"):
            context = "\n\n".join(f"[p.{i+1}] {t[:1800]}" for i, t in enumerate(pages_txt[:12]))
            task = f"Answer using only these excerpts: {q}" if q.strip() else "Summarize key concepts and list 5 study questions."
            out, demo = ai_or_demo(f"{task}\n\n{context}", "Demo summary: connect GROQ_API_KEY for PDF synthesis.")
            status_banner(demo)
            st.markdown(out)

elif page == "Practice & Exams":
    st.subheader("Practice & Exams")
    topic = st.text_input("Topic")
    n = st.slider("Questions", 5, 20, 8)
    if st.button("Generate Paper") and topic.strip():
        out, demo = ai_or_demo(f"Create {n} university exam questions on {topic} with an answer key.", f"Sample paper on {topic}.")
        status_banner(demo)
        st.markdown(out)

elif page == "Quiz Checker":
    st.subheader("Quiz Checker")
    topic = st.text_input("Topic", value="General Quiz")
    key_txt = st.text_input("Answer key (1:A, 2:B)", "1:A, 2:C")
    ans_txt = st.text_input("Your answers (1:A, 2:B)", "1:A, 2:B")
    if st.button("Grade"):
        km = dict((int(a), b) for a, b in re.findall(r"(\d+)\s*:\s*([A-D])", key_txt.upper()))
        am = dict((int(a), b) for a, b in re.findall(r"(\d+)\s*:\s*([A-D])", ans_txt.upper()))
        if km and am:
            score = sum(1 for k, v in km.items() if am.get(k) == v)
            save_quiz_result(username, {"topic": topic, "score": score, "total": len(km)})
            st.success(f"Score: {score}/{len(km)}")

elif page == "Smart Flashcards":
    st.subheader("Smart Flashcards")
    topic = st.text_input("Topic for flashcards")
    if st.button("Generate Cards") and topic.strip():
        raw = ai(f'Return ONLY JSON {{"cards":[{{"front":"...","back":"..."}}]}} with 5 cards on {topic}.')
        data = safe_json(raw) or {"cards": [{"front": f"Define {topic}", "back": "Core concept summary."}]}
        st.session_state.flashcards = data.get("cards", [])
    for i, c in enumerate(st.session_state.flashcards):
        with st.expander(f"{i+1}. {c.get('front', 'Card')}"):
            st.write(c.get("back", ""))

elif page == "Add Pictures":
    st.subheader("Study Picture Library")
    q = st.text_input("Search Wikimedia Commons")
    if st.button("Search") and q.strip():
        st.session_state.pic_results = search_commons_images(q.strip(), limit=6)
    for idx, item in enumerate(st.session_state.get("pic_results", [])):
        st.image(item["image"], caption=item["title"], use_container_width=True)
        if st.button("Save to library", key=f"save_pic_{idx}"):
            save_user_picture(username, item["title"], "image/remote", image_url=item["image"], source_url=item["page"], artist=item["artist"], license_name=item["license"])
            st.success("Saved.")
    for pid, fname, mime, blob, url, src, artist, lic, added in load_user_pictures(username):
        if blob:
            st.image(bytes(blob), caption=f"{fname} ({lic})")
        elif url:
            st.image(url, caption=f"{fname} ({lic})")
        if st.button("Delete", key=f"del_pic_{pid}"):
            delete_user_picture(username, pid)
            st.rerun()

elif page == "My Progress":
    st.subheader("My Progress")
    study_rows, quiz_rows = load_progress(username)
    if study_rows:
        df_s = defaultdict(int)
        for d, m, s in study_rows:
            df_s[s] += int(m)
        st.bar_chart(dict(df_s))
    if quiz_rows:
        st.table([{"Topic": t, "Score": f"{s}/{tot}", "Date": d} for t, s, tot, d in quiz_rows])

elif page == "Settings":
    st.subheader("Settings")
    st.session_state.theme = st.radio("Theme", ["Light", "Dark"], index=0 if st.session_state.theme == "Light" else 1, horizontal=True)
    st.session_state.accent_choice = st.selectbox("Accent", list(ACCENT_PALETTES.keys()), index=list(ACCENT_PALETTES.keys()).index(st.session_state.accent_choice))
    st.session_state.ai_model = st.selectbox("Model", [DEFAULT_MODEL] + FALLBACK_MODELS, index=0)
    if st.button("Record 25m focus session"):
        save_study_session(username, 25, "General")
        st.success("Logged 25 minutes.")
    with st.expander("Danger zone"):
        confirm = st.text_input("Type DELETE")
        if st.button("Delete account") and confirm == "DELETE":
            delete_account_data(username)
            st.session_state.logged = False
            st.rerun()

st.markdown('<div class="footer">SmartStudy AI · Local SQLite + Groq</div>', unsafe_allow_html=True)
