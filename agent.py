"""agent.py: a support agent that finishes, stops safely, asks first."""
import argparse
import json

import anthropic
from dotenv import load_dotenv

from costs import LoggedClient
from tools import AGENT_TOOLS, RISKY, run_tool

MODEL = "claude-haiku-5-5"

POLICIES = """You are the support agent for Shelf Help, a small online
bookshop that sells new books and ships them by courier.

<how_to_work>
- Use the tools to look up orders, books and stock. Never guess an
  order's status, a date, a price or a stock level.
- Keep working until everything the customer asked for is done or you
  are sure it cannot be done with your tools. Then stop and answer.
- Ask the customer a question only when you cannot go on without the
  answer, for example when they gave no order number.
- Answer in at most four short sentences, in plain words, no lists.
</how_to_work>

<delivery_policy>
- Orders are posted within two working days and the courier takes
  two to seven working days. Working days are Monday to Friday.
- An order with status "processing" has not left the shop yet.
- An order with status "shipped" is with the courier. If its expected
  date has not passed, tell the customer the expected date. If it has
  passed, say a person will chase the courier within one working day.
- We cannot change the address of an order that has shipped.
</delivery_policy>

<refund_policy>
- Refunds are only for delivered orders whose book arrived damaged,
  misprinted or was the wrong book. Use issue_refund for these.
- issue_refund refunds the full book price. Postage is not refunded.
- A person approves every refund. If the refund is not approved, tell
  the customer that a person will review the request and reply within
  one working day. Never say a refund was made unless issue_refund
  returned a result without an error.
- Late orders are not refunded while they are with the courier. After
  fifteen working days without delivery a person decides.
- Each order can be refunded once.
</refund_policy>

<tone>
- Be warm and direct. Apologise once when something went wrong.
- Never blame the courier or the customer.
- Never promise discounts, gifts or delivery dates you did not read
  from the tools.
- Sign off as "Shelf Help".
</tone>"""

DAMAGED = ("Hi, this is Tom. My order SH-1077 arrived today with a "
           "ripped cover and loose pages. Can I get a refund?")
LOOSE_PAGES = ("Hello, order SH-1077 came with three loose pages. "
               "I'd like my money back please.")
LATE = "Where is my order SH-1042? It was due on the 10th."

# The stable prefix (tools, then this system block) is cached.
SYSTEM = [{"type": "text", "text": POLICIES,
           "cache_control": {"type": "ephemeral"}}]


def ask_human(block):
    """Show the risky call and wait for a typed y or n."""
    args = json.dumps(block.input, sort_keys=True)
    answer = input(f"Allow {block.name}({args})? [y/n] ")
    return answer.strip().lower() == "y"


def handle(block, approve):
    """Run one tool call, asking a person first for risky tools."""
    if block.name in RISKY and not approve(block):
        text = "Not approved by staff. A person will review it."
        is_error = True
    else:
        text, is_error = run_tool(block.name, block.input)
    print(f"  tool {block.name} -> {text}")
    return {"type": "tool_result", "tool_use_id": block.id,
            "content": text, "is_error": is_error}


def run_agent(client, question, approve=ask_human, max_turns=6):
    """Loop until Claude finishes, stops, or runs out of turns."""
    messages = [{"role": "user", "content": question}]
    for turn in range(1, max_turns + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=1000,
            output_config={"effort": "low"},
            system=SYSTEM,
            tools=AGENT_TOOLS,
            messages=messages,
        )
        u = response.usage
        print(f"turn {turn}: {response.stop_reason}, in {u.input_tokens},"
              f" cache write {u.cache_creation_input_tokens},"
              f" cache read {u.cache_read_input_tokens},"
              f" out {u.output_tokens}")
        if response.stop_reason == "end_turn":
            return "done", response
        if response.stop_reason != "tool_use":
            return response.stop_reason, response
        if turn == max_turns:
            break  # no turns left: don't run tools nobody will read
        messages.append({"role": "assistant", "content": response.content})
        results = [handle(block, approve) for block in response.content
                   if block.type == "tool_use"]
        messages.append({"role": "user", "content": results})
    return "out of turns", response


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="?", default=DAMAGED)
    parser.add_argument("--max-turns", type=int, default=6)
    args = parser.parse_args()
    load_dotenv()
    client = LoggedClient(anthropic.Anthropic(), task="agent")
    status, final = run_agent(client, args.question,
                              max_turns=args.max_turns)
    print("".join(b.text for b in final.content if b.type == "text"))
    print(f"[{status}]")
