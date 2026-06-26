# Natural language descriptions of each table and its columns.
# Used as the knowledge base for schema-scoped retrieval.
# Each entry is embedded offline and stored in ChromaDB.
# At query time, only the top-k most relevant tables are injected into the LLM prompt.

SCHEMA_METADATA: dict[str, dict] = {
    "customers": {
        "description": (
            "Stores customer information including their name, delivery address, "
            "and how many times they have raised complaints in the past."
        ),
        "columns": {
            "customer_id": "Unique identifier for each customer.",
            "name": "Full name of the customer.",
            "address": "Primary delivery address of the customer.",
            "complaint_history": "Number of complaints the customer has previously raised.",
        },
        "sql_schema": (
            "customers(customer_id SERIAL PK, name VARCHAR, address TEXT, complaint_history INT)"
        ),
    },
    "riders": {
        "description": (
            "Stores delivery rider profiles including which zone they operate in, "
            "their vehicle type, and their last known location."
        ),
        "columns": {
            "rider_id": "Unique identifier for each rider.",
            "name": "Full name of the rider.",
            "zone": "City zone the rider is assigned to (e.g. DHA, Gulberg, Johar Town).",
            "vehicle_type": "Type of vehicle used by the rider: bike, van, or cycle.",
            "current_location": "Last known location or address of the rider.",
        },
        "sql_schema": (
            "riders(rider_id SERIAL PK, name VARCHAR, zone VARCHAR, vehicle_type VARCHAR, current_location TEXT)"
        ),
    },
    "orders": {
        "description": (
            "Records every customer order with pickup and delivery addresses, "
            "package weight, declared monetary value, and the date the order was placed."
        ),
        "columns": {
            "order_id": "Unique identifier for each order.",
            "customer_id": "Foreign key referencing the customer who placed the order.",
            "pickup_address": "Address from which the package is picked up.",
            "delivery_address": "Destination address for the package.",
            "weight": "Weight of the package in kilograms.",
            "declared_value": "Declared monetary value of the package in PKR.",
            "created_at": "Timestamp when the order was placed.",
        },
        "sql_schema": (
            "orders(order_id SERIAL PK, customer_id INT FK→customers, pickup_address TEXT, "
            "delivery_address TEXT, weight DECIMAL, declared_value DECIMAL, created_at TIMESTAMP)"
        ),
    },
    "routes": {
        "description": (
            "Defines delivery routes assigned to riders, including which zone "
            "the route covers and how many stops it has."
        ),
        "columns": {
            "route_id": "Unique identifier for each route.",
            "zone": "City zone this route covers.",
            "stops": "Number of delivery stops on this route.",
            "rider_id": "Foreign key referencing the rider assigned to this route.",
        },
        "sql_schema": (
            "routes(route_id SERIAL PK, zone VARCHAR, stops INT, rider_id INT FK→riders)"
        ),
    },
    "deliveries": {
        "description": (
            "Tracks the delivery status of each order, which rider handled it, "
            "how many delivery attempts were made, and when the last status update occurred."
        ),
        "columns": {
            "delivery_id": "Unique identifier for each delivery record.",
            "order_id": "Foreign key referencing the order being delivered.",
            "rider_id": "Foreign key referencing the rider handling the delivery.",
            "status": "Current delivery status: pending, in-transit, delivered, failed, or returned.",
            "attempts": "Number of delivery attempts made so far.",
            "updated_at": "Timestamp of the most recent status update.",
        },
        "sql_schema": (
            "deliveries(delivery_id SERIAL PK, order_id INT FK→orders, rider_id INT FK→riders, "
            "status VARCHAR, attempts INT, updated_at TIMESTAMP)"
        ),
    },
    "financials": {
        "description": (
            "Financial records for each order including payment method, cash-on-delivery amount, "
            "rider commission, fuel allowance, and any penalty deductions applied."
        ),
        "columns": {
            "financial_id": "Unique identifier for each financial record.",
            "order_id": "Foreign key referencing the order this record belongs to.",
            "payment_method": "How the customer paid: COD, online, or prepaid.",
            "cod_amount": "Cash collected on delivery. Zero for non-COD orders.",
            "rider_commission": "Commission paid to the rider for this delivery in PKR.",
            "fuel_allowance": "Fuel reimbursement given to the rider in PKR.",
            "penalty_deductions": "Amount deducted from the rider due to penalties in PKR.",
        },
        "sql_schema": (
            "financials(financial_id SERIAL PK, order_id INT FK→orders, payment_method VARCHAR, "
            "cod_amount DECIMAL, rider_commission DECIMAL, fuel_allowance DECIMAL, penalty_deductions DECIMAL)"
        ),
    },
    "incidents": {
        "description": (
            "Records failed or returned delivery incidents, capturing the reason for failure, "
            "whether a reattempt was scheduled, and whether the package was returned to sender."
        ),
        "columns": {
            "incident_id": "Unique identifier for each incident.",
            "delivery_id": "Foreign key referencing the delivery that failed or was returned.",
            "reason": "Reason for failure: no one home, wrong address, refused, or damaged.",
            "reattempt_scheduled": "Whether another delivery attempt has been scheduled.",
            "returned_to_sender": "Whether the package was sent back to the original sender.",
        },
        "sql_schema": (
            "incidents(incident_id SERIAL PK, delivery_id INT FK→deliveries, reason VARCHAR, "
            "reattempt_scheduled BOOLEAN, returned_to_sender BOOLEAN)"
        ),
    },
}
