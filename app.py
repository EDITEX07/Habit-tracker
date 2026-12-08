# app.py
import streamlit as st
import openai
import datetime
import json

# ---------- Setup ----------
st.set_page_config(page_title="ProAction Chatbot", layout="wide")
openai.api_key = st.secrets["OPENAI_API_KEY"]

# ---------- Helper ----------
def run_action(prompt: str) -> str:
    """Ask the model to turn the user prompt into an action and return the response."""
    try:
        resp = openai.ChatCompletion.create(
            model="gpt-4o-mini",  # or any model you prefer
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
if "history" not in st.session_state:
    st.session_state.history = []

if "overview" not in st.session_state:
    st.session_state.overview = []

# ---------- UI ----------
st.title("📊 ProAction Chatbot")
st.caption("High‑style professional assistant that turns your requests into actions and gives you a clean overview.")

# Chat area
with st.container():
    for msg in st.session_state.history:
        st.write(f"**{msg['role'].title()}**: {msg['content']}")

    user_input = st.text_input("Your request:", placeholder="e.g. Schedule a meeting with the team", key="msg_input")
    if st.button("Run Action", type="primary"):
        if user_input.strip():
            # Log user message
            st.session_state.history.append({"role": "user", "content": user_input})
            # Run action via AI
            action_output = run_action(user_input)
            st.session_state.history.append({"role": "assistant", "content": action_output})
            # Update overview
            st.session_state.overview.append({
                "timestamp": datetime.datetime.now().isoformat(),
                "request": user_input,
                "response": action_output,
            })
            st.experimental_rerun()

# Overview section
st.markdown("---")
st.subheader("📈 Overview")
if st.session_state.overview:
    for item in st.session_state.overview:
        st.markdown(
            f"- **{item['timestamp']}** | *{item['request']}* → {item['response']}"
        )
else:
    st.info("No actions yet. Ask something and click **Run Action**.")

# ---------- Save state ----------
# (Optional) Persist history to a file or database if you want to keep it across sessions.
