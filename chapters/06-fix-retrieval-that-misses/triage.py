"""triage.py: turn a customer email into a Ticket we can trust."""
import json
import sys
from typing import Literal

import anthropic
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from samples import EMAILS

MODEL = "claude-haiku-5-5"

SYSTEM = (
    "You triage customer emails for Shelf Help, a small online bookshop. "
    "Read the email in <email> and fill in the ticket fields."
)


class Ticket(BaseModel):
    category: Literal[
        "late_delivery", "damaged_item", "book_question", "other"
    ]
    urgency: Literal["low", "normal", "high"]
    order_id: str | None = Field(
        description="The order number, like SH-1042, or null if none"
    )
    summary: str = Field(description="One short sentence for the team")


def naive_ticket(client, email):
    """The fragile way: ask for JSON in words, then hope it parses."""
    message = client.messages.create(
        model=MODEL,
        max_tokens=1000,
        output_config={"effort": "low"},
        system=SYSTEM,
        messages=[{"role": "user", "content": (
            f"<email>\n{email}\n</email>\n\nReturn JSON with category, "
            "urgency, order_id and summary."
        )}],
    )
    text = "".join(b.text for b in message.content if b.type == "text")
    print(text)
    return json.loads(text)


def request_ticket(client, email):
    """Ask Claude for a Ticket; returns the whole parsed Message."""
    return client.messages.parse(
        model=MODEL,
        max_tokens=1000,
        output_config={"effort": "low"},
        system=SYSTEM,
        messages=[
            {"role": "user", "content": f"<email>\n{email}\n</email>"}
        ],
        output_format=Ticket,
    )


def triage(client, email):
    """Return a validated Ticket, or raise if the reply was cut off."""
    message = request_ticket(client, email)
    if message.stop_reason != "end_turn":
        raise ValueError(f"no ticket: stop_reason={message.stop_reason}")
    return message.parsed_output


if __name__ == "__main__":
    load_dotenv()
    client = anthropic.Anthropic()
    if sys.argv[1:] == ["naive"]:
        print(naive_ticket(client, EMAILS[0]))
        sys.exit()
    for email in EMAILS:
        ticket = triage(client, email)
        print(ticket.model_dump_json(indent=2))
