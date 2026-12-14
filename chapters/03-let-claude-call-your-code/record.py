"""record.py: save real responses for the offline tests (run rarely)."""
from pathlib import Path

import anthropic
from dotenv import load_dotenv

import assistant
import prompts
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


def save(name, message):
    (OUT / name).write_text(message.to_json(indent=2) + "\n")
    print("saved", OUT / name)


def save_loop(name, question, client):
    recorder = Recorder(client)
    assistant.answer(recorder, question)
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
