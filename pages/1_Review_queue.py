import streamlit as st
from review_queue import get_items, update_item
from style import apply_style, badge

st.set_page_config(page_title="Review queue", page_icon="📋", layout="centered")
apply_style()

st.title("📋 Review queue")
st.caption("Complaints the agent sent to a human. Check the draft reply, then approve, edit, or reject it.")
st.caption("🔒 This queue is private to your browser session. Nothing is saved on the server, "
           "and it is empty again if you refresh the page.")

pending = get_items("pending")
st.subheader(f"Waiting for review ({len(pending)})")

if not pending:
    st.info("Nothing to review. Complaints sent to a human will show up here.")

for item in pending:
    r = item["result"]
    with st.container(border=True):
        st.markdown(f"**{r['product']}**  ·  `{item['id']}`  ·  {item['created']}")
        col1, col2 = st.columns(2)
        col1.markdown(badge("Urgency", r["urgency"]), unsafe_allow_html=True)
        col2.markdown(badge("Risk level", r["risk_level"]), unsafe_allow_html=True)

        st.markdown('<div class="label">Complaint</div>', unsafe_allow_html=True)
        st.write(item["complaint"])
        st.markdown('<div class="label">Why it was sent to a human</div>', unsafe_allow_html=True)
        st.write(r["reason"])

        draft = st.text_area("Draft reply (you can edit it)", value=item["draft"],
                             height=180, key=f"draft_{item['id']}")
        a, b, c = st.columns(3)
        if a.button("✅ Approve", key=f"approve_{item['id']}", type="primary"):
            update_item(item["id"], draft=draft, status="approved")
            st.rerun()
        if b.button("✏️ Save edit", key=f"edit_{item['id']}"):
            update_item(item["id"], draft=draft)
            st.toast("Edit saved")
        if c.button("🚫 Reject", key=f"reject_{item['id']}"):
            update_item(item["id"], status="rejected")
            st.rerun()

done = [i for i in get_items() if i["status"] != "pending"]
if done:
    with st.expander(f"Already decided ({len(done)})"):
        for item in done:
            icon = "✅" if item["status"] == "approved" else "🚫"
            st.markdown(f"{icon} **{item['status']}** · `{item['id']}` · {item['result']['product']}")
            st.caption(item["draft"][:200])
