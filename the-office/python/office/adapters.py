"""Everything that touches the outside world goes through an adapter.

DRY_RUN=1 (default) writes to the 'outbox' list in data/state.json instead of sending, so a
night's work can be reviewed. Only the wallet and search adapters survive: the wallet is what
Ledger sweeps into, and search is what the research path reads. The outbound/publisher/ads/
payments/notifier adapters were removed with the agents that used them -- every one of those
agents reached the world only through a DryRun stub, so they could not earn anything.
"""
import time
import uuid

from . import store


def _log(kind, payload):
    log = store.get("outbox", [])
    log.append({"t": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": kind, **payload})
    store.put("outbox", log[-1000:])


def _id():
    return "dryrun-" + uuid.uuid4().hex[:10]


class DryRunWallet:
    """Crypto treasury. Replace with Coinbase CDP, Circle, or your own signer.
    Keep the approval gate in ledger.py -- never let an agent call send() directly."""
    def send(self, amount_usd: float, to_address: str, network: str, memo: str = "") -> str:
        tx = _id()
        _log("wallet", {"amount_usd": amount_usd, "to": to_address, "network": network, "memo": memo, "tx": tx})
        return tx


class StubSearch:
    """Web search for the research path. Replace with Bing, Brave, SerpAPI, Tavily..."""
    def search(self, query: str) -> list:
        return []
