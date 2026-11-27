"""
seed.py — Smart BachatGat Demo Seed
===================================
Creates demo data:
  ✅ 1 Admin
  ✅ 4 Groups
  ✅ 4 Leaders
  ✅ 36 Members
  ✅ Deposits
  ✅ Savings
  ✅ Loan Schemes
  ✅ Loans (30–70% paid)
  ✅ Repayments
  ✅ Pending Penalties
  ✅ 2–3 Meetings per group

Run:
  python seed.py
"""

from sqlalchemy.orm import Session
from app.db.database import SessionLocal, engine
from app.models.models import (
    Base,
    User,
    Group,
    Member,
    Deposit,
    Loan,
    LoanScheme,
    Repayment,
    Meeting,
    Penalty
)

from app.core.security import hash_password
from datetime import date, timedelta
from random import randint, choice

Base.metadata.create_all(bind=engine)


def seed():

    db: Session = SessionLocal()

    try:

        print("\n📦 Adding demo data...")

        # ============================================================
        # ADMIN
        # ============================================================

        admin = db.query(User).filter(
            User.username == "admin"
        ).first()

        if not admin:

            admin = User(
                name='Admin User',
                username='admin',
                email='admin@bachatgat.in',
                password=hash_password('admin123'),
                role='admin',
                is_active=True
            )

            db.add(admin)
            db.commit()
            db.refresh(admin)

            print("✅ Admin created")

        else:
            print("⏭ Admin already exists")

        # ============================================================
        # GROUPS
        # ============================================================

        groups_data = [

            # SMALL GROUPS

            {
                "group_id": "GRP003",
                "name": "Shivaji Nagar BachatGat",
                "leader": "Sunita Patil",
                "location": "Sangli",
                "meeting_day": "Sunday",
                "members": 5
            },

            {
                "group_id": "GRP004",
                "name": "Mahalaxmi Mahila Group",
                "leader": "Anita Shinde",
                "location": "Satara",
                "meeting_day": "Monday",
                "members": 4
            },

            # LARGE GROUPS

            {
                "group_id": "GRP005",
                "name": "Sahyadri Farmers Group",
                "leader": "Rajesh Pawar",
                "location": "Kolhapur",
                "meeting_day": "Friday",
                "members": 13
            },

            {
                "group_id": "GRP006",
                "name": "Green Village Savings Group",
                "leader": "Meena Jadhav",
                "location": "Pune",
                "meeting_day": "Tuesday",
                "members": 14
            }
        ]

        created_groups = []

        for g in groups_data:

            existing_group = db.query(Group).filter(
                Group.group_id == g["group_id"]
            ).first()

            if existing_group:

                print(f"⏭ Group already exists: {g['group_id']}")

                created_groups.append(existing_group)

            else:

                group = Group(
                    group_id=g["group_id"],
                    name=g["name"],
                    leader=g["leader"],
                    location=g["location"],
                    meeting_day=g["meeting_day"],
                    opening_date=date(2024, 1, 1),
                    total_savings=0,
                    member_count=g["members"],
                    min_members=5,
                    max_members=15,
                    status='Active'
                )

                db.add(group)
                db.commit()
                db.refresh(group)

                created_groups.append(group)

                print(f"✅ Group created: {g['name']}")

        # ============================================================
        # LEADERS
        # ============================================================

        for i, group in enumerate(created_groups):

            username = f"leader{i+1}"

            existing_leader = db.query(User).filter(
                User.username == username
            ).first()

            if existing_leader:
                print(f"⏭ Leader exists: {username}")
                continue

            leader = User(
                name=groups_data[i]["leader"],
                username=username,
                role='leader',
                group_id=group.id,
                password=hash_password('leader@123'),
                phone=f'98765432{i+10}',
                email=f'leader{i+1}@bachatgat.in',
                is_active=True
            )

            db.add(leader)
            db.commit()

            print(f"✅ Leader created: {username}")

        # ============================================================
        # LOAN SCHEMES
        # ============================================================

        schemes = [

            {
                "code": "SCH001",
                "name": "Emergency Loan",
                "rate": 2,
                "max": 50000
            },

            {
                "code": "SCH002",
                "name": "Education Loan",
                "rate": 1.5,
                "max": 100000
            },

            {
                "code": "SCH003",
                "name": "Business Loan",
                "rate": 2.5,
                "max": 150000
            },

            {
                "code": "SCH004",
                "name": "Agriculture Loan",
                "rate": 1,
                "max": 75000
            }
        ]

        scheme_records = []

        for s in schemes:

            existing_scheme = db.query(LoanScheme).filter(
                LoanScheme.scheme_code == s["code"]
            ).first()

            if existing_scheme:

                scheme_records.append(existing_scheme)

                print(f"⏭ Scheme exists: {s['name']}")

                continue

            scheme = LoanScheme(
                scheme_code=s["code"],
                name=s["name"],
                description=s["name"],
                min_amount=1000,
                max_amount=s["max"],
                interest_rate=s["rate"],
                max_tenure_months=12,
                eligibility_note="Active member",
                is_active=True
            )

            db.add(scheme)
            db.commit()
            db.refresh(scheme)

            scheme_records.append(scheme)

            print(f"✅ Scheme created: {s['name']}")

        # ============================================================
        # MEMBERS
        # ============================================================

        member_names = [

            "Rama Shinde", "Lata Pawar", "Meena Kulkarni",
            "Kavita More", "Sushma Desai", "Priya Jadhav",
            "Ganesh Patil", "Rohit Kadam", "Vijay Chavan",
            "Pooja More", "Sneha Patil", "Asha Jadhav",
            "Mahesh Pawar", "Nitin Shinde", "Akash Mane",
            "Deepak Chavan", "Komal Patil", "Rutuja More",
            "Swapnil Kadam", "Tejas Pawar", "Ajay Jadhav",
            "Vaishali More", "Omkar Patil", "Bhagyashree Mane",
            "Anjali Pawar", "Sagar Chavan", "Kiran Kadam",
            "Ramesh More", "Sunil Patil", "Rekha Pawar",
            "Nilesh Mane", "Shubham Chavan", "Pratik Jadhav",
            "Madhuri More", "Sanjay Pawar", "Tejal Patil"
        ]

        occupations = [
            "Farmer",
            "Teacher",
            "Tailor",
            "Business",
            "Worker",
            "Housewife"
        ]

        member_index = 0

        all_members = []

        for gi, group in enumerate(created_groups):

            total_members = groups_data[gi]["members"]

            for i in range(total_members):

                name = member_names[member_index]

                aadhar = f"12345678{1000 + member_index}"

                existing_member = db.query(Member).filter(
                    Member.aadhar_no == aadhar
                ).first()

                if existing_member:

                    all_members.append(existing_member)

                    print(f"⏭ Member exists: {existing_member.name}")

                    member_index += 1
                    continue

                member_id = f"ADHR-{aadhar[-6:]}"

                savings = randint(5000, 50000)

                member = Member(
                    member_id=member_id,
                    name=name,
                    phone=f'900000{1000 + member_index}',
                    aadhar_no=aadhar,
                    occupation=choice(occupations),
                    group_id=group.id,
                    join_date=date(2024, 1, 15),
                    total_savings=savings,
                    total_loans=0,
                    meetings_att=randint(1, 3),
                    status='Active'
                )

                db.add(member)
                db.commit()
                db.refresh(member)

                all_members.append(member)

                # MEMBER LOGIN

                existing_user = db.query(User).filter(
                    User.username == member_id
                ).first()

                if not existing_user:

                    member_user = User(
                        name=name,
                        username=member_id,
                        member_id=member_id,
                        role='member',
                        group_id=group.id,
                        phone=member.phone,
                        password=hash_password(aadhar[-6:]),
                        is_active=True
                    )

                    db.add(member_user)
                    db.commit()

                print(f"✅ Member created: {member_id}")

                member_index += 1

        # ============================================================
        # DEPOSITS
        # ============================================================

        print("\n💰 Creating deposits...")

        for member in all_members:

            for i in range(randint(2, 5)):

                deposit = Deposit(
                    member_id=member.id,
                    group_id=member.group_id,
                    amount=randint(500, 3000),
                    date=date.today() - timedelta(days=randint(1, 100)),
                    description=f"Monthly Savings {i+1}"
                )

                db.add(deposit)

        db.commit()

        print("✅ Deposits created")

        # ============================================================
        # MEETINGS
        # ============================================================
# ============================================================
# MEETINGS
# ============================================================

        print("\n📅 Creating meetings...")

        for group in created_groups:

            for i in range(randint(2, 3)):

                meeting = Meeting(

                    group_id=group.id,

                    title=f"Monthly Meeting {i+1}",

                    date=date.today() - timedelta(days=i * 15),

                    venue="Community Hall",

                    agenda="Savings and loan discussion",

                    status="Scheduled"
                )

                db.add(meeting)

        db.commit()

        print("✅ Meetings created")

        # ============================================================
        # LOANS
        # ============================================================

        print("\n🏦 Creating loans...")

        loan_counter = 1

        for member in all_members:

            if randint(1, 100) <= 60:

                loan_amount = randint(10000, 100000)

                paid_percent = randint(30, 70)

                amount_paid = int((loan_amount * paid_percent) / 100)

                balance = loan_amount - amount_paid

                scheme = choice(scheme_records)

                loan = Loan(
                    loan_id=f"LN{str(loan_counter).zfill(3)}",
                    member_id=member.id,
                    group_id=member.group_id,
                    scheme_id=scheme.id,
                    amount=loan_amount,
                    interest_rate=scheme.interest_rate,
                    disbursed_date=date.today() - timedelta(days=randint(10, 120)),
                    due_date=date.today() + timedelta(days=180),
                    amount_paid=amount_paid,
                    balance=balance,
                    status='Active',
                    approved_by=admin.id
                )

                db.add(loan)
                db.commit()
                db.refresh(loan)

                for r in range(randint(1, 4)):

                    repayment = Repayment(
                        loan_id=loan.id,
                        member_id=member.id,
                        installment_amount=int(amount_paid / 2),
                        payment_date=date.today() - timedelta(days=randint(1, 60)),
                        remaining_balance=balance
                    )

                    db.add(repayment)

                member.total_loans += loan_amount

                loan_counter += 1

        db.commit()

        print("✅ Loans created")

        # ============================================================
        # PENALTIES
        # ============================================================

        print("\n⚠ Creating penalties...")

        for member in [
            choice(all_members),
            choice(all_members),
            choice(all_members)
        ]:

            penalty = Penalty(
                member_id=member.id,
                amount=randint(100, 1000),
                reason="Late meeting attendance",
                penalty_date=date.today() - timedelta(days=randint(1, 30)),
                status='Pending'
            )

            db.add(penalty)

        db.commit()

        print("✅ Penalties created")

        # ============================================================
        # GROUP SAVINGS UPDATE
        # ============================================================

        for group in created_groups:

            members = db.query(Member).filter(
                Member.group_id == group.id
            ).all()

            group.total_savings = sum(
                m.total_savings or 0 for m in members
            )

        db.commit()

        # ============================================================
        # SUMMARY
        # ============================================================

        print("\n" + "="*60)
        print("🎉 SMART BACHATGAT DEMO DATA READY")
        print("="*60)

        print("\n👤 ADMIN")
        print("admin / admin123")

        print("\n👨‍💼 LEADERS")

        for i in range(4):
            print(f"leader{i+1} / leader@123")

        print("\n👥 TOTAL GROUPS:", len(created_groups))
        print("👥 TOTAL MEMBERS:", len(all_members))

        print("\n✅ Run Server:")
        print("uvicorn app.main:app --reload")

    except Exception as e:

        db.rollback()

        print(f"\n❌ Seed failed: {e}")

        raise

    finally:

        db.close()


if __name__ == "__main__":
    seed()