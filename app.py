# app.py
import json
import streamlit as st
import google.generativeai as genai

# --------------------------------------------------------------------------- #
# 1️⃣  Gemini helper – pulls the API key and model name from secrets.toml
# --------------------------------------------------------------------------- #
def get_gemini_client() -> genai.GenerativeModel:
    """Configure and return a Gemini model instance."""
    # Configure the SDK once per request
    genai.configure(api_key=st.secrets["GEMINI_API_KEY"])

    # Use the model name from secrets.toml; fall back to the free tier
    model_name = st.secrets.get("GEMINI_MODEL", "gemini-2.5-flash")
    return genai.GenerativeModel(model_name)

# --------------------------------------------------------------------------- #
# 2️⃣  Ask Gemini – builds the message list and returns the reply text
# --------------------------------------------------------------------------- #
def ask_gemini(prompt: str, history: list | None = None) -> str:
    """Send a prompt (and optional history) to Gemini and return the answer."""
    if history is None:
        history = []

    # Convert conversation history into the format the SDK expects
    messages = [
        {"role": "user", "parts": [{"text": turn["user"]}]}
        for turn in history
    ] + [{"role": "user", "parts": [{"text": prompt}]}]

    client = get_gemini_client()
    response = client.generate_content(messages)
    return response.text

# --------------------------------------------------------------------------- #
# 3️⃣  Streamlit UI
# --------------------------------------------------------------------------- #
def main() -> None:
    st.set_page_config(page_title="J.A.N.E. (Gemini Demo)", layout="centered")

    st.title("🤖 J.A.N.E. (Gemini Demo)")
    st.markdown(
        """
        *J.A.N.E.* is a lightweight demo that talks to the free tier Gemini model.  
        Type a message, hit **Ask Gemini**, and see the reply.  
        The conversation is stored in the session state and can be cleared or saved.
        """
    )

    # Conversation history stored in session state
    if "history" not in st.session_state:
        st.session_state.history = []

    # Input area
    user_input = st.text_area(
        "Your message",
        height=120,
        placeholder="Ask something…",
        key="user_input",
    )

    # Buttons
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        if st.button("Ask Gemini", key="ask"):
            if user_input.strip():
                answer = ask_gemini(user_input, st.session_state.history)
                st.session_state.history.append(
                    {"user": user_input, "assistant": answer}
                )
                st.session_state.user_input = ""

    with col2:
        if st.button("Reset Conversation", key="reset"):
            st.session_state.history = []

    with col3:
        if st.button("Clear Conversation", key="clear"):
            st.session_state.history = []

    with col4:
        if st.button("Save Conversation", key="save"):
            filename = "conversation.json"
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(st.session_state.history, f, ensure_ascii=False, indent=2)
            st.success(f"Conversation saved to {filename}")

    # Render conversation
    if st.session_state.history:
        st.subheader("Conversation")
        for turn in st.session_state.history:
            st.markdown(f"**You:** {turn['user']}")
            st.markdown(f"**J.A.N.E.:** {turn['assistant']}")

if __name__ == "__main__":
    main()
