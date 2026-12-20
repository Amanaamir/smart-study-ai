import os, re, json, sqlite3, hashlib, secrets, urllib.parse
from datetime import date, datetime, timedelta
import streamlit as st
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
for k,v in {'logged':False,'auth_mode':'Login','theme':'Dark','page':'Dashboard','assignments':[], 'study_minutes':0,'activities':0,'quiz_history':[],'chat_history':[],'floating_chat':[],'flashcards':[],'quiz':None,'quiz_result':None,'last_topic':'','streak_days':[]}.items():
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
    m1,m2,m3=st.columns(3)
    m1.metric('Focus time',f"{st.session_state.study_minutes} min")
    m2.metric('Quiz attempts',len(st.session_state.quiz_history))
    m3.metric('Assignments',len(st.session_state.assignments))
    if not st.session_state.study_minutes and not st.session_state.quiz_history and not st.session_state.assignments:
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
    x,y,z=st.columns(3);x.metric('Activities',st.session_state.activities);y.metric('Quiz attempts',len(st.session_state.quiz_history));z.metric('Focus minutes',st.session_state.study_minutes)

# -------------------- AI Study Assistant --------------------
elif page=='AI Study Assistant':
    page_header('AI Study Assistant','A simple chat space for study help, explanations, and everyday questions.','🤖')
    top_left,top_right=st.columns([5,1])
    with top_left:
        st.caption('Ask anything. Your conversation stays available while this app session is active.')
    with top_right:
        if st.button('＋ New chat',key='new_main_chat',use_container_width=True):
            st.session_state.chat_history=[]
            st.rerun()

    if not st.session_state.chat_history:
        st.markdown('''<div class="glass" style="max-width:780px;margin:2rem auto 1.2rem;text-align:center;padding:2rem 1.5rem">
        <div style="font-size:2.3rem">🤖</div><h2 style="margin:.5rem 0">What can I help you with?</h2>
        <p style="margin:0">Ask a question, understand a difficult concept, work through a problem, or explore an idea.</p></div>''',unsafe_allow_html=True)
        st.markdown('''<div style="max-width:780px;margin:auto"><div class="tool-tile" style="min-height:0;margin-bottom:.6rem">💡 <b>Try asking:</b> Explain a difficult topic in simple words · Help me understand this code · Give me an example · Help me plan my revision</div></div>''',unsafe_allow_html=True)

    chat_area=st.container()
    with chat_area:
        for who,msg in st.session_state.chat_history:
            with st.chat_message(who,avatar='🧑‍🎓' if who=='user' else '🤖'):
                st.markdown(msg)

    user_message=st.chat_input('Message SmartStudy AI...')
    if user_message:
        st.session_state.chat_history.append(('user',user_message.strip()))
        with st.spinner('Thinking...'):
            answer=ai_conversation(st.session_state.chat_history)
        if answer:
            st.session_state.chat_history.append(('assistant',answer))
        else:
            if not api_key():
                fallback='Live AI is not connected yet. Add GROQ_API_KEY in Streamlit Cloud → Manage app → Settings → Secrets, then restart the app. Your message is saved in this conversation; try again after connecting the key.'
            else:
                fallback='I could not get a response from Groq. Please open Settings → Test AI connection to check the connection and model. Your message is still in this conversation.'
            st.session_state.chat_history.append(('assistant',fallback))
        st.rerun()
    st.caption('SmartStudy AI · Powered by Groq when the API connection is active.')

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
            st.session_state.quiz_history.append({'topic':'Answer check','score':score,'total':len(correct),'date':date.today().isoformat()})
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
    page_header('AI Mind Maps','Break a complex topic into a clear hierarchy of main ideas, branches, and subtopics.','🗺️')
    topic,level=topic_controls('mind_topic')
    if st.button('Generate mind map',use_container_width=True):
        if not topic.strip():st.warning('Enter a topic first.')
        else:
            out,demo=ai_or_demo(f'Create a hierarchical mind map for {topic}, level {level}. Use a central topic, 4-6 main branches, and subtopics beneath each. Output a clean nested Markdown outline, not Mermaid.','## '+topic+'\n- Definition and purpose\n  - Key terms\n  - Main principles\n- Components\n  - Structure\n  - Functions\n- Process\n  - Stages\n  - Inputs and outputs\n- Applications\n  - Real-world examples\n- Revision\n  - Common mistakes\n  - Practice questions')
            st.session_state.mind_output=out;st.session_state.mind_demo=demo;record_activity()
    if st.session_state.get('mind_output'):status(st.session_state.mind_demo);st.markdown(st.session_state.mind_output)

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
    minutes=st.select_slider('Focus session length',options=[15,20,25,30,45,60],value=25,format_func=lambda x:f'{x} minutes')
    st.markdown(f'<div class="glass" style="text-align:center"><div class="eyebrow">FOCUS BLOCK</div><div style="font-size:4rem;font-weight:800;color:#22D3EE">{minutes}:00</div><p>Keep this page open while you work. Use your device timer; then record the completed session.</p></div>',unsafe_allow_html=True)
    if st.button('Record completed focus session',use_container_width=True):st.session_state.study_minutes+=minutes;record_activity();st.success(f'{minutes} minutes added to your study record.')
    st.caption('This records completed sessions; it is not a background countdown timer.')

# -------------------- Videos --------------------
elif page=='Video Recommendations':
    page_header('Video Recommendations','Find topic-specific learning videos on YouTube without using fabricated video links.','🎬')
    topic=st.text_input('What topic do you want to learn?',value=st.session_state.last_topic)
    kind=st.selectbox('Video style',['Beginner explanation','University lecture','Worked examples','Quick revision'])
    if topic.strip():
        q=urllib.parse.quote_plus(topic+' '+kind+' educational');st.link_button('Search learning videos on YouTube ↗',f'https://www.youtube.com/results?search_query={q}',use_container_width=True)
        st.info('Choose reputable educators or university channels and check that the video matches your course syllabus.')
    else:st.info('Enter a topic to create a YouTube search.')

# -------------------- Analytics --------------------
elif page=='My Performance & Analytics':
    page_header('My Performance & Analytics','Review your recorded quizzes, study activities, and focus time.','📊')
    scores=st.session_state.quiz_history
    a,b,c,d=st.columns(4);a.metric('Study streak',f'{streak()} days');b.metric('Activities',st.session_state.activities);c.metric('Quiz attempts',len(scores));d.metric('Focus time',f"{st.session_state.study_minutes} min")
    if scores:
        st.markdown('### Quiz history')
        for item in reversed(scores[-15:]):st.markdown(f"- **{item['topic']}** — {item['score']}/{item['total']} ({round(item['score']/item['total']*100)}%) · {item['date']}")
        avg=sum(x['score']/x['total'] for x in scores)/len(scores);st.progress(avg);st.caption(f'Average quiz performance: {round(avg*100)}%')
    else:st.info('Your quiz history will appear here after you complete a quiz.')
    st.caption('Current analytics are tracked for this active app session. They reset when the session is cleared.')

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
