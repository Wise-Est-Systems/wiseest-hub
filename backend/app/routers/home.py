"""The homepage payload — everything the foreman's board needs in one call."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, serialize, services
from app.db import get_session

router = APIRouter(prefix="/api", tags=["home"])


@router.get("/home")
def get_home(db: Session = Depends(get_session)):
    activity = db.scalars(
        select(models.Activity).order_by(models.Activity.created_at.desc()).limit(20)
    ).all()
    return {
        "today": services.today_counts(db),
        "do_next": services.do_next(db),
        "best_opportunity": services.best_opportunity(db),
        "biggest_proof_gap": services.biggest_proof_gap(db),
        "growth": services.growth_summary(db),
        "activity": [serialize.activity(a) for a in activity],
    }


@router.get("/activity")
def get_activity(limit: int = 20, db: Session = Depends(get_session)):
    limit = max(1, min(limit, 100))
    rows = db.scalars(
        select(models.Activity).order_by(models.Activity.created_at.desc()).limit(limit)
    ).all()
    return [serialize.activity(a) for a in rows]
