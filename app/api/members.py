from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import date
from app.db.database import get_db
from app.models.models import Member, User, Group
from app.schemas.schemas import MemberCreate, MemberUpdate, MemberOut
from app.core.deps import get_current_user, require_leader
from app.core.security import hash_password

router = APIRouter(prefix="/members", tags=["members"])

GROUP_MIN = 10
GROUP_MAX = 15


def generate_aadhar_member_id(aadhar_no: str) -> str:
    """
    FIX: Deterministic, unique member ID from Aadhaar.
    Format: ADHR-{last 6 digits}
    Example: 123456789012 → ADHR-789012
    """
    return f"ADHR-{aadhar_no[-6:]}"


@router.get("", response_model=List[MemberOut])
def get_members(db: Session = Depends(get_db), user=Depends(get_current_user)):
    # Leaders only see their own group's members
    if user.role == "leader":
        return db.query(Member).filter(Member.group_id == user.group_id).all()
    return db.query(Member).all()


@router.get("/{member_id}", response_model=MemberOut)
def get_member(member_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    m = db.query(Member).filter(Member.id == member_id).first()
    if not m:
        raise HTTPException(404, "Member not found")
    return m


@router.post("", response_model=MemberOut)
def create_member(req: MemberCreate, db: Session = Depends(get_db), user=Depends(require_leader)):
    """
    Create a member (called by leader).
    Changes from old code:
    1. Aadhaar is REQUIRED — validates uniqueness.
    2. member_id = ADHR-{last 6 of Aadhaar} — no more sequential counters.
    3. Group limit enforced: max GROUP_MAX (15) members per group.
    """
    # ── 1. Validate Aadhaar ───────────────────────────────────────────
    if not req.aadhar_no:
        raise HTTPException(status_code=400, detail="Aadhaar number is required")

    aadhar = req.aadhar_no.strip()
    if not aadhar.isdigit() or len(aadhar) != 12:
        raise HTTPException(status_code=400, detail="Aadhaar must be exactly 12 digits")

    if db.query(Member).filter(Member.aadhar_no == aadhar).first():
        raise HTTPException(status_code=400, detail="A member with this Aadhaar number is already registered")

    # ── 2. Derive unique member_id ────────────────────────────────────
    member_id = generate_aadhar_member_id(aadhar)
    if db.query(Member).filter(Member.member_id == member_id).first():
        # Rare collision: two Aadhaar numbers share the same last 6 digits
        # Fall back to full last-8 to ensure uniqueness
        member_id = f"ADHR-{aadhar[-8:]}"
        if db.query(Member).filter(Member.member_id == member_id).first():
            raise HTTPException(
                status_code=409,
                detail="Could not generate unique member ID from Aadhaar. Please contact admin."
            )

    # ── 3. Enforce group member limit ─────────────────────────────────
    group_id = req.group_id or user.group_id
    if group_id:
        group = db.query(Group).filter(Group.id == group_id).first()
        if group:
            current_count = db.query(Member).filter(Member.group_id == group_id).count()
            limit = group.max_members or GROUP_MAX
            if current_count >= limit:
                raise HTTPException(
                    status_code=400,
                    detail=f"Group '{group.name}' has reached the maximum limit of {limit} members. "
                           f"Current count: {current_count}."
                )

    # ── 4. Create Member record ───────────────────────────────────────
    m = Member(
        member_id=member_id,
        name=req.name,
        phone=req.phone,
        email=req.email,
        address=req.address,
        aadhar_no=aadhar,
        occupation=req.occupation,
        group_id=group_id,
        join_date=req.join_date or date.today(),
        status=req.status or "Active",
    )
    db.add(m)

    # Update group member count
    if group_id:
        group = db.query(Group).filter(Group.id == group_id).first()
        if group:
            group.member_count = (group.member_count or 0) + 1

    db.commit()
    db.refresh(m)

    # ── 5. Create linked User account for login ───────────────────────
    # Username = member_id (e.g. ADHR-789012), default password = aadhar last 6
    default_password = aadhar[-6:]
    if not db.query(User).filter(User.username == member_id).first():
        u = User(
            name=req.name,
            username=member_id,        # ADHR-XXXXXX
            member_id=member_id,
            role="member",
            group_id=group_id,
            email=req.email,
            phone=req.phone,
            password=hash_password(default_password),
            is_active=True
        )
        db.add(u)
        db.commit()

    return m


@router.put("/{member_id}", response_model=MemberOut)
def update_member(member_id: int, req: MemberUpdate, db: Session = Depends(get_db), user=Depends(require_leader)):
    m = db.query(Member).filter(Member.id == member_id).first()
    if not m:
        raise HTTPException(404, "Member not found")
    for k, v in req.dict(exclude_unset=True, exclude_none=True).items():
        setattr(m, k, v)
    db.commit()
    db.refresh(m)
    return m


@router.delete("/{member_id}")
def delete_member(member_id: int, db: Session = Depends(get_db), user=Depends(require_leader)):
    m = db.query(Member).filter(Member.id == member_id).first()
    if not m:
        raise HTTPException(404, "Member not found")

    # Decrement group member_count
    if m.group_id:
        group = db.query(Group).filter(Group.id == m.group_id).first()
        if group and group.member_count > 0:
            group.member_count -= 1

    db.delete(m)
    db.commit()
    return {"message": "Member deleted successfully"}
