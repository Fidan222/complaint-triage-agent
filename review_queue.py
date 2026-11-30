"""A tiny review queue saved in a JSON file. Complaints sent to a human are stored here."""
import json
import os
import uuid
from datetime import datetime

# The path can be changed with an environment variable (used by tests).
PATH = os.environ.get("REVIEW_QUEUE_PATH", "review_queue.json")


def _load():
    try:
        with open(PATH) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _save(items):
    with open(PATH, "w") as f:
        json.dump(items, f, indent=2)


def add_item(complaint, result):
    """Add a complaint to the queue as 'pending'. Returns the new item."""
    item = {
        "id": uuid.uuid4().hex[:8],
        "created": datetime.now().isoformat(timespec="seconds"),
        "complaint": complaint,
        "result": result,
        "draft": result["draft_reply"],  # the text a human can edit
        "status": "pending",             # pending, approved, or rejected
    }
    items = _load()
    items.append(item)
    _save(items)
    return item


def get_items(status=None):
    """Return all items, or only those with the given status. Newest first."""
    items = [i for i in _load() if status is None or i["status"] == status]
    return list(reversed(items))


def update_item(item_id, **fields):
    """Change fields (for example draft= or status=) of one item."""
    items = _load()
    for item in items:
        if item["id"] == item_id:
            item.update(fields)
    _save(items)
