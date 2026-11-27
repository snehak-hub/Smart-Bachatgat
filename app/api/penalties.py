from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date
import calendar


from app.db.database import get_db
from app.models.models import Penalty, DepositSchedule, Deposit, Member
from app.schemas.schemas import (
    PenaltyOut, PenaltyCreate, PenaltyPay,
    DepositScheduleCreate, DepositScheduleOut,
)
from app.core.deps import get_current_user, require_leader, require_admin
from app.services.notifications import (
    send_deposit_reminder,
    send_penalty_notification,
    send_overdue_alert,
)

# ── Deposit Schedule ──────────────────────────────────────────────────
schedule_router = APIRouter(prefix="/deposit-schedules", tags=["deposit-schedule"])

@schedule_router.get("", response_model=List[DepositScheduleOut])
def list_schedules(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(DepositSchedule).all()

@schedule_router.post("", response_model=DepositScheduleOut)
def create_or_update_schedule(
    req: DepositScheduleCreate,
    db: Session = Depends(get_db),
    user=Depends(require_leader),
):
    if not (1 <= req.due_day <= 28):
        raise HTTPException(400, "due_day must be between 1 and 28")
    existing = db.query(DepositSchedule).filter(
        DepositSchedule.group_id == req.group_id
    ).first()
    if existing:
        existing.due_day = req.due_day
        existing.amount  = req.amount
        db.commit(); db.refresh(existing)
        return existing
    sched = DepositSchedule(**req.dict(), created_by=user.id)
    db.add(sched); db.commit(); db.refresh(sched)
    return sched


# ── Penalties ─────────────────────────────────────────────────────────
penalties_router = APIRouter(prefix="/penalties", tags=["penalties"])


@penalties_router.get("/my", response_model=List[PenaltyOut])
def get_my_penalties(
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """
    Returns ONLY the penalties for the currently logged-in member.
    Uses the JWT token to identify the member — no filtering needed on frontend.
    """
    member_row = db.query(Member).filter(
        Member.member_id == user.member_id
    ).first()

    if not member_row:
        return []

    return (
        db.query(Penalty)
        .filter(Penalty.member_id == member_row.id)
        .order_by(Penalty.created_at.desc())
        .all()
    )

@penalties_router.get("", response_model=List[PenaltyOut])
def list_penalties(
    group_id:  Optional[int] = None,
    member_id: Optional[int] = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    q = db.query(Penalty)
    if group_id:  q = q.filter(Penalty.group_id  == group_id)
    if member_id: q = q.filter(Penalty.member_id == member_id)
    return q.order_by(Penalty.created_at.desc()).all()

@penalties_router.post("", response_model=PenaltyOut)
def create_penalty(
    req: PenaltyCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user=Depends(require_leader),
):
    exists = db.query(Penalty).filter(
        Penalty.member_id == req.member_id,
        Penalty.month     == req.month,
    ).first()
    if exists:
        raise HTTPException(400, f"Penalty for {req.month} already exists for this member")
    p = Penalty(**req.dict())
    db.add(p); db.commit(); db.refresh(p)
    member = db.query(Member).filter(Member.id == req.member_id).first()
    if member:
        background_tasks.add_task(
            send_penalty_notification,
            member_name=member.name,
            member_email=member.email,
            member_phone=member.phone,
            amount=req.amount,
            month=req.month,
            reason=req.reason or "Late deposit",
        )
    return p

@penalties_router.patch("/{penalty_id}/pay", response_model=PenaltyOut)
def mark_penalty_paid(
    penalty_id: int,
    req: PenaltyPay,
    db: Session = Depends(get_db),
    user=Depends(require_leader),
):
    p = db.query(Penalty).filter(Penalty.id == penalty_id).first()
    if not p:
        raise HTTPException(404, "Penalty not found")
    p.is_paid   = True
    p.paid_date = req.paid_date or date.today()
    db.commit(); db.refresh(p)
    return p

@penalties_router.patch("/{penalty_id}/waive", response_model=PenaltyOut)
def waive_penalty(
    penalty_id: int,
    db: Session = Depends(get_db),
    user=Depends(require_admin),
):
    p = db.query(Penalty).filter(Penalty.id == penalty_id).first()
    if not p:
        raise HTTPException(404, "Penalty not found")
    p.waived    = True
    p.waived_by = user.id
    db.commit(); db.refresh(p)
    return p

@penalties_router.post("/run-monthly-check")
def run_monthly_penalty_check(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user=Depends(require_admin),
):
    """Admin triggers manually at month-end to create penalties for all missing deposits."""
    today     = date.today()
    month_str = today.strftime("%Y-%m")
    created   = []
    PENALTY_AMOUNT = 50.0

    schedules = db.query(DepositSchedule).all()
    for sched in schedules:
        members = db.query(Member).filter(
            Member.group_id == sched.group_id,
            Member.status   == "Active",
        ).all()
        for member in members:
            has_deposit = db.query(Deposit).filter(
                Deposit.member_id == member.id,
                Deposit.date      >= date(today.year, today.month, 1),
                Deposit.date      <= today,
            ).first()
            if not has_deposit:
                already = db.query(Penalty).filter(
                    Penalty.member_id == member.id,
                    Penalty.month     == month_str,
                ).first()
                if not already:
                    p = Penalty(
                        member_id=member.id,
                        group_id=sched.group_id,
                        month=month_str,
                        reason=f"Late/missing deposit – {today.strftime('%B %Y')}",
                        amount=PENALTY_AMOUNT,
                    )
                    db.add(p)
                    created.append(member.name)
                    background_tasks.add_task(
                        send_penalty_notification,
                        member_name=member.name,
                        member_email=member.email,
                        member_phone=member.phone,
                        amount=PENALTY_AMOUNT,
                        month=month_str,
                        reason=f"Late/missing deposit – {today.strftime('%B %Y')}",
                    )
    db.commit()
    return {"message": "Penalty check complete", "penalties_created_for": created}


@penalties_router.post("/send-reminders")
def send_reminders_manual(
    group_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user=Depends(require_leader),
):
    """
    Leader manually triggers reminders for members who haven't deposited yet.
    Calculates actual days_left from today vs due_day and sends correct message.
    """
    today = date.today()
    sched = db.query(DepositSchedule).filter(
        DepositSchedule.group_id == group_id
    ).first()
    if not sched:
        raise HTTPException(404, "No deposit schedule set for this group. Please set it first.")

    last_day = calendar.monthrange(today.year, today.month)[1]
    actual_due_day = min(sched.due_day, last_day)
    due_date  = date(today.year, today.month, actual_due_day)
    days_left = (due_date - today).days

    members  = db.query(Member).filter(
        Member.group_id == group_id,
        Member.status   == "Active",
    ).all()

    reminded = []
    overdue  = []

    for member in members:
        has_deposit = db.query(Deposit).filter(
            Deposit.member_id == member.id,
            Deposit.date      >= date(today.year, today.month, 1),
            Deposit.date      <= today,
        ).first()
        if has_deposit:
            continue

        if days_left >= 0:
            # Not yet due — send reminder
            background_tasks.add_task(
                send_deposit_reminder,
                member_name=member.name,
                member_email=member.email,
                member_phone=member.phone,
                due_day=actual_due_day,
                amount=sched.amount,
                days_left=days_left,
            )
            reminded.append(member.name)
        else:
            # Already past due — send overdue alert
            days_overdue = abs(days_left)
            background_tasks.add_task(
                send_overdue_alert,
                member_name=member.name,
                member_email=member.email,
                member_phone=member.phone,
                amount=sched.amount,
                days_overdue=days_overdue,
                month=today.strftime("%Y-%m"),
            )
            overdue.append(member.name)

    return {
        "due_date": str(due_date),
        "days_left": days_left,
        "reminders_sent": reminded,
        "overdue_alerts_sent": overdue,
    }


