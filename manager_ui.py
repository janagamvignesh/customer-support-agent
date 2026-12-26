import os

import requests
import streamlit as st

API = os.environ.get("API_URL", "http://127.0.0.1:8000")


st.set_page_config(page_title="Manager", page_icon="🛠️")
st.title("Manager page")

key = st.sidebar.text_input("Manager key", type="password")
if not key:
    st.info("Enter the manager key in the sidebar.")
    st.stop()
headers = {"X-Manager-Key": key}


def call(method, path, **kwargs):
    try:
        response = requests.request(method, API + path, headers=headers, timeout=30, **kwargs)
    except requests.RequestException:
        st.error("Cannot reach the API. Is it running?")
        st.stop()
    if response.status_code == 401:
        st.error("Wrong manager key.")
        st.stop()
    if not response.ok:
        st.error(f"Error {response.status_code}: {response.text}")
        st.stop()
    return response.json()


st.subheader("Pending refunds")
refunds = call("GET", "/manager/refunds")
if not refunds:
    st.write("No pending refunds.")
for refund in refunds:
    with st.container(border=True):
        st.write(f"**Refund {refund['refund_id']}** | Order {refund['order_id']}")
        st.write("Reason:", refund["reason"])
        left, right = st.columns(2)
        if left.button("Approve", key=f"approve{refund['refund_id']}"):
            call("POST", f"/manager/refunds/{refund['refund_id']}", json={"decision": "approved"})
            st.rerun()
        if right.button("Reject", key=f"reject{refund['refund_id']}"):
            call("POST", f"/manager/refunds/{refund['refund_id']}", json={"decision": "rejected"})
            st.rerun()

st.subheader("Questions passed to the support team")
tickets = call("GET", "/manager/escalations")
if not tickets:
    st.write("No open questions.")
for ticket in tickets:
    with st.container(border=True):
        st.write(f"**Ticket {ticket['ticket_id']}**: {ticket['question']}")
        if st.button("Mark as handled", key=f"close{ticket['ticket_id']}"):
            call("POST", f"/manager/escalations/{ticket['ticket_id']}/close")
            st.rerun()