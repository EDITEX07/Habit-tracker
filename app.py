import json
import uuid
from datetime import date
from pathlib import Path

import streamlit as st
from google import genai


# -------------------------------------------------------------------
# App configuration and local data
# -------------------------------------------------------------------
st.set_page_config(
    page_title="Goals & Habits",
    page_icon="🎯",
    layout="centered",
)

DATA_FILE = Path("habit_data.json")


def load_data():
    """Load goals and habits from the local JSON file."""
    if not DATA_FILE.exists():
        return {"goals": [], "habits": []}

    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        return {
            "goals": data.get("goals", []),
            "habits": data.get("habits", []),
        }
    except (json.JSONDecodeError, OSError):
        return {"goals": [], "habits": []}


if "goals" not in st.session_state or "habits" not in st.session_state:
    saved_data = load_data()
    st.session_state.goals = saved_data["goals"]
    st.session_state.habits = saved_data["habits"]

if "overview_text" not in st.session_state:
    st.session_state.overview_text = ""

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


def save_data():
    """Save goals and habits locally."""
    data = {
        "goals": st.session_state.goals,
        "habits": st.session_state.habits,
    }
    DATA_FILE.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8",
    )


def today_key():
    return date.today().isoformat()


# -------------------------------------------------------------------
# Gemini API, using Streamlit Secrets
# -------------------------------------------------------------------
def get_gemini_api_key():
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except Exception as error:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Add it to "
            ".streamlit/secrets.toml or your app's Streamlit Secrets settings."
        ) from error

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is empty. Add your Gemini API key to Streamlit Secrets."
        )

    return api_key


@st.cache_resource
def get_gemini_client(api_key):
    return genai.Client(api_key=api_key)


def ask_gemini(prompt, history=None):
    """Send a prompt and optional chat history to Gemini."""
    client = get_gemini_client(get_gemini_api_key())
    contents = []

    for message in history or []:
        role = "model" if message["role"] == "assistant" else "user"
        contents.append(
            {
                "role": role,
                "parts": [{"text": message["content"]}],
            }
        )

    contents.append(
        {
            "role": "user",
            "parts": [{"text": prompt}],
        }
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=contents,
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")

    return response.text


def goal_context():
    """Build a concise summary of the user's current goals and habits."""
    lines = ["Goals:"]

    if st.session_state.goals:
        for goal in st.session_state.goals:
            lines.append(f"- {goal['title']}: {goal.get('description', '')}")
    else:
        lines.append("- None yet")

    lines.append("\nHabits:")
    if st.session_state.habits:
        for habit in st.session_state.habits:
            linked_goal = next(
                (
                    goal["title"]
                    for goal in st.session_state.goals
                    if goal["id"] == habit.get("goal_id")
                ),
                "Unlinked",
            )
            done_today = today_key() in habit.get("completed", [])
            status = "completed today" if done_today else "not completed today"
            lines.append(
                f"- {habit['name']} (supports {linked_goal}; {status})"
            )
    else:
        lines.append("- None yet")

    return "\n".join(lines)


# -------------------------------------------------------------------
# Main page
# -------------------------------------------------------------------
st.title("🎯 Goals & Habits")
st.caption("Make progress on your goals with small, repeatable actions.")

today = date.today()
st.write(f"Today: **{today.strftime('%A, %B %-d, %Y')}**")

# The %-d formatter is not supported on every platform, including Windows.
# Fall back to a portable date format if necessary.
try:
    today_label = today.strftime("%A, %B %-d, %Y")
except ValueError:
    today_label = today.strftime("%A, %B %d, %Y").replace(" 0", " ")
st.write(f"**{today_label}**")


# -------------------------------------------------------------------
# Goals
# -------------------------------------------------------------------
st.markdown("---")
st.subheader("Your goals")

if st.session_state.goals:
    for goal in st.session_state.goals:
        with st.container(border=True):
            goal_cols = st.columns([0.82, 0.18])

            with goal_cols[0]:
                st.markdown(f"**{goal['title']}**")
                if goal.get("description"):
                    st.caption(goal["description"])

            with goal_cols[1]:
                if st.button("Delete", key=f"delete_goal_{goal['id']}"):
                    # Keep habits, but unlink them from the deleted goal.
                    for habit in st.session_state.habits:
                        if habit.get("goal_id") == goal["id"]:
                            habit["goal_id"] = ""

                    st.session_state.goals = [
                        item
                        for item in st.session_state.goals
                        if item["id"] != goal["id"]
                    ]
                    save_data()
                    st.rerun()
else:
    st.info("No goals yet. Add one below to get started.")

with st.expander("＋ Add a goal"):
    with st.form("goal_form", clear_on_submit=True):
        goal_title = st.text_input(
            "Goal",
            placeholder="e.g. Improve my fitness",
        )
        goal_description = st.text_area(
            "Why or how?",
            placeholder="A short description or reason for this goal",
        )
        add_goal = st.form_submit_button("Add goal", use_container_width=True)

        if add_goal:
            if not goal_title.strip():
                st.warning("Give your goal a name first.")
            else:
                st.session_state.goals.append(
                    {
                        "id": str(uuid.uuid4()),
                        "title": goal_title.strip(),
                        "description": goal_description.strip(),
                    }
                )
                save_data()
                st.rerun()


# -------------------------------------------------------------------
# Daily habits
# -------------------------------------------------------------------
st.markdown("---")
st.subheader("Today's habits")

if not st.session_state.habits:
    st.info("Add a supporting habit to create a simple daily action.")

for habit in st.session_state.habits:
    is_done = today_key() in habit.get("completed", [])
    goal = next(
        (
            item
            for item in st.session_state.goals
            if item["id"] == habit.get("goal_id")
        ),
        None,
    )

    habit_cols = st.columns([0.12, 0.68, 0.20])

    checked = habit_cols[0].checkbox(
        "Complete",
        value=is_done,
        key=f"habit_check_{habit['id']}_{today_key()}",
        label_visibility="collapsed",
    )

    if checked != is_done:
        dates = habit.setdefault("completed", [])
        if checked and today_key() not in dates:
            dates.append(today_key())
        elif not checked and today_key() in dates:
            dates.remove(today_key())

        save_data()
        st.rerun()

    habit_cols[1].markdown(f"**{habit['name']}**")
    habit_cols[1].caption(
        goal["title"] if goal else "Unlinked habit"
    )

    if habit_cols[2].button("Delete", key=f"delete_habit_{habit['id']}"):
        st.session_state.habits = [
            item
            for item in st.session_state.habits
            if item["id"] != habit["id"]
        ]
        save_data()
        st.rerun()


with st.expander("＋ Add a supporting habit"):
    goal_options = {"No linked goal": ""}
    goal_options.update(
        {goal["title"]: goal["id"] for goal in st.session_state.goals}
    )

    with st.form("habit_form", clear_on_submit=True):
        habit_name = st.text_input(
            "Habit",
            placeholder="e.g. Walk for 20 minutes",
        )
        selected_goal = st.selectbox(
            "Supports goal",
            list(goal_options.keys()),
        )
        add_habit = st.form_submit_button(
            "Add habit",
            use_container_width=True,
        )

        if add_habit:
            if not habit_name.strip():
                st.warning("Give your habit a name first.")
            else:
                st.session_state.habits.append(
                    {
                        "id": str(uuid.uuid4()),
                        "name": habit_name.strip(),
                        "goal_id": goal_options[selected_goal],
                        "completed": [],
                    }
                )
                save_data()
                st.rerun()


# -------------------------------------------------------------------
# Gemini overview
# -------------------------------------------------------------------
st.markdown("---")
st.subheader("AI overview")
st.caption("Get a practical next step based on your current goals and habits.")

if st.button("✨ Generate my overview"):
    with st.spinner("Reviewing your goals and habits..."):
        try:
            st.session_state.overview_text = ask_gemini(
                "Review my goals and habits. Give me: "
                "1) one brief observation about my current setup, "
                "2) one useful next action for today, and "
                "3) one small adjustment if my plan seems too ambitious.\n\n"
                + goal_context()
            )
        except Exception as error:
            st.error(f"Gemini could not respond: {error}")

if st.session_state.overview_text:
    with st.container(border=True):
        st.markdown(st.session_state.overview_text)


# -------------------------------------------------------------------
# Gemini chat
# -------------------------------------------------------------------
st.markdown("---")
st.subheader("Chat with your AI coach")
st.caption(
    "Ask about your goals, routines, motivation, or how to make a habit easier."
)

for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Message your AI coach...")

if prompt:
    previous_history = st.session_state.chat_history.copy()
    st.session_state.chat_history.append(
        {"role": "user", "content": prompt}
    )

    with st.spinner("Thinking..."):
        try:
            answer = ask_gemini(
                prompt
                + "\n\nCurrent user goals and habits:\n"
                + goal_context(),
                history=previous_history,
            )
        except Exception as error:
            answer = f"Gemini could not respond: {error}"

    st.session_state.chat_history.append(
        {"role": "assistant", "content": answer}
    )
    st.rerun()
