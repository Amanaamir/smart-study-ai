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
MODEL='llama-3.3-70b-versatile'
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
def status(demo):
    if demo:st.markdown('<div class="warnbox">🟡 Demo Mode: live Groq AI is unavailable. Connect GROQ_API_KEY in Streamlit secrets to enable generated answers. Sample content is provided so the interface remains usable.</div>',unsafe_allow_html=True)
    else:st.markdown('<div class="successbox">🟢 Live AI · Powered by Groq + Llama 3.3</div>',unsafe_allow_html=True)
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
# Tools are grouped to keep the sidebar short without removing any feature.
nav_groups = [
    ("✨ AI Study Assistant", [
        ("🤖", "AI Study Assistant"), ("📝", "Assignment Helper")]),
    ("📚 Notes & Learning", [
        ("📚", "AI Notes Generator"), ("📄", "PDF Notes Reader"),
        ("🗺️", "AI Mind Maps"), ("🎬", "Video Recommendations")]),
    ("🧪 Practice & Exams", [
        ("❔", "Question Bank"), ("❓", "Quiz Generator"),
        ("✅", "Quiz Checker"), ("📑", "Exam Paper Generator")]),
    ("🧠 Revision", [("🧠", "Smart Revision Mode"), ("🃏", "Smart Flashcards")]),
    ("📅 Study Planner", [("📅", "Study Planner"), ("⏱️", "Focus Mode")]),
]
all_pages = ["Dashboard"] + [label for _, items in nav_groups for _, label in items] + [
    "Student Profile", "My Performance & Analytics", "Settings"]
if st.session_state.page not in all_pages:
    st.session_state.page = "Dashboard"

with st.sidebar:
    st.markdown('<div class="brand">🎓 SmartStudy <span>AI</span></div><div style="font-size:.78rem;color:#A5B4FC">Intelligent learning platform</div>',unsafe_allow_html=True)
    st.markdown(f'<div class="profile-chip"><b>👩‍🎓 {st.session_state.full_name}</b><br><span style="font-size:.78rem;color:#A5B4FC">University Student</span></div>',unsafe_allow_html=True)
    st.markdown('<div class="sidebar-label">YOUR WORKSPACE</div>',unsafe_allow_html=True)
    if st.button("🏠  Dashboard",key="nav_Dashboard",use_container_width=True,type="primary" if st.session_state.page=="Dashboard" else "secondary"):
        st.session_state.page="Dashboard";st.rerun()
    for group_title, items in nav_groups:
        with st.expander(group_title, expanded=any(st.session_state.page==label for _,label in items)):
            for icon,label in items:
                if st.button(f"{icon}  {label}",key="nav_"+label,use_container_width=True,
                             type="primary" if st.session_state.page==label else "secondary"):
                    st.session_state.page=label;st.rerun()
    if st.button("📊  My Progress",key="nav_MyProgress",use_container_width=True,
                 type="primary" if st.session_state.page=="My Performance & Analytics" else "secondary"):
        st.session_state.page="My Performance & Analytics";st.rerun()
    st.markdown('---')
    if st.button("⚙️  Settings",key="nav_Settings",use_container_width=True,
                 type="primary" if st.session_state.page in ("Settings","Student Profile") else "secondary"):
        st.session_state.page="Settings";st.rerun()
    if st.button("👤  Student Profile",key="nav_Profile",use_container_width=True,
                 type="secondary"):
        st.session_state.page="Student Profile";st.rerun()
    if st.button('↪ Log out',key='sidebar_logout',use_container_width=True):
        st.session_state.logged=False;st.session_state.auth_mode='Login';st.rerun()

page=st.session_state.page

# -------------------- Dashboard --------------------
if page=='Dashboard':
    page_header(f'Welcome, {st.session_state.full_name.split()[0]}!','A simple space to learn, practise, and stay organised.','🎓')
    st.markdown('### What would you like to do?')
    quick_actions=[
        ('🤖','Ask AI','Get help with a question.','AI Study Assistant'),
        ('📝','Create notes','Turn a topic into clear study notes.','AI Notes Generator'),
        ('❓','Practise','Generate questions and test yourself.','Quiz Generator'),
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
    page_header('AI Study Assistant','Your personal university tutor. Ask questions across subjects and get clear, step-by-step help.','🤖')
    a,b,c=st.columns(3)
    with a:subject=st.selectbox('Subject',['General','Computer Science','Mathematics','Biology','Chemistry','Physics','English','Business','Other'])
    with b:level=st.selectbox('Explanation level',['Simple','Standard','Advanced'])
    with c:length=st.selectbox('Answer length',['Short','Medium','Detailed'])
    st.markdown('**Try a prompt**')
    prompts=['Explain in simple words','Give a real-life example','Give me 5 practice questions','Make a quick revision summary','List the most important points']
    cols=st.columns(5)
    for col,p in zip(cols,prompts):
        with col:
            if st.button(p,key='suggest_'+p):st.session_state.assistant_prompt=p;st.rerun()
    for who,msg in st.session_state.chat_history[-12:]:
        with st.chat_message(who):st.markdown(msg)
    with st.form('tutor_form'):
        q=st.text_area('Ask your tutor anything',value=st.session_state.pop('assistant_prompt',''),placeholder='Ask a question, paste a concept, or request help...',height=100)
        send=st.form_submit_button('Send to AI ✨',use_container_width=True)
    if send:
        if not q.strip():st.warning('Type a question first.')
        else:
            st.session_state.chat_history.append(('user',q.strip()))
            prompt=f'Subject: {subject}. Explanation level: {level}. Answer length: {length}. Student request: {q}. Be accurate, structured and supportive.'
            with st.spinner('AI is thinking...'):
                answer=ai(prompt)
            demo=not bool(answer)
            if not answer:answer='Demo Mode is active. To receive live, topic-specific answers, add GROQ_API_KEY in Streamlit secrets. Meanwhile, break the question into: definition, main idea, worked example, and a short self-test. Verify details with your course material.'
            st.session_state.chat_history.append(('assistant',answer));status(demo);st.rerun()
    if st.button('Clear conversation'):st.session_state.chat_history=[];st.rerun()
    st.caption('🤖 Powered by Groq + Llama 3.3 when your API key is connected.')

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

# -------------------- Quiz Generator --------------------
elif page=='Quiz Generator':
    page_header('Quiz Generator','Create university-level MCQs, answer them, and learn from every mistake.','❓')
    with st.form('quiz_generate_form'):
        topic=st.text_input('Topic',placeholder='Enter one topic or chapter');level=st.selectbox('Level',['Easy','Medium','Hard']);count=st.slider('Number of questions',3,15,5);go=st.form_submit_button('Generate quiz',use_container_width=True)
    if go:
        if not topic.strip():st.warning('Enter a topic first.')
        else:
            with st.spinner('Generating and validating your questions...'):
                qs,demo=make_quiz(topic,level,count)
            st.session_state.quiz={'topic':topic,'level':level,'questions':qs,'demo':demo};st.session_state.quiz_result=None;st.session_state.quiz_answers={};record_activity();st.rerun()
    if st.session_state.quiz:
        quiz=st.session_state.quiz;status(quiz['demo'])
        st.markdown(f"### {quiz['topic']} · {quiz['level']} · {len(quiz['questions'])} questions")
        with st.form('answer_quiz_form'):
            answers={}
            for i,q in enumerate(quiz['questions']):
                st.markdown(f"**{i+1}. {q['question']}**")
                answers[i]=st.radio('Choose one answer',q['options'],key=f"q_{i}_{quiz['topic']}_{len(quiz['questions'])}",index=None,label_visibility='collapsed')
                st.markdown('')
            checked=st.form_submit_button('Check My Quiz',use_container_width=True)
        if checked:
            if any(v is None for v in answers.values()):st.warning('Answer every question before checking.')
            else:
                selected={i:quiz['questions'][i]['options'].index(v) for i,v in answers.items()};score=sum(selected[i]==q['answer'] for i,q in enumerate(quiz['questions']))
                st.session_state.quiz_answers=selected;st.session_state.quiz_result=score
                st.session_state.quiz_history.append({'topic':quiz['topic'],'score':score,'total':len(quiz['questions']),'date':date.today().isoformat()});record_activity();st.rerun()
        if st.session_state.quiz_result is not None:
            score=st.session_state.quiz_result;total=len(quiz['questions']);st.markdown(f'### Your score: {score}/{total} · {round(score/total*100)}%');st.progress(score/total)
            for i,q in enumerate(quiz['questions']):
                chosen=st.session_state.quiz_answers.get(i,-1);correct=q['answer'];letter='ABCD'
                if chosen==correct:
                    st.success(f"Q{i+1} · Correct! You chose {letter[chosen]} — {q['options'][chosen]}")
                    st.markdown(f"**Why it is correct:** {q.get('explanation','This option matches the key concept.')}")
                else:
                    chosen_text=q['options'][chosen] if chosen>=0 else 'No answer';correct_text=q['options'][correct]
                    st.error(f"Q{i+1} · Wrong — You chose {letter[chosen] if chosen>=0 else '—'}: {chosen_text}")
                    st.markdown(f"**✅ Correct answer:** {letter[correct]}: {correct_text}")
                    st.markdown(f"**🧠 Why your answer was incorrect:** {q.get('why_wrong','This option does not fully match the concept being tested.')}")
                    st.markdown(f"**💡 Why the correct answer is right:** {q.get('explanation','It best matches the concept being tested.')}")
                    st.markdown(f"**📚 Revise this concept:** {q.get('revise_topic',q.get('correct_concept',quiz['topic']))}")
                    st.markdown(f"**🎯 Remember:** {q.get('correct_concept',quiz['topic'])}")
                st.divider()
            if st.button('Generate New Quiz',use_container_width=True):st.session_state.quiz=None;st.session_state.quiz_result=None;st.rerun()

# -------------------- Quiz Checker --------------------
elif page=='Quiz Checker':
    page_header('Quiz Checker','Check your own MCQ quiz: paste questions with options and the answer key, then get marking and explanations.','✅')
    with st.form('manual_checker'):
        rawq=st.text_area('Paste quiz questions and options',height=220,placeholder='1. Question?\nA. Option one\nB. Option two\nC. Option three\nD. Option four')
        key=st.text_input('Answer key',placeholder='Example: 1-B, 2-D, 3-A');my=st.text_input('Your answers',placeholder='Example: 1-A, 2-D, 3-C')
        go=st.form_submit_button('Check my answers',use_container_width=True)
    if go:
        if not rawq.strip() or not key.strip() or not my.strip():st.warning('Provide the questions, correct answer key, and your answers.')
        else:
            with st.spinner('Checking your work...'):
                out,demo=ai_or_demo(f'Check this student quiz. Questions and options:\n{rawq}\nCorrect answer key: {key}\nStudent answers: {my}\nMark each question, calculate score if possible, identify each incorrect answer, explain why the student answer is wrong, explain the correct concept, and recommend what to revise. If formatting is ambiguous, state assumptions.','Please check the answer key and compare it with your responses manually. Make sure every question number matches before calculating your score.')
            status(demo);st.markdown(out)

# -------------------- Question bank --------------------
elif page=='Question Bank':
    page_header('Question Bank','Generate practice questions in different formats for assignments, class tests, and exam revision.','❔')
    with st.form('question_bank_form'):
        topic=st.text_input('Topic / chapter');level=st.selectbox('Difficulty',['Easy','Medium','Hard']);types=st.multiselect('Question types',['Multiple-choice questions','Short-answer questions','Long-answer questions','True / False','Application and scenario questions'],default=['Short-answer questions','Long-answer questions','Multiple-choice questions']);number=st.slider('Number of questions',5,30,10);include=st.checkbox('Include suggested answers',value=True);go=st.form_submit_button('Generate question bank',use_container_width=True)
    if go:
        if not topic.strip() or not types:st.warning('Enter a topic and select at least one question type.')
        else:
            with st.spinner('Building your question bank...'):
                out,demo=ai_or_demo(f'Create {number} university-level practice questions on {topic}, difficulty {level}. Include these formats: {", ".join(types)}. Distribute questions across the formats. Include suggested answers: {include}. Use clear numbering, label each format, make questions unambiguous, and do not invent curriculum facts.','## Practice question bank\n\n### Short-answer questions\n1. Define the central concept and explain its purpose.\n2. Identify the main components and describe their roles.\n\n### Long-answer questions\n3. Explain the topic using a labelled example.\n4. Compare two important principles.\n\n### MCQs\n5. Which option best describes the main concept?\nA. Option A  B. Option B  C. Option C  D. Option D\n\n**Suggested answers:** Use your class notes and textbook to verify each response.')
            status(demo);st.markdown(out);record_activity()

# -------------------- Exam paper --------------------
elif page=='Exam Paper Generator':
    page_header('Exam Paper Generator','Create a structured practice examination with sections, marks, difficulty balance, and a separate answer key.','📑')
    with st.form('exam_form'):
        subject=st.text_input('Subject');topics=st.text_area('Topics / chapters to include',placeholder='List chapters or paste syllabus topics');duration=st.selectbox('Exam duration',['30 minutes','1 hour','1.5 hours','2 hours','3 hours']);marks=st.selectbox('Total marks',[20,30,50,60,75,100]);level=st.selectbox('Difficulty',['Easy','Balanced','Challenging']);go=st.form_submit_button('Generate exam paper',use_container_width=True)
    if go:
        if not subject.strip() or not topics.strip():st.warning('Enter the subject and topics.')
        else:
            with st.spinner('Designing your examination...'):
                out,demo=ai_or_demo(f'Create a complete practice exam. Subject: {subject}. Topics: {topics}. Duration: {duration}. Total marks: {marks}. Difficulty: {level}. Include clear instructions, sections, question numbering, mark allocation adding to exactly {marks}, a sensible mix of MCQs, short and long questions, then a separate answer key/marking guide. Do not invent curriculum requirements.','## Practice Examination\n\n**Instructions:** Attempt all questions.\n\n### Section A — Short questions\nAnswer briefly. Allocate marks according to the selected total.\n\n### Section B — Extended response\nExplain key concepts and apply them to examples.\n\n### Answer guide\nUse your textbook and class notes to check the key concepts.')
            status(demo);st.markdown(out);record_activity()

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
    st.radio('Appearance',['Dark','Light'],key='theme',horizontal=True)
    if st.session_state.theme=='Light':st.markdown('<style>.stApp{background:linear-gradient(135deg,#F8FAFC,#F3E8FF,#EDE9FE);color:#1E293B}h1,h2,h3,p,label,.stMarkdown{color:#1E293B!important}[data-testid="stSidebar"]{background:#F5F3FF}[data-testid="stSidebar"] *{color:#312E81}</style>',unsafe_allow_html=True)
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
                st.error('The API key was found, but the AI request failed.')
                st.code(st.session_state.get('last_ai_error','No detailed error was returned.'),language='text')
    if st.session_state.get('last_ai_error'):
        with st.expander('Last AI connection error'):
            st.code(st.session_state.last_ai_error,language='text')
    st.code('GROQ_API_KEY = "your_actual_key_here"',language='toml')
    st.caption('Add the real key in Streamlit Cloud → Manage app → Settings → Secrets. Never paste it into app.py or GitHub.')

# -------------------- Floating AI helper --------------------
with st.popover('🤖',help='Open SmartStudy AI chat'):
    st.markdown('### Ask SmartStudy AI')
    st.caption('Ask study questions or general questions. Your recent messages stay visible in this session.')
    for who,msg in st.session_state.floating_chat[-8:]:
        with st.chat_message(who):
            st.markdown(msg)
    with st.form('floating_ai_form',clear_on_submit=True):
        fq=st.text_area('Your question',placeholder='What would you like help with?',height=90)
        send=st.form_submit_button('Send to AI ✨',use_container_width=True)
    if send:
        if not fq.strip():
            st.warning('Type a question first.')
        else:
            st.session_state.floating_chat.append(('user',fq.strip()))
            with st.spinner('AI is thinking...'):
                ans=ai(fq.strip(),system='You are SmartStudy AI, a helpful general-purpose assistant. Answer a broad range of questions clearly, safely, and honestly. For academic questions, explain step by step.')
            if ans:
                st.session_state.floating_chat.append(('assistant',ans))
                status(False)
            else:
                err=st.session_state.get('last_ai_error')
                if not api_key():
                    fallback='Live AI is not connected yet because GROQ_API_KEY was not found. Add it in Streamlit Cloud Secrets. You can still use the study tools in Demo Mode.'
                else:
                    fallback='The Groq request failed. Open Settings → Test AI connection to see the exact error and check your API key/model configuration.'
                st.session_state.floating_chat.append(('assistant',fallback))
                status(True)
            st.rerun()
    if st.button('Clear bot conversation',key='clear_floating_chat'):
        st.session_state.floating_chat=[];st.rerun()

st.markdown('<div class="footer">Built with Streamlit + AI · Verify important academic facts with your course material.</div>',unsafe_allow_html=True)
