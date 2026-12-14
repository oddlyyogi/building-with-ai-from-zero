from fakes import FakeClient

import prompts
from samples import LATE


def test_clear_prompt_puts_each_part_in_tags():
    prompt = prompts.clear_prompt(LATE)
    assert prompt.startswith("<instructions>")
    assert "<examples>" in prompt
    assert prompt.endswith(f"<email>\n{LATE}\n</email>")


def test_clear_reply_follows_the_rules():
    client = FakeClient("clear_reply.json")
    message = prompts.ask(client, prompts.clear_prompt(LATE),
                          system=prompts.SYSTEM)
    text = prompts.text_of(message)
    assert "SH-1042" in text
    assert text.strip().endswith("Shelf Help")
    assert len(text.split()) < 80
    assert "refund" not in text.lower()
    sent = client.messages.calls[0]
    assert sent["system"] == prompts.SYSTEM
    assert sent["output_config"] == {"effort": "low"}
