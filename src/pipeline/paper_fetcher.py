"""Full-text fetcher for arXiv papers.

Strategy:
  1. Try ar5iv HTML  (https://ar5iv.labs.arxiv.org/html/{arxiv_id})
  2. Fallback: abstract only

PDF ingestion is out of scope for Phase 1.
"""

from __future__ import annotations

import logging
import re
from typing import Optional

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

_AR5IV_BASE = "https://ar5iv.labs.arxiv.org/html"
_TIMEOUT = 30  # seconds
_MAX_CHARS = 12_000  # truncate to keep prompt size reasonable


def _clean_text(text: str) -> str:
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def _fetch_ar5iv(arxiv_id: str) -> Optional[str]:
    url = f"{_AR5IV_BASE}/{arxiv_id}"
    try:
        resp = httpx.get(url, timeout=_TIMEOUT, follow_redirects=True)
        if resp.status_code != 200:
            logger.debug("ar5iv returned %d for %s", resp.status_code, arxiv_id)
            return None
    except httpx.HTTPError as e:
        logger.debug("ar5iv fetch failed for %s: %s", arxiv_id, e)
        return None

    soup = BeautifulSoup(resp.text, "html.parser")

    # Remove navigation, figures, references, footnotes
    for tag in soup.select(
        "nav, figure, figcaption, .ltx_bibliography, .ltx_note, script, style"
    ):
        tag.decompose()

    # Main article body
    article = soup.find("article") or soup.find("div", class_="ltx_page_main")
    if article is None:
        return None

    text = _clean_text(article.get_text(separator="\n"))
    return text[:_MAX_CHARS]


def fetch_fulltext(arxiv_id: str, abstract: Optional[str]) -> str:
    """Return the best available text for a paper.

    Tries ar5iv HTML first; falls back to abstract.

    Args:
        arxiv_id: arXiv paper ID (e.g. "2401.12345").
        abstract: Abstract text already stored in DB (fallback).

    Returns:
        Full text string (may be truncated), never None.
    """
    text = _fetch_ar5iv(arxiv_id)
    if text:
        logger.debug("ar5iv full-text retrieved for %s (%d chars)", arxiv_id, len(text))
        return text

    logger.info("ar5iv unavailable for %s; using abstract only.", arxiv_id)
    return abstract or ""
