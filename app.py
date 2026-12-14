import hmac
import uuid

import requests
import streamlit as st

st.set_page_config(page_title="College Notes Bot", page_icon="📚")

WEBHOOK_URL = st.secrets["N8N_WEBHOOK_URL"]


# ---------- LOGIN ----------
def login_screen() -> bool:
    """Shows a login form. Returns True if the user is logged in."""
    if st.session_state.get("user"):
        return True

    st.title("📚 College Notes Bot")
    st.subheader("Please log in")

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")

    if submitted:
        users = st.secrets["users"]
        if username in users and hmac.compare_digest(str(users[username]), password):
            st.session_state.user = username
            st.session_state.session_id = f"{username}-{uuid.uuid4().hex[:8]}"
            st.session_state.messages = []
            st.rerun()
        else:
            st.error("Wrong username or password")
    return False


if not login_screen():
    st.stop()  # nothing below runs until the user is logged in


# ---------- CALL n8n ----------
def ask_n8n(question: str) -> str:
    payload = {
        "action": "sendMessage",
        "sessionId": st.session_state.session_id,
        "chatInput": question,
    }
    auth = None
    if "N8N_USER" in st.secrets:
        auth = (st.secrets["N8N_USER"], st.secrets["N8N_PASS"])

    try:
        r = requests.post(WEBHOOK_URL, json=payload, auth=auth, timeout=120)
        r.raise_for_status()
        data = r.json()
        if isinstance(data, list):
            data = data[0]
        return data.get("output") or data.get("text") or str(data)
    except requests.exceptions.Timeout:
        return "⚠️ The request timed out. Try a simpler question."
    except Exception as e:
        return f"⚠️ Could not reach the chatbot: {e}"


# ---------- SIDEBAR ----------
with st.sidebar:
    st.write(f"Logged in as **{st.session_state.user}**")
    if st.button("🆕 New chat"):
        st.session_state.messages = []
        st.session_state.session_id = f"{st.session_state.user}-{uuid.uuid4().hex[:8]}"
        st.rerun()
    if st.button("Log out"):
        st.session_state.clear()
        st.rerun()


# ---------- CHAT UI ----------
st.title("📚 College Notes Bot")
st.caption("Ask anything from your notes")

# show previous messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# new message
if prompt := st.chat_input("Ask a question about your notes..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Searching your notes..."):
            answer = ask_n8n(prompt)
        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
