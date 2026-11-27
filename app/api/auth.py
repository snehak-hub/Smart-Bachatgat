from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.models import User, Member
from app.schemas.schemas import LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.core.security import verify_password, hash_password, create_access_token
from app.core.deps import get_current_user, require_admin
from datetime import date

router = APIRouter(prefix="/auth", tags=["auth"])


def generate_aadhar_member_id(aadhar_no: str) -> str:
    """
    Derive a deterministic, unique member ID from Aadhaar number.
    Format: ADHR-{last 6 digits of Aadhaar}
    Example: Aadhaar 123456789012  →  ADHR-789012
    """
    return f"ADHR-{aadhar_no[-6:]}"


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == req.username).first()
    if not user or not verify_password(req.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    if user.role != req.role:
        raise HTTPException(status_code=401, detail=f"This account is not a {req.role} account")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Your account has been deactivated")
    token = create_access_token({"sub": user.username, "role": user.role, "id": user.id})
    return {"access_token": token, "token_type": "bearer", "user": user}


@router.post("/register", response_model=UserOut)
def register(req: RegisterRequest, db: Session = Depends(get_db)):

    # ── MEMBER REGISTRATION (was broken — had only `pass`) ──────────────
    if req.role == "member":
        # Aadhaar is mandatory for members
        if not req.aadhar_no:
            raise HTTPException(400, "Aadhaar number is required for member registration")

        aadhar = req.aadhar_no.strip()
        if not aadhar.isdigit() or len(aadhar) != 12:
            raise HTTPException(400, "Aadhaar must be exactly 12 digits")

        member_id = generate_aadhar_member_id(aadhar)

        # Duplicate checks
        if db.query(User).filter(User.member_id == member_id).first():
            raise HTTPException(400, "This Aadhaar is already registered (duplicate member ID)")
        if db.query(Member).filter(Member.aadhar_no == aadhar).first():
            raise HTTPException(400, "This Aadhaar is already registered as a member")

        # For members, username = member_id (ADHR-XXXXXX)
        username = member_id

        # 1. Create User record (for login)
        user = User(
            name=req.name,
            username=username,
            member_id=member_id,
            email=req.email,
            phone=req.phone,
            role="member",
            group_id=req.group_id,
            password=hash_password(req.password),
            is_active=True,
        )
        db.add(user)
        db.flush()  # get user.id without committing

        # 2. Create Member record (for group/loan tracking)
        member = Member(
            member_id=member_id,
            group_id=req.group_id,
            name=req.name,
            phone=req.phone,
            email=req.email,
            aadhar_no=aadhar,
            occupation=getattr(req, "occupation", None),
            join_date=date.today(),
            status="Active",
            total_savings=0.0,
            total_loans=0.0,
            meetings_att=0,
        )
        db.add(member)
        db.commit()
        db.refresh(user)
        return user

    # ── LEADER REGISTRATION ─────────────────────────────────────────────
    elif req.role == "leader":
        if req.aadhar_no:
            aadhar = req.aadhar_no.strip()
            if not aadhar.isdigit() or len(aadhar) != 12:
                raise HTTPException(400, "Aadhaar must be 12 digits")
            leader_id = f"ADHR-{aadhar[-6:]}"
            if db.query(User).filter(User.member_id == leader_id).first():
                raise HTTPException(400, "This Aadhaar is already registered")
            username = leader_id
        else:
            if not req.username:
                raise HTTPException(400, "Username or Aadhaar required")
            if db.query(User).filter(User.username == req.username).first():
                raise HTTPException(400, "Username already taken")
            username = req.username
            leader_id = None

        user = User(
            name=req.name,
            username=username,
            member_id=leader_id,
            email=req.email,
            phone=req.phone,
            role="leader",
            group_id=req.group_id,
            password=hash_password(req.password),
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    # ── ADMIN REGISTRATION ──────────────────────────────────────────────
    else:
        if not req.username:
            raise HTTPException(400, "Username required for admin")
        if db.query(User).filter(User.username == req.username).first():
            raise HTTPException(400, "Username already taken")
        user = User(
            name=req.name,
            username=req.username,
            email=req.email,
            phone=req.phone,
            role=req.role,
            group_id=req.group_id,
            password=hash_password(req.password),
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
