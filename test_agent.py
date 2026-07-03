import os
from pprint import pprint

from api_wrapper import configure_logging, create_anthropic_client, create_anthropic_message
from load_env import load_env

load_env()
configure_logging()

api_key = os.getenv("OPENAI_API_KEY")

client = create_anthropic_client(api_key)

message = create_anthropic_message(
    client,
    model="claude-sonnet-4-5",
    thinking={
        "type": "enabled",
        "budget_tokens": 1500,
    },
    max_tokens=2000,
    messages=[
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": "Привет!",
                }
            ],
        }
    ],
)

pprint(message)
