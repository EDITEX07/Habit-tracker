#!/usr/bin/env python
# app.py

import os
import json
import uuid
from datetime import datetime
import streamlit as st
import openai

# ------------------------------------------------------------------
# 1️⃣  OpenAI setup
# ------------------------------------------------------------------
openai.api_key = os.getenv("OPENAI_API_KEY")
if not openai.api_key:
    st.error("❌ OpenAI API key not found. Set the OPENAI_API_KEY env variable.")
    st.stop()

def ask_openai(prompt: str, model: str = "gpt-4o-mini", max_tokens: int = 2048) -> str:
    """Send a prompt to OpenAI and return the assistant’s reply."""
    try:
        resp = openai.ChatCompletion.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.7,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"❌ Error calling OpenAI: {e}"

# ------------------------------------------------------------------
# 2️⃣  Habit‑tracker helpers
# ------------------------------------------------------------------
DATA_FILE = "habits.json"

def load_habits() -> list:
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_habits(habits: list) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(habits, f, indent=2, ensure_ascii=False)

def get_today() -> str:
    return datetime.now().strftime("%Y-%m-%d")

def add_completion(habits: list, habit_id: str) -> None:
    for h in habits:
        if h["id"] == habit_id:
            today = get_today()
            if today not in h.get("completed", []):
                h.setdefault("completed", []).append(today)
            break

# ------------------------------------------------------------------
# 3️⃣  Streamlit UI
# ------------------------------------------------------------------
st.set_page_config(page_title="Habit Tracker + AI", layout="wide")

# --- Load or init data -------------------------------------------
if "habits" not in st.session_state:
    st.session_state.habits = load_habits()
if "new_habit" not in st.session_state:
    st.session_state.new_habit = False

# --- Styling ------------------------------------------------------
st.markdown(
    """
    <style>
    body {font-family:system-ui, sans-serif;background:#0e1117;color:#e8e6ed;}
    .glass-card {background:rgba(255,255,255,0.07);border-radius:12px;padding:16px;margin:8px 0;}
    .habit-header {display:flex;justify-content:space-between;align-items:center;}
    .habit-title {font-size:1.2rem;font-weight:600;}
    .habit-category {font-size:0.9rem;color:#aaa;}
    .habit-btn {background:#1677ff;color:#fff;border:none;padding:6px 12px;border-radius:6px;}
    .habit-btn:hover {background:#0052cc;}
    .progress-ring {position:relative;width:120px;height:120px;margin:auto;}
    .progress-ring svg {transform:rotate(-90deg);}
    .progress-ring circle {stroke-width:12;fill:none;}
    .progress-ring .bg {stroke:#333;}
    .progress-ring .progress {stroke:#00ff7f;stroke-dasharray:339.292;}
    .bottom-nav {position:fixed;bottom:0;left:0;right:0;background:rgba(3,5,11,0.8);display:flex;justify-content:space-around;padding:12px 0;backdrop-filter:blur(10px);}
    .nav-item {color:#1677ff;font-size:1.2rem;cursor:pointer;}
    .nav-item:hover {color:#fff;}
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Header -------------------------------------------------------
now = datetime.now()
greet = "Good morning" if now.hour < 12 else "Good afternoon" if now.hour < 18 else "Good evening"
st.markdown(f"<h1 style='text-align:center;'>{greet}!</h1>", unsafe_allow_html=True)
st.markdown(f"<h3 style='text-align:center;'>{now.strftime('%A, %B %d, %Y')}</h3>", unsafe_allow_html=True)

# --- Progress ring ------------------------------------------------
def completion_percent(habits):
    if not habits:
        return 0
    total = len(habits)
    completed = sum(1 for h in habits if get_today() in h.get("completed", []))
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

# --- Habit list ---------------------------------------------------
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

# --- Add‑habit form -----------------------------------------------
if st.session_state.new_habit:
    with st.expander("Add New Habit", expanded=True):
        name = st.text_input("Habit name")
        category = st.selectbox("Category", ["Fitness","Study","Productivity","Health","Reading","Personal Growth","Sleep","Custom"])
        if st.button("Save"):
            new_id = str(uuid.uuid4())
            st.session_state.habits.append({"id": new_id, "name": name, "category": category, "completed": []})
            save_habits(st.session_state.habits)
            st.session_state.new_habit = False
            st.rerun()
else:
    if st.button("Add Habit"):
        st.session_state.new_habit = True

# ------------------------------------------------------------------
# 4️⃣  OpenAI chat section
# ------------------------------------------------------------------
st.markdown("<h2>Chat with the AI</h2>", unsafe_allow_html=True)
prompt = st.text_area("Ask me anything…", height=80)
if st.button("Send"):
    with st.spinner("Thinking…"):
        answer = ask_openai(prompt, max_tokens=4096)  # no hard limit – adjust as needed
    st.success(answer)

# ------------------------------------------------------------------
# 5️⃣  Bottom navigation (demo)
# ------------------------------------------------------------------
st.markdown(
    """
    <div class="bottom-nav">
        <div class="nav-item" onclick="location.reload();">🏠</div>
        <div class="nav-item" onclick="alert('My Habits');">📋</div>
        <div class="nav-item" onclick="alert('Analytics');">📈</div>
        <div class="nav-item" onclick="alert('Calendar');">📅</div>
        <div class="nav-item" onclick="alert('Profile');">👤</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------
# 6️⃣  Handle habit completion via custom endpoint
# ------------------------------------------------------------------
if st.experimental_get_query_params().get("event"):
    event = st.experimental_get_query_params()["event"][0]
    if event.startswith("complete_"):
        habit_id = event.split("_")[1]
        add_completion(st.session_state.habits, habit_id)
        save_habits(st.session_state.habits)
        st.experimental_set_query_params()  # clear query
        st.rerun()
