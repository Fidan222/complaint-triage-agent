import json
import os
import streamlit as st
from style import apply_style

apply_style()

st.title("🧭 How it works")
st.caption("A short look at what happens when you triage a complaint.")

st.markdown(
    """
1. **You give the agent a complaint.**
2. **Claude (Haiku) decides which tools to use.** It can call a tool, read the result, and call another. It stops after at most 6 steps.
3. **It gives a final answer as JSON:** product, urgency, risk level, whether a human is needed, a reason, and a draft reply.
4. **Risky complaints go to a human.** They appear on the *Review queue* page, where a person approves, edits, or rejects the draft reply.
"""
)

st.graphviz_chart(
    """
digraph {
  rankdir=LR; bgcolor="transparent"; nodesep=0.4; ranksep=0.5;
  node [shape=box, style="rounded,filled", fillcolor="#131a2a", color="#6366f1",
        fontcolor="#e5e7eb", fontname="Helvetica", fontsize=11, margin="0.15,0.1"];
  edge [color="#9ca3af", fontcolor="#9ca3af", fontname="Helvetica", fontsize=10];

  complaint [label="Customer\\ncomplaint"];
  agent [label="Agent loop\\nClaude Haiku\\nmax 6 steps", fillcolor="#312e81"];
  tools [label="Tools\\ncheck_bank_rules\\nfind_similar_complaints\\nsend_to_human\\ndraft_reply"];
  answer [label="Final JSON answer"];
  human [label="Review queue\\napprove / edit / reject", color="#ef4444"];
  done [label="Done", color="#22c55e"];

  complaint -> agent;
  agent -> tools [label=" calls"];
  tools -> agent [label=" result"];
  agent -> answer;
  answer -> human [label=" needs_human = true"];
  answer -> done [label=" needs_human = false"];
}
""",
    width="stretch",
)

st.subheader("The tools")
st.markdown(
    """
| Tool | What it does |
|---|---|
| `check_bank_rules` | Flags fraud, elderly customers, legal threats, and large amounts of money. Any flag means high risk. |
| `find_similar_complaints` | Finds the 3 most similar past complaints using embeddings (meaning, not just matching words). |
| `send_to_human` | Sends the complaint to the review queue. |
| `draft_reply` | Formats a polite reply. It never asks the customer to send account numbers or personal details by reply; it tells them to call the number on their card or visit a branch. |
"""
)

st.subheader("Accuracy")
project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
results_file = os.environ.get("EVAL_RESULTS_PATH", os.path.join(project_dir, "eval_results.json"))
try:
    with open(results_file) as f:
        r = json.load(f)
except (FileNotFoundError, json.JSONDecodeError):
    r = None

if r:
    col1, col2 = st.columns(2)
    col1.metric("Product accuracy", f"{r['correct']}/{r['total']}", f"{r['correct'] / r['total']:.0%}", delta_color="off")
    col2.metric("Sent to a human", f"{r['sent_to_human']}/{r['total']}")
    first = r.get("start", 0)
    st.caption(
        f"Measured on complaints {first} to {first + r['total'] - 1} of the dataset ({r['date']}). "
        "These were not used while tuning the prompt and the rules, so the score is fairer. "
        "It is still a small sample, so treat the number as a rough guide."
    )

    details = r.get("sent_details", [])
    if details:
        by_rules = [d for d in details if d["flags"]]
        by_agent = [d for d in details if not d["flags"]]
        rule_text = ", ".join(f"#{d['id']} ({' + '.join(d['flags'])})" for d in by_rules)
        agent_text = ", ".join(f"#{d['id']}" for d in by_agent)
        st.markdown(
            f"**Why {len(details)} were sent to a human:** {len(by_rules)} were flagged by the risk rules "
            f"({rule_text}), and {len(by_agent)} were the agent's own choice with no rule flag ({agent_text})."
        )
else:
    st.info("No accuracy result yet. Run `python eval.py` to measure it.")
