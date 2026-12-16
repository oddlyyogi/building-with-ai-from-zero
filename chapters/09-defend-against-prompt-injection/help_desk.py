"""help_desk.py: answer from the whole help center, with caching."""
import argparse

import anthropic
from dotenv import load_dotenv

from costs import PRICES, LoggedClient, cost
from rag.context import help_center

MODEL = "claude-haiku-5-5"

SYSTEM = (
    "You are the support assistant for Shelf Help, a small online "
    "bookshop. Answer only from the help center in <help_center>. "
    "If it does not answer the question, say that a person will reply "
    "within one working day. Answer in at most three short sentences."
)

QUESTIONS = [
    "Do gift cards expire?",
    "Can I change the delivery address after I ordered?",
    "My ebook download link does not work. What can I do?",
    "How long does a refund take to reach my bank?",
]


def system_blocks(cache=True):
    """Our rules, then the help center: the same prefix every time."""
    pages = {"type": "text",
             "text": f"<help_center>\n{help_center()}\n</help_center>"}
    if cache:
        pages["cache_control"] = {"type": "ephemeral"}
    return [{"type": "text", "text": SYSTEM}, pages]


def count(client, question, model=MODEL):
    """Tokens this request would send. Free, and nothing is generated."""
    return client.messages.count_tokens(
        model=model,
        system=system_blocks(),
        messages=[{"role": "user", "content": question}],
    ).input_tokens


def ask(client, question, model=MODEL, cache=True):
    return client.messages.create(
        model=model,
        max_tokens=1000,
        output_config={"effort": "low"},
        system=system_blocks(cache),
        messages=[{"role": "user", "content": question}],
    )


def text_of(message):
    return "".join(b.text for b in message.content if b.type == "text")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--count", action="store_true",
                        help="only count the tokens (free)")
    args = parser.parse_args()
    load_dotenv()
    client = anthropic.Anthropic()
    if args.count:
        tokens = count(client, QUESTIONS[0], args.model)
        price = PRICES[args.model][0]
        print(f"{args.model}: {tokens} input tokens,"
              f" ${tokens * price / 1e6:.5f} per call before caching")
        raise SystemExit
    total = 0.0
    for n, question in enumerate(QUESTIONS, 1):
        logged = LoggedClient(client, task="help-center")
        message = ask(logged, question, args.model, not args.no_cache)
        u = message.usage
        dollars = cost(args.model, u)
        total += dollars
        print(f"Q{n} {question}")
        print(f"   {text_of(message).strip()}")
        print(f"   in {u.input_tokens}, cache write"
              f" {u.cache_creation_input_tokens}, cache read"
              f" {u.cache_read_input_tokens}, out {u.output_tokens}"
              f"  ${dollars:.5f}")
    print(f"{len(QUESTIONS)} questions, ${total:.5f}")
