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
    create_engine,
    func,
    select,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Session, relationship, sessionmaker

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

    classification = relationship(
        "Classification", back_populates="paper", uselist=False
    )
    summary = relationship("Summary", back_populates="paper", uselist=False)


class Classification(Base):
    __tablename__ = "classifications"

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

    id = Column(Integer, primary_key=True)
    paper_id = Column(Integer, ForeignKey("papers.id"), nullable=False)
    overview = Column(Text)
    contributions = Column(JSONB)
    methodology = Column(Text)
    results = Column(Text)
    model_used = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    paper = relationship("Paper", back_populates="summary")


# ---------------------------------------------------------------------------
# Schema management
# ---------------------------------------------------------------------------


def create_tables() -> None:
    """Create all tables if they do not exist."""
    Base.metadata.create_all(get_engine())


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
) -> Paper:
    """Insert a new paper or return the existing one (deduplicated by arxiv_id)."""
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
        )
        session.add(paper)
        session.flush()

    return paper


def get_unclassified_papers(session: Session, limit: int = 50) -> list[Paper]:
    """Return papers that have no classification record yet."""
    stmt = (
        select(Paper)
        .outerjoin(Classification, Paper.id == Classification.paper_id)
        .where(Classification.id.is_(None))
        .limit(limit)
    )
    return list(session.execute(stmt).scalars())


def get_unsummarized_papers(session: Session, limit: int = 50) -> list[Paper]:
    """Return classified papers that have no summary yet."""
    stmt = (
        select(Paper)
        .join(Classification, Paper.id == Classification.paper_id)
        .outerjoin(Summary, Paper.id == Summary.paper_id)
        .where(Summary.id.is_(None))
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
    threshold = 0.80
    clf = Classification(
        paper_id=paper_id,
        primary_category=primary_category,
        sub_category=sub_category,
        secondary_tags=secondary_tags,
        confidence=confidence,
        classified_by=classified_by,
        needs_review=confidence < threshold,
    )
    session.add(clf)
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
    summary = Summary(
        paper_id=paper_id,
        overview=overview,
        contributions=contributions,
        methodology=methodology,
        results=results,
        model_used=model_used,
    )
    session.add(summary)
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
    """Return paper counts grouped by year-month of published_at."""
    rows = session.execute(
        select(
            func.to_char(Paper.published_at, "YYYY-MM").label("month"),
            func.count(Paper.id).label("count"),
        )
        .where(Paper.published_at.isnot(None))
        .group_by("month")
        .order_by("month")
    ).all()
    return [{"month": r.month, "count": r.count} for r in rows]
