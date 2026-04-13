"""Paper detail page — redirects to Papers list.

Paper details are now shown as an in-page modal dialog on the Papers page.
This page exists only for backwards compatibility with any direct links.
"""

from __future__ import annotations

import streamlit as st

from src.db.database import migrate_tables


@st.cache_resource
def _init_db() -> None:
    migrate_tables()


_init_db()

st.set_page_config(page_title="Paper Detail — AISecTracker", layout="wide")
st.title("Paper Detail")
st.info(
    "Paper details are now shown as a pop-up dialog in the **Papers** page. "
    "Select a paper there and click **Details**."
)
if st.button("← Go to Papers"):
    st.switch_page("pages/1_Papers.py")
