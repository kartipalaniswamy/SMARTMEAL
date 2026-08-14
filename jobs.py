"""
APScheduler background jobs.

Jobs:
- Weekly AI digest: pre-compute AI recommendations for all customers ahead of
  the new week, so the dashboard loads instantly.
- Budget summary refresh: recompute budget summaries periodically (lightweight,
  mostly useful if results are cached in the future).

The scheduler is started/stopped via FastAPI's lifespan in main.py.
"""

import logging
from datetime import date
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from database.connection import SessionLocal
from models.user import User, UserRole
from services.ai_service import generate_ai_recommendations

logger = logging.getLogger("smartmeal.scheduler")

scheduler = AsyncIOScheduler()


def weekly_ai_digest_job():
    """
    Runs once a week (Sunday night) to pre-generate AI recommendations
    for every customer, so they're ready when the new week's dashboard loads.
    """
    db = SessionLocal()
    try:
        customers = db.query(User).filter(User.role == UserRole.customer).all()
        logger.info("Running weekly AI digest for %d customers", len(customers))

        for customer in customers:
            try:
                generate_ai_recommendations(db, customer.id)
                logger.info("Generated AI digest for user %s", customer.id)
            except Exception as exc:
                logger.warning("Failed to generate AI digest for user %s: %s", customer.id, exc)
    finally:
        db.close()


def daily_budget_check_job():
    """
    Runs daily to log a quick summary of projected spending — placeholder for
    future push-notification / email reminder integration.
    """
    db = SessionLocal()
    try:
        from services import budget_service

        customers = db.query(User).filter(User.role == UserRole.customer).all()
        today = date.today()
        week_start = budget_service.get_week_start(today)

        for customer in customers:
            summary = budget_service.get_budget_summary(db, customer.id, week_start)
            logger.info(
                "Budget check — user %s: projected=%s actual=%s",
                customer.id,
                summary["projected_spending_current_week"],
                summary["weekly_spending"],
            )
    finally:
        db.close()


def start_scheduler():
    """Register jobs and start the scheduler. Called from main.py lifespan startup."""
    if not scheduler.running:
        # Every Sunday at 8 PM — prep AI suggestions for the upcoming week
        scheduler.add_job(
            weekly_ai_digest_job,
            trigger=CronTrigger(day_of_week="sun", hour=20, minute=0),
            id="weekly_ai_digest",
            replace_existing=True,
        )

        # Every day at 9 AM — daily budget check
        scheduler.add_job(
            daily_budget_check_job,
            trigger=CronTrigger(hour=9, minute=0),
            id="daily_budget_check",
            replace_existing=True,
        )

        scheduler.start()
        logger.info("APScheduler started with jobs: %s", [job.id for job in scheduler.get_jobs()])


def stop_scheduler():
    """Shut down the scheduler. Called from main.py lifespan shutdown."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("APScheduler stopped")
