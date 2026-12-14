"""meter.py: wrap the client and add up tokens and dollars."""
import time

from costs import cost  # one price table for the whole project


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
