"""Runs all agents in dependency order with a fresh session. Safe to call from
the scheduler or from the manual 'refresh' endpoint."""
from __future__ import annotations

from typing import Any

from app.agents import content, metrics, outreach, proofgap, scout
from app.agents.common import log_activity
from app.db import SessionLocal


def run_all() -> dict[str, Any]:
    """Scout (real network) -> Content -> Outreach -> ProofGap.

    Order matters: content/outreach read opportunities Scout just stored; proofgap
    mines the drafts content just wrote.
    """
    db = SessionLocal()
    result: dict[str, Any] = {}
    try:
        result["scout"] = scout.run_scout(db)
        result["content"] = content.run_content(db)
        result["outreach"] = outreach.run_outreach(db)
        result["proofgap"] = proofgap.run_proofgap(db)
        result["metrics"] = metrics.run_metrics(db)
        log_activity(db, "system", "Agent cycle complete")
        db.commit()
    finally:
        db.close()
    return result
