"""hello.py: our first call to Claude, and what comes back."""
import anthropic
from dotenv import load_dotenv

MODEL = "claude-haiku-5-5"


def ask(client, question, max_tokens=300):
    """Send one question to Claude and return the whole Message."""
    return client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        output_config={"effort": "low"},
        messages=[{"role": "user", "content": question}],
    )


def show(message):
    """Print the parts of a Message we care about."""
    for block in message.content:
        if block.type == "text":
            print(f"[{block.type}] {block.text}")
        else:
            print(f"[{block.type}]")
    print("stop_reason:", message.stop_reason)
    usage = message.usage
    print("tokens in:", usage.input_tokens, "out:", usage.output_tokens)


if __name__ == "__main__":
    load_dotenv()
    client = anthropic.Anthropic()

    reply = ask(client, "Recommend one cosy mystery novel. One sentence.")
    show(reply)

    print("---")
    short = ask(client, "Describe a good bookshop in 100 words.",
                max_tokens=20)
    show(short)
