"""Background cadence. The operator never sees or configures this."""
from __future__ import annotations

import os

from apscheduler.schedulers.background import BackgroundScheduler

from app.agents.runner import run_all

_scheduler: BackgroundScheduler | None = None


def start_scheduler() -> BackgroundScheduler | None:
    """Run the full agent cycle on an interval. Returns None if disabled."""
    global _scheduler
    if os.environ.get("HUB_ENABLE_SCHEDULER", "1") != "1":
        return None
    if _scheduler is not None:
        return _scheduler

    interval_min = int(os.environ.get("HUB_AGENT_INTERVAL_MIN", "30"))
    sched = BackgroundScheduler(daemon=True)
    # Recurring cycle, plus one immediate run on boot. Both run in scheduler threads,
    # so neither blocks app startup.
    sched.add_job(run_all, "interval", minutes=interval_min, id="agent_cycle", max_instances=1)
    sched.add_job(run_all, id="agent_first", max_instances=1)
    sched.start()
    _scheduler = sched
    return sched


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
