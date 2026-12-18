"""A chat in the terminal that plays the part of the messaging platform.

With the server running: python demo/chat.py
"""

import os
from uuid import uuid4

import httpx
from dotenv import load_dotenv

WEBHOOK_URL = "http://127.0.0.1:8080/webhooks/messages"
MODEL_TIMEOUT_SECONDS = 180


def main() -> None:
    load_dotenv()
    headers = {"X-Webhook-Token": os.environ["WEBHOOK_TOKEN"]}
    conversation_id = str(uuid4())
    while text := input("You: ").strip():
        message = {
            "message_id": str(uuid4()),
            "conversation_id": conversation_id,
            "text": text,
        }
        response = httpx.post(
            WEBHOOK_URL, json=message, headers=headers, timeout=MODEL_TIMEOUT_SECONDS
        )
        print(f"Bot: {response.json().get('reply', response.text)}\n")


if __name__ == "__main__":
    main()
