"""All database operations for AISecTracker.

This module is the single source of truth for DB access.
Do not write raw SQL or SQLAlchemy queries in other modules.
"""

from __future__ import annotations

import os
from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    func,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Session, relationship, sessionmaker

# Pipeline run status constants
PIPELINE_STATUS_RUNNING = "running"
PIPELINE_STATUS_COMPLETED = "completed"
PIPELINE_STATUS_FAILED = "failed"

# ---------------------------------------------------------------------------
# Engine / Session
# ---------------------------------------------------------------------------

_engine = None
_SessionLocal = None


def get_engine():
    global _engine
    if _engine is None:
        url = os.environ["DATABASE_URL"]
        _engine = create_engine(url, pool_pre_ping=True)
    return _engine


def get_session() -> Session:
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(bind=get_engine(), expire_on_commit=False)
    return _SessionLocal()


# ---------------------------------------------------------------------------
# ORM Models
# ---------------------------------------------------------------------------


class Base(DeclarativeBase):
    pass


class Paper(Base):
    __tablename__ = "papers"

    id = Column(Integer, primary_key=True)
    arxiv_id = Column(String, unique=True, nullable=False)
    title = Column(Text, nullable=False)
    abstract = Column(Text)
    authors = Column(JSONB)          # ["Author 1", "Author 2"]
    published_at = Column(Date)
    updated_at = Column(Date)
    source = Column(String, default="arxiv")
    raw_data = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)
    filtered_out = Column(Boolean, default=False, nullable=False)
    filter_reason = Column(Text, nullable=True)

    classification = relationship(
        "Classification", back_populates="paper", uselist=False
    )
    summary = relationship("Summary", back_populates="paper", uselist=False)


class Classification(Base):
    __tablename__ = "classifications"
    __table_args__ = (UniqueConstraint("paper_id", name="uq_classifications_paper_id"),)

    id = Column(Integer, primary_key=True)
    paper_id = Column(Integer, ForeignKey("papers.id"), nullable=False)
    primary_category = Column(String, nullable=False)
    sub_category = Column(String)
    secondary_tags = Column(ARRAY(String))
    confidence = Column(Float)
    classified_by = Column(String)   # "model_v1" | "manual"
    needs_review = Column(Boolean, default=False)
    classified_at = Column(DateTime, default=datetime.utcnow)

    paper = relationship("Paper", back_populates="classification")


class Summary(Base):
    __tablename__ = "summaries"
    __table_args__ = (UniqueConstraint("paper_id", name="uq_summaries_paper_id"),)

    id = Column(Integer, primary_key=True)
    paper_id = Column(Integer, ForeignKey("papers.id"), nullable=False)
    overview = Column(Text)
    contributions = Column(JSONB)
    methodology = Column(Text)
    results = Column(Text)
    model_used = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    paper = relationship("Paper", back_populates="summary")


class KeywordFilter(Base):
    __tablename__ = "keyword_filters"

    id = Column(Integer, primary_key=True)
    keyword = Column(Text, unique=True, nullable=False)
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id = Column(Integer, primary_key=True)
    status = Column(String, nullable=False, default=PIPELINE_STATUS_RUNNING)
    days_back = Column(Integer, nullable=False)
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    collected_count = Column(Integer, nullable=True)
    classified_count = Column(Integer, nullable=True)
    summarized_count = Column(Integer, nullable=True)


# ---------------------------------------------------------------------------
# Schema management
# ---------------------------------------------------------------------------


_DEFAULT_KEYWORDS: list[str] = [
    "attack", "adversarial", "poison", "inject", "extraction",
    "jailbreak", "backdoor", "deepfake", "watermark", "privacy",
    "robustness", "defense", "detection", "malware", "vulnerability",
    "security", "red-team", "hallucination", "evasion", "bypass",
    "fingerprint", "unlearning", "membership inference", "model inversion",
    "federated", "differential privacy", "safety", "threat", "exploit",
    "steganography", "prompt",
]


def create_tables() -> None:
    """Create all tables if they do not exist."""
    Base.metadata.create_all(get_engine())


def migrate_tables() -> None:
    """Apply incremental schema changes to existing tables.

    Safe to call on every startup — uses ADD COLUMN IF NOT EXISTS so it is
    idempotent.  Also seeds keyword_filters with defaults on first run.
    """
    create_tables()
    engine = get_engine()
    with engine.connect() as conn:
        conn.execute(
            text(
                "ALTER TABLE papers "
                "ADD COLUMN IF NOT EXISTS filtered_out BOOLEAN NOT NULL DEFAULT FALSE"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE papers "
                "ADD COLUMN IF NOT EXISTS filter_reason TEXT"
            )
        )
        # Remove duplicate rows before adding unique constraints.
        # Keeps the row with the highest id (most recent) for each paper_id.
        conn.execute(
            text(
                "DELETE FROM classifications "
                "WHERE id NOT IN ("
                "  SELECT MAX(id) FROM classifications GROUP BY paper_id"
                ")"
            )
        )
        conn.execute(
            text(
                "DELETE FROM summaries "
                "WHERE id NOT IN ("
                "  SELECT MAX(id) FROM summaries GROUP BY paper_id"
                ")"
            )
        )
        conn.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_classifications_paper_id "
                "ON classifications(paper_id)"
            )
        )
        conn.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_summaries_paper_id "
                "ON summaries(paper_id)"
            )
        )
        conn.commit()

    # Seed default keywords (skip if any already exist)
    with Session(engine) as session:
        if session.execute(select(func.count(KeywordFilter.id))).scalar_one() == 0:
            for kw in _DEFAULT_KEYWORDS:
                session.add(KeywordFilter(keyword=kw))
            session.commit()


# ---------------------------------------------------------------------------
# Paper operations
# ---------------------------------------------------------------------------


def upsert_paper(
    session: Session,
    arxiv_id: str,
    title: str,
    abstract: Optional[str],
    authors: list[str],
    published_at: Optional[date],
    updated_at: Optional[date],
    raw_data: dict,
    filtered_out: bool = False,
    filter_reason: Optional[str] = None,
) -> tuple[Paper, bool]:
    """Insert a new paper or update mutable metadata of an existing one.

    Returns:
        (paper, is_new) — is_new=True only when a new row was inserted.

    Update policy for existing papers:
    - Mutable fields (title, abstract, authors, updated_at, raw_data) are refreshed
      so that arXiv revisions are reflected in the DB.
    - filtered_out / filter_reason are NOT updated to preserve manual unfilter decisions.
    """
    paper = session.execute(
        select(Paper).where(Paper.arxiv_id == arxiv_id)
    ).scalar_one_or_none()

    if paper is None:
        paper = Paper(
            arxiv_id=arxiv_id,
            title=title,
            abstract=abstract,
            authors=authors,
            published_at=published_at,
            updated_at=updated_at,
            raw_data=raw_data,
            filtered_out=filtered_out,
            filter_reason=filter_reason,
        )
        session.add(paper)
        session.flush()
        return paper, True

    # Refresh mutable fields for existing papers (arXiv revisions)
    paper.title = title
    paper.abstract = abstract
    paper.authors = authors
    paper.updated_at = updated_at
    paper.raw_data = raw_data
    session.flush()
    return paper, False


def get_unclassified_papers(session: Session, limit: int = 50) -> list[Paper]:
    """Return papers that have no classification record yet, excluding filtered-out papers."""
    stmt = (
        select(Paper)
        .outerjoin(Classification, Paper.id == Classification.paper_id)
        .where(Classification.id.is_(None))
        .where(Paper.filtered_out == False)  # noqa: E712
        .limit(limit)
    )
    return list(session.execute(stmt).scalars())


def get_unsummarized_papers(session: Session, limit: int = 50) -> list[Paper]:
    """Return classified papers that have no summary yet, excluding filtered-out papers."""
    stmt = (
        select(Paper)
        .join(Classification, Paper.id == Classification.paper_id)
        .outerjoin(Summary, Paper.id == Summary.paper_id)
        .where(Summary.id.is_(None))
        .where(Paper.filtered_out == False)  # noqa: E712
        .limit(limit)
    )
    return list(session.execute(stmt).scalars())


# ---------------------------------------------------------------------------
# Classification operations
# ---------------------------------------------------------------------------


def save_classification(
    session: Session,
    paper_id: int,
    primary_category: str,
    sub_category: Optional[str],
    secondary_tags: list[str],
    confidence: float,
    classified_by: str = "model_v1",
) -> Classification:
    """Insert or update the classification for a paper (upsert by paper_id)."""
    threshold = 0.80
    clf = session.execute(
        select(Classification).where(Classification.paper_id == paper_id)
    ).scalar_one_or_none()

    if clf is None:
        clf = Classification(paper_id=paper_id)
        session.add(clf)

    clf.primary_category = primary_category
    clf.sub_category = sub_category
    clf.secondary_tags = secondary_tags
    clf.confidence = confidence
    clf.classified_by = classified_by
    clf.needs_review = confidence < threshold
    clf.classified_at = datetime.utcnow()
    session.flush()
    return clf


# ---------------------------------------------------------------------------
# Summary operations
# ---------------------------------------------------------------------------


def save_summary(
    session: Session,
    paper_id: int,
    overview: str,
    contributions: list[str],
    methodology: str,
    results: str,
    model_used: str,
) -> Summary:
    """Insert or update the summary for a paper (upsert by paper_id)."""
    summary = session.execute(
        select(Summary).where(Summary.paper_id == paper_id)
    ).scalar_one_or_none()

    if summary is None:
        summary = Summary(paper_id=paper_id)
        session.add(summary)

    summary.overview = overview
    summary.contributions = contributions
    summary.methodology = methodology
    summary.results = results
    summary.model_used = model_used
    session.flush()
    return summary


# ---------------------------------------------------------------------------
# Dashboard queries
# ---------------------------------------------------------------------------


def count_papers_by_category(session: Session) -> list[dict]:
    """Return paper counts grouped by primary_category."""
    rows = session.execute(
        select(
            Classification.primary_category,
            func.count(Classification.id).label("count"),
        ).group_by(Classification.primary_category)
    ).all()
    return [{"category": r.primary_category, "count": r.count} for r in rows]


def count_papers_by_month(session: Session) -> list[dict]:
    """Return non-filtered paper counts grouped by year-month of published_at."""
    rows = session.execute(
        select(
            func.to_char(Paper.published_at, "YYYY-MM").label("month"),
            func.count(Paper.id).label("count"),
        )
        .where(Paper.published_at.isnot(None))
        .where(Paper.filtered_out == False)  # noqa: E712
        .group_by("month")
        .order_by("month")
    ).all()
    return [{"month": r.month, "count": r.count} for r in rows]


def count_total_papers(session: Session) -> int:
    """Return the total number of collected papers, excluding filtered-out ones."""
    return session.execute(
        select(func.count(Paper.id)).where(Paper.filtered_out == False)  # noqa: E712
    ).scalar_one()


def count_classified_papers(session: Session) -> int:
    """Return the number of non-filtered papers that have a classification record."""
    return session.execute(
        select(func.count(Classification.id))
        .join(Paper, Paper.id == Classification.paper_id)
        .where(Paper.filtered_out == False)  # noqa: E712
    ).scalar_one()


def count_summarized_papers(session: Session) -> int:
    """Return the number of non-filtered papers that have a summary record."""
    return session.execute(
        select(func.count(Summary.id))
        .join(Paper, Paper.id == Summary.paper_id)
        .where(Paper.filtered_out == False)  # noqa: E712
    ).scalar_one()


# ---------------------------------------------------------------------------
# Pipeline run operations
# ---------------------------------------------------------------------------

# Application-level lock key used with pg_try_advisory_xact_lock to prevent
# concurrent pipeline runs.  Any fixed bigint is fine; this one is arbitrary.
_PIPELINE_ADVISORY_LOCK_ID = 20260412


def create_pipeline_run(session: Session, days_back: int) -> Optional[PipelineRun]:
    """Insert a new pipeline run record with status=running.

    Uses a PostgreSQL transaction-level advisory lock so that two concurrent
    callers (e.g. two browser tabs) cannot both create a running job at the
    same time.

    Returns:
        The new PipelineRun, or None if another run is already in progress.
    """
    # Try to acquire the advisory lock without blocking.  Returns False
    # immediately if another transaction already holds it.
    got_lock: bool = session.execute(
        text("SELECT pg_try_advisory_xact_lock(:lock_id)"),
        {"lock_id": _PIPELINE_ADVISORY_LOCK_ID},
    ).scalar()

    if not got_lock:
        return None

    # Re-check inside the lock: reject if a running job already exists.
    existing = session.execute(
        select(PipelineRun)
        .where(PipelineRun.status == PIPELINE_STATUS_RUNNING)
        .limit(1)
    ).scalar_one_or_none()

    if existing is not None:
        return None

    run = PipelineRun(
        status=PIPELINE_STATUS_RUNNING,
        days_back=days_back,
        started_at=datetime.utcnow(),
    )
    session.add(run)
    session.commit()  # Also releases the xact-level advisory lock.
    return run


def update_pipeline_run(session: Session, run_id: int, **kwargs) -> None:
    """Update fields on an existing pipeline run record."""
    run = session.get(PipelineRun, run_id)
    if run is None:
        return
    for key, value in kwargs.items():
        setattr(run, key, value)
    session.commit()


def get_latest_pipeline_run(session: Session) -> Optional[PipelineRun]:
    """Return the most recently started pipeline run, or None."""
    return session.execute(
        select(PipelineRun).order_by(PipelineRun.started_at.desc()).limit(1)
    ).scalar_one_or_none()


def get_pipeline_runs(session: Session, limit: int = 10) -> list[PipelineRun]:
    """Return the N most recently started pipeline runs."""
    return list(
        session.execute(
            select(PipelineRun).order_by(PipelineRun.started_at.desc()).limit(limit)
        ).scalars()
    )


# ---------------------------------------------------------------------------
# Keyword filter operations
# ---------------------------------------------------------------------------


def get_all_keywords(session: Session) -> list[KeywordFilter]:
    """Return all keyword filter records ordered by keyword."""
    return list(
        session.execute(
            select(KeywordFilter).order_by(KeywordFilter.keyword)
        ).scalars()
    )


def get_active_keywords(session: Session) -> list[str]:
    """Return enabled keyword strings (lowercase) for use in filtering."""
    rows = session.execute(
        select(KeywordFilter.keyword).where(KeywordFilter.enabled == True)  # noqa: E712
    ).scalars()
    return [kw.lower() for kw in rows]


def add_keyword(session: Session, keyword: str) -> Optional[KeywordFilter]:
    """Add a new keyword. Returns None if it already exists."""
    kw = keyword.strip().lower()
    existing = session.execute(
        select(KeywordFilter).where(KeywordFilter.keyword == kw)
    ).scalar_one_or_none()
    if existing:
        return None
    obj = KeywordFilter(keyword=kw)
    session.add(obj)
    session.commit()
    return obj


def remove_keyword(session: Session, keyword_id: int) -> None:
    """Delete a keyword filter record by id."""
    obj = session.get(KeywordFilter, keyword_id)
    if obj:
        session.delete(obj)
        session.commit()


def toggle_keyword(session: Session, keyword_id: int) -> bool:
    """Toggle enabled/disabled. Returns the new enabled state."""
    obj = session.get(KeywordFilter, keyword_id)
    if obj is None:
        return False
    obj.enabled = not obj.enabled
    session.commit()
    return obj.enabled


# ---------------------------------------------------------------------------
# Filtered paper operations
# ---------------------------------------------------------------------------


def get_filtered_papers(
    session: Session,
    limit: int = 200,
    offset: int = 0,
) -> list[Paper]:
    """Return papers that were excluded by the keyword filter."""
    return list(
        session.execute(
            select(Paper)
            .where(Paper.filtered_out == True)  # noqa: E712
            .order_by(Paper.published_at.desc())
            .offset(offset)
            .limit(limit)
        ).scalars()
    )


def count_filtered_papers(session: Session) -> int:
    """Return total count of filtered-out papers."""
    return session.execute(
        select(func.count(Paper.id)).where(Paper.filtered_out == True)  # noqa: E712
    ).scalar_one()


def unfilter_paper(session: Session, paper_id: int) -> None:
    """Clear filtered_out flag so the paper enters the classify/summarize pipeline."""
    paper = session.get(Paper, paper_id)
    if paper:
        paper.filtered_out = False
        paper.filter_reason = None
        session.commit()
