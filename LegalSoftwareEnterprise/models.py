"""
Data models, derived only from the shapes used in the plan.
"""
from dataclasses import dataclass, asdict, field


@dataclass
class Lead:
    """Cosmos container "Leads", partition key /email."""
    id: str
    email: str
    company: str
    type: str                      # e.g. "High-Volume Class Action Litigators"
    location: str
    scraped_at: str                # ISO-8601 UTC
    status: str = "uncontacted"    # uncontacted -> contacted | flagged_by_qa
    historical_friction_points: list = field(default_factory=list)
    source_url: str = ""           # public page the lead was found on (audit trail)


@dataclass
class DocumentTemplate:
    """Output of the Legal Document Specialist: a template, not advice for a specific client."""
    title: str
    file_path: str                 # .docx / .pdf location (Blob Storage URL recommended)
    kind: str = ""                 # e.g. "pleading", "NDA", "SaaS agreement"


@dataclass
class TransactionRecord:
    """Cosmos container "Transactions", partition key /customer_email."""
    id: str                        # Stripe checkout session id
    customer_email: str
    amount_paid: float
    fulfillment_status: str = "pending_delivery"

    def to_item(self) -> dict:
        return asdict(self)


@dataclass
class QAResult:
    """JSON the tester agent returns in Office C."""
    passed: bool
    issues_found: list = field(default_factory=list)


@dataclass
class GlobalRevenueState:
    """Cosmos container "GlobalRevenueState", partition key /year_month."""
    year_month: str
    system_status: str = "Active Stable"
    last_processed_transaction_id: str = ""   # shown on the dashboard; no writer in the plan
