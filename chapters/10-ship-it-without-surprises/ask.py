"""ask.py: ask Claude a question from the terminal, streamed."""
import sys

import anthropic
from dotenv import load_dotenv

MODEL = "claude-haiku-5-5"


def stream_answer(client, question, max_tokens=400):
    """Print the answer as it arrives and return the final Message."""
    with client.messages.stream(
        model=MODEL,
        max_tokens=max_tokens,
        output_config={"effort": "low"},
        messages=[{"role": "user", "content": question}],
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
        message = stream.get_final_message()
    print()
    return message


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('usage: python ask.py "your question"')
    load_dotenv()
    client = anthropic.Anthropic()
    message = stream_answer(client, sys.argv[1])
    usage = message.usage
    print(f"[{message.stop_reason}] {usage.input_tokens} tokens in,",
          f"{usage.output_tokens} tokens out")
