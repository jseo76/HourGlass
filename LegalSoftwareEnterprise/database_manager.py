"""
Cosmos DB access (Database "AgenticEnterprise").

CORE (implemented): `log_successful_transaction`
STUBS: `get_uncontacted_leads`, `update_lead_status`

Auth uses DefaultAzureCredential (az login locally, managed identity in Azure).
Containers are created lazily on first use rather than at import time, so the
Function App can load without Cosmos being reachable.
"""
import os
from functools import lru_cache

from azure.cosmos import CosmosClient, PartitionKey
from azure.identity import DefaultAzureCredential

DATABASE_NAME = "AgenticEnterprise"


@lru_cache(maxsize=1)
def _containers():
    client = CosmosClient(os.environ["COSMOS_DB_ENDPOINT"], credential=DefaultAzureCredential())
    database = client.create_database_if_not_exists(id=DATABASE_NAME)
    leads = database.create_container_if_not_exists(id="Leads", partition_key=PartitionKey(path="/email"))
    transactions = database.create_container_if_not_exists(
        id="Transactions", partition_key=PartitionKey(path="/customer_email")
    )
    return leads, transactions


def get_uncontacted_leads() -> list:
    """TODO: query Leads: SELECT * FROM c WHERE c.status = 'uncontacted'
    (enable_cross_partition_query=True) and return a list of lead dicts."""
    raise NotImplementedError


def update_lead_status(lead_item: dict, new_status: str) -> None:
    """TODO: set lead_item['status'] = new_status and upsert into Leads."""
    raise NotImplementedError


def log_successful_transaction(customer_email: str, session_id: str, amount: float) -> None:
    """Record a verified Stripe payment (prevents dual-delivery). Document id = Stripe session id.

    Because the id is the session id, a Stripe retry of the same event makes create_item raise a
    conflict error. The webhook then fails before sending a second email (good), but it also
    returns an error, so Stripe keeps retrying. The plan doesn't handle this; consider catching the
    conflict in the webhook and returning 200 without redelivering."""
    _, transactions_container = _containers()
    transaction_record = {
        "id": session_id,
        "customer_email": customer_email,
        "amount_paid": amount,
        "fulfillment_status": "pending_delivery",
    }
    transactions_container.create_item(body=transaction_record)
