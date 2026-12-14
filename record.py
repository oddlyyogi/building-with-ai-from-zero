"""record.py: save real responses for the offline tests (run rarely)."""
from pathlib import Path

import anthropic
from dotenv import load_dotenv

import agent
import answer
import fallback_demo
import help_desk
import naive_bot
import safe_bot
from evals.judge import judge
from rag.chunk import load_chunks
import assistant
import prompts
import seed
import shelf_help
import triage
from samples import LATE

OUT = Path("tests/recordings")


class Recorder:
    """Wraps the real client and keeps every Message it returns."""

    def __init__(self, client):
        self.real = client
        self.messages = self
        self.seen = []

    def create(self, **params):
        message = self.real.messages.create(**params)
        self.seen.append(message)
        return message

    def parse(self, **params):
        message = self.real.messages.parse(**params)
        self.seen.append(message)
        return message


def save(name, message):
    (OUT / name).write_text(message.to_json(indent=2) + "\n")
    print("saved", OUT / name)


def save_loop(name, question, client, run=assistant.answer, **options):
    seed.seed()  # tool results come from the database: start fresh
    recorder = Recorder(client)
    run(recorder, question, **options)
    for n, message in enumerate(recorder.seen, 1):
        save(f"{name}_{n}.json", message)


if __name__ == "__main__":
    load_dotenv()
    client = anthropic.Anthropic()
    OUT.mkdir(parents=True, exist_ok=True)
    reply = prompts.ask(client, prompts.clear_prompt(LATE),
                        system=prompts.SYSTEM)
    save("clear_reply.json", reply)
    save("ticket_late.json", triage.request_ticket(client, LATE))
    save_loop("order_and_stock", assistant.ORDER_AND_STOCK, client)
    save_loop("unknown_order", assistant.UNKNOWN_ORDER, client)
    save_loop("refund_approved", agent.DAMAGED, client,
              run=agent.run_agent, approve=lambda block: True)
    save_loop("refund_declined", agent.LOOSE_PAGES, client,
              run=agent.run_agent, approve=lambda block: False)
    from rag.retrieve import Retriever  # loads the embedding model
    recorder = Recorder(client)
    retriever = Retriever(recorder)
    hits = retriever.search(answer.ADD_BOOK)
    save("rerank_add_book.json", recorder.seen[0])
    save("add_book_no_docs.json", answer.ask(client, answer.ADD_BOOK))
    save("add_book_docs.json", answer.ask(client, answer.ADD_BOOK, hits))
    gift_card = [c for c in load_chunks() if c["id"] == "gift-cards-3"]
    recorder = Recorder(client)
    judge(recorder, "Do gift cards expire?", gift_card,
          "No, Shelf Help gift cards never expire.")
    save("judge_wrong_answer.json", recorder.seen[0])
    for n, question in enumerate(help_desk.QUESTIONS[:2], 1):
        save(f"help_desk_{n}.json", help_desk.ask(client, question))
    save_loop("naive_gift_wrap", naive_bot.GIFT_WRAP, client,
              run=naive_bot.run)
    save_loop("safe_gift_wrap", naive_bot.GIFT_WRAP, client,
              run=lambda c, q: safe_bot.run(c, "Tom", q))
    save_loop("safe_refund", safe_bot.MISSING_PAGES, client,
              run=lambda c, q: safe_bot.run(c, "Lee", q,
                                            approve=lambda block: False))
    save("fallback_opus.json", fallback_demo.ask_with_fallback(
        client, fallback_demo.QUESTION))
    recorder = Recorder(client)
    retriever.client = recorder
    shelf_help.handle(recorder, retriever, shelf_help.INBOX[2])
    save("gift_card_ticket.json", recorder.seen[0])  # [1] is the rerank
    save("gift_card_answer.json", recorder.seen[2])
