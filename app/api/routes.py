from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import date
from app.db.database import get_db
from app.models.models import Deposit, Loan, Meeting, Repayment, Member, User
from app.schemas.schemas import (DepositCreate, DepositOut, LoanCreate, LoanOut,
                                  PaymentRequest, MeetingCreate, MeetingOut,
                                  RepaymentOut, UserOut)
from app.core.deps import get_current_user, require_leader, require_admin

# ── Deposits ─────────────────────────────────────────────────────────
deposits_router = APIRouter(prefix="/deposits", tags=["deposits"])

@deposits_router.get("", response_model=List[DepositOut])
def get_deposits(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(Deposit).order_by(Deposit.date.desc()).all()

@deposits_router.post("", response_model=DepositOut)
def create_deposit(req: DepositCreate, db: Session = Depends(get_db), user=Depends(require_leader)):
    d = Deposit(**req.dict(), recorded_by=user.id)
    db.add(d)
    # Update member's total savings
    member = db.query(Member).filter(Member.id == req.member_id).first()
    if member:
        member.total_savings = (member.total_savings or 0) + req.amount
    db.commit(); db.refresh(d)
    return d


# ── Loans ─────────────────────────────────────────────────────────────
loans_router = APIRouter(prefix="/loans", tags=["loans"])

@loans_router.get("", response_model=List[LoanOut])
def get_loans(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(Loan).order_by(Loan.created_at.desc()).all()

@loans_router.post("", response_model=LoanOut)
def create_loan(req: LoanCreate, db: Session = Depends(get_db), user=Depends(require_leader)):
    count = db.query(Loan).count()
    loan_id = f"L{str(count+1).zfill(3)}"
    l = Loan(
        loan_id=loan_id, disbursed_date=date.today(),
        amount_paid=0.0, balance=req.amount,
        approved_by=user.id, **req.dict()
    )
    db.add(l)
    # Update member's total_loans
    member = db.query(Member).filter(Member.id == req.member_id).first()
    if member:
        member.total_loans = (member.total_loans or 0) + req.amount
    db.commit(); db.refresh(l)
    return l

@loans_router.patch("/{loan_id}/payment", response_model=LoanOut)
def record_payment(loan_id: int, req: PaymentRequest, db: Session = Depends(get_db), user=Depends(require_leader)):
    l = db.query(Loan).filter(Loan.id == loan_id).first()
    if not l: raise HTTPException(404, "Loan not found")
    l.amount_paid = (l.amount_paid or 0) + req.amount
    l.balance     = (l.amount or 0) - l.amount_paid
    if l.balance <= 0:
        l.balance = 0; l.status = "Closed"
    # Save repayment record
    r = Repayment(
        loan_id=loan_id, member_id=l.member_id,
        installment_amount=req.amount,
        payment_date=date.today(),
        remaining_balance=l.balance,
        recorded_by=user.id
    )
    db.add(r); db.commit(); db.refresh(l)
    return l

@loans_router.patch("/{loan_id}/close", response_model=LoanOut)
def close_loan(loan_id: int, db: Session = Depends(get_db), user=Depends(require_leader)):
    l = db.query(Loan).filter(Loan.id == loan_id).first()
    if not l: raise HTTPException(404, "Loan not found")
    l.status = "Closed"
    db.commit(); db.refresh(l)
    return l


# ── Meetings ──────────────────────────────────────────────────────────
meetings_router = APIRouter(prefix="/meetings", tags=["meetings"])

@meetings_router.get("", response_model=List[MeetingOut])
def get_meetings(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(Meeting).order_by(Meeting.date.desc()).all()

@meetings_router.post("", response_model=MeetingOut)
def create_meeting(req: MeetingCreate, db: Session = Depends(get_db), user=Depends(require_leader)):
    m = Meeting(**req.dict(), scheduled_by=user.id)
    db.add(m); db.commit(); db.refresh(m)
    return m

@meetings_router.delete("/{meeting_id}")
def delete_meeting(meeting_id: int, db: Session = Depends(get_db), user=Depends(require_leader)):
    m = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not m: raise HTTPException(404, "Meeting not found")
    db.delete(m); db.commit()
    return {"message": "Deleted"}


# ── Users (Admin only) ────────────────────────────────────────────────
# ── Users (Admin only) ────────────────────────────────────────────────
users_router = APIRouter(prefix="/users", tags=["users"])

@users_router.get("", response_model=List[UserOut])
def get_users(db: Session = Depends(get_db), user=Depends(require_leader)):  # ← changed
    return db.query(User).all()

@users_router.patch("/{user_id}")
def update_user(user_id: int, data: dict, db: Session = Depends(get_db), user=Depends(get_current_user)):
    u = db.query(User).filter(User.id == user_id).first()
    if not u: raise HTTPException(404, "User not found")
    for k, v in data.items():
        if hasattr(u, k):
            setattr(u, k, v)
    db.commit(); db.refresh(u)
    return u

@users_router.delete("/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), user=Depends(require_admin)):
    u = db.query(User).filter(User.id == user_id).first()
    if not u: raise HTTPException(404, "User not found")
    db.delete(u); db.commit()
    return {"message": "Deleted"}
