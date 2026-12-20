import os
import re
import hmac
import hashlib
import sqlite3
import secrets
from datetime import datetime, date, timedelta

import streamlit as st

try:
    from groq import Groq
except Exception:
    Groq = None

try:
    import fitz
except Exception:
    fitz = None

st.set_page_config(
    page_title="Smart Study AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = "smart_study.db"
MODEL_NAME = "openai/gpt-oss-120b"

# ------------------------------ THEME ---------------------------------
if "theme" not in st.session_state:
    st.session_state.theme = "Dark"

DARK = st.session_state.theme == "Dark"
if DARK:
    C = {
        "bg": "#090D1B", "surface": "#11182B", "surface2": "#17213A",
        "text": "#F3F6FF", "muted": "#9AA8C7", "border": "rgba(151,170,220,.15)",
        "primary": "#8B7CFF", "accent": "#39D8E8", "input": "#0D1426",
