# app.py
import streamlit as st
from openai import OpenAI
import datetime

# ---------- Gradient CSS ----------
st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(135deg, #1e90ff, #000000);
        color: #f0f0f0;
    }
    .stTextInput > div > div,
    .stButton button {
        background: rgba(255, 255, 255, 0.08);
        color: #f0f0f0;
        border: 1px solid rgba(255, 255, 255, 0.2);
    }
    .stChatMessage[data-role="assistant"] {
        background: rgba(0, 0, 0, 0.2);
    }
    .stChatMessage[data-role="user"] {
        background: rgba(30, 144, 255, 0.2);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Setup ----------
st.set_page_config(page_title="ProAction Chatbot", layout="wide")
client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

# ---------- Helper ----------
def run_action(prompt: str) -> str:
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a professional assistant that executes user requests and returns a concise summary."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"[Error] {e}"

# ---------- Safe rerun helper ----------
def _safe_rerun():
    if hasattr(st, "rerun"):
        st.rerun()
    elif hasattr(st, "experimental_rerun"):
        st.experimental_rerun()
    else:
        st.warning("Automatic app refresh not supported in this Streamlit version.")

# ---------- Session state ----------
for key in ("history", "overview"):
    if key not in st.session_state:
        st.session_state[key] = []

# ---------- Sidebar ----------
with st.sidebar:
    st.title("⚙️ Settings")
    st.radio(
        "Show timestamps in overview",
        ("Yes", "No"),
        index=0,
        key="show_timestamps",
    )
    st.markdown("---")
    st.info("No persistent storage yet. Add a DB or file if you need it.")

# ---------- Main ----------
st.title("📊 ProAction Chatbot")

# Chat panel
for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# Input form
with st.form("action_form", clear_on_submit=True):
    user_input = st.text_input(
        "Your request:", placeholder="e.g. Schedule a meeting with the team"
    )
    submitted = st.form_submit_button("Run Action")

    if submitted and user_input.strip():
        # Log user message
        st.session_state.history.append({"role": "user", "content": user_input})

        # Run the AI action
        with st.spinner("Thinking…"):
            action_output = run_action(user_input)

        # Log assistant reply
        st.session_state.history.append({"role": "assistant", "content": action_output})

        # Update overview
        st.session_state.overview.append(
            {
                "timestamp": datetime.datetime.now().isoformat(),
                "request": user_input,
                "response": action_output,
            }
        )

        # Refresh UI
        _safe_rerun()

# ---------- Overview ----------
st.markdown("---")
st.subheader("📈 Overview")
if st.session_state.overview:
    for item in st.session_state.overview:
        ts = item["timestamp"] if st.session_state.show_timestamps == "Yes" else ""
        st.markdown(
            f"- **{ts}** | *{item['request']}* → {item['response']}"
        )
else:
    st.info("No actions yet. Ask something and click **Run Action**.")
