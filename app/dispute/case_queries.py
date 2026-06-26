"""
Fixed parameterized SQL queries for the dispute case builder.

All queries use %s placeholders — no string interpolation ever.
Executed as the read-only nl_agent user via execute_params().
"""

# Fetch the order and its customer in a single join
ORDER_WITH_CUSTOMER = """
SELECT
    o.order_id,
    o.pickup_address,
    o.delivery_address,
    o.weight,
    o.declared_value,
    o.created_at,
    c.customer_id,
    c.name        AS customer_name,
    c.address     AS customer_address,
    c.complaint_history
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_id = %s
"""

# All delivery attempts for this order
DELIVERIES_FOR_ORDER = """
SELECT
    d.delivery_id,
    d.status,
    d.attempts,
    d.updated_at,
    r.name        AS rider_name,
    r.zone        AS rider_zone,
    r.vehicle_type
FROM deliveries d
JOIN riders r ON d.rider_id = r.rider_id
WHERE d.order_id = %s
ORDER BY d.updated_at ASC
"""

# All incidents linked to deliveries for this order
INCIDENTS_FOR_ORDER = """
SELECT
    i.incident_id,
    i.reason,
    i.reattempt_scheduled,
    i.returned_to_sender,
    d.delivery_id,
    d.status      AS delivery_status
FROM incidents i
JOIN deliveries d ON i.delivery_id = d.delivery_id
WHERE d.order_id = %s
"""

# Financial record for this order
FINANCIALS_FOR_ORDER = """
SELECT
    f.payment_method,
    f.cod_amount,
    f.rider_commission,
    f.fuel_allowance,
    f.penalty_deductions
FROM financials f
WHERE f.order_id = %s
"""

# Resolve a customer name to recent orders (disambiguation fallback)
ORDERS_BY_CUSTOMER_NAME = """
SELECT
    o.order_id,
    o.created_at,
    o.delivery_address,
    c.name AS customer_name
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE LOWER(c.name) LIKE LOWER(%s)
ORDER BY o.created_at DESC
LIMIT 5
"""
