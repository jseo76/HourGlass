"""
Compliance helpers (STUBS), from the warnings in the legal-pipeline plan:
GDPR/CCPA (no personal emails), robots.txt, and CAN-SPAM.

Used by lead_generation_functions.py (scraping) and office_b_sales_functions.py (outreach).
"""
from typing import List

# TODO: extend. The plan says filter out personal mailbox providers like Gmail and Yahoo.
PERSONAL_EMAIL_DOMAINS = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com"}
# The plan says to target generic business addresses like info@ or sales@.
GENERIC_BUSINESS_PREFIXES = {"info", "sales", "contact", "hello", "office"}


def is_allowed_business_email(email: str) -> bool:
    """TODO: True only for generic business addresses on non-personal domains
    (see the two sets above); reject everything else."""
    raise NotImplementedError


def robots_txt_allows(url: str, user_agent: str = "EnterpriseLeadBot") -> bool:
    """TODO: fetch and honor the site's robots.txt before scraping (urllib.robotparser)."""
    raise NotImplementedError


def build_can_spam_footer(recipient_email: str) -> str:
    """TODO: footer with the sender's physical business address (env BUSINESS_PHYSICAL_ADDRESS)
    and a working, immediate unsubscribe link (env UNSUBSCRIBE_BASE_URL + a token for the
    recipient). Refuse to build one if either setting is empty."""
    raise NotImplementedError


def is_suppressed(email: str) -> bool:
    """TODO: True if the address has unsubscribed; check before every send.
    The plan requires an unsubscribe link but not where opt-outs are stored; a Cosmos container
    (e.g. "Suppressions", partition key /email) fits the existing stack."""
    raise NotImplementedError


def filter_leads(leads: List[dict]) -> List[dict]:
    """TODO: drop leads that fail is_allowed_business_email(...)."""
    raise NotImplementedError
