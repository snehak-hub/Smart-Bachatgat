import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional

logger = logging.getLogger(__name__)

SMTP_HOST     = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT     = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER     = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
FROM_EMAIL    = os.getenv("FROM_EMAIL", SMTP_USER)
FROM_NAME     = os.getenv("FROM_NAME",  "Smart BachatGat")

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN  = os.getenv("TWILIO_AUTH_TOKEN",  "")
TWILIO_FROM_PHONE  = os.getenv("TWILIO_FROM_PHONE",  "")


def _ordinal(n: int) -> str:
    if 11 <= (n % 100) <= 13:
        return "th"
    return {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


def _send_email(to_email: str, subject: str, html_body: str):
    if not SMTP_USER or not SMTP_PASSWORD:
        logger.warning("SMTP credentials not set — email skipped.")
        return
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = f"{FROM_NAME} <{FROM_EMAIL}>"
        msg["To"]      = to_email
        msg.attach(MIMEText(html_body, "html"))
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(FROM_EMAIL, to_email, msg.as_string())
        logger.info(f"Email sent to {to_email}: {subject}")
    except Exception as e:
        logger.error(f"Email failed to {to_email}: {e}")


def _send_sms(to_phone: str, body: str):
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        logger.warning("Twilio credentials not set — SMS skipped.")
        return
    try:
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        phone  = to_phone if to_phone.startswith("+") else f"+91{to_phone}"
        client.messages.create(body=body, from_=TWILIO_FROM_PHONE, to=phone)
        logger.info(f"SMS sent to {to_phone}")
    except Exception as e:
        logger.error(f"SMS failed to {to_phone}: {e}")


# ── 1. Deposit reminder (called by scheduler automatically) ───────────
def send_deposit_reminder(
    member_name: str,
    member_email: Optional[str],
    member_phone: Optional[str],
    due_day: int,
    amount: float,
    days_left: int,
):
    """
    Sends a reminder email/SMS to a member that their deposit is due soon.
    days_left = how many days until due date.
    """
    ord_sfx = _ordinal(due_day)

    if days_left > 0:
        urgency_label = f"in <strong>{days_left} day{'s' if days_left > 1 else ''}</strong>"
        urgency_color = "#1976d2" if days_left > 3 else "#e65100"
        urgency_text  = f"in {days_left} day{'s' if days_left > 1 else ''}"
    else:
        urgency_label = "<strong style='color:#d32f2f'>TODAY</strong>"
        urgency_color = "#d32f2f"
        urgency_text  = "TODAY"

    subject = f"📅 Deposit Due {urgency_text.upper()} – BachatGat"
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:540px;margin:auto;
                border:1px solid #e0e0e0;border-radius:10px;overflow:hidden;">
      <div style="background:{urgency_color};padding:22px;text-align:center;">
        <h2 style="color:#fff;margin:0;">📅 Deposit Reminder</h2>
        <p style="color:rgba(255,255,255,0.9);margin:6px 0 0;font-size:14px;">
          Smart BachatGat — Self Help Group
        </p>
      </div>
      <div style="padding:28px;">
        <p style="font-size:16px;">Dear <strong>{member_name}</strong>,</p>
        <p style="font-size:15px;">
          Your monthly savings deposit of
          <strong style="font-size:18px;color:#1b5e20;">₹{amount:.0f}</strong>
          is due {urgency_label} (by the <strong>{due_day}{ord_sfx}</strong> of this month).
        </p>
        <div style="background:#f5f5f5;border-left:4px solid {urgency_color};
                    padding:14px 18px;border-radius:4px;margin:18px 0;">
          <p style="margin:0;font-size:14px;color:#333;">
            💡 <strong>Pay on time</strong> to avoid a late penalty charge.<br/>
            You can pay at the next group meeting or directly to your group leader.
          </p>
        </div>
        <hr style="border:none;border-top:1px solid #eee;margin:20px 0;"/>
        <p style="color:#aaa;font-size:11px;text-align:center;">
          Smart BachatGat — Self Help Group Management System<br/>
          This is an automated reminder. Please do not reply to this email.
        </p>
      </div>
    </div>
    """
    if member_email:
        _send_email(member_email, subject, html)

    sms = (
        f"BachatGat Reminder: Your deposit of Rs.{amount:.0f} is due "
        f"{urgency_text} (by {due_day}{ord_sfx}). Pay on time to avoid penalty."
    )
    if member_phone:
        _send_sms(member_phone, sms)


# ── 2. Penalty notification ───────────────────────────────────────────
def send_penalty_notification(
    member_name: str,
    member_email: Optional[str],
    member_phone: Optional[str],
    amount: float,
    month: str,
    reason: str,
):
    subject = f"⚠️ Penalty Applied – BachatGat ({month})"
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:540px;margin:auto;
                border:1px solid #e0e0e0;border-radius:10px;overflow:hidden;">
      <div style="background:#c62828;padding:22px;text-align:center;">
        <h2 style="color:#fff;margin:0;">⚠️ Penalty Notice</h2>
        <p style="color:rgba(255,255,255,0.85);margin:6px 0 0;font-size:14px;">
          Smart BachatGat — Self Help Group
        </p>
      </div>
      <div style="padding:28px;">
        <p style="font-size:16px;">Dear <strong>{member_name}</strong>,</p>
        <p style="font-size:15px;">
          A penalty of
          <strong style="font-size:18px;color:#b71c1c;">₹{amount:.0f}</strong>
          has been applied to your account for <strong>{month}</strong>.
        </p>
        <div style="background:#fff8f8;border-left:4px solid #c62828;
                    padding:14px 18px;border-radius:4px;margin:18px 0;">
          <p style="margin:0;font-size:14px;color:#555;">
            <strong>Reason:</strong> {reason}
          </p>
        </div>
        <p style="font-size:14px;color:#333;">
          Please pay this penalty at your next group meeting or contact your group leader.
        </p>
        <hr style="border:none;border-top:1px solid #eee;margin:20px 0;"/>
        <p style="color:#aaa;font-size:11px;text-align:center;">
          Smart BachatGat — Self Help Group Management System<br/>
          This is an automated notice. Please do not reply to this email.
        </p>
      </div>
    </div>
    """
    if member_email:
        _send_email(member_email, subject, html)

    sms = (
        f"BachatGat Alert: Penalty of Rs.{amount:.0f} applied for {month}. "
        f"Reason: {reason}. Pay at next meeting or contact your leader."
    )
    if member_phone:
        _send_sms(member_phone, sms)


# ── 3. Overdue alert (sent after due date if still no deposit) ────────
def send_overdue_alert(
    member_name: str,
    member_email: Optional[str],
    member_phone: Optional[str],
    amount: float,
    days_overdue: int,
    month: str,
):
    subject = f"🔴 Deposit Overdue by {days_overdue} Day(s) – BachatGat"
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:540px;margin:auto;
                border:1px solid #e0e0e0;border-radius:10px;overflow:hidden;">
      <div style="background:#b71c1c;padding:22px;text-align:center;">
        <h2 style="color:#fff;margin:0;">🔴 Deposit Overdue</h2>
        <p style="color:rgba(255,255,255,0.85);margin:6px 0 0;font-size:14px;">
          Smart BachatGat — Self Help Group
        </p>
      </div>
      <div style="padding:28px;">
        <p style="font-size:16px;">Dear <strong>{member_name}</strong>,</p>
        <p style="font-size:15px;">
          Your deposit of <strong style="color:#b71c1c;">₹{amount:.0f}</strong>
          for <strong>{month}</strong> is now
          <strong style="color:#b71c1c;">{days_overdue} day{'s' if days_overdue > 1 else ''} overdue</strong>.
        </p>
        <div style="background:#fff8f8;border-left:4px solid #b71c1c;
                    padding:14px 18px;border-radius:4px;margin:18px 0;">
          <p style="margin:0;font-size:14px;color:#333;">
            ⚠️ A penalty may be applied if not paid immediately.<br/>
            Please deposit as soon as possible and inform your group leader.
          </p>
        </div>
        <hr style="border:none;border-top:1px solid #eee;margin:20px 0;"/>
        <p style="color:#aaa;font-size:11px;text-align:center;">
          Smart BachatGat — This is an automated notice. Do not reply.
        </p>
      </div>
    </div>
    """
    if member_email:
        _send_email(member_email, subject, html)

    sms = (
        f"BachatGat URGENT: Your deposit of Rs.{amount:.0f} for {month} is "
        f"{days_overdue} day(s) overdue. Pay immediately to avoid penalty."
    )
    if member_phone:
        _send_sms(member_phone, sms)
