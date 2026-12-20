import os, re, json, sqlite3, hashlib, secrets, urllib.parse, urllib.request, zipfile, base64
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
st.markdown(r'''<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');
:root{color-scheme:dark}.stApp{background:linear-gradient(135deg,#0F0C29 0%,#302B63 58%,#24243E 100%);color:#fff;font-family:'DM Sans',sans-serif}
.block-container{max-width:1440px;padding-top:1.25rem;padding-bottom:3rem}h1,h2,h3{font-family:'Space Grotesk',sans-serif!important;color:#fff!important}
p,li,label,.stMarkdown{color:#CBD5E1}.stCaption{color:#AEBBD0}[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"]{background:#14112E;border-right:1px solid #ffffff20}[data-testid="stSidebar"]>div{padding-top:1.2rem}
.brand{font:700 1.35rem 'Space Grotesk';color:#fff}.brand span{color:#22D3EE}.profile-chip{background:#ffffff10;border:1px solid #ffffff20;border-radius:15px;padding:12px;margin:14px 0}
.sidebar-label{font-size:.68rem;letter-spacing:1.8px;font-weight:800;color:#9CA3AF;margin:1rem 0 .45rem}
[data-testid="stSidebar"] .stButton>button{width:100%;text-align:left;justify-content:flex-start;border-radius:12px!important;min-height:2.7rem;background:#ffffff09!important;border:1px solid #ffffff12!important;color:#E5E7EB!important;font-weight:650!important;transition:all .25s ease}
[data-testid="stSidebar"] .stButton>button:hover{background:linear-gradient(105deg,#A855F7,#EC4899)!important;color:white!important;transform:translateX(3px);box-shadow:0 8px 22px #A855F744!important}
[data-testid="stSidebar"] .stButton>button[kind="primary"]{background:linear-gradient(105deg,#A855F7,#EC4899)!important;color:#fff!important;border-color:#E879F9!important;box-shadow:0 8px 24px #A855F744!important}
.stButton>button,.stDownloadButton>button,.stFormSubmitButton>button{border-radius:12px!important;background:linear-gradient(110deg,#4F46E5,#7C3AED)!important;color:white!important;border:1px solid #ffffff26!important;font-weight:700!important;transition:all .25s ease!important}
.stButton>button:hover,.stDownloadButton>button:hover,.stFormSubmitButton>button:hover{background:linear-gradient(110deg,#A855F7,#EC4899)!important;transform:translateY(-2px);box-shadow:0 10px 25px #7C3AED55!important}
.stTextInput input,.stTextArea textarea{border-radius:12px!important;background:#171431!important;color:white!important;border:1px solid #ffffff28!important}
div[data-baseweb="select"]>div{background:#171431;border-color:#ffffff30;border-radius:12px} [data-testid="stRadio"] label{color:#E5E7EB}
[data-testid="stExpander"]{background:#ffffff0b;border:1px solid #ffffff20;border-radius:15px}
.glass{background:linear-gradient(120deg,#4F46E5aa,#7C3AED88,#06B6D455);border:1px solid #ffffff2a;border-radius:20px;padding:1.25rem 1.4rem;box-shadow:0 15px 45px #09051f55}
.panel{background:#FFFFFF14;border:1px solid #FFFFFF20;border-radius:18px;padding:1.1rem 1.2rem;box-shadow:0 12px 34px #07051b35;transition:all .3s ease}.panel:hover{border-color:#22D3EE88;box-shadow:0 12px 34px #22D3EE18}
.tool-tile{background:#FFFFFF12;border:1px solid #FFFFFF20;border-radius:17px;padding:1rem;min-height:132px;transition:all .3s ease}.tool-tile:hover{transform:translateY(-4px);border-color:#22D3EE;box-shadow:0 12px 30px #22D3EE22}
.eyebrow{font-size:.72rem;letter-spacing:1.8px;color:#22D3EE;font-weight:800}.muted{color:#CBD5E1}.successbox{background:#064E3B55;border:1px solid #34D39977;border-radius:13px;padding:12px}.warnbox{background:#78350F55;border:1px solid #FBBF2477;border-radius:13px;padding:12px}
[data-testid="stProgressBar"]>div>div{background:linear-gradient(90deg,#22D3EE,#A855F7)}.footer{text-align:center;color:#94A3B8;border-top:1px solid #ffffff20;padding:1.5rem;margin-top:3rem;font-size:.82rem}
/* Fixed floating tutor — top-right */ div[data-testid="stPopover"]{position:fixed!important;right:22px!important;top:68px!important;bottom:auto!important;z-index:99999!important;width:54px!important;pointer-events:auto!important}
div[data-testid="stPopover"] button{position:relative!important;z-index:100000!important;pointer-events:auto!important;width:54px!important;height:54px!important;min-width:54px!important;border-radius:50%!important;padding:0!important;font-size:23px!important;background:linear-gradient(135deg,#7C3AED,#EC4899)!important;color:#fff!important;border:1px solid #ffffff66!important;box-shadow:0 0 0 0 #A855F766,0 8px 28px #0007!important;animation:botpulse 3s ease-in-out infinite}
@keyframes botpulse{0%,100%{transform:translateY(0);box-shadow:0 0 0 0 #A855F766,0 8px 28px #0007}50%{transform:translateY(-4px);box-shadow:0 0 0 9px #A855F722,0 8px 32px #A855F755}}
@media(max-width:700px){.block-container{padding-left:1rem;padding-right:1rem}div[data-testid="stPopover"]{right:12px!important;top:58px!important;bottom:auto!important}}
</style>''', unsafe_allow_html=True)

# -------------------- AI service --------------------
# Groq's current recommended replacement for the retired Llama 3.3 70B model.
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

def ai_assistant_reply(history, prompt, image_attachments=None, document_text=""):
    """Send text, extracted documents and optional images to Groq."""
    key = api_key()
    if not key:
        return None
    try:
        from groq import Groq
        client = Groq(api_key=key, timeout=60, max_retries=1)
        user_text = prompt.strip() or "Please explain the attached study material."
        if document_text:
            user_text += "\n\nAttached document text (extracted for context):\n" + document_text[:45000]
        content = [{"type": "text", "text": user_text}]
        for attachment in (image_attachments or [])[:4]:
            encoded = base64.b64encode(attachment["bytes"]).decode("ascii")
            content.append({
                "type": "image_url",
                "image_url": {"url": f'data:{attachment["mime"]};base64,{encoded}'}
            })
        messages = [{
            "role": "system",
            "content": (
                "You are SmartStudy AI, a helpful university study assistant. "
                "Answer the student's actual request, use attached documents and images "
                "when present, explain visual content carefully, and never claim to see "
                "an attachment that was not provided. Be accurate and admit uncertainty."
            )
        }]
        for role, message in history[-16:]:
            messages.append({"role": role, "content": message})
        messages.append({"role": "user", "content": content if len(content) > 1 else user_text})
        model = "meta-llama/llama-4-scout-17b-16e-instruct" if image_attachments else MODEL
        response = client.chat.completions.create(
            model=model, messages=messages, temperature=0.4, max_tokens=3500
        )
        return response.choices[0].message.content
    except Exception as exc:
        st.session_state.last_ai_error = str(exc)[:300]
        return None


def transcribe_assistant_audio(audio_bytes, filename="voice_message.wav"):
    """Transcribe a recorded voice message with Groq Whisper."""
    key = api_key()
    if not key:
        return None
    try:
        from groq import Groq
        client = Groq(api_key=key, timeout=60, max_retries=1)
        result = client.audio.transcriptions.create(
            file=(filename, audio_bytes),
            model="whisper-large-v3-turbo",
            response_format="text"
        )
        return result if isinstance(result, str) else getattr(result, "text", str(result))
    except Exception as exc:
        st.session_state.last_ai_error = str(exc)[:300]
        return None


def extract_assistant_document(upload):
    """Extract readable text from supported study documents."""
    name = upload.name.lower()
    raw = upload.getvalue()
    if len(raw) > 15 * 1024 * 1024:
        raise ValueError("This file is larger than the 15 MB limit.")
    if name.endswith(".txt"):
        return raw.decode("utf-8", errors="replace")
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(BytesIO(raw))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if name.endswith(".docx"):
        from docx import Document
        doc = Document(BytesIO(raw))
        return "\n".join(paragraph.text for paragraph in doc.paragraphs)
    raise ValueError("Supported study documents are PDF, DOCX and TXT.")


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
for k,v in {'logged':False,'auth_mode':'Login','theme':'Dark','page':'Dashboard','assignments':[], 'study_minutes':0,'activities':0,'quiz_history':[],'chat_history':[],'floating_chat':[],'flashcards':[],'quiz':None,'quiz_result':None,'last_topic':'','streak_days':[],'study_sessions':[],'picture_collection':[],'standalone_picture_results':[],'standalone_picture_term':''}.items():
    if k not in st.session_state:st.session_state[k]=v
# Keep the selected appearance separate from the Settings radio widget.
# Streamlit cleans up widget state when its page is not rendered, so the
# persistent `theme` value must never be the widget's own key.
if 'theme_widget' not in st.session_state:
    st.session_state.theme_widget = st.session_state.theme

def apply_theme_choice():
    st.session_state.theme = st.session_state.theme_widget
# Remove the old built-in example assignments from sessions created by earlier app versions.
_example_assignments=[{'subject':'Computer Science','title':'Data structures worksheet','due':'Tomorrow','done':False},{'subject':'Mathematics','title':'Calculus problem set','due':'Friday','done':False},{'subject':'English','title':'Research outline','due':'Next week','done':True}]
if st.session_state.get('assignments') == _example_assignments:
    st.session_state.assignments=[]
if st.session_state.theme=='Light':
    st.markdown(r'''<style>
    :root{color-scheme:light!important}
    .stApp{background:linear-gradient(135deg,#F8FAFC 0%,#F3E8FF 58%,#EDE9FE 100%)!important;color:#1E293B!important}
    h1,h2,h3,h4,h5,h6{color:#1E1B4B!important}
    p,li,label,.stMarkdown,[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"]{color:#334155!important}
    [data-testid="stCaptionContainer"] p,.stCaption{color:#64748B!important}
    .panel,.tool-tile{background:#FFFFFFE8!important;border-color:#C4B5FD!important;box-shadow:0 12px 32px #4C1D950D!important}
    .glass{background:linear-gradient(120deg,#C7D2FE,#E9D5FF,#CFFAFE)!important;border-color:#A78BFA!important}
    .eyebrow{color:#4338CA!important}.muted{color:#475569!important}
    .profile-chip{background:#fff!important;border-color:#DDD6FE!important;color:#312E81!important}
    [data-testid="stSidebar"]{background:#F5F3FF!important;border-right:1px solid #DDD6FE!important}
    [data-testid="stSidebar"] :is(p,span,label,div){color:#312E81}
    [data-testid="stSidebar"] .stButton>button{background:#FFFFFF!important;color:#312E81!important;border-color:#DDD6FE!important}
    [data-testid="stSidebar"] .stButton>button[kind="primary"]{background:linear-gradient(105deg,#7C3AED,#C026D3)!important;color:#fff!important}
    .stTextInput input,.stTextArea textarea,[data-baseweb="input"] input,[data-baseweb="textarea"] textarea{background:#fff!important;color:#1E293B!important;border-color:#C4B5FD!important}
    div[data-baseweb="select"]>div{background:#fff!important;border-color:#C4B5FD!important}
    div[data-baseweb="select"] span,div[data-baseweb="select"] input{color:#1E293B!important}
    [data-testid="stRadio"] label,[data-testid="stCheckbox"] label,[data-testid="stMultiSelect"] label{color:#334155!important}
    [data-testid="stExpander"]{background:#FFFFFFD9!important;border:1px solid #DDD6FE!important}
    [data-testid="stExpander"] summary,[data-testid="stExpander"] summary p{color:#312E81!important}
    [data-testid="stMetric"]{background:#FFFFFFB8;border:1px solid #DDD6FE;border-radius:14px;padding:10px}
    [data-testid="stMetricLabel"],[data-testid="stMetricValue"],[data-testid="stMetricDelta"]{color:#1E293B!important}
    [data-testid="stDataFrame"],[data-testid="stTable"]{background:#fff!important;color:#1E293B!important}
    [data-testid="stPlotlyChart"] text,[data-testid="stVegaLiteChart"] text,[data-testid="stArrowVegaLiteChart"] text{fill:#334155!important;color:#334155!important}
    [data-testid="stCodeBlock"]{background:#F1F5F9!important;color:#1E293B!important}
    [data-testid="stAlert"] p{color:inherit!important}
    .footer{color:#64748B!important;border-color:#DDD6FE!important}
    div[data-testid="stPopover"] button{color:#fff!important}

    /* Complete light palette: override Streamlit and BaseWeb dark surfaces */
    :root{color-scheme:light!important;--ss-ink:#1E1B4B;--ss-text:#334155;--ss-muted:#64748B;--ss-border:#DDD6FE;--ss-surface:#FFFFFF;--ss-soft:#F5F3FF}
    html,body,[data-testid="stAppViewContainer"],[data-testid="stMain"],.main,.block-container{color:#334155!important}
    [data-testid="stHeader"],[data-testid="stToolbar"]{background:rgba(248,250,252,.88)!important}
    [data-testid="stSidebar"]>div{background:#F5F3FF!important}
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"], [data-testid="stSidebar"] .stCaption{color:#475569!important}
    [data-testid="stSidebar"] .sidebar-label{color:#64748B!important}
    [data-testid="stSidebar"] .brand{color:#1E1B4B!important}
    [data-testid="stSidebar"] .profile-chip span{color:#64748B!important}
    [data-testid="stSidebar"] .stButton>button:not([kind="primary"]){background:#FFFFFF!important;color:#312E81!important;border:1px solid #DDD6FE!important}
    [data-testid="stSidebar"] .stButton>button:hover{background:#EDE9FE!important;color:#4C1D95!important;border-color:#C4B5FD!important}
    .stButton>button,.stDownloadButton>button,.stFormSubmitButton>button{background:linear-gradient(110deg,#6D28D9,#9333EA)!important;color:#fff!important;border:1px solid #7C3AED!important}
    .stButton>button:hover,.stDownloadButton>button:hover,.stFormSubmitButton>button:hover{background:linear-gradient(110deg,#5B21B6,#7E22CE)!important;box-shadow:0 8px 22px #6D28D922!important}
    input,textarea,[data-baseweb="input"] input,[data-baseweb="textarea"] textarea,[data-baseweb="select"] input{background:#FFFFFF!important;color:#1E293B!important;border-color:#C4B5FD!important;caret-color:#6D28D9!important}
    input::placeholder,textarea::placeholder{color:#94A3B8!important;opacity:1!important}
    div[data-baseweb="select"]>div,[data-baseweb="datepicker"]>div,[data-baseweb="timepicker"]>div{background:#FFFFFF!important;border-color:#C4B5FD!important;color:#1E293B!important}
    [data-baseweb="popover"],[data-baseweb="menu"],[role="listbox"],[data-testid="stPopover"] [data-testid="stPopoverContent"], [data-testid="stDialog"]{background:#FFFFFF!important;color:#1E293B!important;border:1px solid #DDD6FE!important;box-shadow:0 14px 38px #312E811A!important}
    [role="option"],[role="menuitem"],[data-baseweb="menu"] li{background:#FFFFFF!important;color:#334155!important}
    [role="option"]:hover,[role="menuitem"]:hover,[data-baseweb="menu"] li:hover{background:#F3E8FF!important;color:#4C1D95!important}
    [data-testid="stRadio"] label,[data-testid="stCheckbox"] label,[data-testid="stToggle"] label,[data-testid="stMultiSelect"] label,[data-testid="stSelectbox"] label,[data-testid="stSlider"] label,[data-testid="stDateInput"] label,[data-testid="stTimeInput"] label{color:#334155!important}
    [data-testid="stRadio"] [role="radiogroup"] label,[data-testid="stCheckbox"] label p{color:#334155!important}
    [data-testid="stExpander"], [data-testid="stForm"], [data-testid="stVerticalBlockBorderWrapper"]>div{background:#FFFFFF!important;border-color:#E2D9F8!important}
    [data-testid="stExpander"] summary,[data-testid="stExpander"] summary *,[data-testid="stExpander"] details{color:#312E81!important}
    [data-testid="stMetric"],[data-testid="stMetric"]>div{background:#FFFFFF!important;border-color:#DDD6FE!important}
    [data-testid="stMetricLabel"],[data-testid="stMetricValue"],[data-testid="stMetricDelta"]{color:#1E293B!important}
    [data-testid="stAlert"],[data-testid="stNotification"],[data-testid="stStatusWidget"]{background:#FFFFFF!important;color:#334155!important;border-color:#DDD6FE!important}
    [data-testid="stAlert"] p,[data-testid="stAlert"] div{color:#334155!important}
    [data-testid="stChatMessage"]{background:#FFFFFF!important;border:1px solid #E9D5FF!important;border-radius:14px!important}
    [data-testid="stChatMessage"] p,[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"]{color:#334155!important}
    [data-testid="stChatInput"] textarea{background:#FFFFFF!important;color:#1E293B!important}
    [data-testid="stFileUploader"],[data-testid="stCameraInput"]{background:#FFFFFF!important;border:1px dashed #C4B5FD!important;border-radius:14px!important}
    [data-testid="stFileUploader"] section,[data-testid="stFileUploader"] small,[data-testid="stFileUploader"] span{color:#475569!important}
    [data-testid="stDataFrame"],[data-testid="stTable"],[data-testid="stDataEditor"]{background:#FFFFFF!important;color:#334155!important}
    [data-testid="stDataFrame"] *,[data-testid="stDataEditor"] *{color:#334155!important}
    [data-testid="stCodeBlock"],[data-testid="stCode"]{background:#F1F5F9!important;color:#1E293B!important;border:1px solid #E2E8F0!important}
    pre,code{color:#334155!important}
    a{color:#6D28D9!important}
    hr{border-color:#E2D9F8!important}
    [data-testid="stTabs"] button{color:#64748B!important}
    [data-testid="stTabs"] button[aria-selected="true"]{color:#6D28D9!important;border-bottom-color:#7C3AED!important}
    [data-testid="stProgressBar"]>div{background:#EDE9FE!important}
    [data-testid="stProgressBar"]>div>div{background:linear-gradient(90deg,#7C3AED,#C026D3)!important}
    .glass{color:#312E81!important;box-shadow:0 12px 30px #4C1D9512!important}
    .glass h1,.glass h2,.glass h3,.glass p,.glass span,.glass b{color:#312E81!important}
    .panel,.tool-tile{color:#334155!important}
    .panel h1,.panel h2,.panel h3,.panel h4,.panel b,.tool-tile b{color:#1E1B4B!important}
    .panel p,.tool-tile p{color:#475569!important}
    .successbox{background:#ECFDF5!important;border:1px solid #A7F3D0!important;color:#065F46!important}
    .warnbox{background:#FFFBEB!important;border:1px solid #FDE68A!important;color:#92400E!important}
    .successbox *{color:#065F46!important}.warnbox *{color:#92400E!important}
    .footer{color:#64748B!important}
    /* Keep the floating AI tutor vivid and legible in either appearance */
    div[data-testid="stPopover"] button{background:linear-gradient(135deg,#7C3AED,#EC4899)!important;color:#fff!important}
    </style>''',unsafe_allow_html=True)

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
    st.markdown(f'<div class="glass"><div class="eyebrow">SMARTSTUDY AI WORKSPACE</div><h1 style="margin:.3rem 0">{icon} {title}</h1><p style="margin:0">{subtitle}</p></div>',unsafe_allow_html=True)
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

def search_commons_images(query, limit=8):
    """Search Wikimedia Commons for reusable educational reference images."""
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
            "license_url": plain("LicenseUrl", "Not provided"),
        })
    return results

def download_commons_image(item):
    """Download a Commons result only when the user explicitly adds it."""
    image_url = item.get('image', '')
    if not image_url.startswith('https://upload.wikimedia.org/'):
        raise ValueError('The image URL was not a trusted Wikimedia upload URL.')
    request = urllib.request.Request(image_url, headers={"User-Agent": "SmartStudyAI/1.0 (educational image collection)"})
    with urllib.request.urlopen(request, timeout=20) as response:
        data = response.read(15 * 1024 * 1024 + 1)
        content_type = response.headers.get('Content-Type', '').split(';')[0].lower()
    if len(data) > 15 * 1024 * 1024:
        raise ValueError('This image is larger than the 15 MB collection limit.')
    if content_type not in ('image/jpeg', 'image/png', 'image/webp', 'image/gif', 'image/tiff'):
        raise ValueError('The image source did not return a supported image file.')
    return data, content_type

def render_topic_diagram(markdown_text, title, style='Mind map'):
    """Turn a nested AI outline into a downloadable NetworkX diagram."""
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
        if not match:
            continue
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
        # Arrange the outline as a readable top-to-bottom process.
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
    text_color='#FFFFFF' if st.session_state.theme=='Dark' else '#312E81'
    if style=='Flowchart': text_color='#312E81'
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

def make_quiz(topic,level,count):
    prompt=f'''Create exactly {count} high-quality university multiple-choice questions on {topic}, difficulty {level}. Return ONLY JSON: {{"questions":[{{"question":"...","options":["A...","B...","C...","D..."],"answer":0,"correct_concept":"...","why_wrong":"Explain why a typical incorrect choice is wrong in a kind teaching tone.","explanation":"Explain why the correct answer is correct.","topic":"{topic}","revise_topic":"specific subtopic to revise"}}]}}. answer must be zero-based integer. All four options plausible; exactly one correct. Avoid ambiguity.'''
    raw=ai(prompt);demo=not bool(raw);qs=parse_quiz(raw,topic,count) if raw else None
    if not qs:qs=fallback_quiz(topic,count);demo=True
    return qs,demo

# -------------------- Navigation --------------------
# Keep every destination at one level: no expandable menus or nested options.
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
all_pages = [label for _, label in menu_items] + [
    "Student Profile", "My Performance & Analytics", "Settings"]
if st.session_state.page not in all_pages:
    st.session_state.page = "Dashboard"

with st.sidebar:
    st.markdown('<div class="brand">🎓 SmartStudy <span>AI</span></div><div style="font-size:.78rem;color:#A5B4FC">Intelligent learning platform</div>',unsafe_allow_html=True)
    st.markdown(f'<div class="profile-chip"><b>👩‍🎓 {st.session_state.full_name}</b><br><span style="font-size:.78rem;color:#A5B4FC">University Student</span></div>',unsafe_allow_html=True)
    st.markdown('<div class="sidebar-label">YOUR WORKSPACE</div>',unsafe_allow_html=True)
    for icon, label in menu_items:
        if st.button(f"{icon}  {label}", key="nav_"+label, use_container_width=True,
                     type="primary" if st.session_state.page==label else "secondary"):
            st.session_state.page=label
            st.rerun()
    if st.button("📊  My Progress",key="nav_MyProgress",use_container_width=True,
                 type="primary" if st.session_state.page=="My Performance & Analytics" else "secondary"):
        st.session_state.page="My Performance & Analytics"
        st.rerun()
    if st.button("👤  Student Profile",key="nav_Profile",use_container_width=True,
                 type="primary" if st.session_state.page=="Student Profile" else "secondary"):
        st.session_state.page="Student Profile"
        st.rerun()
    st.markdown('---')
    if st.button("⚙️  Settings",key="nav_Settings",use_container_width=True,
                 type="primary" if st.session_state.page=="Settings" else "secondary"):
        st.session_state.page="Settings"
        st.rerun()
    if st.button('↪ Log out',key='sidebar_logout',use_container_width=True):
        st.session_state.logged=False
        st.session_state.auth_mode='Login'
        st.rerun()

page=st.session_state.page
if page in ("Question Bank", "Quiz Generator", "Exam Paper Generator"):
    page = "Practice & Exams"
    st.session_state.page = page

# -------------------- Dashboard --------------------
if page=='Dashboard':
    page_header(f'Welcome, {st.session_state.full_name.split()[0]}!','A simple space to learn, practise, and stay organised.','🎓')
    st.markdown('### What would you like to do?')
    quick_actions=[
        ('🤖','Ask AI','Get help with a question.','AI Study Assistant'),
        ('📝','Create notes','Turn a topic into clear study notes.','AI Notes Generator'),
        ('❓','Practise','Generate questions and test yourself.','Practice & Exams'),
    ]
    action_cols=st.columns(3)
    for col,(icon,title,description,destination) in zip(action_cols,quick_actions):
        with col:
            st.markdown(f'<div class="tool-tile"><div style="font-size:1.6rem">{icon}</div><b>{title}</b><p style="font-size:.83rem">{description}</p></div>',unsafe_allow_html=True)
            if st.button(f'Open {title}',key=f'dashboard_{destination}',use_container_width=True):
                st.session_state.page=destination
                st.rerun()

    st.markdown('### Your activity')
    dashboard_study,dashboard_quizzes=load_progress(st.session_state.username)
    dashboard_minutes=sum(int(row[1]) for row in dashboard_study)
    m1,m2,m3=st.columns(3)
    m1.metric('Focus time',f"{dashboard_minutes} min")
    m2.metric('Quiz attempts',len(dashboard_quizzes))
    m3.metric('Assignments',len(st.session_state.assignments))
    if not dashboard_minutes and not dashboard_quizzes and not st.session_state.assignments:
        st.caption('Your dashboard starts at zero. Your real activity will appear here as you use the app.')

    st.markdown('### Assignments')
    if st.session_state.assignments:
        for i,a in enumerate(st.session_state.assignments):
            left,right=st.columns([5,1])
            left.markdown(f"**{a['subject']}** · {a['title']}  \n<small>{a.get('due') or 'No due date'}</small>",unsafe_allow_html=True)
            if a.get('done'):
                right.caption('Completed')
            elif right.button('Done',key=f'dashboard_done_{i}'):
                st.session_state.assignments[i]['done']=True
                record_activity()
                st.rerun()
    else:
        st.caption('No assignments added yet.')
    with st.expander('＋ Add an assignment'):
        with st.form('add_assignment'):
            sub=st.text_input('Subject')
            title=st.text_input('Assignment title')
            due=st.text_input('Due date (optional)',placeholder='e.g. 24 December')
            ok=st.form_submit_button('Add assignment')
        if ok:
            if sub.strip() and title.strip():
                st.session_state.assignments.append({'subject':sub.strip(),'title':title.strip(),'due':due.strip() or 'Not set','done':False})
                st.success('Assignment added.')
                st.rerun()
            else:
                st.warning('Enter both a subject and assignment title.')

    st.markdown('### More study tools')
    st.caption('All your existing tools are still available in the left menu.')

# -------------------- Student profile --------------------
elif page=='Student Profile':
    page_header('Student Profile','Manage your learning identity and study preferences.','👤')
    with st.container(border=True):
        st.text_input('Full name',value=st.session_state.full_name,disabled=True);st.text_input('Username',value=st.session_state.username,disabled=True)
        st.info('Your account is stored in the app database. Passwords are stored as salted PBKDF2 hashes.')
    st.markdown('### Learning snapshot')
    profile_study,profile_quizzes=load_progress(st.session_state.username)
    profile_minutes=sum(int(row[1]) for row in profile_study)
    x,y,z=st.columns(3);x.metric('Activities',st.session_state.activities);y.metric('Quiz attempts',len(profile_quizzes));z.metric('Focus minutes',profile_minutes)

# -------------------- Add Pictures --------------------
elif page=='Add Pictures':
    page_header('Add Pictures','Build a reusable collection of real educational visuals for your study materials.','🖼️')
    st.markdown('''<style>
    .picture-card{background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.18);border-radius:18px;padding:14px;margin:5px 0 14px;transition:transform .22s ease,box-shadow .22s ease,border-color .22s ease}
    .picture-card:hover{transform:translateY(-3px);border-color:#22D3EE;box-shadow:0 12px 28px rgba(34,211,238,.14)}
    .picture-meta{font-size:.82rem;opacity:.86;line-height:1.5;overflow-wrap:anywhere}
    [data-testid="stImage"] img{border-radius:13px}
    @media(max-width:650px){.picture-card{padding:10px}}
    </style>''',unsafe_allow_html=True)

    st.markdown('''<div class="panel"><b>✨ Your picture workspace</b><p class="muted" style="margin:.35rem 0 0">Upload your own files or search Wikimedia Commons. Add any number of images to the collection below, remove them whenever you like, and export the collection as a ZIP for your notes.</p></div>''',unsafe_allow_html=True)

    search_tab, upload_tab = st.tabs(['🔎 Search educational pictures','⬆️ Upload your pictures'])
    with search_tab:
        st.markdown('### Find real educational images')
        st.caption('Searches Wikimedia Commons. Source, creator and licence details are shown when the provider supplies them.')
        with st.form('standalone_picture_search_form'):
            picture_query=st.text_input('What picture are you looking for?',key='standalone_picture_query',placeholder='e.g. cell structure, photosynthesis, computer network topology')
            search_submit=st.form_submit_button('🔎 Search pictures',use_container_width=True)
        if search_submit:
            if not picture_query.strip():
                st.warning('Enter a topic or picture description first.')
            else:
                try:
                    with st.spinner('Searching Wikimedia Commons…'):
                        found=search_commons_images(picture_query.strip(),limit=12)
                    st.session_state.standalone_picture_results=found
                    st.session_state.standalone_picture_term=picture_query.strip()
                    if not found: st.info('No matching pictures were found. Try a different phrase, or use fewer keywords.')
                except Exception as e:
                    st.error('Picture search is temporarily unavailable. Check your internet connection and try again.')
                    st.caption(str(e)[:220])
        results=st.session_state.get('standalone_picture_results',[])
        if results:
            st.markdown('#### Results for: '+st.session_state.get('standalone_picture_term',''))
            cols=st.columns(2)
            for idx,item in enumerate(results):
                with cols[idx%2]:
                    st.markdown('<div class="picture-card">',unsafe_allow_html=True)
                    try:
                        st.image(item['image'],use_container_width=True)
                    except Exception:
                        st.warning('Preview unavailable for this result. Open the source page to inspect it.')
                    st.markdown('**'+item.get('title','Educational image')+'**')
                    st.markdown('<div class="picture-meta">Creator: '+item.get('artist','Not specified')+'<br>Licence: '+item.get('license','Check source page')+'</div>',unsafe_allow_html=True)
                    st.markdown('[View source page]('+item.get('page','https://commons.wikimedia.org/')+')')
                    if item.get('license_url') and item['license_url']!='Not provided':
                        st.markdown('[View licence details]('+item['license_url']+')')
                    if st.button('＋ Add to study materials',key='add_commons_picture_'+str(idx),use_container_width=True):
                        try:
                            with st.spinner('Adding image to your collection…'):
                                image_bytes,mime=download_commons_image(item)
                            digest_value=hashlib.sha256(image_bytes).hexdigest()
                            if any(x.get('sha256')==digest_value for x in st.session_state.picture_collection):
                                st.info('This picture is already in your collection.')
                            else:
                                ext={'image/jpeg':'jpg','image/png':'png','image/webp':'webp','image/gif':'gif','image/tiff':'tif'}.get(mime,'img')
                                st.session_state.picture_collection.append({'name':re.sub(r'[^A-Za-z0-9._-]+','_',item.get('title','commons_image'))[:70]+'.'+ext,'bytes':image_bytes,'mime':mime,'origin':'Wikimedia Commons','source':item.get('page',''),'artist':item.get('artist','Not specified'),'license':item.get('license','Check source page'),'license_url':item.get('license_url',''),'sha256':digest_value})
                                st.success('Picture added to your study materials.')
                        except Exception as e:
                            st.error('This picture could not be added. Try another result or open its source page.')
                            st.caption(str(e)[:200])
                    st.markdown('</div>',unsafe_allow_html=True)

    with upload_tab:
        st.markdown('### Upload your own images')
        st.caption('Accepted formats: PNG, JPG, JPEG and WEBP. Files are kept in this active app session; they are not uploaded to a permanent server or database.')
        uploaded_pictures=st.file_uploader('Choose one or more image files',type=['png','jpg','jpeg','webp'],accept_multiple_files=True,key='standalone_picture_upload')
        if uploaded_pictures:
            preview_cols=st.columns(2)
            for idx,up in enumerate(uploaded_pictures):
                with preview_cols[idx%2]:
                    try: st.image(up,caption=up.name,use_container_width=True)
                    except Exception: st.warning(f'Could not preview {up.name}. The file may be damaged.')
            if st.button('＋ Add selected uploads to study materials',key='commit_picture_uploads',use_container_width=True):
                added=0; skipped=0
                for up in uploaded_pictures:
                    try:
                        data=up.getvalue()
                        if not data: raise ValueError('The selected file is empty.')
                        if len(data)>15*1024*1024: raise ValueError('File exceeds the 15 MB per-image limit.')
                        from PIL import Image
                        with Image.open(BytesIO(data)) as im:
                            im.verify()
                            fmt=(im.format or '').upper()
                        mime={'PNG':'image/png','JPEG':'image/jpeg','WEBP':'image/webp'}.get(fmt)
                        if not mime: raise ValueError('Only PNG, JPG, JPEG and WEBP image content is accepted.')
                        digest_value=hashlib.sha256(data).hexdigest()
                        if any(x.get('sha256')==digest_value for x in st.session_state.picture_collection):
                            skipped+=1;continue
                        st.session_state.picture_collection.append({'name':up.name,'bytes':data,'mime':mime,'origin':'Uploaded by you','source':'','artist':'You / not specified','license':'User supplied — confirm you have reuse rights','license_url':'','sha256':digest_value})
                        added+=1
                    except Exception as e:
                        st.error(f'{up.name}: {str(e)[:180]}')
                if added: st.success(f'{added} picture(s) added to your study materials.')
                if skipped: st.info(f'{skipped} duplicate picture(s) were skipped.')
                if added or skipped: st.rerun()

    st.markdown('---')
    collection=st.session_state.get('picture_collection',[])
    st.markdown(f'### 📚 Your study materials · {len(collection)} picture(s)')
    if not collection:
        st.info('Your collection is empty. Search for an educational picture or upload your own, then choose “Add to study materials”.')
    else:
        for idx,item in enumerate(collection):
            left,right=st.columns([1,2])
            with left:
                try: st.image(item['bytes'],use_container_width=True)
                except Exception: st.warning('Saved image preview is unavailable.')
            with right:
                st.markdown('**'+item.get('name','Study picture')+'**')
                st.caption(item.get('origin','Added image')+' · '+item.get('mime','image'))
                st.caption('Creator: '+item.get('artist','Not specified')+' · Licence: '+item.get('license','Not specified'))
                if item.get('source'): st.markdown('[Open original source]('+item['source']+')')
                if item.get('license_url'): st.markdown('[Licence details]('+item['license_url']+')')
                if st.button('🗑️ Remove picture',key='remove_study_picture_'+str(idx)):
                    st.session_state.picture_collection.pop(idx)
                    st.rerun()
        zip_buffer=BytesIO()
        try:
            with zipfile.ZipFile(zip_buffer,'w',zipfile.ZIP_DEFLATED) as archive:
                attribution=['SmartStudy AI — Picture collection','', 'Check each source and licence before reusing externally.','']
                for idx,item in enumerate(collection,1):
                    filename=item.get('name') or f'study_picture_{idx}.img'
                    archive.writestr(f'images/{idx:02d}_{filename}',item['bytes'])
                    attribution.extend([f"Image: {filename}",f"Origin: {item.get('origin','')}",f"Creator: {item.get('artist','')}",f"Licence: {item.get('license','')}",f"Source: {item.get('source','')}",f"Licence details: {item.get('license_url','')}",''])
                archive.writestr('ATTRIBUTION.txt','\n'.join(attribution))
            st.download_button('⬇️ Download all study pictures (ZIP)',data=zip_buffer.getvalue(),file_name='smartstudy_picture_collection.zip',mime='application/zip',use_container_width=True)
        except Exception as e:
            st.error('The picture collection could not be prepared for download. '+str(e)[:160])
    st.caption('Collection lifetime: pictures remain available while this Streamlit session is active. Download the ZIP to keep a copy outside the app.')


# -------------------- AI Study Assistant --------------------
elif page=='AI Study Assistant':
    page_header('AI Study Assistant','Chat with your study companion. Attach documents, photos or a voice message.','🤖')
    top_left, top_right = st.columns([5, 1])
    with top_left:
        st.caption('Ask questions, upload lecture material, or record a voice message. Your chat remains available during this app session.')
    with top_right:
        if st.button('＋ New chat', key='new_main_chat', use_container_width=True):
            st.session_state.chat_history = []
            st.session_state.assistant_draft_version = st.session_state.get('assistant_draft_version', 0) + 1
            st.session_state.assistant_upload_version = st.session_state.get('assistant_upload_version', 0) + 1
            st.rerun()

    if not st.session_state.chat_history:
        st.markdown('''<div class="glass" style="max-width:850px;margin:1.2rem auto;text-align:center;padding:1.8rem">
        <div style="font-size:2.5rem">🤖</div><h2 style="margin:.4rem 0">How can I help you study today?</h2>
        <p style="margin:0">Type a question, attach your lecture material, share a photo from your gallery, or record your voice.</p></div>''', unsafe_allow_html=True)

    for msg_idx, (who, msg) in enumerate(st.session_state.chat_history):
        with st.chat_message(who, avatar='🧑‍🎓' if who == 'user' else '🤖'):
            st.markdown(msg)
            if who == 'assistant' and st.button('🔊 Read aloud', key=f'read_ai_reply_{msg_idx}'):
                import streamlit.components.v1 as components
                components.html(
                    '<script>const utterance = new SpeechSynthesisUtterance('
                    + json.dumps(msg) +
                    '); window.speechSynthesis.cancel(); window.speechSynthesis.speak(utterance);</script>',
                    height=0
                )

    st.markdown('---')
    st.markdown('### Your message')
    upload_version = st.session_state.get('assistant_upload_version', 0)
    upload_key = f'assistant_files_{upload_version}'
    uploads = st.file_uploader(
        '📎 Attach study files or photos from your device/gallery',
        type=['pdf', 'docx', 'txt', 'png', 'jpg', 'jpeg', 'webp'],
        accept_multiple_files=True,
        key=upload_key,
        help='Supported: PDF, DOCX, TXT, PNG, JPG, JPEG and WEBP. Up to 15 MB per file.'
    )
    if uploads:
        preview_cols = st.columns(min(3, len(uploads)))
        for idx, item in enumerate(uploads):
            with preview_cols[idx % len(preview_cols)]:
                if item.type and item.type.startswith('image/'):
                    st.image(item, caption=item.name, use_container_width=True)
                else:
                    st.markdown(f'<div class="tool-tile">📄<br><b>{item.name}</b><br><small>{item.size/1024:.0f} KB</small></div>',
                                unsafe_allow_html=True)

    draft_version = st.session_state.get('assistant_draft_version', 0)
    draft_key = f'assistant_draft_{draft_version}'
    voice_col, voice_help = st.columns([2, 3])
    with voice_col:
        voice_recording = st.audio_input('🎙️ Record a voice message', key='assistant_voice_input')
    with voice_help:
        st.caption('Record your question using your microphone. SmartStudy AI will transcribe it and add the words to your message.')
    if voice_recording:
        st.audio(voice_recording)
        if st.button('🎧 Transcribe voice to message', key='transcribe_assistant_voice'):
            if not api_key():
                st.error('Voice transcription needs a working GROQ_API_KEY in your app secrets.')
            else:
                with st.spinner('Transcribing your voice…'):
                    transcript = transcribe_assistant_audio(voice_recording.getvalue())
                if transcript:
                    current_draft = st.session_state.get(draft_key, '')
                    st.session_state[draft_key] = (current_draft + '\n' + transcript).strip()
                    st.success('Voice message transcribed. You can edit it before sending.')
                    st.rerun()
                else:
                    st.error('Voice transcription failed. Check your Groq connection and try recording again.')

    draft = st.text_area(
        'Message SmartStudy AI',
        key=draft_key,
        height=110,
        placeholder='Ask a question, describe what you need, or add a prompt for your attachments…'
    )
    send_col, clear_col = st.columns([3, 1])
    with send_col:
        send_message = st.button('➤ Send message', key='send_assistant_message', use_container_width=True)
    with clear_col:
        clear_message = st.button('Clear', key='clear_assistant_composer', use_container_width=True)

    if clear_message:
        st.session_state.assistant_draft_version = draft_version + 1
        st.session_state.assistant_upload_version = upload_version + 1
        st.rerun()

    if send_message:
        if not (draft.strip() or uploads):
            st.warning('Write a message or attach at least one file before sending.')
        elif not api_key():
            st.error('Live AI is not connected. Add GROQ_API_KEY in Streamlit Cloud → Manage app → Settings → Secrets.')
        else:
            image_attachments = []
            extracted_documents = []
            attachment_labels = []
            for uploaded in (uploads or []):
                try:
                    data = uploaded.getvalue()
                    if not data:
                        raise ValueError('The file is empty.')
                    if len(data) > 15 * 1024 * 1024:
                        raise ValueError('The file exceeds the 15 MB limit.')
                    lower_name = uploaded.name.lower()
                    if lower_name.endswith(('.png', '.jpg', '.jpeg', '.webp')):
                        from PIL import Image
                        with Image.open(BytesIO(data)) as image_file:
                            image_file.verify()
                        mime = {'png':'image/png', 'jpg':'image/jpeg', 'jpeg':'image/jpeg', 'webp':'image/webp'}[lower_name.rsplit('.', 1)[-1]]
                        image_attachments.append({'name': uploaded.name, 'bytes': data, 'mime': mime})
                        attachment_labels.append('🖼️ ' + uploaded.name)
                    else:
                        extracted = extract_assistant_document(uploaded)
                        if not extracted.strip():
                            raise ValueError('No readable text could be extracted from this document.')
                        extracted_documents.append(f'--- {uploaded.name} ---\n{extracted[:18000]}')
                        attachment_labels.append('📄 ' + uploaded.name)
                except Exception as exc:
                    st.error(f'{uploaded.name}: {str(exc)[:180]}')
            if uploads and len(attachment_labels) == 0:
                st.warning('No attachment could be read. Please correct the file or send a text-only message.')
            else:
                display_text = draft.strip()
                if attachment_labels:
                    display_text = (display_text + '\n\n' if display_text else '') + 'Attachments: ' + ', '.join(attachment_labels)
                st.session_state.chat_history.append(('user', display_text or 'Please explain the attached study material.'))
                with st.spinner('SmartStudy AI is reviewing your message…'):
                    answer = ai_assistant_reply(
                        st.session_state.chat_history[:-1],
                        draft.strip(),
                        image_attachments=image_attachments,
                        document_text='\n\n'.join(extracted_documents)
                    )
                if answer:
                    st.session_state.chat_history.append(('assistant', answer))
                else:
                    err = st.session_state.get('last_ai_error', '')
                    if image_attachments:
                        message = ('I could not analyse the attached image with the configured Groq vision model. '
                                   'Check that your Groq account has access to the vision model, then try again.')
                    else:
                        message = 'I could not get a response from Groq. Check your API key, model access and connection in Settings.'
                    if err:
                        message += '\n\nTechnical detail: ' + err
                    st.session_state.chat_history.append(('assistant', message))
                st.session_state.assistant_draft_version = draft_version + 1
                st.session_state.assistant_upload_version = upload_version + 1
                st.rerun()

    st.caption('Supported attachments: PDF, DOCX, TXT and gallery images (PNG/JPG/JPEG/WEBP). Voice messages are transcribed with Groq Whisper; the assistant replies in text.')

# -------------------- AI notes generator --------------------
elif page=='AI Notes Generator':
    page_header('AI Notes Generator','Create organised, exam-ready notes from any topic or paste your lecture text for a structured rewrite.','📚')
    mode=st.radio('Create notes from',['A topic','My pasted text'],horizontal=True)
    if mode=='A topic':
        topic,level=topic_controls('notes_topic')
        style=st.selectbox('Notes format',['Detailed university notes','Concise revision notes','Exam-focused notes','Beginner-friendly notes'])
        source=''
    else:
        topic='Pasted lecture material';level=st.selectbox('Explanation level',['Easy','Medium','Advanced'],key='pasted_notes_level');style=st.selectbox('Notes format',['Detailed university notes','Concise revision notes','Exam-focused notes','Beginner-friendly notes'],key='pasted_notes_style')
        source=st.text_area('Paste your lecture notes, textbook extract, or class material',height=180)
    if st.button('Generate proper study notes',use_container_width=True):
        if mode=='A topic' and not topic.strip():st.warning('Enter a topic first.')
        elif mode=='My pasted text' and not source.strip():st.warning('Paste your material first.')
        else:
            with st.spinner('Organising your study notes...'):
                prompt=f'Create {style} at {level} level. Topic: {topic}. Include a clear title, learning objectives, definitions, detailed headings and subheadings, step-by-step explanations, examples, important terms, common misconceptions, a quick recap, and 5 review questions. Do not invent citations. Source material if supplied: {source[:20000]}'
                out,demo=ai_or_demo(prompt,demo_summary(topic)+'\n\n### Important terms\n- Add the definitions from your course material.\n\n### Review questions\n1. What is the main idea?\n2. What are its key components?')
            status(demo);st.markdown(out);record_activity()

# -------------------- PDF Notes Reader --------------------
elif page=='PDF Notes Reader':
    page_header('PDF Notes Reader','Upload lecture material and turn it into summaries, detailed notes, key terms, questions, and revision guides.','📄')
    uploaded=st.file_uploader('Upload a text-based PDF',type=['pdf'])
    if uploaded:
        try:
            from pypdf import PdfReader
            reader=PdfReader(uploaded);pdf_text='\n'.join(pg.extract_text() or '' for pg in reader.pages)
            if not pdf_text.strip():st.warning('No selectable text was found. This may be a scanned PDF; OCR is not included in this version.')
            else:
                st.success(f'Read {len(reader.pages)} pages · {len(pdf_text):,} characters extracted.')
                with st.expander('Preview extracted text'):st.text(pdf_text[:7000])
                action=st.selectbox('What should AI create?',['Concise summary','Detailed structured notes','Important definitions and key points','Practice questions with answers','Revision sheet','Explain difficult sections'])
                if st.button('Create from my PDF',use_container_width=True):
                    with st.spinner('Reading and preparing your material...'):
                        out,demo=ai_or_demo(f'Use ONLY the source text below. Task: {action}. Create accurate, well-organised university study material. If the source does not contain an answer, say so.\n\nSOURCE:\n{pdf_text[:24000]}','## PDF study material\n\n'+demo_summary(uploaded.name))
                    status(demo);st.markdown(out);record_activity()
        except Exception as e:st.error(f'Could not read this PDF: {e}')
    else:st.info('Choose a PDF to begin. Text-based PDFs work best; scanned-image OCR is not included.')

# -------------------- Assignment helper --------------------
elif page=='Assignment Helper':
    page_header('Assignment Helper','Understand the task, build a strong outline, improve your writing, and learn how to develop your own answer.','📝')
    with st.form('assignment_form'):
        subject=st.text_input('Subject');prompt=st.text_area('Paste your assignment question or instructions',height=140,placeholder='Paste the full assignment brief here...')
        task=st.selectbox('How should AI help?',['Explain what the question is asking','Create a detailed outline','Develop a step-by-step solution approach','Draft a sample response for me to learn from','Review and improve my own draft','Suggest research questions and key points'])
        level=st.selectbox('Academic level',['Undergraduate','Advanced undergraduate','Postgraduate']);go=st.form_submit_button('Help me with this assignment',use_container_width=True)
    if go:
        if not prompt.strip():st.warning('Paste your assignment question first.')
        else:
            with st.spinner('Working through your assignment...'):
                out,demo=ai_or_demo(f'Subject: {subject}. Academic level: {level}. Student needs: {task}. Assignment instructions:\n{prompt}\nGive structured guidance, explain reasoning, flag where sources are needed, do not fabricate references. Encourage original work and course policy compliance.','## Assignment guidance\n\n1. Identify the task verb and expected output.\n2. Break the prompt into smaller requirements.\n3. Build an outline with an introduction, main sections, evidence, and conclusion.\n4. Use your own course sources and cite them accurately.')
            status(demo);st.markdown(out);record_activity()

# -------------------- Smart revision --------------------
elif page=='Smart Revision Mode':
    page_header('Smart Revision Mode','Turn a topic into a focused revision session with a recap, active-recall prompts, and a quick self-test.','🧠')
    topic,level=topic_controls('revision_topic')
    if st.button('Build my revision session',use_container_width=True):
        if not topic.strip():st.warning('Enter a topic first.')
        else:
            with st.spinner('Preparing your revision session...'):
                out,demo=gen_text(topic,level,'Create a revision pack with a 150-word recap, 8 key facts, 5 active-recall questions, common misconceptions, and a 10-minute revision sequence.')
            st.session_state.revision_output=out;st.session_state.revision_demo=demo;record_activity()
    if st.session_state.get('revision_output'):status(st.session_state.revision_demo);st.markdown(st.session_state.revision_output)

# -------------------- Practice & Exams --------------------
elif page=='Practice & Exams':
    page_header('Practice & Exams','Create one complete practice paper with a balanced mix of MCQs, short answers, and longer exam questions.','📝')
    st.caption('Question Bank, Quiz Generator, and Exam Paper Generator are combined here. There are no separate sub-menus to choose from.')
    with st.form('unified_practice_form'):
        topic=st.text_input('Subject / topic / chapters',placeholder='e.g. Data Structures — Trees, Graphs and Traversals')
        level=st.selectbox('Difficulty',['Easy','Balanced','Challenging'])
        number=st.slider('Total questions',5,30,10)
        marks=st.selectbox('Total marks',[20,30,50,60,75,100])
        duration=st.selectbox('Suggested time',['30 minutes','1 hour','1.5 hours','2 hours','3 hours'])
        include_answers=st.checkbox('Include answer key and explanations',value=True)
        go=st.form_submit_button('Generate practice paper',use_container_width=True)
    if go:
        if not topic.strip():
            st.warning('Enter a subject or topic first.')
        else:
            prompt=(
                f'Create a complete university practice paper on: {topic}. '
                f'Difficulty: {level}. Exactly {number} numbered questions. '
                f'Total marks must add up to exactly {marks}. Suggested duration: {duration}. '
                'Use a balanced mix of multiple-choice questions, short-answer questions, '
                'and longer application/essay questions. Include clear section headings, '
                'marks beside every question, plausible MCQ distractors, and no duplicate questions. '
                'Ensure the number of questions and marks are consistent. '
                f'Include a separate answer key with explanations: {include_answers}. '
                'Do not invent syllabus-specific facts; if context is insufficient, make the scope explicit.'
            )
            fallback=(
                '## Practice Paper\n\n'
                f'**Topic:** {topic}  |  **Difficulty:** {level}  |  **Time:** {duration}  |  **Total:** {marks} marks\n\n'
                '### Section A — Multiple choice\n1. Which statement best describes the central concept?\n'
                'A. A relevant definition  B. An unrelated process  C. An incorrect assumption  D. An incomplete description\n\n'
                '### Section B — Short answers\n2. Define the key concept and explain its purpose.\n'
                '3. Identify its main components and describe their roles.\n\n'
                '### Section C — Application\n4. Apply the concept to a suitable example and explain your reasoning.\n\n'
                '### Answer guide\nUse your lecture notes and prescribed textbook to verify answers.'
            )
            with st.spinner('Creating your practice paper...'):
                out,demo=ai_or_demo(prompt,fallback)
            status(demo)
            st.markdown(out)
            record_activity()

# -------------------- Quiz answer checker --------------------
elif page=='Quiz Checker':
    page_header('Quiz Checker','Check your multiple-choice answers against an answer key and see your score.','✅')
    st.markdown('Paste answers in a simple format such as **1:A, 2:C, 3:B**.')
    with st.form('quiz_checker_form'):
        quiz_topic=st.text_input('Subject / quiz topic',placeholder='e.g. Biology - Cell Structure')
        answer_key=st.text_area('Correct answer key',placeholder='1:A, 2:C, 3:B',height=90)
        student_answers=st.text_area('Your answers',placeholder='1:B, 2:C, 3:B',height=90)
        check=st.form_submit_button('Check my answers',use_container_width=True)
    if check:
        def read_answer_pairs(value):
            pairs={}
            for number,letter in re.findall(r'(?:Q)?\s*(\d+)\s*[:.)-]\s*([A-D])\b',value.upper()):
                pairs[int(number)]=letter
            return pairs
        correct=read_answer_pairs(answer_key)
        submitted=read_answer_pairs(student_answers)
        if not correct or not submitted:
            st.warning('Please enter both sets using the format 1:A, 2:C, 3:B.')
        else:
            common=sorted(set(correct)&set(submitted))
            score=sum(correct[q]==submitted[q] for q in common)
            st.markdown(f'### Your result: {score} / {len(correct)}')
            st.progress(score/len(correct))
            st.caption(f'{round(score/len(correct)*100)}% · {len(correct)-len(common)} unanswered or unmatched question(s).')
            for q in sorted(correct):
                if q not in submitted:st.markdown(f'- **Q{q}:** Not answered · Correct answer: **{correct[q]}**')
                elif correct[q]==submitted[q]:st.markdown(f'- **Q{q}:** <span style="color:#34D399">Correct</span> · {submitted[q]}',unsafe_allow_html=True)
                else:st.markdown(f'- **Q{q}:** Incorrect · Your answer: **{submitted[q]}** · Correct: **{correct[q]}**')
            quiz_item={'topic':quiz_topic.strip() or 'Answer check','score':score,'total':len(correct),'date':date.today().isoformat()}
            st.session_state.quiz_history.append(quiz_item)
            save_quiz_result(st.session_state.username,quiz_item)
            record_activity()

# -------------------- Flashcards --------------------
elif page=='Smart Flashcards':
    page_header('Smart Flashcards','Generate active-recall cards for definitions, processes, formulas, and important concepts.','🃏')
    topic,level=topic_controls('flash_topic');n=st.slider('Number of cards',5,20,8)
    if st.button('Generate flashcards',use_container_width=True):
        if not topic.strip():st.warning('Enter a topic first.')
        else:
            raw=ai(f'Return ONLY JSON {{"cards":[{{"front":"question or term","back":"accurate concise answer"}}]}} with exactly {n} useful university flashcards about {topic}, level {level}.')
            data=safe_json(raw);cards=data.get('cards') if isinstance(data,dict) else None;demo=False
            if not isinstance(cards,list) or len(cards)<n:cards=[{'front':f'What is a key idea in {topic}?','back':f'Define the central concept of {topic}, then give one example and explain its importance.'} for _ in range(n)];demo=True
            st.session_state.flashcards=cards[:n];st.session_state.flash_topic=topic;st.session_state.flash_demo=demo;record_activity();st.rerun()
    if st.session_state.flashcards:
        status(st.session_state.get('flash_demo',True))
        for i,card in enumerate(st.session_state.flashcards):
            with st.expander(f"🃏 {i+1}. {card.get('front','Flashcard')}"):st.markdown(f"**Answer:** {card.get('back','Review this concept in your notes.')}")

# -------------------- Mind maps --------------------
elif page=='AI Mind Maps':
    page_header('AI Mind Maps & Diagrams','Create visual mind maps, concept maps and step-by-step flowcharts from any study topic.','🗺️')
    topic,level=topic_controls('mind_topic')
    diagram_style=st.selectbox('Visual style',['Mind map','Flowchart','Concept map'],key='diagram_style')
    if st.button('Generate visual diagram',use_container_width=True):
        if not topic.strip():st.warning('Enter a topic first.')
        else:
            prompt=f'Create a university-level {diagram_style.lower()} outline about {topic}, difficulty {level}. Return a clean nested Markdown outline only. Use one top-level heading, 4-6 main branches, and 1-3 short subpoints under each. For a flowchart, order the steps from beginning to end. Keep labels concise and factually accurate.'
            fallback='## '+topic+'\n- Definition and purpose\n  - Key terms\n  - Main principles\n- Components\n  - Structure\n  - Functions\n- Process\n  - Stages\n  - Inputs and outputs\n- Applications\n  - Real-world examples\n- Revision\n  - Common mistakes\n  - Practice questions'
            out,demo=ai_or_demo(prompt,fallback)
            st.session_state.mind_output=out;st.session_state.mind_demo=demo;st.session_state.mind_title=topic;st.session_state.mind_style='Flowchart' if diagram_style=='Flowchart' else 'Mind map';record_activity()
    if st.session_state.get('mind_output'):
        status(st.session_state.mind_demo)
        st.markdown('### Diagram outline')
        st.markdown(st.session_state.mind_output)
        try:
            diagram=render_topic_diagram(st.session_state.mind_output,st.session_state.get('mind_title',topic or 'Study topic'),st.session_state.get('mind_style','Mind map'))
            st.markdown('### Visual diagram')
            st.image(diagram,use_container_width=True)
            st.download_button('⬇️ Download diagram as PNG',data=diagram.getvalue(),file_name='smartstudy_diagram.png',mime='image/png',use_container_width=True)
        except Exception as e:
            st.info('The text outline is ready, but the diagram renderer could not display this result. '+str(e)[:160])


    st.markdown('---')
    st.markdown('### 🖼️ Find educational pictures')
    st.caption('Search Wikimedia Commons for real educational images. Results include a source page and licence information; check the source before reusing an image.')
    image_query = st.text_input('What picture do you need?', key='commons_image_query', placeholder='e.g. human heart anatomy, photosynthesis, solar system')
    if st.button('🔎 Search educational pictures', key='search_educational_pictures', use_container_width=True):
        if not image_query.strip():
            st.warning('Enter a topic or picture description first.')
        else:
            try:
                with st.spinner('Finding educational pictures…'):
                    st.session_state.commons_images = search_commons_images(image_query.strip())
                    st.session_state.commons_image_term = image_query.strip()
                if not st.session_state.commons_images:
                    st.info('No matching images were found. Try a shorter or more specific search phrase.')
            except Exception as e:
                st.warning('Picture search is temporarily unavailable. Please try again. Details: ' + str(e)[:180])
    if st.session_state.get('commons_images'):
        st.caption('Search results for: ' + st.session_state.get('commons_image_term', ''))
        image_cols = st.columns(2)
        for idx, item in enumerate(st.session_state.commons_images):
            with image_cols[idx % 2]:
                st.image(item['image'], use_container_width=True, caption=item['title'])
                st.caption('Author: ' + item['artist'] + ' · Licence: ' + item['license'])
                st.markdown('[Open image source and licence](' + item['page'] + ')')

# -------------------- Planner --------------------
elif page=='Study Planner':
    page_header('Study Planner','Build a realistic study schedule around your subject, deadline, and available time.','📅')
    with st.form('planner_form'):
        subject=st.text_input('Subject or goal');topics=st.text_area('Topics to cover');days=st.slider('Days available',1,30,7);hours=st.slider('Study time per day (hours)',1,8,2);go=st.form_submit_button('Create my study plan',use_container_width=True)
    if go:
        if not subject.strip() or not topics.strip():st.warning('Enter your subject and topics.')
        else:
            out,demo=ai_or_demo(f'Create a practical {days}-day plan for {subject}. Topics: {topics}. Available: {hours} hours/day. Include day-by-day tasks, active recall, breaks, revision, and a final self-test.','## Study plan\n\n1. Divide the topic list into manageable sections.\n2. Study one section each day and write concise notes.\n3. Practise retrieval questions after each section.\n4. Reserve the final sessions for mixed practice and revision.')
            status(demo);st.markdown(out);record_activity()

# -------------------- Focus --------------------
elif page=='Focus Mode':
    page_header('Focus Mode','Choose a focus block, minimise distractions, and record completed study time.','⏱️')
    focus_subject=st.text_input('Study subject (for your progress charts)',placeholder='e.g. Biology, Mathematics, Computer Science')
    minutes=st.select_slider('Focus session length',options=[15,20,25,30,45,60],value=25,format_func=lambda x:f'{x} minutes')
    st.markdown(f'<div class="glass" style="text-align:center"><div class="eyebrow">FOCUS BLOCK</div><div style="font-size:4rem;font-weight:800;color:#22D3EE">{minutes}:00</div><p>Keep this page open while you work. Use your device timer; then record the completed session.</p></div>',unsafe_allow_html=True)
    if st.button('Record completed focus session',use_container_width=True):
        st.session_state.study_minutes+=minutes
        st.session_state.study_sessions.append({'date':date.today().isoformat(),'minutes':minutes,'subject':focus_subject.strip() or 'General'})
        save_study_session(st.session_state.username,minutes,focus_subject.strip() or 'General')
        record_activity();st.success(f'{minutes} minutes added to your study record.')
    st.caption('This records completed sessions; it is not a background countdown timer.')


# -------------------- Videos --------------------
elif page=='Video Recommendations':
    page_header('Video Recommendations','Get AI-curated learning paths and find matching educational videos.','🎬')
    st.markdown(
        '<div class="glass"><div class="eyebrow">PERSONALISED VIDEO DISCOVERY</div>'
        '<h3 style="margin:.35rem 0">What would you like to understand?</h3>'
        '<p style="margin:0">SmartStudy AI suggests focused video searches based on your topic, level and learning goal.</p></div>',
        unsafe_allow_html=True
    )
    video_topic = st.text_input('Study topic', value=st.session_state.last_topic,
                                placeholder='e.g. Cell division, Python OOP, integration')
    vcol1, vcol2 = st.columns(2)
    with vcol1:
        video_level = st.selectbox('Your level', ['Beginner', 'Intermediate', 'University level', 'Exam revision'])
    with vcol2:
        video_goal = st.selectbox('What do you need?', ['Understand the concepts', 'Watch worked examples',
                                                         'Prepare for an exam', 'Quick revision'])
    if st.button('✨ Generate AI video recommendations', key='generate_ai_video_recs',
                 use_container_width=True):
        if not video_topic.strip():
            st.warning('Enter a topic first so the AI can tailor recommendations.')
        elif not api_key():
            st.error('Live AI is not connected. Add GROQ_API_KEY in your app secrets to generate recommendations.')
        else:
            rec_prompt = f'''
Create exactly 5 distinct educational video-search recommendations for:
Topic: {video_topic}
Student level: {video_level}
Learning goal: {video_goal}
Return ONLY valid JSON:
{{"recommendations":[{{"focus":"short learning focus","search_query":"specific YouTube search phrase","why":"why this search is useful"}}]}}
Do not invent specific video titles, URLs, creators, or claim a video was verified.
Use varied search intents: conceptual explanation, university lecture, animation/visual,
worked example, and revision where appropriate. Keep search_query concise and useful.
'''
            with st.spinner('Planning your learning video searches…'):
                raw_recs = ai(rec_prompt, "You are an educational video discovery assistant. Return valid JSON only.")
            parsed = safe_json(raw_recs) if raw_recs else None
            recommendations = (parsed or {}).get('recommendations', [])
            if recommendations:
                st.session_state.ai_video_recommendations = recommendations[:5]
                st.session_state.ai_video_topic = video_topic.strip()
            else:
                st.error('The AI could not create recommendations this time. Please try again.')
                if st.session_state.get('last_ai_error'):
                    st.caption(st.session_state.last_ai_error)
    recommendations = st.session_state.get('ai_video_recommendations', [])
    if recommendations:
        st.markdown('### Recommended learning searches')
        st.caption('These are AI-generated search suggestions. Each link opens live YouTube results; individual videos are not pre-verified.')
        for idx, rec in enumerate(recommendations, 1):
            focus = str(rec.get('focus', f'Recommendation {idx}'))
            query = str(rec.get('search_query', '')).strip()
            why = str(rec.get('why', '')).strip()
            if not query:
                continue
            with st.container(border=True):
                st.markdown(f'**{idx}. {focus}**')
                if why:
                    st.write(why)
                youtube_url = 'https://www.youtube.com/results?' + urllib.parse.urlencode({'search_query': query})
                st.link_button('▶ Search YouTube: ' + query, youtube_url, use_container_width=True)
    else:
        st.info('Your recommendations will appear here after you generate them.')
    st.caption('Tip: compare the video with your course syllabus and prefer university channels or trusted educators.')

# -------------------- Analytics --------------------
elif page=='My Performance & Analytics':
    page_header('My Progress','Explore your real study time, quiz results, consistency and assignment completion.','📊')
    study_rows,quiz_rows=load_progress(st.session_state.username)
    today=date.today();last7=[(today-timedelta(days=i)).isoformat() for i in range(6,-1,-1)]
    daily_minutes={d:0 for d in last7}
    for day_value,mins,subject_value in study_rows:
        if day_value in daily_minutes:daily_minutes[day_value]+=mins
    total_minutes=sum(int(r[1]) for r in study_rows)
    total_quizzes=len(quiz_rows)
    avg_score=(sum((r[1]/r[2]) for r in quiz_rows if r[2]) / max(1,len([r for r in quiz_rows if r[2]]))) if quiz_rows else 0
    assignments=st.session_state.assignments
    done_count=sum(1 for a in assignments if a.get('done'))
    a,b,c,d=st.columns(4)
    a.metric('Study streak',f'{streak()} days');b.metric('Recorded study time',f'{total_minutes//60}h {total_minutes%60}m');c.metric('Quiz attempts',total_quizzes);d.metric('Average quiz score',f'{avg_score*100:.0f}%' if quiz_rows else '—')

    st.markdown('### Weekly study activity')
    if any(daily_minutes.values()):
        fig,ax=plt.subplots(figsize=(10,3.2));fig.patch.set_facecolor('#F8FAFC' if st.session_state.theme=='Light' else '#171431')
        ax.bar([datetime.strptime(x,'%Y-%m-%d').strftime('%a') for x in last7],[daily_minutes[x] for x in last7],color='#8B5CF6',width=.62)
        ax.set_ylabel('Minutes studied',color='#475569' if st.session_state.theme=='Light' else '#CBD5E1');chart_style(ax);fig.tight_layout();st.pyplot(fig,use_container_width=True);plt.close(fig)
    else:st.info('No focus sessions recorded yet. Use Focus Mode and record a completed session to start this graph.')

    left,right=st.columns(2)
    with left:
        st.markdown('### Quiz performance over time')
        if quiz_rows:
            dates=[r[3] for r in quiz_rows];values=[(r[1]/r[2])*100 for r in quiz_rows if r[2]]
            labels=[datetime.strptime(x,'%Y-%m-%d').strftime('%d %b') if re.fullmatch(r'\d{4}-\d{2}-\d{2}',x) else x for x in dates[:len(values)]]
            fig,ax=plt.subplots(figsize=(6,3.2));fig.patch.set_facecolor('#F8FAFC' if st.session_state.theme=='Light' else '#171431')
            ax.plot(labels,values,marker='o',linewidth=2.5,color='#8B5CF6');ax.set_ylim(0,100);ax.set_ylabel('Score (%)',color='#475569' if st.session_state.theme=='Light' else '#CBD5E1');chart_style(ax);fig.tight_layout();st.pyplot(fig,use_container_width=True);plt.close(fig)
        else:st.caption('Quiz score trends will appear after you use Quiz Checker.')
    with right:
        st.markdown('### Assignment completion')
        if assignments:
            fig,ax=plt.subplots(figsize=(6,3.2));fig.patch.set_facecolor('#F8FAFC' if st.session_state.theme=='Light' else '#171431')
            ax.bar(['Completed','Pending'],[done_count,len(assignments)-done_count],color=['#10B981','#F59E0B'],width=.55)
            ax.set_ylabel('Assignments',color='#475569' if st.session_state.theme=='Light' else '#CBD5E1');chart_style(ax);fig.tight_layout();st.pyplot(fig,use_container_width=True);plt.close(fig)
            st.caption(f'{done_count} of {len(assignments)} assignments completed in this session.')
        else:st.caption('Add assignments on the Dashboard to see completion progress.')

    st.markdown('### Subject-wise study time')
    subject_totals=defaultdict(int)
    for _,mins,subject_value in study_rows:subject_totals[subject_value]+=int(mins)
    if subject_totals:
        ordered=sorted(subject_totals.items(),key=lambda x:x[1],reverse=True)[:8]
        fig,ax=plt.subplots(figsize=(9,3.4));fig.patch.set_facecolor('#F8FAFC' if st.session_state.theme=='Light' else '#171431')
        ax.barh([x[0] for x in ordered][::-1],[x[1] for x in ordered][::-1],color='#06B6D4');ax.set_xlabel('Minutes studied',color='#475569' if st.session_state.theme=='Light' else '#CBD5E1');chart_style(ax);fig.tight_layout();st.pyplot(fig,use_container_width=True);plt.close(fig)
    else:st.caption('Enter a subject when recording focus sessions to compare study time by subject.')

    st.markdown('### Subject-wise quiz performance')
    quiz_subjects=defaultdict(list)
    for topic_value,score_value,total_value,date_value in quiz_rows:
        if total_value and topic_value!='Answer check':quiz_subjects[topic_value].append((score_value/total_value)*100)
    if quiz_subjects:
        subject_scores=sorted(((name,sum(vals)/len(vals)) for name,vals in quiz_subjects.items()),key=lambda x:x[1],reverse=True)[:8]
        fig,ax=plt.subplots(figsize=(9,3.4));fig.patch.set_facecolor('#F8FAFC' if st.session_state.theme=='Light' else '#171431')
        ax.barh([x[0] for x in subject_scores][::-1],[x[1] for x in subject_scores][::-1],color='#A78BFA')
        ax.set_xlim(0,100);ax.set_xlabel('Average score (%)',color='#475569' if st.session_state.theme=='Light' else '#CBD5E1');chart_style(ax);fig.tight_layout();st.pyplot(fig,use_container_width=True);plt.close(fig)
    else:st.caption('Enter a subject or topic when checking a quiz to build this comparison.')

    with st.expander('View recorded quiz results'):
        if quiz_rows:
            for topic_value,score_value,total_value,date_value in reversed(quiz_rows[-30:]):
                st.write(f'**{topic_value}** — {score_value}/{total_value} ({round(score_value/total_value*100)}%) · {date_value}')
        else:st.caption('No quiz results recorded yet.')
    st.caption('Study sessions and quiz results are saved in this app’s local SQLite database. Assignment status is tracked for the active session. On Streamlit Cloud, local database files may reset after a rebuild or restart; durable cloud backup would require an external database.')

# -------------------- Settings --------------------
elif page=='Settings':
    page_header('Settings','Adjust the appearance and check the AI connection status.','⚙️')
    st.radio('Appearance',['Dark','Light'],key='theme_widget',horizontal=True,on_change=apply_theme_choice)
    if api_key():
        st.success('GROQ_API_KEY detected. Run a connection test below to confirm that Groq can answer.')
    else:
        st.warning('No GROQ_API_KEY detected. Live AI cannot work until the key is added in Streamlit Cloud → App settings → Secrets.')
    if st.button('Test AI connection',key='test_ai_connection',use_container_width=True):
        if not api_key():
            st.error('No API key was found. Add GROQ_API_KEY in Streamlit Cloud Secrets, then restart the app.')
        else:
            with st.spinner('Testing the Groq connection...'):
                test_answer=ai('Reply with exactly: SmartStudy AI connection successful.')
            if test_answer:
                st.success('AI connection works. Groq returned a live response.')
                st.caption(test_answer)
            else:
                st.error('The API key was found, but Groq rejected or could not complete the request.')
                error_text=st.session_state.get('last_ai_error','No detailed error was returned.')
                if 'model_not_found' in error_text or 'does not exist' in error_text:
                    st.info(f'The configured model ({MODEL}) is unavailable to this API key. Check the model ID in app.py and your Groq account access.')
                elif '401' in error_text or 'authentication' in error_text.lower():
                    st.info('Groq rejected the API key. Check that GROQ_API_KEY in Streamlit Secrets is correct and active.')
                elif '429' in error_text or 'rate_limit' in error_text.lower():
                    st.info('Groq rate limit reached. Wait briefly and try again, or review your Groq account limits.')
                st.code(error_text,language='text')
    if st.session_state.get('last_ai_error'):
        with st.expander('Last AI connection error'):
            st.code(st.session_state.last_ai_error,language='text')
    st.code('GROQ_API_KEY = "your_actual_key_here"',language='toml')
    st.caption('Add the real key in Streamlit Cloud → Manage app → Settings → Secrets. Never paste it into app.py or GitHub.')

# -------------------- Floating AI shortcut --------------------
with st.popover('🤖',help='Open the full SmartStudy AI chat'):
    st.markdown('### SmartStudy AI')
    st.caption('Open the full chat assistant to ask questions and continue a conversation.')
    if st.button('Open AI Study Assistant',key='open_full_ai_chat',use_container_width=True):
        st.session_state.page='AI Study Assistant'
        st.rerun()

st.markdown('<div class="footer">Built with Streamlit + AI · Verify important academic facts with your course material.</div>',unsafe_allow_html=True)
