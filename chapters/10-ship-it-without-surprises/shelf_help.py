"""shelf_help.py: the whole assistant, end to end, on today's emails."""
from dotenv import load_dotenv

import answer
import safe_bot
import seed
import triage
from costs import LoggedClient, report
from guards import SAFE_REPLY
from reliable import TRY_LATER, log_error, make_client
from samples import DAMAGED, LATE

GIFT_CARD = "Do your gift cards expire? I want to buy one for my dad. Ana"

INBOX = [
    {"customer": "Tom", "text": DAMAGED},
    {"customer": "Priya", "text": LATE},
    {"customer": "Ana", "text": GIFT_CARD},
]

ORDER_PROBLEMS = {"late_delivery", "damaged_item"}


def handle(client, retriever, mail):
    """Triage, then the agent for order problems, the docs for the rest."""
    ticket = triage.triage(client, mail["text"])
    print(f"ticket: {ticket.category}, {ticket.urgency}, {ticket.order_id}")
    if ticket.category in ORDER_PROBLEMS and ticket.order_id:
        return safe_bot.run(client, mail["customer"], mail["text"])
    hits = retriever.search(mail["text"])
    message = answer.ask(client, mail["text"], hits)
    reply, sources = answer.with_citations(message)
    problems = safe_bot.reply_problems(reply, mail["customer"],
                                       mail["text"])
    if problems:
        print(f"  blocked: {problems}")
        return "blocked", SAFE_REPLY
    return "done", reply + "".join(f"\n  [{n}] {source}" for n, source
                                   in enumerate(sources, 1))


def handle_safely(client, retriever, mail):
    """One email = one task. Busy or down: the customer still hears."""
    logged = LoggedClient(client, task="email")
    retriever.client = logged  # the reranker's calls count too
    try:
        return handle(logged, retriever, mail)
    except TRY_LATER as error:
        log_error(error, "answered with SAFE_REPLY, try later")
        return "try later", SAFE_REPLY


if __name__ == "__main__":
    from rag.retrieve import Retriever  # loads the embedding model

    load_dotenv()
    seed.seed()
    client = make_client()
    retriever = Retriever(client)
    for mail in INBOX:
        print(f"=== {mail['customer']}: {' '.join(mail['text'].split())}")
        status, reply = handle_safely(client, retriever, mail)
        print(reply)
        print(f"[{status}]")
    report()
