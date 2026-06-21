"""Proof Gap page — track claims vs evidence. Highest severity first."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, serialize
from app.agents.common import log_activity
from app.db import get_session

router = APIRouter(prefix="/api/proof-gaps", tags=["proof_gaps"])

_VALID_STATUS = {"PROVEN", "PARTIALLY_PROVEN", "UNPROVEN"}


@router.get("")
def list_proof_gaps(db: Session = Depends(get_session)):
    rows = db.scalars(
        select(models.ProofGap).order_by(
            models.ProofGap.severity.desc(), models.ProofGap.created_at.asc()
        )
    ).all()
    return [serialize.proof_gap(p) for p in rows]


@router.patch("/{gap_id}")
def update_proof_gap(gap_id: int, payload: dict[str, Any] = Body(...), db: Session = Depends(get_session)):
    gap = db.get(models.ProofGap, gap_id)
    if not gap:
        raise HTTPException(404, "proof gap not found")
    if "status" in payload and payload["status"]:
        status = str(payload["status"]).upper()
        if status not in _VALID_STATUS:
            raise HTTPException(400, f"status must be one of {sorted(_VALID_STATUS)}")
        gap.status = status
    if "evidence" in payload and payload["evidence"] is not None:
        gap.evidence = str(payload["evidence"]).strip()
    if "severity" in payload and payload["severity"] is not None:
        gap.severity = max(1, min(5, int(payload["severity"])))
    if "recommended_action" in payload and payload["recommended_action"]:
        gap.recommended_action = str(payload["recommended_action"]).strip()
    log_activity(db, "proofgap", f"Proof gap updated to {gap.status}: {gap.claim[:80]}")
    db.commit()
    return serialize.proof_gap(gap)
