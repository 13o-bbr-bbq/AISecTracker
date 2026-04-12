"""AISecTracker Dashboard — keyword filter settings page."""

from __future__ import annotations

import streamlit as st

from src.db.database import (
    add_keyword,
    get_all_keywords,
    get_session,
    migrate_tables,
    remove_keyword,
    toggle_keyword,
)


@st.cache_resource
def _init_db() -> None:
    migrate_tables()


_init_db()

st.set_page_config(page_title="Settings — AISecTracker", page_icon="🔒", layout="wide")
st.title("⚙️ Settings")

# --------------------------------------------------------------------------- #
# Keyword Filter
# --------------------------------------------------------------------------- #
st.subheader("Keyword Filter")
st.caption(
    "Papers whose title or abstract contain at least one enabled keyword are passed "
    "to the classify/summarize pipeline. Papers matching none of the keywords are "
    "moved to the Filtered Papers page for manual review."
)
st.info("**cs.CR** (Cryptography and Security) always bypasses the keyword filter.", icon="ℹ️")

st.divider()

# --- Add keyword ---
with st.form("add_keyword_form", clear_on_submit=True):
    col_input, col_btn = st.columns([4, 1], vertical_alignment="bottom")
    new_kw = col_input.text_input("New keyword", placeholder="e.g. adversarial")
    submitted = col_btn.form_submit_button("Add", type="primary")

if submitted:
    if not new_kw.strip():
        st.warning("Please enter a keyword.")
    else:
        with get_session() as session:
            result = add_keyword(session, new_kw.strip())
        if result is None:
            st.warning(f'"{new_kw.strip().lower()}" already exists.')
        else:
            st.success(f'Added: "{result.keyword}"')
            st.rerun()

st.divider()

# --- Keyword list ---
with get_session() as session:
    keywords = get_all_keywords(session)

if not keywords:
    st.info("No keywords defined yet.")
else:
    enabled_count = sum(1 for k in keywords if k.enabled)
    st.caption(f"{enabled_count} enabled / {len(keywords)} total")

    for kw in keywords:
        col_kw, col_toggle, col_delete = st.columns([5, 1, 1])
        col_kw.markdown(
            f"{'✅' if kw.enabled else '❌'} `{kw.keyword}`"
        )
        if col_toggle.button(
            "Disable" if kw.enabled else "Enable",
            key=f"toggle_{kw.id}",
        ):
            with get_session() as session:
                toggle_keyword(session, kw.id)
            st.rerun()
        if col_delete.button("Delete", key=f"delete_{kw.id}"):
            with get_session() as session:
                remove_keyword(session, kw.id)
            st.rerun()
