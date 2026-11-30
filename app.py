"""Entry point: streamlit run app.py
It only sets up the page list. The sidebar names come from the titles below."""
import streamlit as st

st.set_page_config(page_title="Complaint Triage Agent", page_icon="🏦", layout="centered")

pages = st.navigation([
    st.Page("pages/0_Triage.py", title="Triage", icon="🏦", default=True),
    st.Page("pages/1_Review_queue.py", title="Review queue", icon="📋"),
    st.Page("pages/2_How_it_works.py", title="How it works", icon="🧭"),
])
pages.run()
