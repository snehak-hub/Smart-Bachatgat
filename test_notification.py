"""
Run this to test if email/SMS is working:
  python test_notification.py
"""
import os
from dotenv import load_dotenv
load_dotenv()

from app.services.notifications import (
    send_deposit_reminder,
    send_penalty_notification,
    send_overdue_alert,
)

# ── Change this to YOUR email to receive the test ──
TEST_EMAIL = "kumbharsneha2004@gmail.com"
TEST_PHONE = "9112994921"   # add your phone like "9876543210" to test SMS too

print("Sending test notifications to:", TEST_EMAIL)
print("-" * 50)

# Test 1: Deposit reminder (3 days before)
print("1. Sending deposit reminder (3 days before)...")
send_deposit_reminder(
    member_name="Rama Shinde (TEST)",
    member_email=TEST_EMAIL,
    member_phone=TEST_PHONE,
    due_day=25,
    amount=500,
    days_left=3,
)
print("   Done.")

# Test 2: Deposit reminder (due TODAY)
print("2. Sending deposit reminder (due today)...")
send_deposit_reminder(
    member_name="Rama Shinde (TEST)",
    member_email=TEST_EMAIL,
    member_phone=TEST_PHONE,
    due_day=25,
    amount=500,
    days_left=0,
)
print("   Done.")

# Test 3: Penalty notice
print("3. Sending penalty notification...")
send_penalty_notification(
    member_name="Rama Shinde (TEST)",
    member_email=TEST_EMAIL,
    member_phone=TEST_PHONE,
    amount=50,
    month="2025-05",
    reason="Late deposit – May 2025",
)
print("   Done.")

# Test 4: Overdue alert
print("4. Sending overdue alert...")
send_overdue_alert(
    member_name="Rama Shinde (TEST)",
    member_email=TEST_EMAIL,
    member_phone=TEST_PHONE,
    amount=500,
    days_overdue=3,
    month="2025-05",
)
print("   Done.")

print("-" * 50)
print("All 4 test emails sent! Check your inbox.")
print("If nothing arrived, check spam folder or check .env SMTP settings.")