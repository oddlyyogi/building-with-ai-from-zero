"""runner_demo.py: the same assistant, with the SDK's Tool Runner."""
import json
import sys

import anthropic
from anthropic import beta_tool
from anthropic.lib.tools import ToolError
from dotenv import load_dotenv

import tools
from assistant import MODEL, SYSTEM


@beta_tool
def get_order(order_id: str) -> str:
    """Look up one order by id. Use it whenever an order number appears.

    Args:
        order_id: Order id, like SH-1042
    """
    try:
        return json.dumps(tools.get_order(order_id), sort_keys=True)
    except LookupError as error:
        raise ToolError(str(error))


@beta_tool
def search_books(text: str) -> str:
    """Find books by part of a title or author; returns ids and prices.

    Args:
        text: Part of a title or author
    """
    return json.dumps(tools.search_books(text), sort_keys=True)


@beta_tool
def check_stock(book_id: str) -> str:
    """Count our copies of one book. Needs a book id, like B01.

    Args:
        book_id: Book id, like B01
    """
    try:
        return json.dumps(tools.check_stock(book_id), sort_keys=True)
    except LookupError as error:
        raise ToolError(str(error))


def answer(client, question):
    """The runner calls Claude and our tools until Claude answers."""
    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=1000,
        output_config={"effort": "low"},
        system=SYSTEM,
        tools=[get_order, search_books, check_stock],
        messages=[{"role": "user", "content": question}],
    )
    for message in runner:
        for block in message.content:
            if block.type == "tool_use":
                print(f"  tool {block.name}({block.input})")
    return message


if __name__ == "__main__":
    load_dotenv()
    client = anthropic.Anthropic()
    final = answer(client, sys.argv[1])
    print("".join(b.text for b in final.content if b.type == "text"))
    print(f"[{final.stop_reason}]")
