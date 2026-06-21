"""All tables. Schema kept deliberately small (Rule 4: simplicity over power)."""
from __future__ import annotations

from sqlalchemy import DateTime, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, now_utc


class Activity(Base):
    """Newest-first feed of everything that happened."""

    __tablename__ = "activity"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(40))  # scout|build|mention|proofgap|approval|content|outreach|system
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped["DateTime"] = mapped_column(DateTime(timezone=True), default=now_utc)


class Opportunity(Base):
    """A conversation worth engaging, discovered by the Scout agent."""

    __tablename__ = "opportunities"
    __table_args__ = (UniqueConstraint("source", "external_id", name="uq_source_external"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(20))  # X|Reddit|GitHub|HackerNews
    url: Mapped[str] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(Text)
    score: Mapped[int] = mapped_column(Integer, default=0)  # 0-100
    suggested_action: Mapped[str] = mapped_column(String(40), default="Reply")
    status: Mapped[str] = mapped_column(String(20), default="new")  # new|saved|ignored|replied
    external_id: Mapped[str] = mapped_column(String(120), default="")
    created_at: Mapped["DateTime"] = mapped_column(DateTime(timezone=True), default=now_utc)


class ProofGap(Base):
    """A claim tracked against its evidence."""

    __tablename__ = "proof_gaps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    claim: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="UNPROVEN")  # PROVEN|PARTIALLY_PROVEN|UNPROVEN
    evidence: Mapped[str] = mapped_column(Text, default="")
    severity: Mapped[int] = mapped_column(Integer, default=3)  # 1 (low) .. 5 (critical)
    recommended_action: Mapped[str] = mapped_column(Text, default="Validate")
    created_at: Mapped["DateTime"] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped["DateTime"] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)


class DraftPost(Base):
    """Content-agent output. Enters the approval queue; never auto-publishes."""

    __tablename__ = "draft_posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    impact: Mapped[str] = mapped_column(String(10), default="MEDIUM")  # HIGH|MEDIUM|LOW
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending|approved|rejected
    created_at: Mapped["DateTime"] = mapped_column(DateTime(timezone=True), default=now_utc)
    decided_at: Mapped["DateTime"] = mapped_column(DateTime(timezone=True), nullable=True)


class DraftOutreach(Base):
    """Outreach-agent output. Enters the approval queue; never auto-sends."""

    __tablename__ = "draft_outreach"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(Integer, nullable=True)
    recipient: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    impact: Mapped[str] = mapped_column(String(10), default="MEDIUM")
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped["DateTime"] = mapped_column(DateTime(timezone=True), default=now_utc)
    decided_at: Mapped["DateTime"] = mapped_column(DateTime(timezone=True), nullable=True)


class Approval(Base):
    """The 'Tasks' category of the approval queue (manual to-dos to confirm)."""

    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text, default="")
    impact: Mapped[str] = mapped_column(String(10), default="MEDIUM")
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped["DateTime"] = mapped_column(DateTime(timezone=True), default=now_utc)
    decided_at: Mapped["DateTime"] = mapped_column(DateTime(timezone=True), nullable=True)


class GrowthMetric(Base):
    """Timeseries of growth numbers. Latest row per metric = current value."""

    __tablename__ = "growth_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    metric: Mapped[str] = mapped_column(String(40))  # users|followers|downloads|mentions|artifacts
    value: Mapped[int] = mapped_column(Integer, default=0)
    source: Mapped[str] = mapped_column(String(20), default="manual")  # manual|derived
    captured_at: Mapped["DateTime"] = mapped_column(DateTime(timezone=True), default=now_utc)


class Setting(Base):
    """Simple key-value settings (keywords, flags)."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(60), unique=True)
    value: Mapped[str] = mapped_column(Text, default="")
