from conversation_manager import create_conversation, process_customer_message
from gofig_knowledge_service import answer_gofig_question
from order_service import lookup_order


def get_next_action(conversation: dict, customer_message: str | None = None) -> dict:
    intent = conversation["intent"]
    order_id = conversation.get("order_id")

    if intent in ["DELIVERY_DELAY", "ORDER_STATUS"]:
        if not order_id:
            return {"action": "ASK_ORDER_ID", "message": "Could you please share your order ID?"}
        result = lookup_order(order_id)
        if not result["found"]:
            return {"action": "ORDER_NOT_FOUND", "message": "I couldn't find an order with that ID. Please check it and try again."}
        order = result["order"]
        return {
            "action": "ORDER_LOOKUP_SUCCESS",
            "message": (
                f"I found your order {order['order_id']}.\n"
                f"Product: {order['product']}\n"
                f"Order status: {order['status']}\n"
                f"Payment: {order['payment_status']}\n"
                f"Delivery: {order['delivery_status']}\n"
                f"Estimated delivery: {order['estimated_delivery']}"
            ),
            "order": order,
        }

    if intent == "REFUND_REQUEST":
        if not order_id:
            return {"action": "ASK_ORDER_ID", "message": "Could you please share your order ID so I can help with your refund query?"}
        return {"action": "CHECK_REFUND_ELIGIBILITY", "message": "I have your order ID. The applicable refund policy and order details must be checked before confirming eligibility."}

    if intent == "DAMAGED_PRODUCT":
        if not order_id:
            return {"action": "ASK_ORDER_ID", "message": "I'm sorry your product arrived damaged. Could you please share your order ID?"}
        if not customer_message:
            return {"action": "COLLECT_DAMAGE_DETAILS", "message": "Could you describe the damage and tell me which product was affected?"}
        knowledge = answer_gofig_question(customer_message)
        return {"action": "DAMAGE_POLICY_RESPONSE", "message": knowledge["answer"], "sources": knowledge["sources"]}

    if intent == "PAYMENT_ISSUE":
        if not order_id:
            return {"action": "ASK_ORDER_ID", "message": "Could you please share your order ID so I can help investigate the payment issue?"}
        return {"action": "CHECK_PAYMENT_STATUS", "message": "The payment status must be verified."}

    if intent == "CANCELLATION":
        if not order_id:
            return {"action": "ASK_ORDER_ID", "message": "Could you please share your order ID to help with your cancellation request?"}
        return {"action": "CHECK_CANCELLATION_OPTIONS", "message": "The order status and cancellation rules must be checked before confirming cancellation."}

    if intent == "ADDRESS_CHANGE":
        if not order_id:
            return {"action": "ASK_ORDER_ID", "message": "Could you please share your order ID so I can help with your address change request?"}
        return {"action": "CHECK_ADDRESS_CHANGE_OPTIONS", "message": "The dispatch status must be checked before confirming an address change."}

    if intent == "GENERAL_QUERY":
        if not customer_message:
            return {"action": "ASK_CLARIFICATION", "message": "What would you like to know about Gofig?"}
        result = answer_gofig_question(customer_message)
        return {"action": "KNOWLEDGE_RESPONSE", "message": result["answer"], "sources": result["sources"]}

    return {"action": "HUMAN_ESCALATION", "message": "I'm unable to resolve this confidently. I'll direct your query to the customer support team."}
