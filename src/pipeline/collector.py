"""arXiv paper collector.

Responsibilities:
- Fetch new papers from the arXiv API
- Save raw JSON to data/raw/
- Insert deduplicated records into the papers table

Rate limit: minimum 3 seconds between requests (enforced here).
"""

from __future__ import annotations

import json
import logging
import time
from datetime import date, datetime
from pathlib import Path
from typing import Optional

import arxiv

from src.db.database import get_active_keywords, get_session, upsert_paper

logger = logging.getLogger(__name__)

_RAW_DATA_DIR = Path("data/raw")
_REQUEST_INTERVAL = 3  # seconds


def _save_raw(arxiv_id: str, data: dict) -> None:
    _RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = _RAW_DATA_DIR / f"{arxiv_id.replace('/', '_')}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2))


def _result_to_dict(result: arxiv.Result) -> dict:
    return {
        "arxiv_id": result.entry_id.split("/abs/")[-1],
        "title": result.title,
        "abstract": result.summary,
        "authors": [a.name for a in result.authors],
        "published_at": result.published.date().isoformat() if result.published else None,
        "updated_at": result.updated.date().isoformat() if result.updated else None,
        "categories": result.categories,
        "pdf_url": result.pdf_url,
        "entry_id": result.entry_id,
    }


# arXiv categories that bypass the keyword filter (always treated as relevant)
_BYPASS_CATEGORIES = {"cs.CR"}


def _passes_keyword_filter(
    title: str,
    abstract: Optional[str],
    paper_categories: list[str],
    keywords: list[str],
) -> tuple[bool, Optional[str]]:
    """Check whether a paper passes the keyword filter.

    Returns:
        (passes, filter_reason)
        passes=True  → include in pipeline
        passes=False → filtered_out=True with reason string
    """
    # cs.CR papers always bypass the filter
    if any(c in _BYPASS_CATEGORIES for c in paper_categories):
        return True, None

    if not keywords:
        # No keywords defined → pass everything
        return True, None

    haystack = f"{title} {abstract or ''}".lower()
    for kw in keywords:
        if kw in haystack:
            return True, None

    return False, "No matching security keywords"


def fetch_papers(
    categories: list[str],
    max_results: int = 100,
    days_back: Optional[int] = None,
) -> list[dict]:
    """Fetch papers from arXiv and persist them to DB.

    Args:
        categories: arXiv category codes (e.g. ["cs.CR", "cs.LG"]).
        max_results: Maximum papers to fetch per category.
        days_back: If set, skip papers published more than this many days ago.
                   Filtering is done client-side after fetching to avoid arXiv
                   API HTTP 500 errors caused by submittedDate in search queries.

    Returns:
        List of raw paper dicts that were newly inserted (including filtered-out ones).
    """
    from datetime import timedelta, timezone

    cutoff_date: Optional[date] = None
    if days_back is not None:
        cutoff_date = (datetime.now(timezone.utc) - timedelta(days=days_back)).date()
        logger.info("Date filter: published_at >= %s", cutoff_date)

    # Load active keywords once before iterating categories
    with get_session() as session:
        keywords = get_active_keywords(session)
    logger.info("Keyword filter: %d active keywords", len(keywords))

    newly_inserted: list[dict] = []

    for category in categories:
        logger.info("Fetching category=%s max_results=%d", category, max_results)

        client = arxiv.Client()
        search = arxiv.Search(
            query=f"cat:{category}",
            max_results=max_results,
            sort_by=arxiv.SortCriterion.SubmittedDate,
        )

        results = list(client.results(search))

        date_skipped = 0
        kw_filtered = 0
        with get_session() as session:
            for result in results:
                raw = _result_to_dict(result)
                arxiv_id = raw["arxiv_id"]

                published = (
                    date.fromisoformat(raw["published_at"])
                    if raw["published_at"]
                    else None
                )

                # Client-side date filter
                if cutoff_date and published and published < cutoff_date:
                    date_skipped += 1
                    continue

                _save_raw(arxiv_id, raw)

                updated = (
                    date.fromisoformat(raw["updated_at"])
                    if raw["updated_at"]
                    else None
                )

                # Keyword filter
                passes, reason = _passes_keyword_filter(
                    title=raw["title"],
                    abstract=raw["abstract"],
                    paper_categories=raw["categories"],
                    keywords=keywords,
                )
                if not passes:
                    kw_filtered += 1

                paper = upsert_paper(
                    session=session,
                    arxiv_id=arxiv_id,
                    title=raw["title"],
                    abstract=raw["abstract"],
                    authors=raw["authors"],
                    published_at=published,
                    updated_at=updated,
                    raw_data=raw,
                    filtered_out=not passes,
                    filter_reason=reason,
                )

                if paper.created_at and (
                    datetime.now(timezone.utc).replace(tzinfo=None) - paper.created_at
                ).total_seconds() < 5:
                    newly_inserted.append(raw)

            session.commit()

        logger.info(
            "category=%s fetched=%d date_filtered=%d kw_filtered=%d new=%d",
            category,
            len(results),
            date_skipped,
            kw_filtered,
            len(newly_inserted),
        )
        time.sleep(_REQUEST_INTERVAL)

    return newly_inserted
