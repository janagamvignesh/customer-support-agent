import os
import uuid

import requests
import streamlit as st

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000") + "/chat"

st.set_page_config(page_title="Customer Support", page_icon="💬")
st.title("Customer Support")
st.caption("Ask about orders, refunds, tickets or our shop policies.")

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

question = st.chat_input("Type your message")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    try:
        response = requests.post(
            API_URL,
            json={"message": question, "session_id": st.session_state.session_id},
            timeout=120,
        )
        response.raise_for_status()
        reply = response.json()["reply"]
    except requests.RequestException:
        reply = "Sorry, the support service is not available right now."

    st.session_state.messages.append({"role": "assistant", "content": reply})
    with st.chat_message("assistant"):
        st.write(reply)