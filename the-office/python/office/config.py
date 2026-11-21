import json
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent          # python/
load_dotenv(ROOT / ".env")

HTML_DIR = ROOT.parent / "html"
DATA = Path(os.getenv("OFFICE_DATA", ROOT / "data"))
TEMPLATES = Path(os.getenv("OFFICE_TEMPLATES", ROOT / "data" / "templates"))
WORKSPACE = Path(os.getenv("OFFICE_WORKSPACE", ROOT / "workspace"))
PLUGINS_DIR = Path(os.getenv("OFFICE_PLUGINS", ROOT / "plugins"))          # drop-in plugins (plugin.json each)
AGENTS_DIR = Path(os.getenv("OFFICE_AGENTS_DIR", ROOT / "agents.d"))       # agents defined as JSON/YAML files

OPENAI_MODEL = os.getenv("OFFICE_MODEL", "gpt-4.1")
DRY_RUN = os.getenv("DRY_RUN", "1") == "1"

# The Office — money
TREASURY_WALLET = os.getenv("TREASURY_WALLET", "")
TREASURY_NETWORK = os.getenv("TREASURY_NETWORK", "base")
SWEEP_AUTO_APPROVE_USD = float(os.getenv("SWEEP_AUTO_APPROVE_USD", "2500"))

# Coinbase Business: crypto checkout links on invoices (optional; empty = skipped, no error)
COINBASE_BUSINESS_KEY_NAME = os.getenv("COINBASE_BUSINESS_KEY_NAME", "")
COINBASE_BUSINESS_KEY_SECRET = os.getenv("COINBASE_BUSINESS_KEY_SECRET", "").replace("\\n", "\n")
COINBASE_BUSINESS_WEBHOOK_SECRET = os.getenv("COINBASE_BUSINESS_WEBHOOK_SECRET", "")

# The Lobby — marketing & customer service
AD_AUTO_APPROVE_USD = float(os.getenv("AD_AUTO_APPROVE_USD", "250"))      # new ad budgets above this need the password
REFUND_AUTO_USD = float(os.getenv("REFUND_AUTO_USD", "100"))              # refunds above this go to the owner
DISCOUNT_MAX_AUTO_PCT = float(os.getenv("DISCOUNT_MAX_AUTO_PCT", "25"))   # retention discounts above this need the password
SUPPORT_SLA_MIN = int(os.getenv("SUPPORT_SLA_MIN", "15"))                  # first-reply target in minutes
BRIEFING_HOUR = int(os.getenv("BRIEFING_HOUR", "7"))                       # local hour for the morning briefing

# USD per 1M tokens (input, output). Used to charge agents' spend limits. Update to current pricing.
PRICES = {
    "gpt-4.1": (2.00, 8.00),
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    # Gemini pricing (USD per 1M input/output tokens)
    "gemini-2.5-pro": (1.25, 5.00),
    "gemini-2.5-flash": (0.30, 1.20),
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-1.5-pro": (1.25, 5.00),
    "gemini-1.5-flash": (0.075, 0.30),
}


def model_price(model: str) -> tuple[float, float]:
    """USD per 1M input/output tokens, with optional environment-only overrides."""
    raw = os.getenv("OFFICE_MODEL_PRICES", "")
    if raw:
        try:
            prices = json.loads(raw)
            value = prices.get(model)
            if isinstance(value, list) and len(value) == 2:
                return float(value[0]), float(value[1])
        except (ValueError, TypeError, json.JSONDecodeError):
            raise ValueError("OFFICE_MODEL_PRICES must be JSON mapping model ids to [input, output]")
    return PRICES.get(model, (0.0, 0.0))


def owner_password_hash() -> str:
    """The owner password hash lives in data/owner.json (written by 'python run.py set-password')."""
    f = DATA / "owner.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8")).get("password_hash", "")
    return ""
