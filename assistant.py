"""assistant.py: Claude answers with live shop data, via our tools."""
import sys

import anthropic
from dotenv import load_dotenv

from tools import TOOLS, run_tool

MODEL = "claude-haiku-5-5"

SYSTEM = (
    "You are the support assistant for Shelf Help, a small online "
    "bookshop. Use the tools to look up orders and books; never guess "
    "order details or stock. Answer in at most three sentences."
)

ORDER_AND_STOCK = ("Where is my order SH-1042? "
                   "And is Salt and Stars in stock?")
UNKNOWN_ORDER = "Can you check order SH-9999 for me?"


def answer(client, question):
    """Loop: call Claude, run the tools it asks for, until it answers."""
    messages = [{"role": "user", "content": question}]
    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=1000,
            output_config={"effort": "low"},
            system=SYSTEM,
            tools=TOOLS,
            messages=messages,
        )
        if response.stop_reason != "tool_use":
            return response
        messages.append({"role": "assistant", "content": response.content})
        calls = [b for b in response.content if b.type == "tool_use"]
        print(f"Claude asks for {len(calls)} tool call(s):")
        results = []
        for block in calls:
            text, is_error = run_tool(block.name, block.input)
            print(f"  tool {block.name}({block.input}) -> {text}")
            results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": text,
                "is_error": is_error,
            })
        messages.append({"role": "user", "content": results})


if __name__ == "__main__":
    load_dotenv()
    client = anthropic.Anthropic()
    question = sys.argv[1] if len(sys.argv) > 1 else ORDER_AND_STOCK
    final = answer(client, question)
    print("".join(b.text for b in final.content if b.type == "text"))
    print(f"[{final.stop_reason}]")
