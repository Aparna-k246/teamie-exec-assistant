import os
import httpx
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

st.set_page_config(page_title="Teamie Executive Assistant", page_icon="📅", layout="wide")
st.title("📅 Executive Assistant (Calendar + Gmail)")

with st.sidebar:
    st.header("⏰ Daily 9:00 AM Brief")
    if st.button("Run 9:00 AM Brief Now"):
        with st.spinner("Generating brief from Calendar & Gmail..."):
            try:
                r = httpx.post(f"{BACKEND_URL}/api/brief/run", timeout=60.0)
                r.raise_for_status()
                data = r.json()
                st.success(f"Brief generated! Sent to: {data.get('sent_to') or 'UI only'}")
                st.markdown(data["brief"])
            except Exception as e:
                st.error(f"Error: {e}")

    st.divider()
    st.header("🧠 Persistent Memory")
    try:
        mems = httpx.get(f"{BACKEND_URL}/api/memories", timeout=10.0).json().get("memories", [])
        if not mems:
            st.caption("No memories stored yet. Chat with the assistant to build memory.")
        for m in mems:
            st.markdown(f"**[{m['category']}] {m['key']}**: {m['value']}")
    except Exception:
        st.caption("Backend not reachable yet.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask me to schedule meetings, read/send emails, or update your calendar..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Working..."):
            try:
                r = httpx.post(f"{BACKEND_URL}/api/chat", json={"message": prompt}, timeout=60.0)
                r.raise_for_status()
                reply = r.json()["reply"]
            except Exception as e:
                reply = f"Error: {e}"
            st.markdown(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})
