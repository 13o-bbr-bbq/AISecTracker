"""Pipeline entry point.

Runs the full pipeline in sequence:
  collect → classify → summarize → export
"""

from __future__ import annotations

import logging
import os
import sys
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
    cfg = load_config()

    # ------------------------------------------------------------------ #
    # 1. Collect
    # ------------------------------------------------------------------ #
    from src.pipeline.collector import fetch_papers

    logger.info("=== Stage 1: Collect ===")
    fetch_papers(
        categories=cfg["arxiv"]["categories"],
        max_results=cfg["arxiv"]["max_results_per_query"],
        days_back=cfg["arxiv"].get("days_back"),
    )

    # ------------------------------------------------------------------ #
    # 2. Classify
    # ------------------------------------------------------------------ #
    from src.pipeline.classifier import classify_papers

    logger.info("=== Stage 2: Classify ===")
    classify_papers(batch_size=cfg["pipeline"]["batch_size"])

    # ------------------------------------------------------------------ #
    # 3. Summarize
    # ------------------------------------------------------------------ #
    from src.pipeline.summarizer import summarize_papers

    logger.info("=== Stage 3: Summarize ===")
    summarize_papers(batch_size=cfg["pipeline"]["batch_size"])

    logger.info("=== Pipeline complete ===")


if __name__ == "__main__":
    main()
