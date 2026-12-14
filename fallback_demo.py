"""fallback_demo.py: let the API retry a declined request elsewhere."""
import anthropic
from dotenv import load_dotenv

MODEL = "claude-opus-5-5"
BETA = "server-side-fallback-2026-07-01"
QUESTION = "Recommend one cosy mystery novel. One sentence."


def ask_with_fallback(client, question, model=MODEL, fallbacks="default"):
    return client.beta.messages.create(
        model=model,
        max_tokens=300,
        output_config={"effort": "low"},
        betas=[BETA],
        fallbacks=fallbacks,
        messages=[{"role": "user", "content": question}],
    )


def describe(response):
    """Who answered, and did anyone decline on the way?"""
    print(f"answered by {response.model}, stop_reason"
          f" {response.stop_reason}")
    for block in response.content:
        if block.type == "fallback":
            print(f"  {block.from_.model} declined,"
                  f" {block.to.model} took over")
        elif block.type == "text":
            print(f"  {block.text}")
    if response.stop_reason == "refusal":
        details = response.stop_details
        print(f"  refused: {details.category}, {details.explanation}")


if __name__ == "__main__":
    load_dotenv()
    client = anthropic.Anthropic()
    info = client.beta.models.retrieve(MODEL, betas=[BETA])
    print(f"{MODEL} may fall back to: {info.allowed_fallback_models}")
    describe(ask_with_fallback(client, QUESTION))
    try:  # Haiku 5.5 has no server-side fallback
        ask_with_fallback(client, QUESTION, "claude-haiku-5-5",
                          [{"model": "claude-sonnet-5-5"}])
    except anthropic.BadRequestError as error:
        print(f"claude-haiku-5-5 with a fallback list: {error.status_code}"
              f" {error.body['error']['message']}")
