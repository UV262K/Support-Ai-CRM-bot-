from order_extractor import extract_order_id

# Prototype-only process-local conversation state.
conversations: dict[str, dict] = {}


def create_conversation(conversation_id: str, intent: str) -> dict:
    conversations[conversation_id] = {
        "intent": intent,
        "order_id": None,
        "issue": "Order not delivered",
        "status": "awaiting_order_id",
    }
    return conversations[conversation_id]


def update_order_id(conversation_id: str, order_id: str) -> dict:
    if conversation_id not in conversations:
        raise ValueError("Conversation not found")
    conversations[conversation_id]["order_id"] = order_id
    conversations[conversation_id]["status"] = "ready_for_order_lookup"
    return conversations[conversation_id]


def process_customer_message(conversation_id: str, message: str) -> dict:
    if conversation_id not in conversations:
        raise ValueError("Conversation not found")
    order_id = extract_order_id(message)
    if order_id:
        return update_order_id(conversation_id, order_id)
    return conversations[conversation_id]
