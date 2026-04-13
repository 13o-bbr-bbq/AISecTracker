"""AISecTracker Dashboard — top page (statistics overview)."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.db.database import (
    Classification,
    count_papers_by_category,
    count_papers_by_month,
    count_total_papers,
    migrate_tables,
    get_session,
)
from sqlalchemy import func, select


@st.cache_resource
def _init_db() -> None:
    migrate_tables()


_init_db()

st.set_page_config(
    page_title="AISecTracker",
    page_icon="🔒",
    layout="wide",
)

st.title("🔒 AISecTracker")
st.caption("AI Security Research Tracker — Phase 1")


@st.cache_data(ttl=300)
def load_category_counts():
    import pandas as pd
    with get_session() as session:
        rows = count_papers_by_category(session)
    return pd.DataFrame(rows)


@st.cache_data(ttl=300)
def load_monthly_counts():
    import pandas as pd
    with get_session() as session:
        rows = count_papers_by_month(session)
    return pd.DataFrame(rows)


cat_df = load_category_counts()
monthly_df = load_monthly_counts()

# --- Metrics ---
col1, col2, col3 = st.columns(3)
with get_session() as _s:
    total = count_total_papers(_s)
col1.metric("Total Papers", f"{total:,}")

if not monthly_df.empty:
    last = monthly_df.iloc[-1]
    col2.metric("Papers This Month", f"{int(last['count']):,}", last["month"])
else:
    col2.metric("Papers This Month", "—")

with get_session() as _s:
    needs_review = _s.execute(
        select(func.count(Classification.id)).where(Classification.needs_review == True)  # noqa: E712
    ).scalar_one()
col3.metric("Needs Review", needs_review)

st.divider()

# --- Charts ---
left, right = st.columns(2)

with left:
    st.subheader("Papers by Category")
    if not cat_df.empty:
        fig = px.bar(
            cat_df.sort_values("count", ascending=True),
            x="count", y="category", orientation="h",
            color="category",
            color_discrete_sequence=px.colors.qualitative.Safe,
        )
        fig.update_layout(showlegend=False, height=350, margin=dict(l=0, r=0))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data yet.")

with right:
    st.subheader("Papers per Month")
    if not monthly_df.empty:
        fig2 = px.line(monthly_df, x="month", y="count", markers=True)
        fig2.update_layout(height=350, margin=dict(l=0, r=0))
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("No data yet.")

st.divider()
st.caption(
    "Thank you to [arXiv](https://arxiv.org) for use of its open access interoperability. "
    "This service uses the arXiv API but is not endorsed or affiliated with arXiv."
)
