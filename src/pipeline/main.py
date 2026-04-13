"""Pipeline entry point.

Runs the full pipeline in sequence:
  collect → classify → summarize → export

Usage:
  python -m src.pipeline.main [--days-back N] [--run-id ID]

  --days-back N   Override days_back in settings.yaml (collect papers from last N days)
  --run-id ID     ID of an existing pipeline_runs record to update (created by dashboard)
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

# Ensure repo root is on sys.path so `src.*` imports work whether this file is
# run directly (VSCode debugger) or as a module (`python -m src.pipeline.main`).
_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import yaml

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def load_config(path: str = "config/settings.yaml") -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def main() -> None:
    parser = argparse.ArgumentParser(description="AISecTracker pipeline")
    parser.add_argument(
        "--days-back",
        type=int,
        default=None,
        help="Collect papers from the last N days (overrides settings.yaml)",
    )
    parser.add_argument(
        "--run-id",
        type=int,
        default=None,
        help="ID of an existing pipeline_runs record to update",
    )
    args = parser.parse_args()

    cfg = load_config()
    days_back: int = args.days_back or cfg["arxiv"].get("days_back", 7)

    from src.db.database import (
        PIPELINE_STATUS_COMPLETED,
        PIPELINE_STATUS_FAILED,
        create_pipeline_run,
        get_session,
        migrate_tables,
        update_pipeline_run,
    )

    # Ensure schema is up to date regardless of whether the dashboard was opened first
    migrate_tables()

    # ---------------------------------------------------------------------- #
    # Resolve or create pipeline_runs record
    # ---------------------------------------------------------------------- #
    if args.run_id is not None:
        run_id = args.run_id
    else:
        with get_session() as session:
            run = create_pipeline_run(session, days_back=days_back)
        if run is None:
            logger.error(
                "Cannot start pipeline: another run is already in progress."
            )
            sys.exit(1)
        run_id = run.id

    logger.info("Pipeline run id=%d  days_back=%d", run_id, days_back)

    try:
        # ------------------------------------------------------------------ #
        # 1. Collect
        # ------------------------------------------------------------------ #
        from src.pipeline.collector import fetch_papers

        logger.info("=== Stage 1: Collect ===")
        papers = fetch_papers(
            categories=cfg["arxiv"]["categories"],
            max_results=cfg["arxiv"]["max_results_per_query"],
            days_back=days_back,
        )
        with get_session() as session:
            update_pipeline_run(session, run_id, collected_count=len(papers))

        # ------------------------------------------------------------------ #
        # 2. Classify — loop until all unclassified papers are processed
        # ------------------------------------------------------------------ #
        from src.pipeline.classifier import classify_papers

        logger.info("=== Stage 2: Classify ===")
        classified = 0
        while True:
            n = classify_papers(batch_size=cfg["pipeline"]["batch_size"])
            classified += n
            if n == 0:
                break
        with get_session() as session:
            update_pipeline_run(session, run_id, classified_count=classified)

        # ------------------------------------------------------------------ #
        # 3. Summarize — loop until all unsummarized papers are processed
        # ------------------------------------------------------------------ #
        from src.pipeline.summarizer import summarize_papers

        logger.info("=== Stage 3: Summarize ===")
        summarized = 0
        while True:
            n = summarize_papers(batch_size=cfg["pipeline"]["batch_size"])
            summarized += n
            if n == 0:
                break
        with get_session() as session:
            update_pipeline_run(
                session,
                run_id,
                summarized_count=summarized,
                status=PIPELINE_STATUS_COMPLETED,
                finished_at=datetime.now(timezone.utc),
            )

        logger.info("=== Pipeline complete (run_id=%d) ===", run_id)

    except Exception as exc:
        logger.exception("Pipeline failed (run_id=%d): %s", run_id, exc)
        with get_session() as session:
            update_pipeline_run(
                session,
                run_id,
                status=PIPELINE_STATUS_FAILED,
                error_message=str(exc),
                finished_at=datetime.now(timezone.utc),
            )
        sys.exit(1)


if __name__ == "__main__":
    main()
