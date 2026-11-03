"""
Automated digital delivery via SendGrid (CORE, fully implemented).
"""
import logging
import os

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

SENDGRID_API_KEY = os.environ.get("SendGridApiKey")
FROM_EMAIL = "delivery@yourlegalsoftware.com"  # must be a verified sender in SendGrid


def deliver_software_package(customer_email: str, license_key: str, transaction_id: str) -> bool:
    """Email the license key and download link. Returns True on success."""
    if not SENDGRID_API_KEY:
        logging.error("SendGrid API Key missing from environment configs.")
        return False

    message = Mail(
        from_email=FROM_EMAIL,
        to_emails=customer_email,
        subject="Your Legal Software Access & License Activation Key",
        html_content=f"""
        <h3>Thank you for your purchase!</h3>
        <p><strong>Transaction ID:</strong> {transaction_id}</p>
        <div style="background-color: #f1f5f9; padding: 15px; border-radius: 8px; margin: 20px 0; font-family: monospace;">
            <strong>Your License Activation Key:</strong><br/>
            <span style="font-size: 18px; color: #0f172a; font-weight: bold;">{license_key}</span>
        </div>
        <p><a href="https://yourlegalsoftware.com">Download Installation Package</a></p>
        """,
    )
    try:
        sg = SendGridAPIClient(SENDGRID_API_KEY)
        sg.send(message)
        return True
    except Exception as e:
        logging.error(f"SendGrid delivery failed: {str(e)}")
        return False
