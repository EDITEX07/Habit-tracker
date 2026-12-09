# app.py
# -------------
# Streamlit habit‑tracker with AI chat
# ------------------------------------
# Dependencies: streamlit, openai, pytz, python‑dateutil, uuid
# ------------------------------------

import streamlit as st
from datetime import datetime
import uuid
import pytz
import json
import os
import openai

# ------------------------------------------------------------------
# 1️⃣  Configuration & helpers
# ------------------------------------------------------------------
DATA_FILE = "habits.json"

def load_habits():
    if not os.path.isfile(DATA_FILE):
        return []
    with open(DATA_FILE, "r", encoding="utf‑8") as f:
        return json.load(f)

def save_habits(habits):
    with open(DATA_FILE, "w", encoding="utf‑8") as f:
        json.dump(habits, f, indent=2)

def get_today():
    tz = pytz.timezone("UTC")  # change to your local TZ if desired
    return datetime.now(tz).strftime("%Y-%m-%d")

def add_completion(habits, habit_id):
    for h in habits:
        if h["id"] == habit_id:
            today = get_today()
            if today not in h.get("completed", []):
                h.setdefault("completed", []).append(today)
            break

def ask_openai(prompt, max_tokens=400):
    try:
        resp = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"⚠️ {e}"

# ------------------------------------------------------------------
# 2️⃣  Streamlit session state
# ------------------------------------------------------------------
if "habits" not in st.session_state:
    st.session_state.habits = load_habits()
if "new_habit" not in st.session_state:
    st.session_state.new_habit = False

# ------------------------------------------------------------------
# 3️⃣  Page layout (dark theme)
# ------------------------------------------------------------------
st.set_page_config(
    page_title="Habit Tracker & AI",
    layout="centered",
    initial_sidebar_state="collapsed",
    page_icon="🏠",
)

st.markdown(
    """
    <style>
    body {background:#121212;color:#e0e0e0;}
    .stButton>button {background:#1e88e5;color:white;}
    .stTextArea textarea {background:#1e1e1e;color:white;}
    .glass-card {background:rgba(255,255,255,0.05);border-radius:12px;padding:12px;margin:8px 0;}
    .habit-header{display:flex;justify-content:space-between;align-items:center;}
    .habit-title{font-weight:600;font-size:1.1rem;}
    .habit-category{font-size:0.85rem;color:#aaa;}
    .progress-ring{position:relative;width:120px;height:120px;margin:auto;}
    .progress-ring circle{fill:none;stroke-width:12;}
    .progress-ring .bg{stroke:#444;}
    .progress-ring .progress{stroke:#4caf50;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------
# 4️⃣  Header
# ------------------------------------------------------------------
now = datetime.now()
greet = (
    "Good morning"
    if now.hour < 12
    else "Good afternoon"
    if now.hour < 18
    else "Good evening"
)
st.markdown(f"<h1 style='text-align:center;'>{greet}!</h1>", unsafe_allow_html=True)
st.markdown(
    f"<h3 style='text-align:center;'>{now.strftime('%A, %B %d, %Y')}</h3>",
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------
# 5️⃣  Progress ring
# ------------------------------------------------------------------
def completion_percent(habits):
    if not habits:
        return 0
    total = len(habits)
    completed = sum(
        1 for h in habits if get_today() in h.get("completed", [])
    )
    return int(completed / total * 100)

percent = completion_percent(st.session_state.habits)
st.markdown(
    f"""
    <div class="progress-ring">
        <svg width="120" height="120">
            <circle class="bg" cx="60" cy="60" r="54"/>
            <circle class="progress" cx="60" cy="60" r="54" stroke-dasharray="339.292" stroke-dashoffset="{339.292 - percent/100*339.292}"/>
        </svg>
        <div style="position:absolute;top:0;left:0;width:120px;height:120px;display:flex;align-items:center;justify-content:center;font-size:1.5rem;font-weight:700;">{percent}%</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------
# 6️⃣  Habit list
# ------------------------------------------------------------------
st.markdown("<h2>My Habits</h2>", unsafe_allow_html=True)
for h in st.session_state.habits:
    completed_today = get_today() in h.get("completed", [])
    st.markdown(
        f"""
        <div class="glass-card">
            <div class="habit-header">
                <div>
                    <div class="habit-title">{h['name']}</div>
                    <div class="habit-category">{h['category']}</div>
                </div>
                <button class="habit-btn" onclick="fetch('/_streamlit/events?event=complete_{h['id']}',{{method:'POST'}})">{'✓' if completed_today else 'Add'}</button>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ------------------------------------------------------------------
# 7️⃣  Add‑habit form
# ------------------------------------------------------------------
if st.session_state.new_habit:
    with st.expander("Add New Habit", expanded=True):
        name = st.text_input("Habit name")
        category = st.selectbox(
            "Category",
            [
                "Fitness",
                "Study",
                "Productivity",
                "Health",
                "Reading",
                "Personal Growth",
                "Sleep",
                "Custom",
            ],
        )
        if st.button("Save"):
            new_id = str(uuid.uuid4())
            st.session_state.habits.append(
                {"id": new_id, "name": name, "category": category, "completed": []}
            )
            save_habits(st.session_state.habits)
            st.session_state.new_habit = False
            st.rerun()
else:
    if st.button("Add Habit"):
        st.session_state.new_habit = True

# ------------------------------------------------------------------
# 8️⃣  Chat with the AI
# ------------------------------------------------------------------
st.markdown("<h2>Chat with the AI</h2>", unsafe_allow_html=True)
prompt = st.text_area("Ask me anything…", height=80)
if st.button("Send"):
    with st.spinner("Thinking…"):
        answer = ask_openai(prompt, max_tokens=400)
    st.success(answer)

# ------------------------------------------------------------------
# 9️⃣  Bottom navigation (demo)
# ------------------------------------------------------------------
st.markdown(
    """
    <div style="display:flex;justify-content:center;margin-top:20px;">
        <button onclick="location.reload();" style="margin:0 8px;">🏠 Home</button>
        <button style="margin:0 8px;">📋 My Habits</button>
        <button style="margin:0 8px;">📈 Analytics</button>
        <button style="margin:0 8px;">📅 Calendar</button>
    </div>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------
# 🔟  Handle habit completion via custom endpoint
# ------------------------------------------------------------------
try:
    query_params = st.experimental_get_query_params()
except AttributeError:
    query_params = {}

event = query_params.get("event", [None])[0]
if event and event.startswith("complete_"):
    habit_id = event.split("_")[1]
    add_completion(st.session_state.habits, habit_id)
    save_habits(st.session_state.habits)
    st.experimental_set_query_params()  # clear the event
    st.rerun()
