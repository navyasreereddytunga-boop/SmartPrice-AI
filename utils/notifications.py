"""
notifications.py — WhatsApp (Twilio) and Email (SMTP) alert senders.
"""

import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

TWILIO_SID   = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM  = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASSWORD", "")


# ── WhatsApp ─────────────────────────────────────────────────────────────────

def send_whatsapp(to_number: str, message: str) -> tuple[bool, str]:
    """
    Send WhatsApp message via Twilio.
    to_number should be in format: +91XXXXXXXXXX
    """
    if not TWILIO_SID or not TWILIO_TOKEN:
        return False, "Twilio credentials not configured."

    try:
        from twilio.rest import Client
        client = Client(TWILIO_SID, TWILIO_TOKEN)

        to_whatsapp = f"whatsapp:{to_number}" if not to_number.startswith("whatsapp:") else to_number

        msg = client.messages.create(
            body=message,
            from_=TWILIO_FROM,
            to=to_whatsapp
        )
        logger.info(f"WhatsApp sent: SID={msg.sid}")
        return True, msg.sid

    except Exception as e:
        logger.error(f"WhatsApp send failed: {e}")
        return False, str(e)


# ── Email ─────────────────────────────────────────────────────────────────────

def send_email(to_email: str, subject: str, body_html: str) -> tuple[bool, str]:
    """Send HTML email via SMTP."""
    if not SMTP_USER or not SMTP_PASS:
        return False, "SMTP credentials not configured."

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = f"SmartPrice AI <{SMTP_USER}>"
        msg["To"]      = to_email

        part = MIMEText(body_html, "html")
        msg.attach(part)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_USER, to_email, msg.as_string())

        logger.info(f"Email sent to {to_email}")
        return True, "Email sent"

    except Exception as e:
        logger.error(f"Email send failed: {e}")
        return False, str(e)


# ── Alert builders ────────────────────────────────────────────────────────────

def build_whatsapp_message(product: dict) -> str:
    drop_pct = 0
    if product.get("original_price") and product["original_price"] > 0:
        drop_pct = round(
            (product["original_price"] - product["current_price"]) / product["original_price"] * 100, 1
        )

    return (
        f"🔔 *SmartPrice AI — Price Drop Alert!*\n\n"
        f"📦 *{product['nickname']}*\n"
        f"💰 Current Price: ₹{product['current_price']:,.0f}\n"
        f"🎯 Your Target:   ₹{product['target_price']:,.0f}\n"
        f"📉 Drop: {drop_pct}% below original\n\n"
        f"🛒 Buy Now: {product['url']}\n\n"
        f"_Tracked by SmartPrice AI_"
    )


def build_email_html(product: dict) -> tuple[str, str]:
    """Returns (subject, html_body)."""
    drop_pct = 0
    if product.get("original_price") and product["original_price"] > 0:
        drop_pct = round(
            (product["original_price"] - product["current_price"]) / product["original_price"] * 100, 1
        )

    subject = f"🔔 Price Drop! {product['nickname']} is now ₹{product['current_price']:,.0f}"

    html = f"""
    <!DOCTYPE html>
    <html>
    <body style="font-family: Arial, sans-serif; background: #f4f4f4; padding: 20px;">
      <div style="max-width: 600px; margin: auto; background: #fff; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 20px rgba(0,0,0,0.08);">
        <div style="background: linear-gradient(135deg, #FF6B35, #F7C59F); padding: 30px; text-align: center;">
          <h1 style="color: white; margin: 0; font-size: 28px;">🎯 Price Drop Alert!</h1>
          <p style="color: rgba(255,255,255,0.9); margin: 8px 0 0;">SmartPrice AI detected a deal for you</p>
        </div>
        <div style="padding: 30px;">
          <h2 style="color: #333; margin-top: 0;">{product['nickname']}</h2>
          <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
            <tr style="background: #f8f8f8;">
              <td style="padding: 12px; border-radius: 6px 0 0 6px;"><strong>💰 Current Price</strong></td>
              <td style="padding: 12px; color: #e53e3e; font-size: 24px; font-weight: bold;">₹{product['current_price']:,.0f}</td>
            </tr>
            <tr>
              <td style="padding: 12px;"><strong>🎯 Your Target</strong></td>
              <td style="padding: 12px; color: #38a169; font-size: 20px;">₹{product['target_price']:,.0f}</td>
            </tr>
            <tr style="background: #f8f8f8;">
              <td style="padding: 12px;"><strong>📉 Savings</strong></td>
              <td style="padding: 12px; color: #667eea; font-weight: bold;">{drop_pct}% off original price</td>
            </tr>
          </table>
          <div style="text-align: center; margin: 30px 0;">
            <a href="{product['url']}"
               style="background: #FF6B35; color: white; padding: 16px 40px; border-radius: 8px;
                      text-decoration: none; font-size: 18px; font-weight: bold; display: inline-block;">
              🛒 Buy Now on {product.get('platform', 'Store')}
            </a>
          </div>
          <p style="color: #999; font-size: 12px; text-align: center;">
            This alert was sent by SmartPrice AI. Prices may change.
          </p>
        </div>
      </div>
    </body>
    </html>
    """
    return subject, html


# ── Dispatcher ────────────────────────────────────────────────────────────────

def send_price_alert(product: dict, user: dict) -> dict:
    """
    Send alerts through all configured channels.
    Returns dict with channel → (success, message).
    """
    results = {}

    wa_msg = build_whatsapp_message(product)
    email_subject, email_html = build_email_html(product)

    # WhatsApp
    phone = user.get("phone", "")
    if phone:
        ok, msg = send_whatsapp(phone, wa_msg)
        results["whatsapp"] = (ok, msg)
    else:
        results["whatsapp"] = (False, "No phone number on file")

    # Email
    email = user.get("email", "")
    if email:
        ok, msg = send_email(email, email_subject, email_html)
        results["email"] = (ok, msg)
    else:
        results["email"] = (False, "No email on file")

    return results
