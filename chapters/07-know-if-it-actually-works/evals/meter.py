"""meter.py: wrap the client and add up tokens and dollars."""
import time

# $ per million tokens: input, output, cache write (5 min), cache read
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50, 0.125, 0.01),
    "claude-sonnet-5-5": (2.0, 10.0, 2.5, 0.10),
    "claude-opus-5-5": (4.0, 20.0, 5.0, 0.20),
}


def cost(model, usage):
    price_in, price_out, price_write, price_read = PRICES[model]
    return (usage.input_tokens * price_in
            + usage.output_tokens * price_out
            + (usage.cache_creation_input_tokens or 0) * price_write
            + (usage.cache_read_input_tokens or 0) * price_read) / 1e6


class Meter:
    """Looks like a client; counts every call that goes through it."""

    def __init__(self, client):
        self.real = client
        self.messages = self
        self.calls, self.dollars, self.seconds = 0, 0.0, 0.0
        self.last = {}  # the last request we sent

    def _track(self, method, params):
        self.last = params
        start = time.perf_counter()
        message = method(**params)
        self.seconds += time.perf_counter() - start
        self.calls += 1
        self.dollars += cost(params["model"], message.usage)
        return message

    def create(self, **params):
        return self._track(self.real.messages.create, params)

    def parse(self, **params):
        return self._track(self.real.messages.parse, params)
