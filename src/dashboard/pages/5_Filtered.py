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
PAGE_SIZE = 20

with get_session() as session:
    total = count_filtered_papers(session)

if total == 0:
    st.info("No filtered papers.")
    st.stop()

total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
page = int(st.session_state.get("filtered_page", 0))
page = min(page, total_pages - 1)

# --------------------------------------------------------------------------- #
# Pagination controls (top)
# --------------------------------------------------------------------------- #
p_col1, p_col2, p_col3 = st.columns([1, 3, 1])
if p_col1.button("← Prev", disabled=page == 0, key="filtered_prev_top"):
    st.session_state["filtered_page"] = page - 1
    st.rerun()
p_col2.markdown(
    f"<div style='text-align:center'>Page {page + 1} / {total_pages}"
    f"&nbsp;&nbsp;({total} papers total)</div>",
    unsafe_allow_html=True,
)
if p_col3.button("Next →", disabled=page >= total_pages - 1, key="filtered_next_top"):
    st.session_state["filtered_page"] = page + 1
    st.rerun()

# --------------------------------------------------------------------------- #
# Paper list
# --------------------------------------------------------------------------- #
offset = page * PAGE_SIZE
with get_session() as session:
    papers = get_filtered_papers(session, limit=PAGE_SIZE, offset=offset)

for i, paper in enumerate(papers, start=1):
    row_num = offset + i
    label = f"**#{row_num}** {paper.title}  `{paper.published_at or '—'}`"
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
