# app.py
import streamlit as st
from openai import OpenAI
import datetime

# ---------- Page & Theme ----------
st.set_page_config(page_title="ProAction Chatbot", layout="wide")
client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

# ---------- CSS (dark‑gradient, professional) ----------
st.markdown(
    """
    <style>
    /* Global background */
    .stApp {
        background: linear-gradient(135deg, #0a0a0a, #000000);
        color: #eaeaea;
    }

    /* Chat messages */
    .stChatMessage[data-role="user"] {
        background: linear-gradient(135deg, #1e1e1e, #2c2c2c);
        color: #ffffff;
        border-radius: 8px;
        padding: 12px;
    }
    .stChatMessage[data-role="assistant"] {
        background: linear-gradient(135deg, #1a1a1a, #2f2f2f);
        color: #dcdcdc;
        border-radius: 8px;
        padding: 12px;
    }

    /* Input & button */
    .stTextInput > div > div {
        background: linear-gradient(135deg, #222222, #333333);
        color: #ffffff;
        border: 1px solid #444444;
        border-radius: 4px;
    }
    .stButton button {
        background: linear-gradient(135deg, #444444, #555555);
        color: #ffffff;
        border: none;
        border-radius: 4px;
        font-weight: 600;
        padding: 8px 16px;
    }
    .stButton button:hover {
        background: linear-gradient(135deg, #555555, #666666);
    }

    /* Overview cards */
    .overview-card {
        background: linear-gradient(135deg, #1c1c1c, #2b2b2b);
        color: #dcdcdc;
        border-radius: 8px;
        padding: 12px;
        margin-bottom: 8px;
    }

    /* Sidebar */
    .stSidebar .sidebar-content {
        background: linear-gradient(135deg, #0d0d0d, #1b1b1b);
        color: #ffffff;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Helper ----------
def run_action(prompt: str) -> str:
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system",
                 "content": "You are a professional assistant that executes user requests and returns a concise summary."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"[Error] {e}"

# ---------- Session state ----------
for key in ("history", "overview"):
    if key not in st.session_state:
        st.session_state[key] = []

# ---------- Sidebar ----------
with st.sidebar:
    st.title("⚙️ Settings")
    st.radio("Show timestamps", ("Yes", "No"), index=0, key="show_timestamps")
    st.markdown("---")
    st.info("No persistence yet. Add a DB or file if you need it.")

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
        # Log user
        st.session_state.history.append({"role": "user", "content": user_input})

        # Run AI
        with st.spinner("Thinking…"):
            action_output = run_action(user_input)

        # Log assistant
        st.session_state.history.append({"role": "assistant", "content": action_output})

        # Overview entry
        st.session_state.overview.append(
            {
                "timestamp": datetime.datetime.now().isoformat(),
                "request": user_input,
                "response": action_output,
            }
        )
        st.experimental_rerun()

# ---------- Overview ----------
st.markdown("---")
st.subheader("📈 Overview")
if st.session_state.overview:
    for item in st.session_state.overview:
        ts = (
            item["timestamp"]
            if st.session_state.show_timestamps == "Yes"
            else ""
        )
        st.markdown(
            f'<div class="overview-card"><strong>{ts}</strong> | '
            f'<em>{item["request"]}</em> → {item["response"]}</div>',
            unsafe_allow_html=True,
        )
else:
    st.info("No actions yet. Ask something and click **Run Action**.")
