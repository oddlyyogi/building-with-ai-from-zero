"""fakes.py: a tiny stand-in for anthropic.Anthropic in tests."""
from pathlib import Path

from anthropic.types import Message, ParsedMessage

RECORDINGS = Path(__file__).parent / "recordings"


class FakeMessages:
    def __init__(self, names):
        self.names = list(names)
        self.calls = []

    def _next(self):
        return (RECORDINGS / self.names.pop(0)).read_text()

    def create(self, **params):
        self.calls.append(params)
        return Message.model_validate_json(self._next())

    def parse(self, *, output_format, **params):
        self.calls.append(params)
        message = ParsedMessage.model_validate_json(self._next())
        for block in message.content:
            if block.type == "text":
                block.parsed_output = output_format.model_validate_json(
                    block.text
                )
        return message


class FakeClient:
    """Returns recorded responses, in order. No key, no network."""

    def __init__(self, *names):
        self.messages = FakeMessages(names)
