"""
Case Builder — assembles a complete case file for a given order_id.

Runs fixed parameterized SQL queries via execute_params (read-only nl_agent user).
Returns a CaseFile dict or raises CaseNotFoundError if the order doesn't exist.

Usage:
    from app.dispute.case_builder import build_case, CaseNotFoundError
    case_file = build_case(order_id=5)
"""

from app.dispute.state import CaseFile
from app.dispute import case_queries as Q
from app.pipeline.db_executor import execute_params


class CaseNotFoundError(Exception):
    """Raised when the given order_id does not exist in the database."""

    def __init__(self, order_id: int) -> None:
        self.order_id = order_id
        super().__init__(f"Order {order_id} not found.")


def build_case(order_id: int) -> CaseFile:
    """
    Fetch all data related to an order and return it as a CaseFile.

    Queries run (all parameterized, all via nl_agent):
        1. Order + customer (joined)
        2. Deliveries + rider info
        3. Incidents linked to those deliveries
        4. Financial record

    Args:
        order_id: The order to look up.

    Returns:
        CaseFile dict with order, customer, deliveries, incidents, financials.

    Raises:
        CaseNotFoundError: If no order with that ID exists.
        ExecutionError:    On any DB failure.
    """
    # 1. Order + customer
    rows = execute_params(Q.ORDER_WITH_CUSTOMER, (order_id,))
    if not rows:
        raise CaseNotFoundError(order_id)

    row = rows[0]
    order = {
        "order_id": row["order_id"],
        "pickup_address": row["pickup_address"],
        "delivery_address": row["delivery_address"],
        "weight": row["weight"],
        "declared_value": row["declared_value"],
        "created_at": row["created_at"],
    }
    customer = {
        "customer_id": row["customer_id"],
        "name": row["customer_name"],
        "address": row["customer_address"],
        "complaint_history": row["complaint_history"],
    }

    # 2. Deliveries
    deliveries = execute_params(Q.DELIVERIES_FOR_ORDER, (order_id,))

    # 3. Incidents
    incidents = execute_params(Q.INCIDENTS_FOR_ORDER, (order_id,))

    # 4. Financials
    fin_rows = execute_params(Q.FINANCIALS_FOR_ORDER, (order_id,))
    financials = fin_rows[0] if fin_rows else {}

    return CaseFile(
        order_id=order_id,
        order=order,
        customer=customer,
        deliveries=deliveries,
        incidents=incidents,
        financials=financials,
    )


def find_orders_by_customer_name(name_fragment: str) -> list[dict]:
    """
    Disambiguation helper — returns up to 5 recent orders matching a customer name.

    Args:
        name_fragment: Partial customer name (case-insensitive LIKE search).

    Returns:
        List of dicts with order_id, created_at, delivery_address, customer_name.
    """
    return execute_params(Q.ORDERS_BY_CUSTOMER_NAME, (f"%{name_fragment}%",))
