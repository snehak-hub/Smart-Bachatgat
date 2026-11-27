from sqlalchemy import Column, Integer, String, Float, Boolean, Date, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import enum

class RoleEnum(str, enum.Enum):
    admin  = "admin"
    leader = "leader"
    member = "member"

class User(Base):
    __tablename__ = "users"
    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String(100), nullable=False)
    username   = Column(String(50),  nullable=False, unique=True, index=True)
    email      = Column(String(100), nullable=True)
    password   = Column(String(255), nullable=False)
    role       = Column(String(20),  nullable=False)
    phone      = Column(String(15),  nullable=True)
    group_id   = Column(Integer, ForeignKey("groups.id"), nullable=True)
    member_id  = Column(String(20),  nullable=True, unique=True, index=True)
    is_active  = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Group(Base):
    __tablename__ = "groups"
    id            = Column(Integer, primary_key=True, index=True)
    group_id      = Column(String(10),  nullable=False, unique=True)
    name          = Column(String(100), nullable=False)
    leader_id     = Column(Integer, ForeignKey("users.id"), nullable=True)
    leader        = Column(String(100), nullable=True)
    opening_date  = Column(Date,        nullable=True)
    meeting_day   = Column(String(30),  nullable=True)
    location      = Column(String(200), nullable=True)
    total_savings = Column(Float, default=0.0, nullable=False)
    member_count  = Column(Integer, default=0, nullable=False)
    min_members   = Column(Integer, default=10, nullable=False)
    max_members   = Column(Integer, default=15, nullable=False)
    status        = Column(String(20), default="Active", nullable=False)
    created_at    = Column(DateTime(timezone=True), server_default=func.now())

    members    = relationship("Member",          back_populates="group")
    loans      = relationship("Loan",            back_populates="group")
    loan_apps  = relationship("LoanApplication", back_populates="group")
    deposits   = relationship("Deposit",         back_populates="group")
    meetings   = relationship("Meeting",         back_populates="group")

class Member(Base):
    __tablename__ = "members"
    id            = Column(Integer, primary_key=True, index=True)
    member_id     = Column(String(20),  nullable=False, unique=True, index=True)
    group_id      = Column(Integer, ForeignKey("groups.id"), nullable=True)
    name          = Column(String(100), nullable=False)
    phone         = Column(String(15),  nullable=False)
    email         = Column(String(100), nullable=True)
    address       = Column(Text,        nullable=True)
    aadhar_no     = Column(String(12),  nullable=False, unique=True, index=True)
    occupation    = Column(String(100), nullable=True)
    total_savings = Column(Float, default=0.0, nullable=False)
    total_loans   = Column(Float, default=0.0, nullable=False)
    meetings_att  = Column(Integer, default=0, nullable=False)
    join_date     = Column(Date,   nullable=True)
    status        = Column(String(20), default="Active", nullable=False)
    created_at    = Column(DateTime(timezone=True), server_default=func.now())

    group      = relationship("Group",          back_populates="members")
    loans      = relationship("Loan",           back_populates="member")
    loan_apps  = relationship("LoanApplication",back_populates="member")
    deposits   = relationship("Deposit",        back_populates="member")
    repayments = relationship("Repayment",      back_populates="member")

class Deposit(Base):
    __tablename__ = "deposits"
    id          = Column(Integer, primary_key=True, index=True)
    member_id   = Column(Integer, ForeignKey("members.id"), nullable=False)
    group_id    = Column(Integer, ForeignKey("groups.id"),  nullable=True)
    amount      = Column(Float, nullable=False)
    date        = Column(Date,  nullable=False)
    description = Column(String(200), nullable=True)
    recorded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())

    member = relationship("Member", back_populates="deposits")
    group  = relationship("Group",  back_populates="deposits")

class LoanScheme(Base):
    __tablename__ = "loan_schemes"
    id               = Column(Integer, primary_key=True, index=True)
    scheme_code      = Column(String(20),  nullable=False, unique=True)
    name             = Column(String(100), nullable=False)
    description      = Column(Text,        nullable=True)
    min_amount       = Column(Float,       nullable=False, default=1000.0)
    max_amount       = Column(Float,       nullable=False, default=50000.0)
    interest_rate    = Column(Float,       nullable=False, default=2.0)
    max_tenure_months= Column(Integer,     nullable=False, default=12)
    eligibility_note = Column(Text,        nullable=True)
    is_active        = Column(Boolean,     default=True, nullable=False)
    created_by       = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at       = Column(DateTime(timezone=True), server_default=func.now())

    loan_applications = relationship("LoanApplication", back_populates="scheme")

class LoanApplication(Base):
    __tablename__ = "loan_applications"
    id               = Column(Integer, primary_key=True, index=True)
    app_id           = Column(String(15),  nullable=False, unique=True)
    member_id        = Column(Integer, ForeignKey("members.id"), nullable=False)
    group_id         = Column(Integer, ForeignKey("groups.id"),  nullable=True)
    scheme_id        = Column(Integer, ForeignKey("loan_schemes.id"), nullable=False)
    amount_requested = Column(Float,   nullable=False)
    tenure_months    = Column(Integer, nullable=False)
    purpose          = Column(Text,    nullable=True)
    status           = Column(String(20), default="Pending", nullable=False)
    applied_date     = Column(Date,  nullable=True)
    reviewed_by      = Column(Integer, ForeignKey("users.id"), nullable=True)
    review_date      = Column(DateTime(timezone=True), nullable=True)
    admin_remarks    = Column(Text,  nullable=True)
    loan_id          = Column(Integer, ForeignKey("loans.id"), nullable=True)
    created_at       = Column(DateTime(timezone=True), server_default=func.now())

    member = relationship("Member",     back_populates="loan_apps")
    group  = relationship("Group",      back_populates="loan_apps")
    scheme = relationship("LoanScheme", back_populates="loan_applications")
    loan   = relationship("Loan",       foreign_keys=[loan_id])

class Loan(Base):
    __tablename__ = "loans"
    id             = Column(Integer, primary_key=True, index=True)
    loan_id        = Column(String(10), nullable=True)
    member_id      = Column(Integer, ForeignKey("members.id"), nullable=False)
    group_id       = Column(Integer, ForeignKey("groups.id"),  nullable=True)
    scheme_id      = Column(Integer, ForeignKey("loan_schemes.id"), nullable=True)
    amount         = Column(Float, nullable=False)
    interest_rate  = Column(Float, default=2.0, nullable=False)
    disbursed_date = Column(Date,  nullable=True)
    due_date       = Column(Date,  nullable=True)
    amount_paid    = Column(Float, default=0.0, nullable=False)
    balance        = Column(Float, nullable=True)
    status         = Column(String(20), default="Active", nullable=False)
    approved_by    = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at     = Column(DateTime(timezone=True), server_default=func.now())

    member     = relationship("Member",    back_populates="loans")
    group      = relationship("Group",     back_populates="loans")
    repayments = relationship("Repayment", back_populates="loan")

class Repayment(Base):
    __tablename__ = "repayments"
    id                 = Column(Integer, primary_key=True, index=True)
    loan_id            = Column(Integer, ForeignKey("loans.id"),    nullable=False)
    member_id          = Column(Integer, ForeignKey("members.id"),  nullable=False)
    installment_amount = Column(Float, nullable=False)
    payment_date       = Column(Date,  nullable=False)
    remaining_balance  = Column(Float, nullable=False)
    recorded_by        = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at         = Column(DateTime(timezone=True), server_default=func.now())

    loan   = relationship("Loan",   back_populates="repayments")
    member = relationship("Member", back_populates="repayments")

class Meeting(Base):
    __tablename__ = "meetings"
    id           = Column(Integer, primary_key=True, index=True)
    group_id     = Column(Integer, ForeignKey("groups.id"), nullable=True)
    title        = Column(String(100), nullable=False)
    agenda       = Column(Text,        nullable=True)
    date         = Column(Date,        nullable=False)
    time         = Column(String(20),  nullable=True)
    venue        = Column(String(200), nullable=True)
    attendance   = Column(Integer,     nullable=True)
    notes        = Column(Text,        nullable=True)
    scheduled_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at   = Column(DateTime(timezone=True), server_default=func.now())

    group = relationship("Group", back_populates="meetings")

class Gallery(Base):
    __tablename__ = "gallery"
    id          = Column(Integer, primary_key=True, index=True)
    group_id    = Column(Integer, ForeignKey("groups.id"),   nullable=False)
    meeting_id  = Column(Integer, ForeignKey("meetings.id"), nullable=True)
    image_url   = Column(String(500), nullable=False)
    caption     = Column(String(200), nullable=True)
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())

# ─── NEW TABLE 11: deposit_schedules ─────────────────────────────────
class DepositSchedule(Base):
    __tablename__ = "deposit_schedules"
    id         = Column(Integer, primary_key=True, index=True)
    group_id   = Column(Integer, ForeignKey("groups.id"), nullable=False)
    due_day    = Column(Integer, nullable=False)
    amount     = Column(Float,   nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)

# ─── NEW TABLE 12: penalties ──────────────────────────────────────────
class Penalty(Base):
    __tablename__ = "penalties"
    id         = Column(Integer, primary_key=True, index=True)
    member_id  = Column(Integer, ForeignKey("members.id"), nullable=False)
    group_id   = Column(Integer, ForeignKey("groups.id"),  nullable=False)
    month      = Column(String(7),   nullable=False)   # "YYYY-MM"
    reason     = Column(String(200), nullable=True)
    amount     = Column(Float,       nullable=False)
    is_paid    = Column(Boolean, default=False, nullable=False)
    paid_date  = Column(Date,    nullable=True)
    waived     = Column(Boolean, default=False, nullable=False)
    waived_by  = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    member = relationship("Member", backref="penalties")
    group  = relationship("Group",  backref="penalties")
