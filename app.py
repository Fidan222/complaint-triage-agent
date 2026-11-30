import html
import json
import streamlit as st
from agent import run_agent

st.set_page_config(page_title="Complaint Triage Agent", page_icon="🏦", layout="centered")

EXAMPLES = {
    "Fraud + elderly + large money": (
        "My 82 year old mother was scammed. Someone stole $15,000 from her checking "
        "account and the bank refuses to help. I am calling my lawyer."
    ),
    "Overdraft fee": (
        "I was charged an overdraft fee on my checking account even though I had "
        "enough money. The bank refused to refund it."
    ),
    "Credit report error": (
        "There is an account on my credit report that is not mine. I disputed it "
        "twice and the company keeps verifying it without any proof."
    ),
    "Late payment on credit card": (
        "I always pay my credit card on time, but this month I was charged a late "
        "fee and my interest rate went up. Please fix my account."
    ),
    "Mortgage payment confusion": (
        "My mortgage servicer applied my payment to the wrong month and now says I "
        "am behind. I cannot get anyone on the phone to explain it."
    ),
}

TOOL_INFO = {
    "check_bank_rules": ("🛡️", "Checking the complaint against the bank's risk rules"),
    "find_similar_complaints": ("🔎", "Looking for similar past complaints"),
    "send_to_human": ("🚨", "Sending the complaint to a human reviewer"),
    "draft_reply": ("✉️", "Drafting a reply to the customer"),
}

URGENCY_COLORS = {"high": "#ef4444", "medium": "#eab308", "low": "#22c55e"}

st.markdown(
    """
<style>
.card {background:#131a2a; border:1px solid #243049; border-left:4px solid #6366f1;
       border-radius:10px; padding:14px 16px; margin:10px 0;}
.card h4 {margin:0 0 4px 0; font-size:1rem;}
.card .why {color:#9ca3af; font-size:.9rem; margin-bottom:6px;}
.card pre {background:#0b0f19; border-radius:6px; padding:8px; font-size:.8rem;
           white-space:pre-wrap; word-break:break-word; margin:6px 0 0 0;}
.badge {display:inline-block; padding:4px 14px; border-radius:999px; font-weight:700;
        color:#0b0f19; text-transform:uppercase; font-size:.85rem; letter-spacing:.04em;}
.human {background:linear-gradient(90deg,#7f1d1d,#b91c1c); color:#fff; text-align:center;
        font-size:1.6rem; font-weight:800; padding:18px; border-radius:12px; margin:14px 0;
        border:2px solid #fca5a5;}
.label {color:#9ca3af; font-size:.8rem; text-transform:uppercase; letter-spacing:.06em;}
</style>
""",
    unsafe_allow_html=True,
)

st.title("🏦 Complaint Triage Agent")
st.caption("Sorts bank complaints by product and urgency, and sends risky ones to a human.")

choice = st.selectbox("Pick an example", ["(write my own)"] + list(EXAMPLES))
default_text = EXAMPLES.get(choice, "")
complaint = st.text_area("Or paste a complaint", value=default_text, height=150, key=choice)

if st.button("Triage complaint", type="primary", disabled=not complaint.strip()):
    st.subheader("Agent steps")
    steps_box = st.container()

    def show_step(event):
        """Draw one card for each tool the agent uses."""
        if event["type"] != "tool":
            return
        icon, description = TOOL_INFO.get(event["name"], ("🔧", event["name"]))
        why = event["why"] or description
        with steps_box:
            st.markdown(
                f"""<div class="card">
<h4>{icon} Step {event['step']}: {html.escape(event['name'])}</h4>
<div class="why">{html.escape(why)}</div>
<div class="label">Input</div><pre>{html.escape(json.dumps(event['input'], indent=2)[:600])}</pre>
<div class="label">Result</div><pre>{html.escape(json.dumps(event['result'], indent=2)[:900])}</pre>
</div>""",
                unsafe_allow_html=True,
            )

    with st.spinner("Agent is working..."):
        result = run_agent(complaint, on_step=show_step)

    st.subheader("Final answer")
    if result["needs_human"]:
        st.markdown('<div class="human">⚠️ SENT TO HUMAN</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="label">Product</div>', unsafe_allow_html=True)
        st.markdown(f"**{result['product']}**")
    with col2:
        for label, key in (("Urgency", "urgency"), ("Risk level", "risk_level")):
            color = URGENCY_COLORS[result[key]]
            st.markdown(
                f'<div class="label">{label}</div>'
                f'<span class="badge" style="background:{color}">{result[key]}</span>',
                unsafe_allow_html=True,
            )

    st.markdown('<div class="label">Reason</div>', unsafe_allow_html=True)
    st.write(result["reason"])
    if result["draft_reply"]:
        st.markdown('<div class="label">Draft reply</div>', unsafe_allow_html=True)
        st.code(result["draft_reply"], language=None)
