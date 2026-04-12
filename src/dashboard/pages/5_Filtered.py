"""AISecTracker Dashboard — filtered papers review page."""

from __future__ import annotations

import streamlit as st

from src.db.database import (
    count_filtered_papers,
    get_filtered_papers,
    get_session,
    migrate_tables,
    unfilter_paper,
)


@st.cache_resource
def _init_db() -> None:
    migrate_tables()


_init_db()

st.set_page_config(page_title="Filtered Papers — AISecTracker", page_icon="🔒", layout="wide")
st.title("🚫 Filtered Papers")
st.caption(
    "Papers excluded by the keyword filter. "
    "Click **Move to Active** to send a paper through the classify/summarize pipeline."
)

# --------------------------------------------------------------------------- #
# Pagination state
# --------------------------------------------------------------------------- #
PAGE_SIZE = 50

if "filtered_page" not in st.session_state:
    st.session_state["filtered_page"] = 0

with get_session() as session:
    total = count_filtered_papers(session)

if total == 0:
    st.info("No filtered papers.")
    st.stop()

total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
page = st.session_state["filtered_page"]

st.caption(f"{total} filtered papers total — page {page + 1} of {total_pages}")

# --------------------------------------------------------------------------- #
# Paper list
# --------------------------------------------------------------------------- #
offset = page * PAGE_SIZE
with get_session() as session:
    papers = get_filtered_papers(session, limit=PAGE_SIZE, offset=offset)

for paper in papers:
    label = f"{paper.title}  ({paper.published_at or '—'})"
    with st.expander(label):
        col_meta, col_action = st.columns([5, 1])
        with col_meta:
            abstract_preview = (paper.abstract or "")[:400]
            if len(paper.abstract or "") > 400:
                abstract_preview += "..."
            st.markdown(abstract_preview)
            st.markdown(
                f"**Reason:** `{paper.filter_reason or '—'}`  "
                f"&nbsp;&nbsp;[arXiv ↗](https://arxiv.org/abs/{paper.arxiv_id})"
            )
        with col_action:
            if st.button("Move to Active ▶", key=f"unfilter_{paper.id}"):
                with get_session() as session:
                    unfilter_paper(session, paper.id)
                st.success(f'Moved "{paper.title[:60]}..." to active.')
                st.rerun()

# --------------------------------------------------------------------------- #
# Pagination controls
# --------------------------------------------------------------------------- #
st.divider()
prev_col, _, next_col = st.columns([1, 8, 1])
if prev_col.button("← Prev", disabled=page == 0):
    st.session_state["filtered_page"] -= 1
    st.rerun()
if next_col.button("Next →", disabled=page >= total_pages - 1):
    st.session_state["filtered_page"] += 1
    st.rerun()
