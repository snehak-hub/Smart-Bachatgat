"""
loan_schemes.py
---------------
Two routers:
  1. /loan-schemes   — Admin CRUD for loan scheme definitions
  2. /loan-applications — Members apply; Admin reviews (approve / reject)

Flow:
  Member → POST /loan-applications  (status=Pending)
  Admin  → PATCH /loan-applications/{id}/review  (Approved → Loan created, Rejected → closed)
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import date, datetime, timedelta
from app.db.database import get_db
from app.models.models import LoanScheme, LoanApplication, Loan, Member, Group
from app.schemas.schemas import (
    LoanSchemeCreate, LoanSchemeUpdate, LoanSchemeOut,
    LoanApplicationCreate, LoanApplicationReview, LoanApplicationOut,
    LoanOut
)
from app.core.deps import get_current_user, require_admin

# ── Loan Schemes Router ────────────────────────────────────────────────
schemes_router = APIRouter(prefix="/loan-schemes", tags=["loan-schemes"])


@schemes_router.get("", response_model=List[LoanSchemeOut])
def list_schemes(db: Session = Depends(get_db), user=Depends(get_current_user)):
    """All users can view available loan schemes."""
    return db.query(LoanScheme).filter(LoanScheme.is_active == True).all()


@schemes_router.get("/all", response_model=List[LoanSchemeOut])
def list_all_schemes(db: Session = Depends(get_db), user=Depends(require_admin)):
    """Admin: view all schemes including inactive."""
    return db.query(LoanScheme).all()


@schemes_router.post("", response_model=LoanSchemeOut)
def create_scheme(req: LoanSchemeCreate, db: Session = Depends(get_db), user=Depends(require_admin)):
    """Admin creates a new loan scheme."""
    count = db.query(LoanScheme).count()
    scheme_code = f"SCH{str(count + 1).zfill(3)}"

    # Prevent duplicate scheme name
    if db.query(LoanScheme).filter(LoanScheme.name == req.name).first():
        raise HTTPException(status_code=400, detail=f"A scheme named '{req.name}' already exists")

    scheme = LoanScheme(
        scheme_code=scheme_code,
        name=req.name,
        description=req.description,
        min_amount=req.min_amount,
        max_amount=req.max_amount,
        interest_rate=req.interest_rate,
        max_tenure_months=req.max_tenure_months,
        eligibility_note=req.eligibility_note,
        is_active=req.is_active if req.is_active is not None else True,
        created_by=user.id
    )
    db.add(scheme)
    db.commit()
    db.refresh(scheme)
    return scheme


@schemes_router.put("/{scheme_id}", response_model=LoanSchemeOut)
def update_scheme(scheme_id: int, req: LoanSchemeUpdate, db: Session = Depends(get_db), user=Depends(require_admin)):
    """Admin updates a loan scheme."""
    scheme = db.query(LoanScheme).filter(LoanScheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(404, "Loan scheme not found")
    for k, v in req.dict(exclude_unset=True, exclude_none=True).items():
        setattr(scheme, k, v)
    db.commit()
    db.refresh(scheme)
    return scheme


@schemes_router.delete("/{scheme_id}")
def delete_scheme(scheme_id: int, db: Session = Depends(get_db), user=Depends(require_admin)):
    """Admin deactivates a scheme (soft delete — keeps history intact)."""
    scheme = db.query(LoanScheme).filter(LoanScheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(404, "Loan scheme not found")
    # Soft delete — don't hard delete since applications may reference it
    scheme.is_active = False
    db.commit()
    return {"message": f"Scheme '{scheme.name}' deactivated successfully"}


# ── Loan Applications Router ───────────────────────────────────────────
applications_router = APIRouter(prefix="/loan-applications", tags=["loan-applications"])


@applications_router.get("", response_model=List[LoanApplicationOut])
def list_applications(
    status: str = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    """
    Admin: sees all applications (optionally filtered by status).
    Leader: sees applications from their group.
    Member: sees only their own applications.
    """
    q = db.query(LoanApplication)

    if user.role == "member":
        # Find member record linked to this user
        member = db.query(Member).filter(Member.aadhar_no != None).filter(
            Member.member_id == user.member_id
        ).first()
        if member:
            q = q.filter(LoanApplication.member_id == member.id)
        else:
            return []

    elif user.role == "leader":
        q = q.filter(LoanApplication.group_id == user.group_id)

    # Admin sees all
    if status:
        q = q.filter(LoanApplication.status == status)

    return q.order_by(LoanApplication.created_at.desc()).all()


@applications_router.get("/pending", response_model=List[LoanApplicationOut])
def pending_applications(db: Session = Depends(get_db), user=Depends(require_admin)):
    """Admin: quick view of all pending applications awaiting review."""
    return (
        db.query(LoanApplication)
        .filter(LoanApplication.status == "Pending")
        .order_by(LoanApplication.created_at.asc())
        .all()
    )


@applications_router.post("", response_model=LoanApplicationOut)
def apply_for_loan(
    req: LoanApplicationCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    """
    Member (or leader on behalf of member) submits a loan application.
    Status starts as 'Pending' — admin must approve.
    """
    # Validate member exists
    member = db.query(Member).filter(Member.id == req.member_id).first()
    if not member:
        raise HTTPException(404, "Member not found")

    # Validate scheme exists and is active
    scheme = db.query(LoanScheme).filter(LoanScheme.id == req.scheme_id).first()
    if not scheme:
        raise HTTPException(404, "Loan scheme not found")
    if not scheme.is_active:
        raise HTTPException(400, f"Scheme '{scheme.name}' is currently inactive")

    # Validate amount within scheme limits
    if req.amount_requested < scheme.min_amount:
        raise HTTPException(
            400,
            f"Minimum loan amount for '{scheme.name}' is ₹{scheme.min_amount:,.0f}"
        )
    if req.amount_requested > scheme.max_amount:
        raise HTTPException(
            400,
            f"Maximum loan amount for '{scheme.name}' is ₹{scheme.max_amount:,.0f}"
        )

    # Validate tenure
    if req.tenure_months < 1 or req.tenure_months > scheme.max_tenure_months:
        raise HTTPException(
            400,
            f"Tenure must be between 1 and {scheme.max_tenure_months} months for this scheme"
        )

    # Check if member already has a pending application
    existing = db.query(LoanApplication).filter(
        LoanApplication.member_id == req.member_id,
        LoanApplication.status == "Pending"
    ).first()
    if existing:
        raise HTTPException(
            400,
            f"Member already has a pending loan application ({existing.app_id}). "
            f"Wait for it to be reviewed before applying again."
        )

    # Check if member has an active loan
    active_loan = db.query(Loan).filter(
        Loan.member_id == req.member_id,
        Loan.status == "Active"
    ).first()
    if active_loan:
        raise HTTPException(
            400,
            f"Member already has an active loan ({active_loan.loan_id}). "
            f"Please repay existing loan before applying for a new one."
        )

    count = db.query(LoanApplication).count()
    app_id = f"APP{str(count + 1).zfill(3)}"

    app = LoanApplication(
        app_id=app_id,
        member_id=req.member_id,
        group_id=req.group_id or member.group_id,
        scheme_id=req.scheme_id,
        amount_requested=req.amount_requested,
        tenure_months=req.tenure_months,
        purpose=req.purpose,
        status="Pending",
        applied_date=date.today(),
    )
    db.add(app)
    db.commit()
    db.refresh(app)
    return app


@applications_router.patch("/{app_id}/review", response_model=LoanApplicationOut)
def review_application(
    app_id: int,
    req: LoanApplicationReview,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    """
    Admin approves or rejects a loan application.
    - Approved: a Loan record is automatically created and linked.
    - Rejected: application is closed with admin remarks.
    """
    app = db.query(LoanApplication).filter(LoanApplication.id == app_id).first()
    if not app:
        raise HTTPException(404, "Loan application not found")

    if app.status != "Pending":
        raise HTTPException(400, f"Application is already '{app.status}' — cannot be reviewed again")

    if req.status not in ("Approved", "Rejected"):
        raise HTTPException(400, "Status must be 'Approved' or 'Rejected'")

    app.status        = req.status
    app.reviewed_by   = user.id
    app.review_date   = datetime.now()
    app.admin_remarks = req.admin_remarks

    if req.status == "Approved":
        # Auto-create the Loan record from this application
        scheme = db.query(LoanScheme).filter(LoanScheme.id == app.scheme_id).first()
        loan_count = db.query(Loan).count()
        loan_id_str = f"L{str(loan_count + 1).zfill(3)}"

        due_date = date.today() + timedelta(days=30 * app.tenure_months)

        loan = Loan(
            loan_id=loan_id_str,
            member_id=app.member_id,
            group_id=app.group_id,
            scheme_id=app.scheme_id,
            amount=app.amount_requested,
            interest_rate=scheme.interest_rate if scheme else 2.0,
            disbursed_date=date.today(),
            due_date=due_date,
            amount_paid=0.0,
            balance=app.amount_requested,
            status="Active",
            approved_by=user.id,
        )
        db.add(loan)
        db.flush()  # get loan.id

        app.loan_id = loan.id

        # Update member total_loans
        member = db.query(Member).filter(Member.id == app.member_id).first()
        if member:
            member.total_loans = (member.total_loans or 0) + app.amount_requested

    db.commit()
    db.refresh(app)
    return app


@applications_router.get("/{app_id}", response_model=LoanApplicationOut)
def get_application(app_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    app = db.query(LoanApplication).filter(LoanApplication.id == app_id).first()
    if not app:
        raise HTTPException(404, "Loan application not found")
    return app
