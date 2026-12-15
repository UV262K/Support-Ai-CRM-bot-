import json
import os

from dotenv import load_dotenv
from google import genai

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY not found")

client = genai.Client(api_key=api_key)
MODEL = "gemini-3.5-flash-lite"
INTENTS = [
    "DELIVERY_DELAY", "DAMAGED_PRODUCT", "REFUND_REQUEST",
    "PAYMENT_ISSUE", "ORDER_STATUS", "CANCELLATION",
    "ADDRESS_CHANGE", "GENERAL_QUERY", "OTHER",
]


def classify_intent(message: str) -> dict:
    prompt = f"""
Classify the customer's main support intent.
Choose exactly one: {INTENTS}
Return only JSON with keys intent, reason, confidence.
If unclear, use OTHER. Do not answer the customer.
Customer message: {message}
"""
    response = client.models.generate_content(model=MODEL, contents=prompt)
    result = json.loads(response.text)
    if result.get("intent") not in INTENTS:
        raise ValueError("Gemini returned an invalid intent")
    return result
