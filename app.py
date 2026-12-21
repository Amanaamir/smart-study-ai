import os, re, json, sqlite3, hashlib, secrets, urllib.parse, urllib.request
from datetime import date, datetime, timedelta
import streamlit as st
from io import BytesIO
from collections import defaultdict
from dotenv import load_dotenv
load_dotenv()
st.set_page_config(page_title='SmartStudy AI', page_icon='🎓', layout='wide', initial_sidebar_state='expanded')

# -------------------- Visual system --------------------
st.markdown('''<style>
:root{color-scheme:dark}.stApp{background:linear-gradient(135deg,#070B1C 0%,#101B3D 58%,#071426 100%);color:#fff;font-family:system-ui,-apple-system,'Segoe UI',sans-serif}
.block-container{max-width:1440px;padding-top:1.25rem;padding-bottom:3rem}h1,h2,h3{font-family:system-ui,-apple-system,'Segoe UI',sans-serif!important;color:#fff!important}
p,li,label,.stMarkdown{color:#CBD5E1}.stCaption{color:#AEBBD0}[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"]{background:#0B1430;border-right:1px solid #ffffff20}[data-testid="stSidebar"]>div{padding-top:1.2rem}
.brand{font:700 1.35rem 'Space Grotesk';color:#fff}.brand span{color:#22D3EE}.profile-chip{background:#ffffff10;border:1px solid #ffffff20;border-radius:15px;padding:12px;margin:14px 0}
.sidebar-label{font-size:.68rem;letter-spacing:1.8px;font-weight:800;color:#9CA3AF;margin:1rem 0 .45rem}
[data-testid="stSidebar"] .stButton>button{width:100%;text-align:left;justify-content:flex-start;border-radius:15px!important;min-height:2.7rem;background:transparent!important;border:1px solid transparent!important;color:#E5E7EB!important;font-weight:650!important;transition:all .25s ease;position:relative;overflow:hidden}
[data-testid="stSidebar"] .stButton>button:hover{background:linear-gradient(105deg,#2563EB,#06B6D4)!important;color:white!important;transform:translateX(3px);box-shadow:0 8px 22px #0891B255!important}
[data-testid="stSidebar"] .stButton>button[kind="primary"]{background:linear-gradient(105deg,#2563EB,#06B6D4)!important;color:#fff!important;border-color:#38BDF8!important;box-shadow:0 8px 24px #0891B255!important}
.stButton>button,.stDownloadButton>button,.stFormSubmitButton>button{border-radius:12px!important;background:linear-gradient(110deg,#2563EB,#0891B2)!important;color:white!important;border:1px solid #ffffff26!important;font-weight:700!important;transition:all .25s ease!important}
.stButton>button:hover,.stDownloadButton>button:hover,.stFormSubmitButton>button:hover{background:linear-gradient(110deg,#3B82F6,#06B6D4)!important;transform:translateY(-2px);box-shadow:0 10px 25px #0284C755!important}
.stTextInput input,.stTextArea textarea{border-radius:12px!important;background:#0D1733!important;color:white!important;border:1px solid #ffffff28!important}
div[data-baseweb="select"]>div{background:#0D1733;border-color:#ffffff30;border-radius:12px}
[data-testid="stExpander"]{background:#ffffff0b;border:1px solid #ffffff20;border-radius:15px}
.glass{background:linear-gradient(120deg,#1D4ED8aa,#2563EB88,#06B6D455);border:1px solid #ffffff2a;border-radius:20px;padding:1.25rem 1.4rem;box-shadow:0 15px 45px #09051f55}
.panel{background:#FFFFFF14;border:1px solid #FFFFFF20;border-radius:18px;padding:1.1rem 1.2rem;box-shadow:0 12px 34px #07051b35}
.eyebrow{font-size:.72rem;letter-spacing:1.8px;color:#22D3EE;font-weight:800}.muted{color:#CBD5E1}
.successbox{background:#064E3B55;border:1px solid #34D39977;border-radius:13px;padding:12px}
.warnbox{background:#78350F55;border:1px solid #FBBF2477;border-radius:13px;padding:12px}
.footer{text-align:center;color:#94A3B8;border-top:1px solid #ffffff20;padding:1.5rem;margin-top:3rem;font-size:.82rem}
</style>''', unsafe_allow_html=True)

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

def ai_conversation(history, system='You are SmartStudy AI, a helpful general-purpose assistant and university tutor. Answer directly, maintain context across turns, and explain clearly.'):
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

def extract_uploaded_text(upload):
    name=upload.name.lower(); raw=upload.getvalue()
    if name.endswith('.pdf'):
        from pypdf import PdfReader
        return '\n'.join(page.extract_text() or '' for page in PdfReader(BytesIO(raw)).pages)
    if name.endswith(('.txt','.md')):
        return raw.decode('utf-8',errors='replace')
    if name.endswith(('.png','.jpg','.jpeg','.webp')):
        return ''
    return ''

def parse_quiz_upload_with_ai(paper_text, answers_text, subject='Uploaded paper'):
    prompt=f'You are an accurate university exam marker. Read this uploaded question paper and the student answers. Return ONLY JSON: {{"title":"...","questions":[{{"number":1,"question":"...","correct_answer":"...","student_answer":"...","is_correct":true,"feedback":"...","confidence":"high|medium|low"}}],"summary":"..."}}. Paper text: {paper_text[:24000]} Student answers: {answers_text[:12000]}'
    raw=ai(prompt,system='You are a careful exam marker. Be fair, show uncertainty, and never invent unreadable content.')
    return safe_json(raw)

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

# -------------------- Graphviz DOT Mind Map helpers --------------------
def _dot_escape(text):
    return str(text or '').replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').strip()

def clean_dot_code(raw, fallback_topic='Study Topic'):
    if not raw:
        return ''
    text = re.sub(r'^```(?:dot|graphviz)?\s*|\s*```$', '', raw.strip(), flags=re.I | re.M).strip()
    m = re.search(r'(?:strict\s+)?(?:di)?graph\s+[A-Za-z0-9_"]*\s*\{.*\}', text, flags=re.S)
    if m:
        text = m.group(0).strip()
    if not re.search(r'\b(?:di)?graph\b', text):
        return ''
    return text

def build_dot_mindmap(topic, level, diagram_style='Mind map', outline_text=''):
    clean_topic = (topic or 'Study Topic').strip()
    rankdir = 'TB' if diagram_style == 'Flowchart' else 'LR'
    layout = 'dot' if diagram_style == 'Flowchart' else 'twopi' if diagram_style == 'Mind map' else 'dot'
    prompt = (
        f'Generate ONLY valid Graphviz DOT code for a university-level {diagram_style.lower()} on "{clean_topic}" (difficulty: {level}).\n'
        f'- Start with digraph SmartStudyMindMap {{ and end with }}.\n'
        f'- Use rankdir={rankdir}; and layout={layout}; if appropriate.\n'
        f'- Include node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, color="#38BDF8", fillcolor="#172554", fontcolor="#F8FAFC"];\n'
        f'- Include edge [color="#67E8F9", penwidth=1.6, fontcolor="#E2E8F0", fontsize=10];\n'
        f'- Root node should highlight "{_dot_escape(clean_topic)}" with fillcolor="#4F46E5".\n'
        f'- Create 4-6 clear branches and 1-3 concise child nodes per branch.\n'
        f'- Do NOT include markdown fences or commentary outside the DOT block.'
    )
    if outline_text.strip():
        prompt += '\nBase it on this outline:\n' + outline_text[:4000]
    raw = ai(prompt, system='You output only syntactically valid Graphviz DOT diagrams.')
    cleaned = clean_dot_code(raw, clean_topic)
    if cleaned:
        return cleaned, False

    root_esc = _dot_escape(clean_topic)
    branches = []
    if outline_text.strip():
        current_parent = None
        idx = 0
        for line in outline_text.splitlines():
            m = re.match(r'^(\s*)(?:[-*+]\s+|\d+[.)]\s+)(.+)$', line)
            if not m:
                continue
            indent = len(m.group(1).replace('\t', '    '))
            label = _dot_escape(re.sub(r'\s+', ' ', m.group(2)).strip()[:60])
            idx += 1
            nid = f'n{idx}'
            if indent < 2:
                branches.append(f'  {nid} [label="{label}", fillcolor="#0F766E"];')
                branches.append(f'  root -> {nid};')
                current_parent = nid
            elif current_parent:
                branches.append(f'  {nid} [label="{label}", fillcolor="#1E293B"];')
                branches.append(f'  {current_parent} -> {nid};')
    if not branches:
        defaults = [
            ('Core Definition', ['Key terms', 'Purpose']),
            ('Main Components', ['Structure', 'Relationships']),
            ('Key Process', ['Inputs & steps', 'Outputs']),
            ('Applications', ['Real-world use', 'Case examples']),
            ('Exam Revision', ['Common mistakes', 'Practice prompts']),
        ]
        for i, (b_label, subs) in enumerate(defaults, start=1):
            bid = f'b{i}'
            branches.append(f'  {bid} [label="{_dot_escape(b_label)}", fillcolor="#0F766E"];')
            branches.append(f'  root -> {bid};')
            for j, s_label in enumerate(subs, start=1):
                sid = f's{i}_{j}'
                branches.append(f'  {sid} [label="{_dot_escape(s_label)}", fillcolor="#1E293B"];')
                branches.append(f'  {bid} -> {sid};')

    dot = (
        f'digraph SmartStudyMindMap {{\n'
        f'  graph [rankdir={rankdir}, bgcolor="transparent", pad="0.35", nodesep="0.45", ranksep="0.75"];\n'
        f'  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, color="#38BDF8", fillcolor="#172554", fontcolor="#F8FAFC", penwidth=1.5];\n'
        f'  edge [color="#67E8F9", penwidth=1.6, fontcolor="#E2E8F0", fontsize=10];\n'
        f'  root [label="{root_esc}", fillcolor="#4F46E5", color="#A5B4FC", fontsize=13, penwidth=2.2];\n'
        + '\n'.join(branches)
        + '\n}'
    )
    return dot, True

# -------------------- Local account database --------------------
DB='smartstudy_users.db'
def init_db():
    with sqlite3.connect(DB) as c:
        c.execute('CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, full_name TEXT NOT NULL, salt TEXT NOT NULL, password_hash TEXT NOT NULL)')
        c.execute('CREATE TABLE IF NOT EXISTS assistant_chats(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, title TEXT NOT NULL, messages_json TEXT NOT NULL DEFAULT "[]", created_at TEXT NOT NULL, updated_at TEXT NOT NULL)')
        c.execute("CREATE TABLE IF NOT EXISTS study_sessions(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, session_date TEXT NOT NULL, minutes INTEGER NOT NULL, subject TEXT NOT NULL DEFAULT 'General')")
        c.execute('CREATE TABLE IF NOT EXISTS quiz_results(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, topic TEXT NOT NULL, score INTEGER NOT NULL, total INTEGER NOT NULL, result_date TEXT NOT NULL)')

def delete_account_data(username):
    username = username.strip().lower()
    with sqlite3.connect(DB) as c:
        for tbl in ('study_sessions','quiz_results','assistant_chats','users'):
            c.execute(f'DELETE FROM {tbl} WHERE username=?', (username,))
    try:
        load_progress.clear()
    except Exception:
        pass

def create_assistant_chat(username):
    now=datetime.now().isoformat(timespec='seconds')
    with sqlite3.connect(DB) as c:
        cur=c.execute("INSERT INTO assistant_chats(username,title,messages_json,created_at,updated_at) VALUES(?,?,?,?,?)",
                      (username, 'New chat', '[]', now, now))
        return cur.lastrowid

def load_assistant_chats(username):
    with sqlite3.connect(DB) as c:
        rows=c.execute("SELECT id,title,messages_json,updated_at FROM assistant_chats WHERE username=? ORDER BY updated_at DESC,id DESC",(username,)).fetchall()
    chats=[]
    for chat_id,title,raw,updated in rows:
        try: messages=json.loads(raw or '[]')
        except (TypeError,ValueError): messages=[]
        chats.append({'id':chat_id,'title':title,'messages':messages,'updated_at':updated})
    return chats

def save_assistant_chat(username, chat_id, messages):
    if not chat_id:return
    title='New chat'
    for who,msg in messages:
        if who=='user':
            clean=' '.join(str(msg).strip().split())
            title=clean[:52] + ('…' if len(clean)>52 else '') or 'New chat'
            break
    now=datetime.now().isoformat(timespec='seconds')
    with sqlite3.connect(DB) as c:
        c.execute("UPDATE assistant_chats SET title=?,messages_json=?,updated_at=? WHERE id=? AND username=?",
                  (title,json.dumps(messages,ensure_ascii=False),now,int(chat_id),username))

def delete_assistant_chat(username, chat_id):
    with sqlite3.connect(DB) as c:
        c.execute('DELETE FROM assistant_chats WHERE id=? AND username=?',(int(chat_id),username))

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
for k,v in {'logged':False,'auth_mode':'Login','theme':'Dark','page':'Dashboard','assignments':[],'study_minutes':0,'activities':0,'quiz_history':[],'chat_history':[],'flashcards':[],'last_topic':'','streak_days':[],'study_sessions':[],'uploaded_pdf_names':set(),'notes_output':'','notes_demo':False,'notes_title':'','practice_output':'','practice_demo':False,'practice_title':'','focus_running':False,'focus_started_at':None,'focus_duration':25,'dot_output':'','dot_demo':False,'dot_title':''}.items():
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
    st.markdown(f'<div class="glass"><h1 style="margin:.3rem 0">{icon} {title}</h1><p style="margin:0">{subtitle}</p></div>',unsafe_allow_html=True)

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
    load_progress.clear()

def save_quiz_result(username, item):
    with sqlite3.connect(DB) as c:
        c.execute('INSERT INTO quiz_results(username,topic,score,total,result_date) VALUES(?,?,?,?,?)',
                  (username, item.get('topic','Quiz'), int(item['score']), int(item['total']), item.get('date',date.today().isoformat())))
    load_progress.clear()

@st.cache_data(ttl=15, show_spinner=False)
def load_progress(username):
    with sqlite3.connect(DB) as c:
        study=c.execute('SELECT session_date,minutes,subject FROM study_sessions WHERE username=? ORDER BY session_date', (username,)).fetchall()
        quizzes=c.execute('SELECT topic,score,total,result_date FROM quiz_results WHERE username=? ORDER BY result_date', (username,)).fetchall()
    return study, quizzes

def render_topic_diagram(markdown_text, title, style='Mind map'):
    import matplotlib.pyplot as plt
    import networkx as nx
    import textwrap, math, zlib
    root = (title or 'Main topic').strip()[:72]
    palettes = [
        ['#6D28D9', '#C4B5FD', '#EDE9FE', '#A78BFA'],
        ['#0369A1', '#7DD3FC', '#E0F2FE', '#38BDF8'],
        ['#047857', '#6EE7B7', '#D1FAE5', '#34D399'],
    ]
    palette = palettes[zlib.crc32(root.lower().encode('utf-8')) % len(palettes)]
    graph = nx.DiGraph()
    graph.add_node(0, label=root, depth=0, kind='root')
    stack = [(0, 0)]
    next_id = 1
    for raw in (markdown_text or '').splitlines():
        match = re.match(r'^(\s*)(?:[-*+]\s+|\d+[.)]\s+)(.+)$', raw)
        if not match: continue
        indent = len(match.group(1).replace('\t', '    '))
        depth = max(1, indent // 2 + 1)
        label = re.sub(r'\s+', ' ', match.group(2)).strip()[:90]
        while len(stack) > 1 and stack[-1][1] >= depth: stack.pop()
        parent = stack[-1][0]
        graph.add_node(next_id, label=label, depth=depth)
        graph.add_edge(parent, next_id)
        stack.append((next_id, depth))
        next_id += 1
    if len(graph) < 3: raise ValueError('The outline was too small.')
    pos = nx.spring_layout(graph, seed=42, k=1.8)
    light = st.session_state.get('theme', 'Dark') == 'Light'
    bg = '#F8FAFC' if light else '#171431'
    fg = '#172554' if light else '#FFFFFF'
    fig, ax = plt.subplots(figsize=(12, 8))
    fig.patch.set_facecolor(bg); ax.set_facecolor(bg)
    nx.draw_networkx_edges(graph, pos, edge_color=palette[0], width=1.8, ax=ax)
    for node, data in graph.nodes(data=True):
        wrapped = '\n'.join(textwrap.wrap(data['label'], width=18))
        nx.draw_networkx_nodes(graph, pos, nodelist=[node], node_color=[palette[min(data['depth'],2)]], edgecolors=palette[0], linewidths=2, node_size=3600, ax=ax)
        ax.text(pos[node][0], pos[node][1], wrapped, ha='center', va='center', fontsize=9, fontweight='bold', color='#172554')
    ax.set_title(root, fontsize=16, fontweight='bold', color=fg)
    ax.axis('off'); fig.tight_layout()
    output = BytesIO()
    fig.savefig(output, format='png', dpi=180, bbox_inches='tight', facecolor=bg)
    plt.close(fig); output.seek(0)
    return output

def demo_summary(topic):
    return f'## {topic}\n\n**Overview:** {topic} is best understood by starting with its definition, identifying its key parts, and seeing how those parts connect.\n\n### Key points\n- Core definition\n- Important principles\n- Applications'

def gen_text(topic,level,kind,extra=''):
    prompt=f'Create high-quality university study material. Topic: {topic}. Level: {level}. Task: {kind}. {extra} Avoid fabricated citations.'
    return ai_or_demo(prompt,demo_summary(topic))

def parse_quiz(raw,topic,count):
    data=safe_json(raw);qs=data.get('questions') if isinstance(data,dict) else None
    if not isinstance(qs,list):return None
    valid=[]
    for q in qs[:count]:
        if isinstance(q,dict) and isinstance(q.get('options'),list) and len(q['options'])==4 and isinstance(q.get('answer'),int) and 0<=q['answer']<4:
            valid.append(q)
    return valid if valid else None

def fallback_quiz(topic,count):
    base=[('What is the best starting point for understanding this topic?',['Memorise unrelated facts','Understand its core definition','Skip foundations','Guess'],1)]
    return [{'question':f'{base[0][0]} ({topic})','options':base[0][1],'answer':base[0][2]} for _ in range(count)]

def make_quiz(topic,level,count):
    prompt=f'Create exactly {count} university MCQs on {topic} ({level}). Return ONLY JSON: {{"questions":[{{"question":"...","options":["A","B","C","D"],"answer":0,"explanation":"..."}}]}}.'
    raw=ai(prompt);qs=parse_quiz(raw,topic,count) if raw else None
    if not qs:return fallback_quiz(topic,count), True
    return qs, False

# -------------------- Sidebar --------------------
menu_items = [
    ("🏠", "Dashboard"),
    ("🤖", "AI Study Assistant"),
    ("📝", "Assignment Helper"),
    ("📚", "AI Notes Generator"),
    ("🗺️", "AI Mind Maps"),
    ("🎬", "Video Recommendations"),
    ("📝", "Practice & Exams"),
    ("✅", "Quiz Checker"),
    ("🧠", "Smart Revision Mode"),
    ("📅", "Study Planner"),
    ("⏱️", "Focus Mode"),
]
all_pages = [label for _, label in menu_items] + ["Student Profile", "My Performance & Analytics", "Settings"]
if st.session_state.page not in all_pages:
    st.session_state.page = "Dashboard"

with st.sidebar:
    st.markdown('<div class="brand">🎓 SmartStudy <span>AI</span></div>',unsafe_allow_html=True)
    st.markdown(f'<div class="profile-chip"><b>👩‍🎓 {st.session_state.full_name}</b><br><span style="font-size:.78rem;color:#A5B4FC">University Student</span></div>',unsafe_allow_html=True)
    for icon, label in menu_items:
        if st.button(f"{icon}  {label}", key="nav_"+label, use_container_width=True, type="primary" if st.session_state.page==label else "secondary"):
            st.session_state.page=label;st.rerun()
    if st.button("📊  My Progress",key="nav_MyProgress",use_container_width=True,type="primary" if st.session_state.page=="My Performance & Analytics" else "secondary"):
        st.session_state.page="My Performance & Analytics";st.rerun()
    if st.button("👤  Student Profile",key="nav_Profile",use_container_width=True,type="primary" if st.session_state.page=="Student Profile" else "secondary"):
        st.session_state.page="Student Profile";st.rerun()
    st.markdown('---')
    if st.button("⚙️  Settings",key="nav_Settings",use_container_width=True,type="primary" if st.session_state.page=="Settings" else "secondary"):
        st.session_state.page="Settings";st.rerun()
    if st.button('↪ Log out',key='sidebar_logout',use_container_width=True):
        st.session_state.logged=False;st.session_state.auth_mode='Login';st.rerun()

page=st.session_state.page

# -------------------- Pages --------------------
if page=='Dashboard':
    first_name = st.session_state.full_name.split()[0]
    page_header(f'Welcome back, {first_name}!', 'Here is your learning overview.', '🏠')
    study_rows, quiz_rows = load_progress(st.session_state.username)
    total_minutes = sum(int(r[1]) for r in study_rows)
    valid_q = [r for r in quiz_rows if int(r[2]) > 0]
    avg_pct = (100 * sum(int(r[1]) for r in valid_q) / sum(int(r[2]) for r in valid_q)) if valid_q else None
    c1, c2, c3, c4 = st.columns(4)
    c1.metric('Overall Average', f'{avg_pct:.1f}%' if avg_pct is not None else '—')
    c2.metric('Quizzes Attempted', len(quiz_rows))
    c3.metric('Study Hours', f'{total_minutes/60:.1f}')
    c4.metric('Study Streak', f'{streak()} days')

elif page=='Student Profile':
    page_header('Student Profile','Manage your learning identity.','👤')
    st.text_input('Full name',value=st.session_state.full_name,disabled=True)
    st.text_input('Username',value=st.session_state.username,disabled=True)

elif page=='AI Study Assistant':
    page_header('AI Study Assistant','Ask questions and continue saved conversations.','🤖')
    username=st.session_state.username
    chats=load_assistant_chats(username)
    selected_id=st.session_state.get('assistant_chat_id')
    history_col,chat_col=st.columns([1.15,3.4])
    with history_col:
        if st.button('＋ New chat',use_container_width=True,type='primary'):
            st.session_state.assistant_chat_id=create_assistant_chat(username)
            st.session_state.chat_history=[];st.rerun()
        for chat in chats:
            if st.button(('● ' if chat['id']==selected_id else '　')+chat['title'],key=f"c_{chat['id']}",use_container_width=True):
                st.session_state.assistant_chat_id=chat['id'];st.session_state.chat_history=chat['messages'];st.rerun()
    with chat_col:
        for who,msg in st.session_state.chat_history:
            with st.chat_message(who,avatar='🧑‍🎓' if who=='user' else '🤖'):st.markdown(msg)
        user_msg=st.chat_input('Ask a question...')
        if user_msg:
            if not st.session_state.get('assistant_chat_id'):
                st.session_state.assistant_chat_id=create_assistant_chat(username)
            st.session_state.chat_history.append(('user',user_msg.strip()))
            ans=ai_conversation(st.session_state.chat_history)
            st.session_state.chat_history.append(('assistant',ans or 'Connect GROQ_API_KEY for live answers.'))
            save_assistant_chat(username,st.session_state.assistant_chat_id,st.session_state.chat_history)
            st.rerun()

elif page=='AI Notes Generator':
    page_header('AI Notes Generator','Create organised, exam-ready notes.','📚')
    topic,level=topic_controls('notes_topic')
    if st.button('Generate proper study notes',use_container_width=True) and topic.strip():
        out,demo=gen_text(topic,level,'Create detailed university study notes with headings, examples, and review questions.')
        st.session_state.notes_output=out;st.session_state.notes_demo=demo;record_activity()
    if st.session_state.get('notes_output'):
        status(st.session_state.notes_demo);st.markdown(st.session_state.notes_output)

elif page=='Assignment Helper':
    page_header('Assignment Helper','Understand your assignment and build an outline.','📝')
    prompt=st.text_area('Paste your assignment instructions',height=140)
    if st.button('Help me with this assignment',use_container_width=True) and prompt.strip():
        out,demo=ai_or_demo(prompt,'## Assignment guidance\n\nBreak the prompt into clear requirements and build an outline.')
        status(demo);st.markdown(out);record_activity()

elif page=='Smart Revision Mode':
    page_header('Smart Revision Mode','Focused recap and active-recall prompts.','🧠')
    topic,level=topic_controls('revision_topic')
    if st.button('Build my revision session',use_container_width=True) and topic.strip():
        out,demo=gen_text(topic,level,'Create a revision pack with recap, key facts, and active-recall prompts.')
        st.session_state.revision_output=out;st.session_state.revision_demo=demo;record_activity()
    if st.session_state.get('revision_output'):status(st.session_state.revision_demo);st.markdown(st.session_state.revision_output)

elif page=='Practice & Exams':
    page_header('Practice & Exams','Generate a quick quiz or exam paper.','📝')
    assessment_type=st.radio('Type',['Quiz','Exam'],horizontal=True)
    topic=st.text_input('Subject / topic')
    level=st.selectbox('Difficulty',['Easy','Balanced','Challenging'])
    number=st.slider('Questions',5,20,10)
    if st.button('Generate '+assessment_type,use_container_width=True) and topic.strip():
        if assessment_type=='Quiz':
            qs,demo=make_quiz(topic.strip(),level,number)
            st.session_state.generated_quiz={'topic':topic.strip(),'questions':qs,'demo':demo,'submitted':False,'answers':{}}
        else:
            out,demo=ai_or_demo(f'Create a {number}-question exam on {topic} ({level}).','## Exam Paper\n\n1. Explain the core principles.')
            st.session_state.practice_output=out;st.session_state.practice_demo=demo
        record_activity()
    quiz=st.session_state.get('generated_quiz')
    if quiz and assessment_type=='Quiz':
        if not quiz.get('submitted'):
            with st.form('quiz_form'):
                sel={i:st.radio(f"Q{i+1}. {q['question']}",q['options'],index=None,key=f'qz_{i}') for i,q in enumerate(quiz['questions'])}
                if st.form_submit_button('Submit quiz',use_container_width=True):
                    quiz['answers']={str(i):v for i,v in sel.items()};quiz['submitted']=True;st.rerun()
        else:
            score=sum(1 for i,q in enumerate(quiz['questions']) if quiz['answers'].get(str(i))==q['options'][q['answer']])
            st.success(f"Result: {score} / {len(quiz['questions'])}")
            if not quiz.get('saved'):
                save_quiz_result(st.session_state.username,{'topic':quiz['topic'],'score':score,'total':len(quiz['questions']),'date':date.today().isoformat()})
                quiz['saved']=True
    elif assessment_type=='Exam' and st.session_state.get('practice_output'):
        status(st.session_state.practice_demo);st.markdown(st.session_state.practice_output)

elif page=='Quiz Checker':
    page_header('Quiz & Exam Checker','Upload a quiz/exam paper and submit your answers for marking.','✅')
    uploaded=st.file_uploader('Upload paper (PDF, TXT, MD, PNG, JPG)',type=['pdf','txt','md','png','jpg','jpeg','webp'])
    if uploaded:
        txt=extract_uploaded_text(uploaded)
        if txt.strip():st.session_state.uploaded_exam_text=txt;st.session_state.uploaded_exam_name=uploaded.name;st.success(f'Read {uploaded.name}')
        else:st.warning('No readable text found.')
    if st.session_state.get('uploaded_exam_text'):
        ans=st.text_area('Your answers',height=160)
        if st.button('Check answers',use_container_width=True) and ans.strip():
            res=parse_quiz_upload_with_ai(st.session_state.uploaded_exam_text,ans)
            if res:st.json(res)
            else:st.error('Could not mark this paper.')

elif page=='AI Mind Maps':
    page_header('AI Mind Maps & Diagrams','Generate Graphviz DOT AI mind maps, concept outlines, and flowcharts from any study topic.','🗺️')
    topic,level=topic_controls('mind_topic')
    diagram_style=st.selectbox('Visual style',['Mind map','Flowchart','Diagram'],key='diagram_style')
    col1, col2 = st.columns(2)
    with col1:
        gen_dot = st.button('🕸️ Generate DOT AI Mind Map', use_container_width=True, type='primary')
    with col2:
        gen_both = st.button('✨ Generate DOT + Outline Diagram', use_container_width=True)

    if gen_dot or gen_both:
        if not topic.strip():
            st.warning('Enter a topic first.')
        else:
            if gen_both:
                prompt=f'Design a concise university-level {diagram_style.lower()} outline for: {topic} ({level}). Return ONLY a nested Markdown outline.'
                fallback='## '+topic+'\n- Core concept\n  - Definition\n  - Key terms\n- Structure\n  - Components\n- Applications\n  - Examples'
                outline_out, outline_demo = ai_or_demo(prompt, fallback)
                st.session_state.mind_output=outline_out;st.session_state.mind_demo=outline_demo
                st.session_state.mind_title=topic;st.session_state.mind_style=diagram_style
            dot_code, dot_demo = build_dot_mindmap(topic.strip(), level, diagram_style, outline_text=st.session_state.get('mind_output','') if gen_both else '')
            st.session_state.dot_output=dot_code;st.session_state.dot_demo=dot_demo;st.session_state.dot_title=topic.strip()
            record_activity()

    if st.session_state.get('dot_output') or st.session_state.get('mind_output'):
        status(st.session_state.get('dot_demo',False) or st.session_state.get('mind_demo',False))
        tab_dot, tab_png, tab_edit = st.tabs(['🕸️ DOT Mind Map', '🖼️ Outline & PNG Diagram', '✏️ DOT Code'])
        with tab_dot:
            dot_src=st.session_state.get('dot_output','')
            if dot_src:
                st.graphviz_chart(dot_src, use_container_width=True)
                st.download_button('⬇️ Download DOT file (.dot)', data=dot_src.encode('utf-8'), file_name='smartstudy_mindmap.dot', mime='text/vnd.graphviz', use_container_width=True)
            else:
                st.info('Click **Generate DOT AI Mind Map** to build a DOT graph.')
        with tab_png:
            if st.session_state.get('mind_output'):
                st.markdown(st.session_state.mind_output)
                try:
                    diagram=render_topic_diagram(st.session_state.mind_output, st.session_state.get('mind_title', topic or 'Study topic'), st.session_state.get('mind_style','Mind map'))
                    st.image(diagram, use_container_width=True)
                    st.download_button('⬇️ Download diagram as PNG', data=diagram.getvalue(), file_name='smartstudy_diagram.png', mime='image/png', use_container_width=True)
                except Exception as e:
                    st.info('Outline ready; PNG note: '+str(e)[:160])
            else:
                st.info('Click **Generate DOT + Outline Diagram** to build both views.')
        with tab_edit:
            edited_dot=st.text_area('Graphviz DOT source', value=st.session_state.get('dot_output',''), height=280, key='dot_editor_area')
            if st.button('Apply DOT edits', key='apply_dot_edits', use_container_width=True):
                st.session_state.dot_output=clean_dot_code(edited_dot) or edited_dot.strip()
                st.rerun()

elif page=='Study Planner':
    page_header('Study Planner','Build a realistic study schedule.','📅')
    subject=st.text_input('Subject');topics=st.text_area('Topics');days=st.slider('Days',1,30,7)
    if st.button('Create study plan',use_container_width=True) and subject.strip():
        out,demo=ai_or_demo(f'{days}-day study plan for {subject}: {topics}','## Study plan\n\nStudy daily with active recall.')
        status(demo);st.markdown(out);record_activity()

elif page=='Focus Mode':
    import time
    from streamlit_autorefresh import st_autorefresh
    page_header('Focus Mode','Run a timed study block and save completed study time.','⏱️')
    focus_subject=st.text_input('Study subject',key='focus_subject_input')
    minutes=st.select_slider('Length',options=[15,20,25,30,45,60],value=25)
    if not st.session_state.get('focus_running'):
        if st.button('▶ Start focus session',use_container_width=True):
            st.session_state.focus_running=True;st.session_state.focus_started_at=time.time();st.session_state.focus_duration=minutes;st.rerun()
    else:
        st_autorefresh(interval=1000,key='focus_countdown_refresh')
        elapsed=max(0,int(time.time()-st.session_state.focus_started_at));remaining=max(0,int(st.session_state.focus_duration*60-elapsed))
        st.markdown(f'<div class="glass" style="text-align:center"><div style="font-size:3.5rem;font-weight:800">{remaining//60:02d}:{remaining%60:02d}</div></div>',unsafe_allow_html=True)
        if st.button('✓ Finish & save',use_container_width=True):
            save_study_session(st.session_state.username,max(1,elapsed//60),focus_subject.strip() or 'General')
            st.session_state.focus_running=False;record_activity();st.rerun()

elif page=='Video Recommendations':
    page_header('Video Recommendations','Find topic-specific learning videos on YouTube.','🎬')
    topic=st.text_input('Topic',value=st.session_state.last_topic)
    if topic.strip():
        st.link_button('Search YouTube ↗',f'https://www.youtube.com/results?search_query={urllib.parse.quote_plus(topic+" university lecture")}',use_container_width=True)

elif page=='My Performance & Analytics':
    page_header('My Progress','Explore your real study time and quiz results.','📊')
    study_rows,quiz_rows=load_progress(st.session_state.username)
    st.metric('Recorded study minutes', sum(int(r[1]) for r in study_rows))
    st.metric('Quiz attempts', len(quiz_rows))

elif page=='Settings':
    page_header('Settings','Personalise your SmartStudy AI experience.','⚙️')
    st.radio('Appearance',['Dark','Light'],key='theme_widget',horizontal=True,on_change=apply_theme_choice)
    _accent_to_dot = {'Blue':'🔵 Blue','Cyan':'🩵 Cyan','Purple':'🟣 Purple','Pink':'🩷 Pink'}
    if 'accent_dot_widget' not in st.session_state:
        st.session_state.accent_dot_widget = _accent_to_dot.get(st.session_state.accent_choice, '🔵 Blue')
    st.radio('Accent colour', ['🔵 Blue', '🩵 Cyan', '🟣 Purple', '🩷 Pink'], key='accent_dot_widget', horizontal=True, on_change=apply_accent_choice)

with st.popover('🤖',help='Open SmartStudy AI'):
    if st.button('Open AI Study Assistant',key='open_full_ai_chat',use_container_width=True):
        st.session_state.page='AI Study Assistant';st.rerun()

st.markdown('<div class="footer">Built with Streamlit + AI · Verify important academic facts with your course material.</div>',unsafe_allow_html=True)
