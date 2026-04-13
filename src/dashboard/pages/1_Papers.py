"""Paper list page with filters, pagination, and in-page detail modal."""

from __future__ import annotations

import pandas as pd
import streamlit as st
from sqlalchemy import select

from src.db.database import (
    Classification,
    Paper,
    Summary,
    get_session,
    migrate_tables,
)


@st.cache_resource
def _init_db() -> None:
    migrate_tables()


_init_db()

st.set_page_config(page_title="Papers — AISecTracker", layout="wide")
st.title("Papers")

# ---------------------------------------------------------------------------
# Category → color mapping for badge-style display
# ---------------------------------------------------------------------------
_CATEGORY_COLORS: dict[str, str] = {
    "Attacks": "red",
    "Defenses": "blue",
    "AI Models & Architectures": "green",
    "Application Domains": "orange",
    "Governance & Compliance": "violet",
    "Research Infrastructure": "gray",
}

PAGE_SIZE = 20


def _category_badge(primary: str | None, sub: str | None) -> str:
    """Return a colored markdown badge string for expander labels."""
    if not primary:
        return ":gray[—]"
    color = _CATEGORY_COLORS.get(primary, "gray")
    label = f"{primary} › {sub}" if sub else primary
    return f":{color}[{label}]"


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

@st.cache_data(ttl=300)
def load_papers(category: str | None, keyword: str) -> pd.DataFrame:
    with get_session() as session:
        stmt = (
            select(
                Paper.id,
                Paper.arxiv_id,
                Paper.title,
                Paper.abstract,
                Paper.published_at,
                Paper.authors,
                Classification.primary_category,
                Classification.sub_category,
                Classification.secondary_tags,
                Classification.confidence,
                Classification.needs_review,
            )
            .outerjoin(Classification, Paper.id == Classification.paper_id)
            .where(Paper.filtered_out == False)  # noqa: E712
            .order_by(Paper.published_at.desc())
        )
        if category:
            stmt = stmt.where(Classification.primary_category == category)

        rows = session.execute(stmt).all()

    df = pd.DataFrame(
        rows,
        columns=[
            "id", "arxiv_id", "title", "abstract", "published_at", "authors",
            "primary_category", "sub_category", "secondary_tags",
            "confidence", "needs_review",
        ],
    )

    if keyword:
        kw = keyword.lower()
        df = df[
            df["title"].str.lower().str.contains(kw, na=False)
            | df["abstract"].str.lower().str.contains(kw, na=False)
        ]

    return df


@st.cache_data(ttl=300)
def load_categories() -> list[str]:
    with get_session() as session:
        rows = session.execute(
            select(Classification.primary_category).distinct()
        ).scalars().all()
    return sorted(r for r in rows if r)


def load_paper_detail(paper_id: int):
    with get_session() as session:
        return session.execute(
            select(
                Paper.arxiv_id,
                Paper.title,
                Paper.abstract,
                Paper.authors,
                Paper.published_at,
                Paper.updated_at,
                Classification.primary_category,
                Classification.sub_category,
                Classification.secondary_tags,
                Classification.confidence,
                Classification.needs_review,
                Summary.overview,
                Summary.contributions,
                Summary.methodology,
                Summary.results,
                Summary.model_used,
            )
            .outerjoin(Classification, Paper.id == Classification.paper_id)
            .outerjoin(Summary, Paper.id == Summary.paper_id)
            .where(Paper.id == paper_id)
        ).one_or_none()


# ---------------------------------------------------------------------------
# Detail modal
# ---------------------------------------------------------------------------

@st.dialog("Paper Detail", width="large")
def _show_detail(paper_id: int) -> None:
    row = load_paper_detail(paper_id)
    if row is None:
        st.error("Paper not found.")
        return

    st.subheader(row.title)

    meta1, meta2, meta3 = st.columns(3)
    meta1.markdown(f"**Published:** {row.published_at}")
    color = _CATEGORY_COLORS.get(row.primary_category or "", "gray")
    cat_label = f"{row.primary_category or '—'} › {row.sub_category}" if row.sub_category else (row.primary_category or "—")
    meta2.markdown(f"**Category:** :{color}[{cat_label}]")
    meta3.markdown(f"[arXiv ↗](https://arxiv.org/abs/{row.arxiv_id})")

    if row.needs_review:
        st.warning("⚠️ This classification needs manual review.")

    if row.secondary_tags:
        st.markdown("**Tags:** " + " · ".join(f"`{t}`" for t in row.secondary_tags))

    if row.authors:
        st.markdown("**Authors:** " + ", ".join(row.authors))

    st.divider()

    if row.overview:
        st.subheader("Overview")
        st.write(row.overview)

        st.subheader("Key Contributions")
        if row.contributions:
            for item in row.contributions:
                st.markdown(f"- {item}")

        st.subheader("Methodology")
        st.write(row.methodology or "—")

        st.subheader("Experiments & Results")
        st.write(row.results or "—")

        st.caption(f"Summary generated by: {row.model_used}")
    else:
        st.info("No summary available yet.")

    st.divider()
    with st.expander("Abstract (original)"):
        st.write(row.abstract or "—")


# ---------------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------------
filter_col1, filter_col2 = st.columns([2, 3])
with filter_col1:
    categories = ["All"] + load_categories()
    selected_cat = st.selectbox("Category", categories)
with filter_col2:
    keyword = st.text_input("Keyword search (title / abstract)", "")

cat_filter = None if selected_cat == "All" else selected_cat
df = load_papers(cat_filter, keyword)

# Reset page when filters change
filter_key = f"{cat_filter}|{keyword}"
if st.session_state.get("_papers_filter_key") != filter_key:
    st.session_state["papers_page"] = 0
    st.session_state["_papers_filter_key"] = filter_key

# Sort: needs_review first, then by date
df_sorted = df.sort_values(["needs_review", "published_at"], ascending=[False, False])
total_count = len(df_sorted)
st.caption(f"{total_count} papers found")

if df_sorted.empty:
    st.info("No papers match the filter.")
    st.stop()

# ---------------------------------------------------------------------------
# Pagination controls (top)
# ---------------------------------------------------------------------------
page = int(st.session_state.get("papers_page", 0))
total_pages = max(1, (total_count + PAGE_SIZE - 1) // PAGE_SIZE)
page = min(page, total_pages - 1)

p_col1, p_col2, p_col3 = st.columns([1, 3, 1])
if p_col1.button("← Prev", disabled=page == 0):
    st.session_state["papers_page"] = page - 1
    st.rerun()
p_col2.markdown(
    f"<div style='text-align:center'>Page {page + 1} / {total_pages}"
    f"&nbsp;&nbsp;({total_count} papers total)</div>",
    unsafe_allow_html=True,
)
if p_col3.button("Next →", disabled=page >= total_pages - 1):
    st.session_state["papers_page"] = page + 1
    st.rerun()

# ---------------------------------------------------------------------------
# Paper list
# ---------------------------------------------------------------------------
page_df = df_sorted.iloc[page * PAGE_SIZE : (page + 1) * PAGE_SIZE]
offset = page * PAGE_SIZE

for i, (_, row) in enumerate(page_df.iterrows(), start=1):
    row_num = offset + i
    flag = "⚠️ " if row["needs_review"] else ""
    badge = _category_badge(row["primary_category"], row["sub_category"])
    label = f"**#{row_num}** {flag}{badge} — {row['title']}  `{row['published_at']}`"

    with st.expander(label, expanded=False):
        c1, c2 = st.columns([4, 1])
        with c1:
            st.markdown(f"**Abstract:** {row['abstract'] or '*(no abstract)*'}")
        with c2:
            if row["confidence"]:
                st.markdown(f"**Confidence:** {row['confidence']:.2f}")
            st.markdown(f"[arXiv ↗](https://arxiv.org/abs/{row['arxiv_id']})")
            if st.button("Details", key=f"detail_{row['id']}"):
                _show_detail(int(row["id"]))
