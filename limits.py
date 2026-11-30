"""Limits for live mode, because every live run uses the app owner's API key.
- Each browser session gets SESSION_LIMIT live runs.
- The whole app gets DAILY_LIMIT live runs per day (UTC), counted for all visitors together.
The daily count is saved in usage.json, so it survives a restart of the app."""
import json
import os
import threading
from datetime import datetime, timezone
import streamlit as st

SESSION_LIMIT = 10
DAILY_LIMIT = 100

# The file can be changed with an environment variable (used by tests).
USAGE_FILE = os.environ.get(
    "USAGE_FILE",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "usage.json"),
)

_lock = threading.Lock()  # one lock for the whole app, so two visitors can't both take the last run


def _today():
    return datetime.now(timezone.utc).date().isoformat()


def _daily_count():
    """How many live runs happened today. A new day, or a missing or broken file, means 0."""
    try:
        with open(USAGE_FILE) as f:
            data = json.load(f)
        return data["count"] if data["date"] == _today() else 0
    except (FileNotFoundError, json.JSONDecodeError, KeyError, TypeError):
        return 0


def _save_daily_count(count):
    tmp = USAGE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"date": _today(), "count": count}, f)
    os.replace(tmp, USAGE_FILE)  # swap in the new file in one step


def session_runs_left():
    return max(0, SESSION_LIMIT - st.session_state.get("live_runs", 0))


def blocked_reason():
    """Why no live run is possible right now: 'session', 'daily', or None if one is allowed."""
    if session_runs_left() == 0:
        return "session"
    if _daily_count() >= DAILY_LIMIT:
        return "daily"
    return None


def reserve_run():
    """Take one live run. Returns None if it worked, or 'session' / 'daily' if a limit is reached."""
    with _lock:
        reason = blocked_reason()
        if reason:
            return reason
        _save_daily_count(_daily_count() + 1)
        st.session_state["live_runs"] = st.session_state.get("live_runs", 0) + 1
        return None


def release_run():
    """Give a run back, for example when the API failed before the agent could work."""
    with _lock:
        _save_daily_count(max(0, _daily_count() - 1))
        st.session_state["live_runs"] = max(0, st.session_state.get("live_runs", 0) - 1)


def message(reason):
    """A friendly message for a reached limit."""
    if reason == "session":
        return (f"You have used all {SESSION_LIMIT} live runs for this session. "
                "Demo mode is still available: switch live mode off to replay the saved examples.")
    return (f"The app has reached its limit of {DAILY_LIMIT} live runs for today. "
            "Demo mode is still available, and live mode will be back tomorrow.")
