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

GUIDE = """<guide>
Categories:
- late_delivery: an order has not arrived, is late, or is marked
  delivered but the customer does not have it.
- damaged_item: a book arrived damaged (torn, bent, wet, loose pages),
  misprinted (pages missing, blank or repeated) or it is the wrong
  book. A wrong book is damaged_item, not other.
- book_question: a question about books we sell: titles, authors,
  editions, formats, series, what to read.
- other: everything else, for example accounts, sign-in, payments,
  gift cards, discount codes, ebook downloads and shipping questions.

Urgency:
- high: the customer needs it by a date in the next seven days (a
  birthday, a present, an exam, a meeting), or says this is not their
  first message about the problem.
- normal: something has gone wrong, with no deadline, and it is the
  first message about it.
- low: a question or request where nothing has gone wrong yet.
Anger or exclamation marks alone do not make a ticket high.

Order id:
- Our order ids are SH- followed by four digits. Write them that way
  even if the customer did not: "sh2004" and "SH 2004" are SH-2004.
- If there is no order number in the email, use null. Never invent one.

Summary: one short sentence a colleague can act on, with the order id
and the book title when the email gives them.

Examples:
- "My copy of Tide Lines came with the last chapter missing, order
  sh0977." -> damaged_item, normal, SH-0977.
- "Order SH-0990 was due Monday and my book group meets on Thursday!"
  -> late_delivery, high, SH-0990.
- "Do you sell signed copies?" -> book_question, low, null.
</guide>"""

# Stable instructions first, cached; only the email changes per call.
CACHED_SYSTEM = [{"type": "text", "text": f"{SYSTEM}\n\n{GUIDE}",
                  "cache_control": {"type": "ephemeral"}}]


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


def request_ticket(client, email, model=MODEL, effort="low"):
    """Ask Claude for a Ticket; returns the whole parsed Message."""
    return client.messages.parse(
        model=model,
        max_tokens=1000,
        output_config={"effort": effort},
        system=CACHED_SYSTEM,
        messages=[
            {"role": "user", "content": f"<email>\n{email}\n</email>"}
        ],
        output_format=Ticket,
    )


def triage(client, email, model=MODEL):
    """Return a validated Ticket, or raise if the reply was cut off."""
    message = request_ticket(client, email, model)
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
