# ------------------------------------------------------------------
# 0️⃣  Imports & constants
# ------------------------------------------------------------------
import streamlit as st
import openai
import uuid
import json
import os
from datetime import datetime
import pytz

# ------------------------------------------------------------------
# 1️⃣  OpenAI helper
# ------------------------------------------------------------------
def ask_openai(prompt: str, model: str = "gpt-4o-mini", max_tokens: int = 4096, temperature: float = 0.7) -> str:
    try:
        # New OpenAI API (>=1.0.0)
        response = openai.ChatCompletion.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"⚠️ Error: {e}"

# ------------------------------------------------------------------
# 2️⃣  Habit persistence helpers
# ------------------------------------------------------------------
HABITS_FILE = "habits.json"

def load_habits() -> list:
    if not os.path.exists(HABITS_FILE):
        return []
    with open(HABITS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_habits(habits: list):
    with open(HABITS_FILE, "w", encoding="utf-8") as f:
        json.dump(habits, f, indent=2)

def get_today() -> str:
    return datetime.now(pytz.timezone("Asia/Kolkata")).strftime("%Y-%m-%d")

def add_completion(habits: list, habit_id: str):
    for h in habits:
        if h["id"] == habit_id:
            today = get_today()
            if today not in h.get("completed", []):
                h.setdefault("completed", []).append(today)
            break

# ------------------------------------------------------------------
# 3️⃣  Session state initialization
# ------------------------------------------------------------------
if "habits" not in st.session_state:
    st.session_state.habits = load_habits()
if "new_habit" not in st.session_state:
    st.session_state.new_habit = False

# ------------------------------------------------------------------
# 4️⃣  Custom CSS (embedded)
# ------------------------------------------------------------------
st.markdown(
    """
    <style>
    body {font-family:system-ui, sans-serif;background:#0a0a0a;color:#e0e0e0;}
    .progress-ring {position:relative;width:120px;height:120px;margin:auto;}
    .progress-ring .bg {fill:none;stroke:#333;stroke-width:8;}
    .progress-ring .progress {fill:none;stroke:#2ecc71;stroke-width:8;stroke-linecap:round;}
    .glass-card {background:rgba(255,255,255,0.08);border-radius:12px;padding:12px;margin:8px 0;}
    .habit-header {display:flex;justify-content:space-between;align-items:center;}
    .habit-title {font-weight:600;}
    .habit-category {font-size:0.9rem;color:#bbb;}
    .habit-btn {background:#2ecc71;border:none;color:#fff;padding:6px 12px;border-radius:6px;cursor:pointer;}
    .habit-btn:hover {background:#27ae60;}
    .bottom-nav {position:fixed;bottom:0;left:0;width:100%;background:#1a1a1a;display:flex;justify-content:space-around;padding:12px 0;}
    .nav-item {color:#bbb;font-size:1.8rem;cursor:pointer;}
    .nav-item:hover {color:#fff;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------
# 5️⃣  Header
# ------------------------------------------------------------------
now = datetime.now()
greet = "Good morning" if now.hour < 12 else "Good afternoon" if now.hour < 18 else "Good evening"
st.markdown(f"<h1 style='text-align:center;'>{greet}!</h1>", unsafe_allow_html=True)
st.markdown(f"<h3 style='text-align:center;'>{now.strftime('%A, %B %d, %Y')}</h3>", unsafe_allow_html=True)

# ------------------------------------------------------------------
# 6️⃣  Progress ring
# ------------------------------------------------------------------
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

# ------------------------------------------------------------------
# 7️⃣  Habit list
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
# 8️⃣  Add‑habit form
# ------------------------------------------------------------------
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
# 9️⃣  Chat with the AI
# ------------------------------------------------------------------
st.markdown("<h2>Chat with the AI</h2>", unsafe_allow_html=True)
prompt = st.text_area("Ask me anything…", height=80)
if st.button("Send"):
    with st.spinner("Thinking…"):
        answer = ask_openai(prompt, max_tokens=4096)
    st.success(answer)

# ------------------------------------------------------------------
# 🔟  Bottom navigation (demo)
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
# 1️⃣  Handle habit completion via custom endpoint
# ------------------------------------------------------------------
# Safe extraction of query params – works even on older Streamlit releases
try:
    query_params = st.experimental_get_query_params()
except AttributeError:
    query_params = {}

event = query_params.get("event", [None])[0]
if event and event.startswith("complete_"):
    habit_id = event.split("_")[1]
    add_completion(st.session_state.habits, habit_id)
    save_habits(st.session_state.habits)
    st.experimental_set_query_params()   # clear the event
    st.rerun()
