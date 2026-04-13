"""AISecTracker Dashboard — paper collection page.

Allows users to trigger the collect → classify → summarize pipeline
directly from the dashboard without restarting containers.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

import streamlit as st

from src.db.database import (
    PIPELINE_STATUS_COMPLETED,
    PIPELINE_STATUS_FAILED,
    PIPELINE_STATUS_RUNNING,
    count_classified_papers,
    count_filtered_papers,
    count_summarized_papers,
    count_total_papers,
    create_pipeline_run,
    get_pipeline_runs,
    get_session,
    migrate_tables,
    update_pipeline_run,
)


@st.cache_resource
def _init_db() -> None:
    migrate_tables()


_init_db()

st.set_page_config(page_title="Collect — AISecTracker", page_icon="🔒", layout="wide")
st.title("📥 Collect Papers")

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _start_pipeline(days_back: int) -> Optional[int]:
    """Create a DB run record and spawn the pipeline subprocess.

    Returns the run_id, or None if another pipeline is already running.
    """
    with get_session() as session:
        run = create_pipeline_run(session, days_back=days_back)
        if run is None:
            return None
        run_id = run.id

    subprocess.Popen(
        [
            sys.executable,
            "-m",
            "src.pipeline.main",
            "--days-back",
            str(days_back),
            "--run-id",
            str(run_id),
        ],
        cwd=str(_REPO_ROOT),
    )
    return run_id


def _load_runs() -> list:
    with get_session() as session:
        return get_pipeline_runs(session, limit=10)


# --------------------------------------------------------------------------- #
# Check whether a run is currently in progress
# --------------------------------------------------------------------------- #
runs = _load_runs()
latest = runs[0] if runs else None
is_running = latest is not None and latest.status == PIPELINE_STATUS_RUNNING

# --------------------------------------------------------------------------- #
# Collection form
# --------------------------------------------------------------------------- #
st.subheader("Collection Settings")

with st.form("collect_form"):
    days_back = st.slider(
        "Look-back period (days_back)",
        min_value=1,
        max_value=30,
        value=7,
        help="Number of days to look back from today when fetching papers.",
    )
    submitted = st.form_submit_button(
        "▶ Fetch Papers",
        disabled=is_running,
        type="primary",
    )

if submitted and not is_running:
    run_id = _start_pipeline(days_back)
    if run_id is None:
        st.warning("A pipeline run is already in progress. Please wait for it to finish.")
    st.rerun()

# --------------------------------------------------------------------------- #
# Status display
# --------------------------------------------------------------------------- #
st.divider()
st.subheader("Latest Run")

if latest is None:
    st.info("No runs yet.")
elif latest.status == PIPELINE_STATUS_RUNNING:
    st.warning(f"⏳ Running... (days_back={latest.days_back})")
    cols = st.columns(3)
    cols[0].metric(
        "New Papers Added",
        latest.collected_count if latest.collected_count is not None else "—",
        help="Papers newly inserted into the database in this run.",
    )
    cols[1].metric(
        "Classified (this run)",
        latest.classified_count if latest.classified_count is not None else "—",
        help="Papers classified by LLM in this run.",
    )
    cols[2].metric(
        "Summarized (this run)",
        latest.summarized_count if latest.summarized_count is not None else "—",
        help="Papers summarized by LLM in this run.",
    )
    time.sleep(3)
    st.rerun()
elif latest.status == PIPELINE_STATUS_COMPLETED:
    st.success("✅ Completed")
    cols = st.columns(3)
    cols[0].metric(
        "New Papers Added",
        latest.collected_count if latest.collected_count is not None else "—",
        help="Papers newly inserted into the database in this run.",
    )
    cols[1].metric(
        "Classified (this run)",
        latest.classified_count if latest.classified_count is not None else "—",
        help="Papers classified by LLM in this run.",
    )
    cols[2].metric(
        "Summarized (this run)",
        latest.summarized_count if latest.summarized_count is not None else "—",
        help="Papers summarized by LLM in this run.",
    )
elif latest.status == PIPELINE_STATUS_FAILED:
    st.error("❌ Pipeline failed")
    if latest.error_message:
        st.code(latest.error_message)

# --------------------------------------------------------------------------- #
# Current database state
# --------------------------------------------------------------------------- #
st.divider()
st.subheader("Current Database State")
with get_session() as _s:
    db_total = count_total_papers(_s)
    db_filtered = count_filtered_papers(_s)
    db_classified = count_classified_papers(_s)
    db_summarized = count_summarized_papers(_s)

db_unclassified = db_total - db_classified
db_unsummarized = db_classified - db_summarized

dc1, dc2, dc3, dc4 = st.columns(4)
dc1.metric("Total Active Papers", db_total, help="Non-filtered papers in the database.")
dc2.metric("Filtered Papers", db_filtered, help="Papers excluded by keyword filter.")
dc3.metric(
    "Classified",
    db_classified,
    delta=f"{db_unclassified} pending" if db_unclassified > 0 else None,
    delta_color="inverse" if db_unclassified > 0 else "normal",
    help="Active papers with a classification record.",
)
dc4.metric(
    "Summarized",
    db_summarized,
    delta=f"{db_unsummarized} pending" if db_unsummarized > 0 else None,
    delta_color="inverse" if db_unsummarized > 0 else "normal",
    help="Classified papers with a summary record.",
)
if db_unclassified > 0 or db_unsummarized > 0:
    st.caption(
        f"⚠️ {db_unclassified} unclassified and {db_unsummarized} unsummarized papers remain. "
        "Run **▶ Fetch Papers** again to process them."
    )

# --------------------------------------------------------------------------- #
# Run history
# --------------------------------------------------------------------------- #
if len(runs) > 1:
    st.divider()
    st.subheader("Run History")

    _status_labels = {
        PIPELINE_STATUS_RUNNING: "⏳ Running",
        PIPELINE_STATUS_COMPLETED: "✅ Completed",
        PIPELINE_STATUS_FAILED: "❌ Failed",
    }

    history = []
    for r in runs:
        history.append(
            {
                "Started At": r.started_at.strftime("%Y-%m-%d %H:%M:%S") if r.started_at else "—",
                "Status": _status_labels.get(r.status, r.status),
                "days_back": r.days_back,
                "Collected": r.collected_count if r.collected_count is not None else "—",
                "Classified": r.classified_count if r.classified_count is not None else "—",
                "Summarized": r.summarized_count if r.summarized_count is not None else "—",
            }
        )

    import pandas as pd
    st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
