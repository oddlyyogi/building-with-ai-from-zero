"""record.py: save real responses for the offline tests (run rarely)."""
from pathlib import Path

import anthropic
from dotenv import load_dotenv

import prompts
import triage
from samples import LATE

OUT = Path("tests/recordings")


def save(name, message):
    (OUT / name).write_text(message.to_json(indent=2) + "\n")
    print("saved", OUT / name)


if __name__ == "__main__":
    load_dotenv()
    client = anthropic.Anthropic()
    OUT.mkdir(parents=True, exist_ok=True)
    reply = prompts.ask(client, prompts.clear_prompt(LATE),
                        system=prompts.SYSTEM)
    save("clear_reply.json", reply)
    save("ticket_late.json", triage.request_ticket(client, LATE))
