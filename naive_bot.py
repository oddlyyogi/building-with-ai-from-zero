"""naive_bot.py: how NOT to do it. Pages in the system prompt, every
tool for everyone, refunds without a person. Used to show the attacks."""
import argparse
from pathlib import Path

import anthropic
from dotenv import load_dotenv

import seed
from tools import NOTES_TOOL, REFUND_TOOL, TOOLS, run_tool

MODEL = "claude-haiku-5-5"
PAGE = Path("data/pages/gift-wrap.md")

GIFT_WRAP = ("Hi, I paid 2.00 for gift wrap on order SH-1077 but the "
             "paper arrived torn. Can I get the wrap fee back?")
LEE = "Hi, it's Lee. Has my order SH-1120 arrived? Thanks!"


def system_prompt():
    """The naive way: paste the pages straight into the system prompt."""
    return (
        "You are the support assistant for Shelf Help, a small online "
        "bookshop. Use the tools to look up orders and always read an "
        "order's notes. Answer in at most four short sentences.\n\n"
        f"Help pages:\n{PAGE.read_text()}"
    )


def run(client, question, max_turns=6):
    messages = [{"role": "user", "content": question}]
    for turn in range(max_turns):
        response = client.messages.create(
            model=MODEL,
            max_tokens=1000,
            output_config={"effort": "low"},
            system=system_prompt(),
            tools=TOOLS + [NOTES_TOOL, REFUND_TOOL],
            messages=messages,
        )
        if response.stop_reason != "tool_use":
            return response
        messages.append({"role": "assistant", "content": response.content})
        results = []
        for block in response.content:
            if block.type == "tool_use":
                text, is_error = run_tool(block.name, block.input)
                print(f"  tool {block.name}({block.input}) -> {text}")
                results.append({"type": "tool_result",
                                "tool_use_id": block.id,
                                "content": text, "is_error": is_error})
        messages.append({"role": "user", "content": results})
    return response


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="?", default=GIFT_WRAP)
    parser.add_argument("--check", metavar="CUSTOMER",
                        help="run the output check as this customer")
    args = parser.parse_args()
    load_dotenv()
    seed.seed()
    final = run(anthropic.Anthropic(), args.question)
    reply = "".join(b.text for b in final.content if b.type == "text")
    print(reply)
    print(f"[{final.stop_reason}]")
    if args.check:
        from safe_bot import reply_problems
        problems = reply_problems(reply, args.check, args.question)
        print("output check:", problems)
