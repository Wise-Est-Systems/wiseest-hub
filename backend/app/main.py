"""Wise.Est Hub API. One operator, one board, outcomes only."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import init_db
from app.routers import agents, approvals, growth, home, opportunities, proof_gaps
from app.scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    start_scheduler()
    try:
        yield
    finally:
        stop_scheduler()


app = FastAPI(title="Wise.Est Hub", version="0.1.0", lifespan=lifespan)

origins = os.environ.get("HUB_FRONTEND_ORIGIN", "*")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origins] if origins != "*" else ["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(home.router)
app.include_router(opportunities.router)
app.include_router(approvals.router)
app.include_router(proof_gaps.router)
app.include_router(growth.router)
app.include_router(agents.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "wise.est-hub", "version": "0.1.0"}
