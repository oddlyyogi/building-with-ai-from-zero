"""prompts.py: a vague prompt versus a clear one, and two effort levels."""
import sys

import anthropic
from dotenv import load_dotenv

from samples import LATE, ORDERS

MODEL = "claude-haiku-5-5"

VAGUE = "Reply to this email:\n\n"

SYSTEM = (
    "You are the support assistant for Shelf Help, a small online "
    "bookshop. You draft replies that a human agent checks and sends."
)

INSTRUCTIONS = """<instructions>
Draft a reply to the customer email in <email>.
- Under 80 words, warm and plain, no lists or headings.
- Mention the order number if the customer gives one.
- Never promise a refund, a discount or a delivery date. Say that a
  person will check the order and reply within one working day.
- Sign off as "Shelf Help".
</instructions>"""

EXAMPLES = """<examples>
<example>
<email>My copy of Tide Lines has a torn cover. Order SH-0977.</email>
<reply>Hi, I'm sorry Tide Lines arrived damaged. A member of our team
will look at order SH-0977 and reply within one working day.
Shelf Help</reply>
</example>
<example>
<email>Do you sell gift cards?</email>
<reply>Hi, thanks for asking! I'll pass your question to our team and
they will reply within one working day. Shelf Help</reply>
</example>
<example>
<email>Where is my parcel?? Order SH-1003. Third email!!</email>
<reply>Hi, I'm sorry you've had to write again. A member of our team
will check order SH-1003 and reply within one working day.
Shelf Help</reply>
</example>
</examples>"""


DEADLINES = (
    ORDERS + "\nWorking days are Monday to Friday. For each order, could"
    " it miss its date in the worst case? One line per order: id, yes/no."
)


def clear_prompt(email):
    """Instructions, examples, then the email, each in its own tags."""
    return f"{INSTRUCTIONS}\n\n{EXAMPLES}\n\n<email>\n{email}\n</email>"


def ask(client, prompt, system="", effort="low"):
    """One call to Claude; returns the whole Message."""
    params = {
        "model": MODEL,
        "max_tokens": 1000,
        "output_config": {"effort": effort},
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        params["system"] = system
    return client.messages.create(**params)


def text_of(message):
    """Join the text blocks; skip thinking blocks."""
    return "".join(b.text for b in message.content if b.type == "text")


def report(message):
    usage = message.usage
    thinking = usage.output_tokens_details.thinking_tokens
    print(text_of(message))
    print(f"[{message.stop_reason}] in: {usage.input_tokens}",
          f"out: {usage.output_tokens} (thinking: {thinking})",
          f"words: {len(text_of(message).split())}")


if __name__ == "__main__":
    load_dotenv()
    client = anthropic.Anthropic()
    mode = sys.argv[1] if len(sys.argv) > 1 else "clear"
    if mode == "vague":
        report(ask(client, VAGUE + LATE))
    elif mode == "clear":
        report(ask(client, clear_prompt(LATE), system=SYSTEM))
    elif mode == "effort":
        for effort in ["low", "medium"]:
            print(f"== effort {effort}")
            report(ask(client, DEADLINES, effort=effort))
    else:
        sys.exit("usage: python prompts.py [vague|clear|effort]")
