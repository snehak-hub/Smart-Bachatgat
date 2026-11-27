from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List
from datetime import date, datetime


# ── Auth ──────────────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    username: str
    password: str
    role:     str

class RegisterRequest(BaseModel):
    name:       str
    username:   Optional[str] = None   # For leaders/admins; members use ADHR-XXXXXX
    password:   str
    role:       str
    email:      Optional[str] = None
    phone:      Optional[str] = None
    group_id:   Optional[int] = None
    aadhar_no:  Optional[str] = None   # Required for members; derives member_id
    occupation: Optional[str] = None   # Required for members

class UserOut(BaseModel):
    id:        int
    name:      str
    username:  str
    email:     Optional[str]
    role:      str
    phone:     Optional[str]
    group_id:  Optional[int]
    member_id: Optional[str]
    is_active: bool
    class Config: from_attributes = True

class TokenResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    user:         UserOut


# ── Group ─────────────────────────────────────────────────────────────
class GroupCreate(BaseModel):
    name:          str
    leader:        Optional[str]   = None
    leader_id:     Optional[int]   = None
    location:      Optional[str]   = None
    meeting_day:   Optional[str]   = None
    opening_date:  Optional[date]  = None
    status:        Optional[str]   = "Active"
    total_savings: Optional[float] = 0.0
    min_members:   Optional[int]   = 10
    max_members:   Optional[int]   = 15

    @validator("max_members")
    def validate_max(cls, v, values):
        if v is not None and v > 15:
            raise ValueError("Group cannot have more than 15 members")
        if "min_members" in values and values["min_members"] is not None and v < values["min_members"]:
            raise ValueError("max_members must be >= min_members")
        return v

class GroupOut(BaseModel):
    id:            int
    group_id:      str
    name:          str
    leader:        Optional[str]
    leader_id:     Optional[int]
    location:      Optional[str]
    meeting_day:   Optional[str]
    opening_date:  Optional[date]
    total_savings: float
    member_count:  int
    min_members:   int
    max_members:   int
    status:        str
    class Config: from_attributes = True


# ── Member ────────────────────────────────────────────────────────────
class MemberCreate(BaseModel):
    name:       str
    phone:      str
    aadhar_no:  str
    group_id:   Optional[int]  = None
    email:      Optional[str]  = None
    address:    Optional[str]  = None
    occupation: Optional[str]  = None
    join_date:  Optional[date] = None
    status:     Optional[str]  = "Active"

    @validator("aadhar_no")
    def validate_aadhar(cls, v):
        v = v.strip()
        if not v.isdigit() or len(v) != 12:
            raise ValueError("Aadhaar number must be exactly 12 digits")
        return v

class MemberUpdate(BaseModel):
    name:       Optional[str] = None
    phone:      Optional[str] = None
    email:      Optional[str] = None
    address:    Optional[str] = None
    occupation: Optional[str] = None
    status:     Optional[str] = None

class MemberOut(BaseModel):
    id:            int
    member_id:     str
    group_id:      Optional[int]
    name:          str
    phone:         str
    email:         Optional[str]
    address:       Optional[str]
    aadhar_no:     str
    occupation:    Optional[str]
    total_savings: float
    total_loans:   float
    meetings_att:  int
    join_date:     Optional[date]
    status:        str
    class Config: from_attributes = True


# ── Deposit ───────────────────────────────────────────────────────────
class DepositCreate(BaseModel):
    member_id:   int
    amount:      float
    date:        date
    description: Optional[str] = None
    group_id:    Optional[int] = None

class DepositOut(BaseModel):
    id:          int
    member_id:   int
    group_id:    Optional[int]
    amount:      float
    date:        date
    description: Optional[str]
    class Config: from_attributes = True


# ── Loan Scheme ────────────────────────────────────────────────────────
class LoanSchemeCreate(BaseModel):
    name:              str
    description:       Optional[str]  = None
    min_amount:        float          = 1000.0
    max_amount:        float          = 50000.0
    interest_rate:     float          = 2.0
    max_tenure_months: int            = 12
    eligibility_note:  Optional[str]  = None
    is_active:         Optional[bool] = True

class LoanSchemeUpdate(BaseModel):
    name:              Optional[str]   = None
    description:       Optional[str]   = None
    min_amount:        Optional[float] = None
    max_amount:        Optional[float] = None
    interest_rate:     Optional[float] = None
    max_tenure_months: Optional[int]   = None
    eligibility_note:  Optional[str]   = None
    is_active:         Optional[bool]  = None

class LoanSchemeOut(BaseModel):
    id:                int
    scheme_code:       str
    name:              str
    description:       Optional[str]
    min_amount:        float
    max_amount:        float
    interest_rate:     float
    max_tenure_months: int
    eligibility_note:  Optional[str]
    is_active:         bool
    class Config: from_attributes = True


# ── Loan Application ───────────────────────────────────────────────────
class LoanApplicationCreate(BaseModel):
    member_id:        int
    group_id:         Optional[int]  = None
    scheme_id:        int
    amount_requested: float
    tenure_months:    int
    purpose:          Optional[str]  = None

class LoanApplicationReview(BaseModel):
    status:        str            # "Approved" or "Rejected"
    admin_remarks: Optional[str] = None

class LoanApplicationOut(BaseModel):
    id:               int
    app_id:           str
    member_id:        int
    group_id:         Optional[int]
    scheme_id:        int
    amount_requested: float
    tenure_months:    int
    purpose:          Optional[str]
    status:           str
    applied_date:     Optional[date]
    reviewed_by:      Optional[int]
    review_date:      Optional[datetime]
    admin_remarks:    Optional[str]
    loan_id:          Optional[int]
    class Config: from_attributes = True


# ── Loan ──────────────────────────────────────────────────────────────
class LoanCreate(BaseModel):
    member_id:     int
    amount:        float
    interest_rate: Optional[float] = 2.0
    due_date:      Optional[date]  = None
    group_id:      Optional[int]   = None
    scheme_id:     Optional[int]   = None

class PaymentRequest(BaseModel):
    amount: float

class LoanOut(BaseModel):
    id:             int
    loan_id:        Optional[str]
    member_id:      int
    group_id:       Optional[int]
    scheme_id:      Optional[int]
    amount:         float
    interest_rate:  float
    disbursed_date: Optional[date]
    due_date:       Optional[date]
    amount_paid:    float
    balance:        Optional[float]
    status:         str
    class Config: from_attributes = True


# ── Meeting ───────────────────────────────────────────────────────────
class MeetingCreate(BaseModel):
    title:    str
    date:     date
    group_id: Optional[int]   = None
    time:     Optional[str]   = None
    venue:    Optional[str]   = None
    agenda:   Optional[str]   = None

class MeetingOut(BaseModel):
    id:         int
    group_id:   Optional[int]
    title:      str
    agenda:     Optional[str]
    date:       date
    time:       Optional[str]
    venue:      Optional[str]
    attendance: Optional[int]
    notes:      Optional[str]
    class Config: from_attributes = True


# ── Repayment ─────────────────────────────────────────────────────────
class RepaymentOut(BaseModel):
    id:                 int
    loan_id:            int
    member_id:          int
    installment_amount: float
    payment_date:       date
    remaining_balance:  float
    class Config: from_attributes = True


# ─── NEW: Deposit Schedule schemas ───────────────────────────────────
class DepositScheduleCreate(BaseModel):
    group_id: int
    due_day:  int
    amount:   float

class DepositScheduleOut(BaseModel):
    id:        int
    group_id:  int
    due_day:   int
    amount:    float


    class Config:
        from_attributes = True

# ─── NEW: Penalty schemas ─────────────────────────────────────────────
class PenaltyOut(BaseModel):
    id:        int
    member_id: int
    group_id:  int
    month:     str
    reason:    Optional[str]
    amount:    float
    is_paid:   bool
    paid_date: Optional[date] = None
    waived:    bool
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class PenaltyCreate(BaseModel):
    member_id: int
    group_id:  int
    month:     str
    reason:    Optional[str] = None
    amount:    float

class PenaltyPay(BaseModel):
    paid_date: Optional[date] = None
