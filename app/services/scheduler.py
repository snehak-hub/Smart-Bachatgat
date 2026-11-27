"""
scheduler.py
============
Automatic daily job that:
  1. Sends deposit REMINDERS (3 days before + 1 day before + on due day)
  2. Sends OVERDUE alerts (1, 3, 7 days after due date if no deposit)
  3. Auto-creates PENALTIES (on the day after due date if no deposit)

Starts automatically when FastAPI starts via lifespan event in main.py.
No cron setup needed — runs inside the Python process.
"""

import logging
from datetime import date, datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.models.models import DepositSchedule, Deposit, Member, Penalty
from app.services.notifications import (
    send_deposit_reminder,
    send_overdue_alert,
    send_penalty_notification,
)

logger = logging.getLogger(__name__)

# Penalty amount (₹) applied automatically after due date
AUTO_PENALTY_AMOUNT = float(50)

# How many days before due_day to send reminders
REMINDER_DAYS_BEFORE = [3, 1, 0]  # 3 days before, 1 day before, on due day


def _get_db() -> Session:
    db = SessionLocal()
    try:
        return db
    except Exception:
        db.close()
        raise


def run_daily_deposit_job():
    """
    Runs every day at 9:00 AM.
    Checks all group deposit schedules and:
      - Sends reminders if due date is approaching
      - Sends overdue alerts if past due date
      - Auto-creates penalties 1 day after due date
    """
    today     = date.today()
    month_str = today.strftime("%Y-%m")
    db        = SessionLocal()

    try:
        schedules = db.query(DepositSchedule).all()
        logger.info(f"[Scheduler] Running deposit job for {today} | {len(schedules)} group(s)")

        for sched in schedules:
            due_day = sched.due_day

            # Build the actual due_date for this month
            # Cap to last day of month (e.g. Feb 28 if due_day=30)
            import calendar
            last_day = calendar.monthrange(today.year, today.month)[1]
            actual_due_day = min(due_day, last_day)
            due_date = date(today.year, today.month, actual_due_day)

            days_until_due = (due_date - today).days  # negative = overdue

            members = db.query(Member).filter(
                Member.group_id == sched.group_id,
                Member.status   == "Active",
            ).all()

            for member in members:
                # Check if deposit already made this month
                has_deposit = db.query(Deposit).filter(
                    Deposit.member_id == member.id,
                    Deposit.date      >= date(today.year, today.month, 1),
                    Deposit.date      <= today,
                ).first()

                if has_deposit:
                    continue  # Already paid — skip

                # ── REMINDER: 3 days before, 1 day before, on due day ──────
                if days_until_due in REMINDER_DAYS_BEFORE:
                    logger.info(
                        f"[Scheduler] Reminder → {member.name} | {days_until_due}d before due"
                    )
                    send_deposit_reminder(
                        member_name=member.name,
                        member_email=member.email,
                        member_phone=member.phone,
                        due_day=actual_due_day,
                        amount=sched.amount,
                        days_left=days_until_due,
                    )

                # ── OVERDUE ALERT: 1, 3, 7 days after due date ─────────────
                days_overdue = -days_until_due  # positive if past due
                if days_overdue in [1, 3, 7]:
                    logger.info(
                        f"[Scheduler] Overdue alert → {member.name} | {days_overdue}d overdue"
                    )
                    send_overdue_alert(
                        member_name=member.name,
                        member_email=member.email,
                        member_phone=member.phone,
                        amount=sched.amount,
                        days_overdue=days_overdue,
                        month=month_str,
                    )

                # ── AUTO PENALTY: 1 day after due date ─────────────────────
                if days_overdue == 1:
                    already = db.query(Penalty).filter(
                        Penalty.member_id == member.id,
                        Penalty.month     == month_str,
                    ).first()
                    if not already:
                        p = Penalty(
                            member_id=member.id,
                            group_id=sched.group_id,
                            month=month_str,
                            reason=f"Late deposit – {today.strftime('%B %Y')}",
                            amount=AUTO_PENALTY_AMOUNT,
                        )
                        db.add(p)
                        db.commit()
                        logger.info(
                            f"[Scheduler] Auto-penalty created for {member.name} | {month_str}"
                        )
                        send_penalty_notification(
                            member_name=member.name,
                            member_email=member.email,
                            member_phone=member.phone,
                            amount=AUTO_PENALTY_AMOUNT,
                            month=month_str,
                            reason=f"Late deposit – {today.strftime('%B %Y')}",
                        )

    except Exception as e:
        logger.error(f"[Scheduler] Job failed: {e}")
    finally:
        db.close()


def create_scheduler() -> AsyncIOScheduler:
    """Create and return the APScheduler instance (not yet started)."""
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        run_daily_deposit_job,
        trigger=CronTrigger(hour=9, minute=0),   # Every day at 9:00 AM
        id="daily_deposit_job",
        replace_existing=True,
        misfire_grace_time=3600,                  # Run even if missed by up to 1 hour
    )
    return scheduler
