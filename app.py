import os, re, json, sqlite3, hashlib, secrets, urllib.parse, urllib.request
from datetime import date, datetime, timedelta
import streamlit as st
import matplotlib.pyplot as plt
import networkx as nx
from io import BytesIO
from collections import defaultdict
from dotenv import load_dotenv
load_dotenv()
st.set_page_config(page_title='SmartStudy AI', page_icon='🎓', layout='wide', initial_sidebar_state='expanded')

# -------------------- Visual system --------------------
st.markdown(r"""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');
:root{color-scheme:dark}.stApp{background:linear-gradient(135deg,#070B1C 0%,#101B3D 58%,#071426 100%);color:#fff;font-family:'DM Sans',sans-serif}
.block-container{max-width:1440px;padding-top:1.25rem;padding-bottom:3rem}h1,h2,h3{font-family:'Space Grotesk',sans-serif!important;color:#fff!important}
p,li,label,.stMarkdown{color:#CBD5E1}.stCaption{color:#AEBBD0}[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"]{background:#0B1430;border-right:1px solid #ffffff20}[data-testid="stSidebar"]>div{padding-top:1.2rem}
.brand{font:700 1.35rem 'Space Grotesk';color:#fff}.brand span{color:#22D3EE}.profile-chip{background:#ffffff10;border:1px solid #ffffff20;border-radius:15px;padding:12px;margin:14px 0}
.sidebar-label{font-size:.68rem;letter-spacing:1.8px;font-weight:800;color:#9CA3AF;margin:1rem 0 .45rem}
[data-testid="stSidebar"] .stButton>button{width:100%;text-align:left;justify-content:flex-start;border-radius:15px!important;min-height:2.7rem;background:transparent!important;border:1px solid transparent!important;color:#E5E7EB!important;font-weight:650!important;transition:all .25s ease;position:relative;overflow:hidden}
[data-testid="stSidebar"] .stButton>button:hover{background:linear-gradient(105deg,#2563EB,#06B6D4)!important;color:white!important;transform:translateX(3px);box-shadow:0 8px 22px #0891B255!important}
[data-testid="stSidebar"] .stButton>button[kind="primary"]{background:linear-gradient(105deg,#2563EB,#06B6D4)!important;color:#fff!important;border-color:#38BDF8!important;box-shadow:0 8px 24px #0891B255!important}
[data-testid="stSidebar"] .stButton>button[kind="primary"]:after{content:'';width:7px;height:7px;border-radius:50%;background:#fff;display:inline-block;margin-left:auto;box-shadow:0 0 10px #fff}
.stButton>button,.stDownloadButton>button,.stFormSubmitButton>button{border-radius:12px!important;background:linear-gradient(110deg,#2563EB,#0891B2)!important;color:white!important;border:1px solid #ffffff26!important;font-weight:700!important;transition:all .25s ease!important}
.stButton>button:hover,.stDownloadButton>button:hover,.stFormSubmitButton>button:hover{background:linear-gradient(110deg,#3B82F6,#06B6D4)!important;transform:translateY(-2px);box-shadow:0 10px 25px #0284C755!important}
.stTextInput input,.stTextArea textarea{border-radius:12px!important;background:#0D1733!important;color:white!important;border:1px solid #ffffff28!important}
div[data-baseweb="select"]>div{background:#0D1733;border-color:#ffffff30;border-radius:12px} [data-testid="stRadio"] label{color:#E5E7EB}[data-testid="stRadio"] div[role="radiogroup"] label{border-radius:999px;transition:all .2s ease}[data-testid="stRadio"] div[role="radiogroup"] label:hover{background:#ffffff14;box-shadow:0 0 0 1px #38BDF855}
[data-testid="stExpander"]{background:#ffffff0b;border:1px solid #ffffff20;border-radius:15px}

/* Heading wrapper with ambient bubbles */
.glass-wrap{position:relative;z-index:1;margin-bottom:1.15rem}
.glass-wrap::before,.glass-wrap::after{content:"";position:absolute;border-radius:999px;pointer-events:none;filter:blur(28px);z-index:-1}
.glass-wrap::before{width:190px;height:140px;top:-30px;left:-24px;background:radial-gradient(circle,rgba(56,189,248,.42),transparent 70%)}
.glass-wrap::after{width:220px;height:130px;right:-22px;bottom:-28px;background:radial-gradient(circle,rgba(168,85,247,.36),transparent 70%)}
.glass{position:relative;overflow:hidden;background:linear-gradient(120deg,#1D4ED8aa,#2563EB88,#06B6D455);border:1px solid #ffffff2a;border-radius:20px;padding:1.25rem 1.4rem;box-shadow:0 15px 45px #09051f55}
.glass .ss-bubble{position:absolute;border-radius:999px;pointer-events:none;background:radial-gradient(circle at 30% 30%,rgba(255,255,255,.35),rgba(99,102,241,.06));animation:ssFloat 6s ease-in-out infinite}
.glass .ss-b1{width:54px;height:54px;top:-16px;right:13%}
.glass .ss-b2{width:26px;height:26px;bottom:10px;right:5%;animation-delay:-2s}
.glass .ss-b3{width:16px;height:16px;top:18px;left:45%;animation-delay:-4s}
@keyframes ssFloat{0%,100%{transform:translateY(0) scale(1);opacity:.65}50%{transform:translateY(-7px) scale(1.08);opacity:1}}

.panel{background:#FFFFFF14;border:1px solid #FFFFFF20;border-radius:18px;padding:1.1rem 1.2rem;box-shadow:0 12px 34px #07051b35;transition:all .3s ease}.panel:hover{border-color:#38BDF888;box-shadow:0 12px 34px #22D3EE18}
.tool-tile{background:#FFFFFF12;border:1px solid #FFFFFF20;border-radius:17px;padding:1rem;min-height:132px;transition:all .3s ease}.tool-tile:hover{transform:translateY(-4px);border-color:#22D3EE;box-shadow:0 12px 30px #22D3EE22}
.eyebrow{font-size:.72rem;letter-spacing:1.8px;color:#22D3EE;font-weight:800}.muted{color:#CBD5E1}.successbox{background:#064E3B55;border:1px solid #34D39977;border-radius:13px;padding:12px}.warnbox{background:#78350F55;border:1px solid #FBBF2477;border-radius:13px;padding:12px}
[data-testid="stProgressBar"]>div>div{background:linear-gradient(90deg,#22D3EE,#A855F7)}.footer{text-align:center;color:#94A3B8;border-top:1px solid #ffffff20;padding:1.5rem;margin-top:3rem;font-size:.82rem}
div[data-testid="stPopover"]{position:fixed!important;right:22px!important;top:68px!important;bottom:auto!important;z-index:99999!important;width:54px!important;pointer-events:auto!important}
div[data-testid="stPopover"] button{position:relative!important;z-index:100000!important;pointer-events:auto!important;width:54px!important;height:54px!important;min-width:54px!important;border-radius:50%!important;padding:0!important;font-size:23px!important;background:linear-gradient(135deg,#2563EB,#06B6D4)!important;color:#fff!important;border:1px solid #ffffff66!important;box-shadow:0 0 0 0 #38BDF866,0 8px 28px #0007!important;animation:botpulse 3s ease-in-out infinite}
@keyframes botpulse{0%,100%{transform:translateY(0);box-shadow:0 0 0 0 #38BDF866,0 8px 28px #0007}50%{transform:translateY(-4px);box-shadow:0 0 0 9px #38BDF822,0 8px 32px #38BDF855}}
@media(max-width:700px){.block-container{padding-left:1rem;padding-right:1rem}div[data-testid="stPopover"]{right:12px!important;top:58px!important;bottom:auto!important}}
</style>""", unsafe_allow_html=True)

# -------------------- AI service --------------------
MODEL='openai/gpt-oss-120b'
def api_key():
    try:
        k=st.secrets.get('GROQ_API_KEY','')
        if k:return k
    except Exception:pass
    return os.environ.get('GROQ_API_KEY','')
def ai(prompt, system='You are SmartStudy AI, a careful and encouraging university tutor. Be accurate, structured, and useful. Do not invent sources or claim certainty when unsure.'):
    key=api_key()
    if not key:return None
    try:
        from groq import Groq
        client=Groq(api_key=key,timeout=35,max_retries=1)
        res=client.chat.completions.create(model=MODEL,messages=[{'role':'system','content':system},{'role':'user','content':prompt}],temperature=.45,max_tokens=3500)
        return res.choices[0].message.content
    except Exception as e:
        st.session_state.last_ai_error=str(e)[:240]
        return None
def ai_or_demo(prompt, demo, system=None):
    answer=ai(prompt,system) if system else ai(prompt)
    return (answer,False) if answer else (demo,True)
def ai_conversation(history, system="You are SmartStudy AI, a helpful general-purpose assistant and university tutor. Answer the user's actual question directly, maintain context across turns, explain clearly, and be honest about uncertainty. Do not invent sources or facts."):
    key=api_key()
    if not key:return None
    try:
        from groq import Groq
        client=Groq(api_key=key,timeout=45,max_retries=1)
        messages=[{'role':'system','content':system}] + [{'role':role,'content':content} for role,content in history[-20:]]
        res=client.chat.completions.create(model=MODEL,messages=messages,temperature=.45,max_tokens=3500)
        return res.choices[0].message.content
    except Exception as e:
        st.session_state.last_ai_error=str(e)[:240]
        return None
def status(demo):
    if demo:st.markdown('<div class="warnbox">🟡 Demo Mode: live Groq AI is unavailable. Connect GROQ_API_KEY in Streamlit secrets to enable generated answers. Sample content is provided so the interface remains usable.</div>',unsafe_allow_html=True)
    else:st.markdown('<div class="successbox">🟢 Live AI · Powered by Groq · GPT-OSS 120B</div>',unsafe_allow_html=True)
def safe_json(raw):
    if not raw:return None
    raw=re.sub(r'^```(?:json)?\s*|\s*```$','',raw.strip(),flags=re.I)
    try:return json.loads(raw)
    except Exception:
        m=re.search(r'\{.*\}',raw,re.S)
        if m:
            try:return json.loads(m.group())
            except Exception:return None
    return None

# -------------------- Local account database --------------------
DB='smartstudy_users.db'
def init_db():
    with sqlite3.connect(DB) as c:
        c.execute('CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, full_name TEXT NOT NULL, salt TEXT NOT NULL, password_hash TEXT NOT NULL)')
        c.execute("CREATE TABLE IF NOT EXISTS study_sessions(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, session_date TEXT NOT NULL, minutes INTEGER NOT NULL, subject TEXT NOT NULL DEFAULT 'General')")
        c.execute('CREATE TABLE IF NOT EXISTS quiz_results(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, topic TEXT NOT NULL, score INTEGER NOT NULL, total INTEGER NOT NULL, result_date TEXT NOT NULL)')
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
def digest(p,s):return hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),180000).hex()
def signup(n,u,p):
    salt=secrets.token_hex(16)
    try:
        with sqlite3.connect(DB) as c:c.execute('INSERT INTO users VALUES(?,?,?,?)',(u.lower(),n,salt,digest(p,salt)))
        return True
    except sqlite3.IntegrityError:return False
def login(u,p):
    with sqlite3.connect(DB) as c:r=c.execute('SELECT salt,password_hash,full_name FROM users WHERE username=?',(u.lower().strip(),)).fetchone()
    return r if r and secrets.compare_digest(digest(p,r[0]),r[1]) else None
init_db()
for k,v in {'logged':False,'auth_mode':'Login','theme':'Dark','page':'Dashboard','assignments':[], 'study_minutes':0,'activities':0,'quiz_history':[],'chat_history':[],'floating_chat':[],'flashcards':[],'quiz':None,'quiz_result':None,'last_topic':'','streak_days':[],'study_sessions':[],'uploaded_pdf_names':set()}.items():
    if k not in st.session_state:st.session_state[k]=v
if 'theme_widget' not in st.session_state:
    st.session_state.theme_widget = st.session_state.theme
if 'accent_choice' not in st.session_state:
    st.session_state.accent_choice = 'Blue'

def apply_theme_choice():
    st.session_state.theme = st.session_state.theme_widget

def apply_accent_choice():
    _dot_to_accent = {'🔵 Blue':'Blue','🩵 Cyan':'Cyan','🟣 Purple':'Purple','🩷 Pink':'Pink'}
    st.session_state.accent_choice = _dot_to_accent.get(st.session_state.accent_dot_widget, 'Blue')

_example_assignments=[{'subject':'Computer Science','title':'Data structures worksheet','due':'Tomorrow','done':False},{'subject':'Mathematics','title':'Calculus problem set','due':'Friday','done':False},{'subject':'English','title':'Research outline','due':'Next week','done':True}]
if st.session_state.get('assignments') == _example_assignments:
    st.session_state.assignments=[]

_theme_light = st.session_state.theme == 'Light'
_accent_palettes = {
    'Blue': ('#4F46E5', '#0EA5E9', '#A5B4FC'),
    'Cyan': ('#0891B2', '#22D3EE', '#67E8F9'),
    'Purple': ('#7C3AED', '#C026D3', '#C4B5FD'),
    'Pink': ('#DB2777', '#F472B6', '#F9A8D4'),
}
_ac1, _ac2, _ac_soft = _accent_palettes.get(st.session_state.accent_choice, _accent_palettes['Blue'])

if _theme_light:
    st.markdown(f"""<style>
    :root {{ color-scheme:light!important; --ss-accent-1:{_ac1}; --ss-accent-2:{_ac2}; --ss-accent-soft:{_ac_soft}; }}
    .stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"],.main {{ background:#F8FAFC!important; color:#172033!important; }}
    [data-testid="stHeader"],[data-testid="stToolbar"] {{ background:rgba(248,250,252,.92)!important; }}
    h1,h2,h3,h4,h5,h6 {{ color:#172033!important; }}
    p,li,label,[data-testid="stMarkdownContainer"],[data-testid="stCaptionContainer"] {{ color:#334155!important; }}
    .stCaption,.muted {{ color:#64748B!important; }}
    .glass-wrap::before {{ background:radial-gradient(circle,rgba(56,189,248,.35),transparent 70%)!important; }}
    .glass-wrap::after {{ background:radial-gradient(circle,rgba(129,140,248,.28),transparent 70%)!important; }}
    .glass {{ background:linear-gradient(135deg,#E0F2FE 0%,#DBEAFE 65%,#EDE9FE 100%)!important; border:1px solid #BFDBFE!important; box-shadow:0 12px 28px rgba(15,23,42,.06)!important; }}
    .glass .ss-bubble {{ background:radial-gradient(circle at 30% 30%,rgba(255,255,255,.92),rgba(99,102,241,.14))!important; }}
    .glass h1,.glass h2,.glass h3,.glass p,.glass span,.glass b {{ color:#0F172A!important; }}
    .eyebrow {{ color:#2563EB!important; }}
    .panel,.tool-tile,[data-testid="stMetric"] {{ background:#FFFFFF!important; color:#1E293B!important; border:1px solid #E2E8F0!important; box-shadow:0 6px 18px rgba(15,23,42,.05)!important; }}
    .panel h1,.panel h2,.panel h3,.panel h4,.panel b,.tool-tile b {{ color:#0F172A!important; }}
    .panel p,.tool-tile p {{ color:#475569!important; }}
    [data-testid="stSidebar"],[data-testid="stSidebar"]>div {{ background:linear-gradient(180deg,#F8FAFC 0%,#F1F5F9 100%)!important; border-right:1px solid #E2E8F0!important; }}
    [data-testid="stSidebar"] .brand {{ color:#0F172A!important; }}
    [data-testid="stSidebar"] .sidebar-label {{ color:#64748B!important; }}
    [data-testid="stSidebar"] .profile-chip {{ background:#FFFFFF!important; border:1px solid #E2E8F0!important; color:#0F172A!important; }}
    [data-testid="stSidebar"] .stButton>button:not([kind="primary"]) {{ background:#FFFFFF!important; color:#1E293B!important; border:1px solid #E2E8F0!important; border-radius:999px!important; box-shadow:0 6px 16px rgba(15,23,42,.05)!important; }}
    [data-testid="stSidebar"] .stButton>button:not([kind="primary"]):hover {{ background:linear-gradient(90deg,#EFF6FF,#EEF2FF)!important; color:#0F172A!important; border-color:#93C5FD!important; transform:translateX(4px)!important; box-shadow:0 10px 22px rgba(59,130,246,.14)!important; }}
    [data-testid="stSidebar"] .stButton>button[kind="primary"] {{ background:linear-gradient(90deg,var(--ss-accent-1),var(--ss-accent-2))!important; color:#FFFFFF!important; border-radius:999px!important; border-color:transparent!important; box-shadow:0 10px 24px rgba(37,99,235,.26)!important; }}
    .stButton>button,.stDownloadButton>button,.stFormSubmitButton>button {{ background:linear-gradient(90deg,var(--ss-accent-1),var(--ss-accent-2))!important; color:#FFFFFF!important; border:none!important; }}
    input,textarea,[data-baseweb="input"] input,[data-baseweb="textarea"] textarea,[data-baseweb="select"] input {{ background:#FFFFFF!important; color:#0F172A!important; border:1.5px solid #0F172A!important; border-radius:14px!important; }}
    div[data-baseweb="select"]>div {{ background:#FFFFFF!important; border-color:#CBD5E1!important; color:#0F172A!important; }}
    [data-testid="stExpander"],[data-testid="stForm"],[data-testid="stVerticalBlockBorderWrapper"]>div {{ background:#FFFFFF!important; border-color:#E2E8F0!important; }}
    [data-testid="stAlert"] {{ background:#1E293B!important; color:#E2E8F0!important; border:1px solid #334155!important; border-radius:12px!important; }}
    [data-testid="stAlert"] p,[data-testid="stAlert"] div {{ color:#E2E8F0!important; }}
    [data-testid="stProgressBar"]>div {{ background:#E2E8F0!important; }}
    [data-testid="stProgressBar"]>div>div {{ background:linear-gradient(90deg,var(--ss-accent-1),var(--ss-accent-2))!important; }}
    .successbox {{ background:#ECFDF5!important; border:1px solid #A7F3D0!important; color:#065F46!important; }}
    .warnbox {{ background:#FFFBEB!important; border:1px solid #FDE68A!important; color:#92400E!important; }}
    .footer {{ color:#64748B!important; border-color:#E2E8F0!important; }}
    </style>""", unsafe_allow_html=True)
else:
    st.markdown(f"""<style>
    :root {{ --ss-accent-1:{_ac1}; --ss-accent-2:{_ac2}; --ss-accent-soft:{_ac_soft}; }}
    [data-testid="stSidebar"] .stButton>button:hover,[data-testid="stSidebar"] .stButton>button[kind="primary"],.stButton>button:hover {{ background:linear-gradient(105deg,var(--ss-accent-1),var(--ss-accent-2))!important; border-color:var(--ss-accent-2)!important; }}
    </style>""", unsafe_allow_html=True)

# -------------------- Authentication --------------------
if not st.session_state.logged:
    st.markdown('<div style="max-width:560px;margin:6vh auto 1rem;text-align:center"><div style="font-size:3rem">🎓</div><div class="brand" style="font-size:2.2rem">SmartStudy <span>AI</span></div><p>Your personal AI-powered university study space</p></div>',unsafe_allow_html=True)
    _,mid,_=st.columns([1,1.6,1])
    with mid:
        with st.container(border=True):
            st.markdown('### '+('Welcome back' if st.session_state.auth_mode=='Login' else 'Create your student account'))
            if st.session_state.auth_mode=='Login':
                with st.form('login_form'):
                    u=st.text_input('Username');p=st.text_input('Password',type='password');go=st.form_submit_button('Login',use_container_width=True)
                if go:
                    r=login(u,p)
                    if r:st.session_state.logged=True;st.session_state.full_name=r[2];st.session_state.username=u.lower().strip();st.rerun()
                    else:st.error('Incorrect username or password.')
                if st.button('New student? Create an account',use_container_width=True):st.session_state.auth_mode='Sign Up';st.rerun()
            else:
                with st.form('signup_form'):
                    n=st.text_input('Full name');u=st.text_input('Choose username');p=st.text_input('Password',type='password');p2=st.text_input('Confirm password',type='password');go=st.form_submit_button('Create account',use_container_width=True)
                if go:
                    if not n.strip() or not u.strip() or not p:st.warning('Complete all fields.')
                    elif not re.fullmatch(r'[A-Za-z0-9_.-]{3,24}',u.strip()):st.warning('Username must be 3–24 letters, numbers, dots, _ or -.')
                    elif len(p)<6:st.warning('Use at least 6 characters for your password.')
                    elif p!=p2:st.warning('Passwords do not match.')
                    elif signup(n.strip(),u.strip(),p):st.session_state.logged=True;st.session_state.full_name=n.strip();st.session_state.username=u.lower().strip();st.rerun()
                    else:st.error('That username is already taken.')
                if st.button('Already registered? Login',use_container_width=True):st.session_state.auth_mode='Login';st.rerun()
    st.markdown('<div class="footer">Built with Streamlit + AI</div>',unsafe_allow_html=True);st.stop()

# -------------------- Shared helpers --------------------
def record_activity():
    st.session_state.activities+=1;d=date.today().isoformat()
    if d not in st.session_state.streak_days:st.session_state.streak_days.append(d)
def streak():
    days=set(st.session_state.streak_days);d=date.today();d=d if d.isoformat() in days else d-timedelta(days=1);n=0
    while d.isoformat() in days:n+=1;d-=timedelta(days=1)
    return n
def page_header(title,subtitle,icon='✨'):
    st.markdown(
        f'<div class="glass-wrap"><div class="glass">'
        f'<span class="ss-bubble ss-b1"></span><span class="ss-bubble ss-b2"></span><span class="ss-bubble ss-b3"></span>'
        f'<div class="eyebrow">SMARTSTUDY AI WORKSPACE</div><h1 style="margin:.3rem 0">{icon} {title}</h1><p style="margin:0">{subtitle}</p></div></div>',
        unsafe_allow_html=True
    )
def topic_controls(key='topic'):
    a,b=st.columns([3,1])
    with a:t=st.text_input('Topic / subject',key=key,placeholder='e.g. Cell biology, Python functions, calculus')
    with b:l=st.selectbox('Difficulty',['Easy','Medium','Hard'],key=key+'_level')
    st.session_state.last_topic=t
    return t,l
def save_study_session(username, minutes, subject):
    with sqlite3.connect(DB) as c:
        c.execute('INSERT INTO study_sessions(username,session_date,minutes,subject) VALUES(?,?,?,?)',
                  (username, date.today().isoformat(), int(minutes), subject.strip() or 'General'))
def save_quiz_result(username, item):
    with sqlite3.connect(DB) as c:
        c.execute('INSERT INTO quiz_results(username,topic,score,total,result_date) VALUES(?,?,?,?,?)',
                  (username, item.get('topic','Quiz'), int(item['score']), int(item['total']), item.get('date',date.today().isoformat())))
def load_progress(username):
    with sqlite3.connect(DB) as c:
        study=c.execute('SELECT session_date,minutes,subject FROM study_sessions WHERE username=? ORDER BY session_date', (username,)).fetchall()
        quizzes=c.execute('SELECT topic,score,total,result_date FROM quiz_results WHERE username=? ORDER BY result_date', (username,)).fetchall()
    return study, quizzes
def save_user_picture(username, filename, mime_type, image_data=None, image_url=None,
                      source_url=None, artist='User upload', license_name='User-provided image'):
    fingerprint = hashlib.sha256(image_data if image_data is not None else (image_url or '').encode('utf-8')).hexdigest()
    with sqlite3.connect(DB) as c:
        cur = c.execute("""INSERT OR IGNORE INTO user_pictures
            (username,filename,mime_type,image_data,image_url,source_url,artist,license,content_hash,added_at)
            VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (username, filename, mime_type, image_data, image_url, source_url, artist,
             license_name, fingerprint, datetime.now().isoformat(timespec='seconds')))
        return cur.rowcount == 1
def load_user_pictures(username):
    with sqlite3.connect(DB) as c:
        return c.execute("""SELECT id,filename,mime_type,image_data,image_url,source_url,artist,license,added_at
            FROM user_pictures WHERE username=? ORDER BY id DESC""", (username,)).fetchall()
def delete_user_picture(username, picture_id):
    with sqlite3.connect(DB) as c:
        cur = c.execute('DELETE FROM user_pictures WHERE id=? AND username=?', (int(picture_id), username))
        return cur.rowcount == 1
def search_commons_images(query, limit=8):
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"{query} filetype:bitmap", "gsrnamespace": 6,
        "gsrlimit": limit, "prop": "imageinfo", "iiprop": "url|extmetadata",
        "iiurlwidth": 700,
    }
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": "SmartStudyAI/1.0 (educational image search)"})
    with urllib.request.urlopen(request, timeout=18) as response:
        payload = json.loads(response.read().decode("utf-8"))
    pages = payload.get("query", {}).get("pages", {})
    results = []
    for item in pages.values():
        info = (item.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        image_url = info.get("thumburl") or info.get("url")
        if not image_url:
            continue
        def plain(key, default="Not specified"):
            value = meta.get(key, {}).get("value", default)
            return re.sub(r"<[^>]+>", "", str(value)).strip() or default
        results.append({
            "title": item.get("title", "Educational image").replace("File:", ""),
            "image": image_url,
            "page": info.get("descriptionurl", "https://commons.wikimedia.org/"),
            "artist": plain("Artist", "Author not listed"),
            "license": plain("LicenseShortName", "Check source page"),
        })
    return results
def render_topic_diagram(markdown_text, title, style='Mind map'):
    lines=[ln.rstrip() for ln in (markdown_text or '').splitlines() if ln.strip()]
    root=title.strip() or 'Main topic'
    graph=nx.DiGraph(); graph.add_node(0,label=root,depth=0)
    stack=[(0,-1)]; next_id=1
    for raw in lines:
        stripped=raw.strip()
        if stripped.startswith('#'):
            candidate=stripped.lstrip('#').strip()
            if candidate and len(candidate)<90: root=candidate
            continue
        match=re.match(r'^(\s*)(?:[-*+]\s+|\d+[.)]\s+)(.+)$',raw)
        if not match: continue
        indent=len(match.group(1).replace('\t','    ')); label=match.group(2).strip()
        label=re.sub(r'\*\*|__|`','',label)
        if not label: continue
        depth=max(1, indent//2+1)
        while len(stack)>1 and stack[-1][1]>=depth: stack.pop()
        parent=stack[-1][0]
        graph.add_node(next_id,label=label[:58],depth=depth)
        graph.add_edge(parent,next_id);stack.append((next_id,depth));next_id+=1
    graph.nodes[0]['label']=root[:58]
    if graph.number_of_nodes()==1:
        for idx,label in enumerate(['Definition','Key concepts','Examples','Applications','Revision'],1):
            graph.add_node(idx,label=label,depth=1);graph.add_edge(0,idx)
    fig,ax=plt.subplots(figsize=(12, max(6, min(10, graph.number_of_nodes()*.34))))
    fig.patch.set_facecolor('#F8FAFC' if st.session_state.theme=='Light' else '#171431')
    ax.set_facecolor('#F8FAFC' if st.session_state.theme=='Light' else '#171431')
    if style=='Flowchart':
        pos=nx.multipartite_layout(graph,subset_key='depth',align='vertical',scale=2)
        nx.draw_networkx_edges(graph,pos,ax=ax,edge_color='#8B5CF6',width=1.8,arrows=True,arrowsize=17,node_size=2600)
        for depth in sorted({d['depth'] for _,d in graph.nodes(data=True)}):
            nodes=[n for n,d in graph.nodes(data=True) if d['depth']==depth]
            nx.draw_networkx_nodes(graph,pos,nodelist=nodes,node_shape='s',node_color='#DDD6FE' if depth else '#7C3AED',edgecolors='#8B5CF6',linewidths=1.5,node_size=2600,ax=ax)
    else:
        pos=nx.spring_layout(graph,seed=17,k=1.25,iterations=120)
        nx.draw_networkx_edges(graph,pos,ax=ax,edge_color='#A78BFA',width=1.5,arrows=True,arrowsize=15,alpha=.9)
        for depth in sorted({d['depth'] for _,d in graph.nodes(data=True)}):
            nodes=[n for n,d in graph.nodes(data=True) if d['depth']==depth]
            nx.draw_networkx_nodes(graph,pos,nodelist=nodes,node_color=('#7C3AED' if depth==0 else '#C4B5FD' if depth==1 else '#EDE9FE'),edgecolors='#8B5CF6',linewidths=1.4,node_size=2400 if depth==0 else 1850,ax=ax)
    labels={n:d['label'] for n,d in graph.nodes(data=True)}
    text_color='#312E81' if (st.session_state.theme=='Light' or style=='Flowchart') else '#FFFFFF'
    nx.draw_networkx_labels(graph,pos,labels=labels,font_size=8,font_weight='bold',font_color=text_color,ax=ax)
    ax.set_title(title,fontsize=16,fontweight='bold',color=('#1E1B4B' if st.session_state.theme=='Light' else '#FFFFFF'),pad=18)
    ax.axis('off');fig.tight_layout()
    output=BytesIO();fig.savefig(output,format='png',dpi=190,bbox_inches='tight',facecolor=fig.get_facecolor());plt.close(fig);output.seek(0)
    return output
def chart_style(ax):
    light=st.session_state.theme=='Light'
    ax.set_facecolor('#FFFFFF' if light else '#211D45')
    ax.tick_params(colors='#475569' if light else '#CBD5E1',labelsize=8)
    for spine in ax.spines.values(): spine.set_color('#DDD6FE' if light else '#514B79')
    ax.grid(axis='y',alpha=.2)
def demo_summary(topic):return f'## {topic}\n\n**Overview:** {topic} is best understood by starting with its definition, identifying its key parts, and seeing how those parts connect.\n\n### Key points\n- Learn the core definition and purpose.\n- Identify the important terms and principles.\n- Understand the process in logical steps.\n- Study one clear example or application.\n- Test recall and review mistakes.\n\n*Use your course textbook to verify subject-specific details.*'
def gen_text(topic,level,kind,extra=''):
    prompt=f'Create high-quality university study material. Topic: {topic}. Level: {level}. Task: {kind}. Requirements: structured headings, clear explanations, examples where useful, key terms, and a short self-check. {extra} Avoid fabricated citations.'
    return ai_or_demo(prompt,demo_summary(topic))
def parse_quiz(raw,topic,count):
    data=safe_json(raw);qs=data.get('questions') if isinstance(data,dict) else None
    if not isinstance(qs,list) or len(qs)<1:return None
    valid=[]
    for q in qs[:count]:
        if not isinstance(q,dict):continue
        opts=q.get('options');ans=q.get('answer')
        if isinstance(opts,list) and len(opts)==4 and isinstance(ans,int) and 0<=ans<4:
            q.setdefault('explanation','The correct option best matches the key concept.');q.setdefault('why_wrong','This choice does not fully match the concept being tested.');q.setdefault('correct_concept',topic);q.setdefault('revise_topic',topic);valid.append(q)
    return valid if valid else None
def fallback_quiz(topic,count):
    base=[('What is the best starting point for understanding this topic?',['Memorise unrelated facts','Understand its core definition','Skip the foundations','Guess the answer'],1,'The definition establishes the foundation.','The selected option skips the foundational meaning.','Core definition'),('Which approach best supports understanding?',['Connect ideas to examples','Avoid practice','Copy without thinking','Ignore key terms'],0,'Examples connect ideas to real situations.','The selected approach does not build understanding.','Applications'),('How should you check your understanding?',['Only reread passively','Avoid questions','Use active recall','Skip revision'],2,'Active recall tests what you can retrieve.','Passive or absent practice cannot reliably reveal gaps.','Active recall'),('What is useful when organising complex ideas?',['Random notes','A structured concept map','No headings','Unrelated facts'],1,'A concept map makes relationships visible.','The selected option does not organise relationships.','Concept mapping'),('What should you do with a mistake?',['Ignore it','Memorise the letter','Review the reason and retry','Stop studying'],2,'Reviewing the reasoning turns an error into learning.','Ignoring the reasoning leaves the misconception in place.','Error correction')]
    qs=[]
    for i in range(count):
        q,o,a,e,w,c=base[i%len(base)];qs.append({'question':f'{q} (Topic: {topic})','options':o,'answer':a,'explanation':e,'why_wrong':w,'correct_concept':c,'revise_topic':c})
    return qs

# -------------------- Sidebar Navigation --------------------
menu_items = [
    ("🏠", "Dashboard"), ("🤖", "AI Study Assistant"), ("📝", "Assignment Helper"),
    ("📚", "AI Notes Generator"), ("📄", "PDF Notes Reader"), ("🗺️", "AI Mind Maps"),
    ("🖼️", "Add Pictures"), ("🎬", "Video Recommendations"), ("📝", "Practice & Exams"),
    ("✅", "Quiz Checker"), ("🧠", "Smart Revision Mode"), ("🃏", "Smart Flashcards"),
    ("📅", "Study Planner"), ("⏱️", "Focus Mode"),
]
all_pages = [label for _, label in menu_items] + ["Student Profile", "My Performance & Analytics", "Settings"]
if st.session_state.page not in all_pages:
    st.session_state.page = "Dashboard"

with st.sidebar:
    st.markdown('<div class="brand">🎓 SmartStudy <span>AI</span></div><div style="font-size:.78rem;color:#A5B4FC">Intelligent learning platform</div>',unsafe_allow_html=True)
    st.markdown(f'<div class="profile-chip"><b>👩‍🎓 {st.session_state.full_name}</b><br><span style="font-size:.78rem;color:#A5B4FC">University Student</span></div>',unsafe_allow_html=True)
    st.markdown('<div class="sidebar-label">YOUR WORKSPACE</div>',unsafe_allow_html=True)
    for icon, label in menu_items:
        if st.button(f"{icon}  {label}", key="nav_"+label, use_container_width=True,
                     type="primary" if st.session_state.page==label else "secondary"):
            st.session_state.page=label; st.rerun()
    if st.button("📊  My Progress",key="nav_MyProgress",use_container_width=True,
                 type="primary" if st.session_state.page=="My Performance & Analytics" else "secondary"):
        st.session_state.page="My Performance & Analytics"; st.rerun()
    if st.button("👤  Student Profile",key="nav_Profile",use_container_width=True,
                 type="primary" if st.session_state.page=="Student Profile" else "secondary"):
        st.session_state.page="Student Profile"; st.rerun()
    st.markdown('---')
    if st.button("⚙️  Settings",key="nav_Settings",use_container_width=True,
                 type="primary" if st.session_state.page=="Settings" else "secondary"):
        st.session_state.page="Settings"; st.rerun()
    if st.button('↪ Log out',key='sidebar_logout',use_container_width=True):
        st.session_state.logged=False; st.session_state.auth_mode='Login'; st.rerun()

page=st.session_state.page
if page in ("Question Bank", "Quiz Generator", "Exam Paper Generator"):
    page = "Practice & Exams"; st.session_state.page = page

# -------------------- Pages (unchanged logic) --------------------
if page=='Dashboard':
    first_name = st.session_state.full_name.split()[0]
    page_header(f'Welcome back, {first_name}!', 'Here is your learning overview — every number updates from your recorded activity.', '🏠')
    dashboard_study, dashboard_quizzes = load_progress(st.session_state.username)
    total_minutes = sum(int(row[1]) for row in dashboard_study)
    total_quiz_attempts = len(dashboard_quizzes)
    valid_quizzes = [r for r in dashboard_quizzes if int(r[2]) > 0]
    total_marks = sum(int(r[1]) for r in valid_quizzes)
    total_possible = sum(int(r[2]) for r in valid_quizzes)
    average_pct = (100 * total_marks / total_possible) if total_possible else None
    active_dates = {str(r[0]) for r in dashboard_study} | {str(r[3]) for r in dashboard_quizzes}
    today = date.today(); cursor_day = today if today.isoformat() in active_dates else today - timedelta(days=1); active_streak = 0
    while cursor_day.isoformat() in active_dates: active_streak += 1; cursor_day -= timedelta(days=1)
    subject_scores = defaultdict(list)
    for topic_value, score_value, total_value, _ in valid_quizzes:
        if total_value: subject_scores[str(topic_value)].append(100 * int(score_value) / int(total_value))
    subject_averages = {k: sum(v) / len(v) for k, v in subject_scores.items()}
    strongest_subject = max(subject_averages, key=subject_averages.get) if subject_averages else '—'
    weakest_subject = min(subject_averages, key=subject_averages.get) if subject_averages else '—'
    notes_count = len(st.session_state.get('uploaded_pdf_names', set()))
    xp = len(dashboard_study) * 5 + total_quiz_attempts * 10
    level = xp // 60 + 1; xp_to_next = 60 - (xp % 60)

    metric_data = [
        ('📊', 'Overall performance', f'{average_pct:.1f}%' if average_pct is not None else '—', 'average quiz marks'),
        ('📝', 'Quizzes attempted', str(total_quiz_attempts), 'total attempts'),
        ('📄', 'Notes uploaded', str(notes_count), 'PDF notes · this session'),
        ('⏱️', 'Study hours', f'{total_minutes / 60:.1f}', 'focus + quizzes'),
        ('🔥', 'Study streak', f'{active_streak} days', 'consecutive active days'),
        ('💪', 'Strongest subject', strongest_subject, 'best average quiz score'),
        ('🎯', 'Weakest subject', weakest_subject, 'area to practise next'),
        ('🏅', f'Level {level}', f'{xp} XP', f'next at {xp + xp_to_next} XP'),
    ]
    st.markdown('### 📊 Overall performance')
    for row_start in (0, 4):
        cols = st.columns(4)
        for col, (m_icon, m_label, m_val, m_note) in zip(cols, metric_data[row_start:row_start+4]):
            with col:
                st.markdown(f'<div class="panel"><b>{m_icon} {m_label}</b><div style="font-size:1.5rem;font-weight:800;margin:.25rem 0">{m_val}</div><small class="muted">{m_note}</small></div>', unsafe_allow_html=True)

    st.markdown('### 🎯 Target progress')
    cur_avg = average_pct if average_pct is not None else 0.0
    st.caption(f'Current average {cur_avg:.1f}% · target 80%')
    st.progress(min(cur_avg / 80, 1.0))

    st.markdown('### 📝 Assignments')
    if st.session_state.assignments:
        for i, a in enumerate(st.session_state.assignments):
            left, right = st.columns([5, 1])
            left.markdown(f"**{a['subject']}** · {a['title']}  \n<small>{a.get('due') or 'No due date'}</small>", unsafe_allow_html=True)
            if a.get('done'): right.caption('Completed')
            elif right.button('Done', key=f'dashboard_done_{i}'):
                st.session_state.assignments[i]['done'] = True; record_activity(); st.rerun()
    with st.expander('＋ Add an assignment'):
        with st.form('add_assignment'):
            sub = st.text_input('Subject'); title = st.text_input('Assignment title'); due = st.text_input('Due date (optional)')
            if st.form_submit_button('Add assignment') and sub.strip() and title.strip():
                st.session_state.assignments.append({'subject': sub.strip(), 'title': title.strip(), 'due': due.strip() or 'Not set', 'done': False}); st.rerun()

elif page=='Study Planner':
    page_header('Study Planner','Build a realistic study schedule around your subject, deadline, and available time.','📅')
    with st.container(border=True):
        with st.form('planner_form'):
            subject=st.text_input('Subject or goal'); topics=st.text_area('Topics to cover', height=130)
            days=st.slider('Days available',1,30,7); hours=st.slider('Study time per day (hours)',1,8,2)
            go=st.form_submit_button('Create my study plan',use_container_width=True)
    if go:
        if not subject.strip() or not topics.strip(): st.warning('Enter your subject and topics.')
        else:
            out,demo=ai_or_demo(f'Create a practical {days}-day plan for {subject}. Topics: {topics}. Available: {hours} hours/day.','## Study plan\n\n1. Divide topics into daily blocks.\n2. Practise active recall.\n3. Reserve the final day for review.')
            status(demo); st.markdown(out); record_activity()

elif page=='My Performance & Analytics':
    page_header('My Progress','Explore your real study time, quiz results, consistency and assignment completion.','📊')
    study_rows,quiz_rows=load_progress(st.session_state.username)
    today=date.today(); last7=[(today-timedelta(days=i)).isoformat() for i in range(6,-1,-1)]
    daily_minutes={d:0 for d in last7}
    for day_value,mins,_ in study_rows:
        if day_value in daily_minutes: daily_minutes[day_value]+=mins
    total_minutes=sum(int(r[1]) for r in study_rows); total_quizzes=len(quiz_rows)
    avg_score=(sum((r[1]/r[2]) for r in quiz_rows if r[2]) / max(1,len([r for r in quiz_rows if r[2]]))) if quiz_rows else 0
    a,b,c,d=st.columns(4)
    a.metric('Study streak',f'{streak()} days'); b.metric('Recorded study time',f'{total_minutes//60}h {total_minutes%60}m'); c.metric('Quiz attempts',total_quizzes); d.metric('Average quiz score',f'{avg_score*100:.0f}%' if quiz_rows else '—')
    st.markdown('### Weekly study activity')
    if any(daily_minutes.values()):
        fig,ax=plt.subplots(figsize=(10,3.2)); fig.patch.set_facecolor('#F8FAFC' if _theme_light else '#171431')
        ax.bar([datetime.strptime(x,'%Y-%m-%d').strftime('%a') for x in last7],[daily_minutes[x] for x in last7],color='#8B5CF6',width=.62)
        chart_style(ax); fig.tight_layout(); st.pyplot(fig,use_container_width=True); plt.close(fig)
    else:
        st.info('No focus sessions recorded yet. Use Focus Mode and record a completed session to start this graph.')

elif page=='Settings':
    page_header('Settings','Adjust the appearance and check the AI connection status.','⚙️')
    st.radio('Appearance',['Dark','Light'],key='theme_widget',horizontal=True,on_change=apply_theme_choice)
    _accent_to_dot = {'Blue':'🔵 Blue','Cyan':'🩵 Cyan','Purple':'🟣 Purple','Pink':'🩷 Pink'}
    if 'accent_dot_widget' not in st.session_state:
        st.session_state.accent_dot_widget = _accent_to_dot.get(st.session_state.accent_choice, '🔵 Blue')
    st.radio('Choose an accent colour', ['🔵 Blue', '🩵 Cyan', '🟣 Purple', '🩷 Pink'], key='accent_dot_widget', horizontal=True, label_visibility='collapsed', on_change=apply_accent_choice)
    if api_key(): st.success('GROQ_API_KEY detected.')
    else: st.warning('No GROQ_API_KEY detected.')

else:
    page_header(page, 'SmartStudy AI workspace module.', '✨')
    st.info('This workspace section is active; paste your remaining page branches from your original file here if you trimmed any.')

with st.popover('🤖',help='Open the full SmartStudy AI chat'):
    st.markdown('### SmartStudy AI')
    if st.button('Open AI Study Assistant',key='open_full_ai_chat',use_container_width=True):
        st.session_state.page='AI Study Assistant'; st.rerun()

st.markdown('<div class="footer">Built with Streamlit + AI · Verify important academic facts with your course material.</div>',unsafe_allow_html=True)
