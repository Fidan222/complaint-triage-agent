"""A review queue kept in the visitor's own session (st.session_state).
Nothing is saved on the server, and nobody can see another visitor's complaints.
The queue is empty again when the browser tab is closed or refreshed."""
import uuid
from datetime import datetime
import streamlit as st


def _items():
    return st.session_state.setdefault("review_queue", [])


def add_item(complaint, result):
    """Add a complaint to this session's queue as 'pending'. Returns the new item.
    If the same complaint is already waiting, it is not added a second time."""
    for existing in _items():
        if existing["status"] == "pending" and existing["complaint"] == complaint:
            return existing
    item = {
        "id": uuid.uuid4().hex[:8],
        "created": datetime.now().isoformat(timespec="seconds"),
        "complaint": complaint,
        "result": result,
        "draft": result["draft_reply"],  # the text a human can edit
        "status": "pending",             # pending, approved, or rejected
    }
    _items().append(item)
    return item


def get_items(status=None):
    """Return all items, or only those with the given status. Newest first."""
    items = [i for i in _items() if status is None or i["status"] == status]
    return list(reversed(items))


def update_item(item_id, **fields):
    """Change fields (for example draft= or status=) of one item."""
    for item in _items():
        if item["id"] == item_id:
            item.update(fields)
