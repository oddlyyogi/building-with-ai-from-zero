"""nightly.py: triage the day's stored emails in one cheap batch."""
import argparse
import json
from collections import Counter
from pathlib import Path

import anthropic
from dotenv import load_dotenv

import triage
from costs import LoggedClient, log_usage
from rag.context import run_batch

INBOX = Path("data/inbox.jsonl")
TICKETS = Path("logs/tickets.jsonl")

# The same JSON schema messages.parse sends for a Ticket.
TICKET_FORMAT = {"type": "json_schema",
                 "schema": anthropic.transform_schema(triage.Ticket)}


def load_inbox(path=INBOX):
    with open(path) as f:
        return [json.loads(line) for line in f]


def ticket_request(mail):
    """One batch request: the triage call, written out as plain JSON."""
    return {
        "custom_id": mail["id"],
        "params": {
            "model": triage.MODEL,
            "max_tokens": 1000,
            "output_config": {"effort": "low", "format": TICKET_FORMAT},
            "system": triage.CACHED_SYSTEM,
            "messages": [{"role": "user",
                          "content": f"<email>\n{mail['text']}\n</email>"}],
        },
    }


def collect_tickets(client, batch):
    """Validate every result as a Ticket and log its usage at batch price."""
    tickets = {}
    for result in client.messages.batches.results(batch.id):
        if result.result.type != "succeeded":
            print(f"{result.custom_id}: {result.result.type}")
            continue
        message = result.result.message
        log_usage("nightly-triage", result.custom_id, triage.MODEL,
                  message.usage, batch=True)
        text = "".join(b.text for b in message.content if b.type == "text")
        tickets[result.custom_id] = triage.Ticket.model_validate_json(text)
    return dict(sorted(tickets.items()))


def triage_now(client, inbox):
    """The same emails, one call each, while we wait: full price."""
    tickets = {}
    for mail in inbox:
        logged = LoggedClient(client, task="triage-now")
        tickets[mail["id"]] = triage.triage(logged, mail["text"])
    return tickets


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--now", action="store_true",
                        help="no batch: one call per email")
    args = parser.parse_args()
    load_dotenv()
    client = anthropic.Anthropic()
    inbox = load_inbox()
    if args.now:
        tickets = triage_now(client, inbox)
    else:
        batch = run_batch(client, [ticket_request(m) for m in inbox])
        tickets = collect_tickets(client, batch)
    with open(TICKETS, "w") as f:
        for mail_id, ticket in tickets.items():
            f.write(json.dumps({"id": mail_id, **ticket.model_dump()}) + "\n")
    print(f"{len(tickets)} tickets saved to {TICKETS}")
    print(Counter(t.category for t in tickets.values()).most_common())
    print(Counter(t.urgency for t in tickets.values()).most_common())
