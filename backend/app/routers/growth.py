"""Growth page — simple cards. Manual metrics are operator-entered (real numbers
from your real dashboards); derived metrics are real internal counts."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, services
from app.agents.common import log_activity
from app.db import get_session

router = APIRouter(prefix="/api/growth", tags=["growth"])

MANUAL_METRICS = {"users", "followers", "downloads", "mentions"}
WEEK_SECONDS = 7 * 24 * 3600


def _weekly_growth(db: Session, metric: str, current: int) -> int:
    """current minus the most recent snapshot at least 7 days old (0 if no history)."""
    rows = db.scalars(
        select(models.GrowthMetric)
        .where(models.GrowthMetric.metric == metric)
        .order_by(models.GrowthMetric.captured_at.desc())
    ).all()
    if not rows:
        return 0
    newest = rows[0].captured_at
    for r in rows:
        if (newest - r.captured_at).total_seconds() >= WEEK_SECONDS:
            return current - int(r.value)
    # No snapshot a week old yet: growth measured from the oldest we have.
    return current - int(rows[-1].value)


@router.get("")
def get_growth(db: Session = Depends(get_session)):
    summary = services.growth_summary(db)
    cards = []
    for metric, value in summary.items():
        cards.append(
            {
                "metric": metric,
                "value": value,
                "weekly_growth": _weekly_growth(db, metric, value),
                "source": "derived" if metric in services.DERIVED_METRICS else "manual",
            }
        )
    return {"cards": cards}


@router.put("/{metric}")
def set_metric(metric: str, payload: dict[str, Any] = Body(...), db: Session = Depends(get_session)):
    """Operator records a real number from a real dashboard (followers, downloads...)."""
    if metric not in MANUAL_METRICS:
        raise HTTPException(400, f"metric must be one of {sorted(MANUAL_METRICS)}")
    if "value" not in payload:
        raise HTTPException(400, "value is required")
    value = int(payload["value"])
    db.add(models.GrowthMetric(metric=metric, value=value, source="manual"))
    log_activity(db, "system", f"Growth metric updated: {metric} = {value}")
    db.commit()
    return {"metric": metric, "value": value}
