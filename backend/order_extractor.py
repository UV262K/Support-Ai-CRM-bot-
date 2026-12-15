import re


def extract_order_id(message: str) -> str | None:
    match = re.search(r"\bGOF\d+\b", message, re.IGNORECASE)
    return match.group().upper() if match else None
