"""PROOF GAP — finds claims that lack evidence.

Two real sources of claims:
  1. A base set of the build's load-bearing claims (seeded once).
  2. Claim-shaped sentences mined from the content drafts you generate, so a draft
     that asserts something becomes a tracked claim until you back it with evidence.
"""
from __future__ import annotations

import re
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models
from app.agents.common import log_activity

# Words that turn a sentence into an evidence-bearing claim.
CLAIM_MARKERS = {
    "proven": 5,
    "verified": 5,
    "guarantees": 5,
    "secure": 4,
    "tamper-proof": 5,
    "production": 4,
    "first": 3,
    "works": 3,
    "validated": 4,
    "deterministic": 3,
    "reproducible": 3,
}

# Load-bearing claims of the build that must each be backed by real evidence.
BASE_CLAIMS = [
    ("Desktop verification works end-to-end", 5),
    ("Frozen v0.1.0 fingerprints are reproducible", 4),
    ("Canonicalization is deterministic across systems", 4),
    ("Refusal sealing produces a checkable artifact", 3),
]

_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")


def _existing_claims(db: Session) -> set[str]:
    rows = db.scalars(select(models.ProofGap.claim)).all()
    return {c.strip().lower() for c in rows}


def mine_claims(text: str) -> list[tuple[str, int]]:
    """Return (claim_sentence, severity) for sentences that assert something."""
    found: list[tuple[str, int]] = []
    for sentence in _SENT_SPLIT.split(text or ""):
        s = sentence.strip()
        if len(s) < 12:
            continue
        low = s.lower()
        severities = [sev for marker, sev in CLAIM_MARKERS.items() if marker in low]
        if severities:
            found.append((s[:300], max(severities)))
    return found


def run_proofgap(db: Session) -> dict[str, Any]:
    existing = _existing_claims(db)
    created = 0

    # 1) Seed base claims once.
    for claim, severity in BASE_CLAIMS:
        if claim.strip().lower() in existing:
            continue
        existing.add(claim.strip().lower())
        db.add(
            models.ProofGap(
                claim=claim,
                status="UNPROVEN",
                severity=severity,
                recommended_action="Validate and attach evidence",
            )
        )
        created += 1

    # 2) Mine claims out of the content drafts.
    bodies = db.scalars(select(models.DraftPost.body)).all()
    for body in bodies:
        for claim, severity in mine_claims(body):
            key = claim.strip().lower()
            if key in existing:
                continue
            existing.add(key)
            db.add(
                models.ProofGap(
                    claim=claim,
                    status="UNPROVEN",
                    severity=severity,
                    recommended_action="Attach evidence or soften the claim",
                )
            )
            created += 1

    if created:
        log_activity(db, "proofgap", f"Proof Gap detected {created} unsupported claim(s)")
    db.commit()
    return {"created": created}


def open_gap_counts(db: Session) -> dict[str, int]:
    """Helper for the homepage: how many gaps are open and how many are critical."""
    open_total = db.scalar(
        select(func.count())
        .select_from(models.ProofGap)
        .where(models.ProofGap.status != "PROVEN")
    )
    critical = db.scalar(
        select(func.count())
        .select_from(models.ProofGap)
        .where(models.ProofGap.status == "UNPROVEN", models.ProofGap.severity >= 4)
    )
    return {"open": int(open_total or 0), "critical": int(critical or 0)}
