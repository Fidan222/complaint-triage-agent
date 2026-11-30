"""Shared look for all pages: dark cards, badges, and the human warning."""
import streamlit as st

URGENCY_COLORS = {"high": "#ef4444", "medium": "#eab308", "low": "#22c55e"}

CSS = """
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
"""


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)


def badge(label, value):
    """HTML for a label with a red/yellow/green badge underneath."""
    color = URGENCY_COLORS[value]
    return (
        f'<div class="label">{label}</div>'
        f'<span class="badge" style="background:{color}">{value}</span>'
    )
