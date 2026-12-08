# app.py
import streamlit as st
import openai
import datetime

# ---------- Setup ----------
st.set_page_config(page_title="ProAction Chatbot", layout="wide")
openai.api_key = st.secrets["OPENAI_API_KEY"]

# ---------- Helper ----------
def run_action(prompt: str) -> str:
    try:
        resp = openai.ChatCompletion.create(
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

# ---------- Session state ----------
for key in ("history", "overview"):
    if key not in st.session_state:
        st.session_state[key] = []

# ---------- Sidebar ----------
with st.sidebar:
    st.title("⚙️ Settings")
    st.subheader("Chat")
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

# Input
with st.form("action_form", clear_on_submit=True):
    user_input = st.text_input("Your request:", placeholder="e.g. Schedule a meeting with the team")
    submitted = st.form_submit_button("Run Action")

    if submitted and user_input.strip():
        # Log user message
        st.session_state.history.append({"role": "user", "content": user_input})

        # Show spinner while waiting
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
        # Refresh the chat
        st.experimental_rerun()

# Overview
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
