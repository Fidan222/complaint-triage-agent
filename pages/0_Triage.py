import html
import json
import os
import re
import time
import anthropic
import streamlit as st
import limits
from agent import run_agent
from examples import EXAMPLES
from review_queue import add_item
from style import URGENCY_COLORS, apply_style, badge

apply_style()

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(PROJECT_DIR, "demo_results.json")) as f:
    DEMO = json.load(f)

TOOL_INFO = {
    "check_bank_rules": ("🛡️", "Checking the complaint against the bank's risk rules"),
    "find_similar_complaints": ("🔎", "Looking for similar past complaints"),
    "send_to_human": ("🚨", "Sending the complaint to a human reviewer"),
    "draft_reply": ("✉️", "Drafting a reply to the customer"),
}


def first_sentence(text, limit=140):
    """The first sentence of a complaint, cut short if it is long."""
    sentence = re.split(r"(?<=[.!?])\s+", " ".join(text.split()), maxsplit=1)[0]
    return sentence if len(sentence) <= limit else sentence[:limit].rstrip() + "…"


def result_html(name, result):
    """Turn a tool's result into readable HTML (not raw JSON)."""
    if isinstance(result, dict) and "error" in result:
        return f'<div class="muted">⚠️ Tool error: {html.escape(str(result["error"]))}</div>'

    if name == "check_bank_rules":
        chips = "".join(f'<span class="chip">{html.escape(flag)}</span>' for flag in result["flags"])
        chips = chips or '<span class="muted">No risk flags</span>'
        color = URGENCY_COLORS[result["risk_level"]]
        risk = f'<span class="badge" style="background:{color}">{result["risk_level"]} risk</span>'
        return f"<div>{chips} {risk}</div>"

    if name == "find_similar_complaints":
        if not result:
            return '<div class="muted">No similar complaints found.</div>'
        return "".join(
            f'<div class="sim"><b>{html.escape(r["product"])}</b>'
            f' <span class="muted">· similarity {r.get("similarity", "?")}</span><br>'
            f'{html.escape(first_sentence(r["text"]))}</div>'
            for r in result
        )

    if name == "send_to_human":
        return (f'<div><span class="chip">{html.escape(result["status"])}</span></div>'
                f'<div class="muted">{html.escape(result["reason"])}</div>')

    if name == "draft_reply":
        return f'<div class="reply">{html.escape(result["draft"])}</div>'

    return f"<pre>{html.escape(json.dumps(result, indent=2)[:900])}</pre>"


def show_step(event, box, number):
    """Draw one card for a tool the agent used."""
    icon, description = TOOL_INFO.get(event["name"], ("🔧", event["name"]))
    why = event["why"] or description
    # draft_reply: show only the result. The input is the same text.
    if event["name"] == "draft_reply":
        input_html = ""
    else:
        input_html = f'<div class="label">Input</div><pre>{html.escape(json.dumps(event["input"], indent=2)[:600])}</pre>'
    with box:
        st.markdown(
            f"""<div class="card">
<h4>{icon} Step {number}: {html.escape(event['name'])}</h4>
<div class="why">{html.escape(why)}</div>
{input_html}
<div class="label">Result</div>{result_html(event['name'], event['result'])}
</div>""",
            unsafe_allow_html=True,
        )


def make_step_drawer(box):
    """Returns a function that draws tool steps, numbered 1, 2, 3... in the order they run.
    (The agent's own step number repeats when two tools run in the same step.)"""
    count = 0

    def draw(event):
        nonlocal count
        if event["type"] == "tool":
            count += 1
            show_step(event, box, count)

    return draw


def show_final(result, queued):
    """Show the final answer."""
    st.subheader("Final answer")
    if result["needs_human"]:
        st.markdown('<div class="human">⚠️ SENT TO HUMAN</div>', unsafe_allow_html=True)
        if queued:
            st.caption("Added to your Review queue page (private to this session).")

    st.markdown('<div class="label">Product</div>', unsafe_allow_html=True)
    st.markdown(f"**{result['product']}**")

    # Urgency and risk level side by side.
    col1, col2 = st.columns(2)
    col1.markdown(badge("Urgency", result["urgency"]), unsafe_allow_html=True)
    col2.markdown(badge("Risk level", result["risk_level"]), unsafe_allow_html=True)

    st.markdown('<div class="label">Reason</div>', unsafe_allow_html=True)
    st.write(result["reason"])
    if result["draft_reply"]:
        st.markdown('<div class="label">Draft reply</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="reply">{html.escape(result["draft_reply"])}</div>', unsafe_allow_html=True)


st.title("🏦 Complaint Triage Agent")
st.caption("Sorts bank complaints by product and urgency, and sends risky ones to a human.")

def get_api_key():
    """The app owner's key from Streamlit secrets, or None if it is not set up.
    It is only passed to the API client. It is never shown on the page."""
    try:
        return st.secrets["ANTHROPIC_API_KEY"] or None
    except Exception:  # no secrets file, or no such secret
        return None


api_key = get_api_key()
if api_key:
    live = st.toggle("Live mode: run the real agent on any complaint", value=False)
else:
    live = False
    st.caption("Live mode is not set up on this server, so only demo mode is available.")

if not live:
    st.info("Demo mode: showing saved results. No API calls are made.")
    choice = st.selectbox("Pick an example", list(DEMO))
    complaint = st.text_area("Complaint", value=DEMO[choice]["complaint"], height=130,
                             disabled=True, key=f"demo_{choice}")
    clicked = st.button("Show result", type="primary")
else:
    st.success("Live mode: the agent runs for real. Do not paste personal information: "
               "the complaint is sent to Anthropic.")
    limit_box = st.empty()

    def show_limit_status():
        """Show the runs left, or a friendly message if a limit is reached. Returns the reason."""
        reason = limits.blocked_reason()
        with limit_box.container():
            if reason:
                st.warning(limits.message(reason))
            else:
                st.caption(f"Live runs left in this session: {limits.session_runs_left()} of {limits.SESSION_LIMIT}.")
        return reason

    limit_reason = show_limit_status()
    choice = st.selectbox("Pick an example", ["(write my own)"] + list(EXAMPLES))
    complaint = st.text_area("Or paste a complaint", value=EXAMPLES.get(choice, ""),
                             height=150, max_chars=4000, key=f"live_{choice}")
    clicked = st.button("Triage complaint", type="primary",
                        disabled=not complaint.strip() or bool(limit_reason))

if clicked:
    st.subheader("Agent steps")
    draw_step = make_step_drawer(st.container())

    if not live:
        # Replay the saved run, with a short pause so it feels live.
        saved = DEMO[choice]
        queued = saved["result"]["needs_human"]
        if queued:
            # Add it right away, before the replay, so it is in the queue even if you leave early.
            add_item(saved["complaint"], saved["result"])
        for event in saved["steps"]:
            time.sleep(0.5)
            draw_step(event)
        show_final(saved["result"], queued=queued)
    elif (reason := limits.reserve_run()):
        st.warning(limits.message(reason))  # a limit was reached since the page loaded
    else:
        try:
            client = anthropic.Anthropic(api_key=api_key)  # the key from Streamlit secrets
            with st.spinner("Agent is working..."):
                result = run_agent(complaint, on_step=draw_step, client=client)
        except anthropic.APIError:
            limits.release_run()  # the run did not work, so it does not count
            st.error("Live mode is not working right now. Please try again later, or use demo mode.")
        else:
            if result["needs_human"]:
                add_item(complaint, result)
            show_final(result, queued=result["needs_human"])
        show_limit_status()  # update "runs left" now that this run is counted
