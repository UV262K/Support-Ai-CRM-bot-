# Fictional in-memory records for workflow demonstration only.
orders = {
    "GOF12345": {
        "order_id": "GOF12345",
        "status": "Delayed",
        "product": "Grocery Essentials Pack",
        "payment_status": "Paid",
        "delivery_status": "In transit",
        "estimated_delivery": "Tomorrow",
    },
    "GOF98765": {
        "order_id": "GOF98765",
        "status": "Delivered",
        "product": "Snacks Combo",
        "payment_status": "Paid",
        "delivery_status": "Delivered",
        "estimated_delivery": "Already delivered",
    },
    "GOF45678": {
        "order_id": "GOF45678",
        "status": "Processing",
        "product": "Beverage Pack",
        "payment_status": "Paid",
        "delivery_status": "Not dispatched",
        "estimated_delivery": "Not available yet",
    },
}


def lookup_order(order_id: str) -> dict:
    order = orders.get(order_id)
    if order is None:
        return {"found": False, "message": "We couldn't find an order with that ID."}
    return {"found": True, "order": order}
