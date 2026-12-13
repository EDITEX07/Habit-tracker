# app.py
import datetime
import json
import os
import streamlit as st

# ---------- Helpers ------------------------------------------------------- #
def _today_key() -> str:
    """Return a string like '2024‑12‑13' for today's date."""
    return datetime.date.today().isoformat()


def _load_data() -> dict:
    """Load habit data from session state (or create a new one)."""
    return st.session_state.setdefault("habits", {})


def _save_data(data: dict):
    """Persist the data back into session state."""
    st.session_state.habits = data


def _add_habit(name: str):
    """Create a new habit entry."""
    data = _load_data()
    data.setdefault(name, {"created": _today_key(), "log": {}})
    _save_data(data)


def _toggle_today(name: str):
    """Mark/unmark today as done for a habit."""
    data = _load_data()
    log = data[name]["log"]
    today = _today_key()
    log[today] = not log.get(today, False)
    _save_data(data)


def _habit_progress(name: str) -> float:
    """Return percentage of days the habit was done in the current month."""
    data = _load_data()
    log = data[name]["log"]
    month = datetime.date.today().month
    days_in_month = (datetime.date.today().replace(day=28) + datetime.timedelta(days=4)).day
    done = sum(1 for d, val in log.items() if val and datetime.datetime.strptime(d, "%Y-%m-%d").month == month)
    return done / days_in_month if days_in_month else 0


# ---------- Streamlit UI ------------------------------------------------- #
st.set_page_config(page_title="Habit Tracker", layout="wide")

# Reddish theme via custom CSS
st.markdown(
    """
    <style>
    body { background: #f8f0f3; color: #4a4a4a; }
    .stButton button { background:#d32f2f; color:white; border:none; }
    .stButton button:hover { background:#b71c1c; }
    .habit-card { background:#ffebee; padding:1rem; border-radius:8px; margin:0.5rem 0; }
    .habit-card h4 { margin:0; }
    .habit-card button { float:right; }
    .progress { background:#ffccbc; height:8px; border-radius:4px; overflow:hidden; }
    .progress div { background:#d32f2f; height:100%; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🔴 Habit Tracker")

# ---------- Add a new habit --------------------------------------------- #
with st.form("add_form"):
    new_habit = st.text_input("New habit name", key="new_habit_input")
    submitted = st.form_submit_button("Add habit")
    if submitted and new_habit.strip():
        _add_habit(new_habit.strip())
        st.success(f"Added *{new_habit.strip()}*")
        st.experimental_rerun()

# ---------- Habit list --------------------------------------------------- #
habits = _load_data()
if not habits:
    st.info("No habits yet. Add one above.")
else:
    cols = st.columns(3)
    for i, (name, meta) in enumerate(habits.items()):
        with cols[i % 3]:
            with st.container():
                st.markdown(f'<div class="habit-card"><h4>{name}</h4>', unsafe_allow_html=True)

                # Show today's status
                today_done = meta["log"].get(_today_key(), False)
                btn_text = "✓ Done" if today_done else "Mark as Done"
                if st.button(btn_text, key=f"toggle_{name}"):
                    _toggle_today(name)
                    st.experimental_rerun()

                # Progress bar for the current month
                progress = _habit_progress(name)
                st.markdown(
                    f'''
                    <div class="progress"><div style="width:{progress*100}%"></div></div>
                    <small>{int(progress*100)}% this month</small>
                    ''',
                    unsafe_allow_html=True,
                )

                # Optional: show log for the last 7 days
                last_7 = sorted(meta["log"].keys(), reverse=True)[:7]
                if last_7:
                    st.markdown("**Last 7 days:**")
                    for d in last_7:
                        status = "✅" if meta["log"][d] else "❌"
                        st.markdown(f"{d}: {status}")

                st.markdown("</div>", unsafe_allow_html=True)
