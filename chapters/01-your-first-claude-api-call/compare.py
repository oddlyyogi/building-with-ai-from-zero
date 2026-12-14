"""compare.py: the same small prompt on three Claude models."""
import anthropic
from dotenv import load_dotenv

# US dollars per million tokens: (input, output)
# (Haiku 5.5 rates are for prompts up to 100,000 tokens)
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
}
PROMPT = "In one sentence, why do people love secondhand bookshops?"


def run(client, model):
    """Ask one model the prompt and return the Message."""
    return client.messages.create(
        model=model,
        max_tokens=300,
        output_config={"effort": "low"},
        messages=[{"role": "user", "content": PROMPT}],
    )


def cost(model, usage):
    """Dollars for one call, from its token counts."""
    price_in, price_out = PRICES[model]
    return (usage.input_tokens * price_in
            + usage.output_tokens * price_out) / 1_000_000


if __name__ == "__main__":
    load_dotenv()
    client = anthropic.Anthropic()
    for model in PRICES:
        message = run(client, model)
        text = next(b.text for b in message.content
                    if b.type == "text")
        usage = message.usage
        print(f"== {model}")
        print(text)
        print(f"   {usage.input_tokens} in, {usage.output_tokens} out,",
              f"${cost(model, usage):.6f}")
