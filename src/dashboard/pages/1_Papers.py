"""Paper list page with filters."""

from __future__ import annotations

import pandas as pd
import streamlit as st
from sqlalchemy import select

from src.db.database import Classification, Paper, get_session, migrate_tables


@st.cache_resource
def _init_db() -> None:
    migrate_tables()


_init_db()

st.set_page_config(page_title="Papers — AISecTracker", layout="wide")
st.title("Papers")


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
                Classification.primary_category,
                Classification.sub_category,
                Classification.confidence,
                Classification.needs_review,
            )
            .outerjoin(Classification, Paper.id == Classification.paper_id)
            .order_by(Paper.published_at.desc())
        )
        if category:
            stmt = stmt.where(Classification.primary_category == category)

        rows = session.execute(stmt).all()

    df = pd.DataFrame(
        rows,
        columns=[
            "id", "arxiv_id", "title", "abstract", "published_at",
            "primary_category", "sub_category",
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
    return sorted(rows)


# --- Filters ---
filter_col1, filter_col2 = st.columns([2, 3])
with filter_col1:
    categories = ["All"] + load_categories()
    selected_cat = st.selectbox("Category", categories)
with filter_col2:
    keyword = st.text_input("Keyword search (title / overview)", "")

cat_filter = None if selected_cat == "All" else selected_cat
df = load_papers(cat_filter, keyword)

st.caption(f"{len(df)} papers found")

if df.empty:
    st.info("No papers match the filter.")
    st.stop()

# --- Table ---
# Show review-needed first
df_sorted = df.sort_values(["needs_review", "published_at"], ascending=[False, False])

for _, row in df_sorted.iterrows():
    flag = "⚠️ " if row["needs_review"] else ""
    label = (
        f"{flag}[{row['primary_category'] or '—'}] "
        f"{row['title']}  ({row['published_at']})"
    )
    with st.expander(label):
        c1, c2 = st.columns([4, 1])
        with c1:
            st.markdown(f"**Abstract:** {row['abstract'] or '*(no abstract)*'}")
        with c2:
            st.markdown(f"**Sub-category:** {row['sub_category'] or '—'}")
            if row["confidence"]:
                st.markdown(f"**Confidence:** {row['confidence']:.2f}")
            st.markdown(f"[arXiv ↗](https://arxiv.org/abs/{row['arxiv_id']})")
            if st.button("View detail", key=f"detail_{row['id']}"):
                st.session_state["selected_paper_id"] = int(row["id"])
                st.switch_page("pages/2_Detail.py")
