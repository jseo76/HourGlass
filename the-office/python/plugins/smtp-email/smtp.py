"""Outbound adapter: sends Email via SMTP. SMS/Chat raise so you notice they aren't wired."""
import os
import smtplib
import uuid
from email.message import EmailMessage


class SmtpOutbound:
    def __init__(self):
        self.host = os.environ["SMTP_HOST"]
        self.port = int(os.getenv("SMTP_PORT", "587"))
        self.user = os.getenv("SMTP_USER", "")
        self.password = os.getenv("SMTP_PASS", "")
        self.sender = os.environ["SMTP_FROM"]
        self.footer = os.getenv("SMTP_FOOTER", "\n\n—\nReply STOP to opt out.")

    def send(self, channel, to, subject, body):
        if channel.lower() != "email":
            raise NotImplementedError(f"smtp-email only sends Email, not {channel}")
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = self.sender, to, subject or "(no subject)"
        msg["Message-ID"] = f"<{uuid.uuid4().hex}@office>"
        msg.set_content(body + self.footer)
        with smtplib.SMTP(self.host, self.port, timeout=20) as s:
            s.starttls()
            if self.user:
                s.login(self.user, self.password)
            s.send_message(msg)
        return msg["Message-ID"]
