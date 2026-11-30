import html
import json
import os
import time
import anthropic
import streamlit as st
from agent import run_agent
from examples import EXAMPLES
from review_queue import add_item
from style import apply_style, badge

st.set_page_config(page_title="Complaint Triage Agent", page_icon="🏦", layout="centered")
apply_style()

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_results.json")) as f:
    DEMO = json.load(f)

TOOL_INFO = {
    "check_bank_rules": ("🛡️", "Checking the complaint against the bank's risk rules"),
    "find_similar_complaints": ("🔎", "Looking for similar past complaints"),
    "send_to_human": ("🚨", "Sending the complaint to a human reviewer"),
    "draft_reply": ("✉️", "Drafting a reply to the customer"),
}


def show_step(event, box):
    """Draw one card for a tool the agent used."""
    if event["type"] != "tool":
        return
    icon, description = TOOL_INFO.get(event["name"], ("🔧", event["name"]))
    why = event["why"] or description
    with box:
        st.markdown(
            f"""<div class="card">
<h4>{icon} Step {event['step']}: {html.escape(event['name'])}</h4>
<div class="why">{html.escape(why)}</div>
<div class="label">Input</div><pre>{html.escape(json.dumps(event['input'], indent=2)[:600])}</pre>
<div class="label">Result</div><pre>{html.escape(json.dumps(event['result'], indent=2)[:900])}</pre>
</div>""",
            unsafe_allow_html=True,
        )


def show_final(result, queued):
    """Show the final answer."""
    st.subheader("Final answer")
    if result["needs_human"]:
        st.markdown('<div class="human">⚠️ SENT TO HUMAN</div>', unsafe_allow_html=True)
        if queued:
            st.caption("Added to your Review queue page (private to this session).")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="label">Product</div>', unsafe_allow_html=True)
        st.markdown(f"**{result['product']}**")
    with col2:
        st.markdown(badge("Urgency", result["urgency"]), unsafe_allow_html=True)
        st.markdown(badge("Risk level", result["risk_level"]), unsafe_allow_html=True)

    st.markdown('<div class="label">Reason</div>', unsafe_allow_html=True)
    st.write(result["reason"])
    if result["draft_reply"]:
        st.markdown('<div class="label">Draft reply</div>', unsafe_allow_html=True)
        st.code(result["draft_reply"], language=None)


st.title("🏦 Complaint Triage Agent")
st.caption("Sorts bank complaints by product and urgency, and sends risky ones to a human.")

with st.expander("Run live with your own Anthropic API key (optional)"):
    api_key = st.text_input("Anthropic API key", type="password", placeholder="sk-ant-...")
    st.caption(
        "Your key is used only for your own requests in this session. It is never saved or logged. "
        "Without a key, the app replays saved demo results and makes no API calls."
    )
api_key = api_key.strip()
live = bool(api_key)

if not live:
    st.info("Demo mode: showing saved results. No API calls are made.")
    choice = st.selectbox("Pick an example", list(DEMO))
    complaint = st.text_area("Complaint", value=DEMO[choice]["complaint"], height=130,
                             disabled=True, key=f"demo_{choice}")
    clicked = st.button("Show result", type="primary")
else:
    st.success("Live mode: complaints are triaged with your API key.")
    choice = st.selectbox("Pick an example", ["(write my own)"] + list(EXAMPLES))
    complaint = st.text_area("Or paste a complaint", value=EXAMPLES.get(choice, ""),
                             height=150, key=f"live_{choice}")
    clicked = st.button("Triage complaint", type="primary", disabled=not complaint.strip())

if clicked:
    st.subheader("Agent steps")
    steps_box = st.container()

    if not live:
        # Replay the saved run, with a short pause so it feels live.
        saved = DEMO[choice]
        for event in saved["steps"]:
            time.sleep(0.5)
            show_step(event, steps_box)
        show_final(saved["result"], queued=False)
    else:
        try:
            client = anthropic.Anthropic(api_key=api_key)  # the visitor's key, never the one in .env
            with st.spinner("Agent is working..."):
                result = run_agent(complaint, on_step=lambda e: show_step(e, steps_box), client=client)
        except anthropic.AuthenticationError:
            st.error("The API key was not accepted. Check it and try again.")
        except anthropic.APIError as e:
            st.error(f"The API returned an error ({type(e).__name__}). Try again.")
        else:
            if result["needs_human"]:
                add_item(complaint, result)
            show_final(result, queued=result["needs_human"])
