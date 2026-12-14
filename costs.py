"""costs.py: log what every call cost, then report it per task."""
import json
import uuid
from pathlib import Path

LOG = Path("logs/usage.jsonl")

# $ per million tokens: input, output, cache write (5 min), cache read
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50, 0.125, 0.01),
    "claude-sonnet-5-5": (2.0, 10.0, 2.5, 0.10),
    "claude-opus-5-5": (4.0, 20.0, 5.0, 0.20),
}
BATCH = 0.5  # the Batch API halves every price


def cost(model, usage, batch=False):
    price_in, price_out, price_write, price_read = PRICES[model]
    dollars = (usage.input_tokens * price_in
               + usage.output_tokens * price_out
               + (usage.cache_creation_input_tokens or 0) * price_write
               + (usage.cache_read_input_tokens or 0) * price_read) / 1e6
    return dollars * BATCH if batch else dollars


def log_usage(task, run, model, usage, batch=False, path=LOG,
              request_id=None):
    """Append one line per call to the usage log."""
    row = {"task": task, "run": run, "model": model,
           "request_id": request_id,
           "in": usage.input_tokens,
           "write": usage.cache_creation_input_tokens or 0,
           "read": usage.cache_read_input_tokens or 0,
           "out": usage.output_tokens, "batch": batch,
           "dollars": round(cost(model, usage, batch), 8)}
    path.parent.mkdir(exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(row) + "\n")
    return row


class LoggedClient:
    """Looks like a client; logs the usage of every call of one task."""

    def __init__(self, client, task, path=LOG):
        self.real = client
        self.messages = self
        self.task, self.path = task, path
        self.run = uuid.uuid4().hex[:8]  # one id per completed task

    def _log(self, params, message):
        log_usage(self.task, self.run, params["model"], message.usage,
                  path=self.path,
                  request_id=getattr(message, "_request_id", None))
        return message

    def create(self, **params):
        return self._log(params, self.real.messages.create(**params))

    def parse(self, **params):
        return self._log(params, self.real.messages.parse(**params))


def summary(rows):
    """{task: {"runs", "calls", "dollars"}} from the log rows."""
    tasks = {}
    for row in rows:
        t = tasks.setdefault(row["task"],
                             {"runs": set(), "calls": 0, "dollars": 0.0})
        t["runs"].add(row["run"])
        t["calls"] += 1
        t["dollars"] += row["dollars"]
    for t in tasks.values():
        t["runs"] = len(t["runs"])
    return tasks


def report(path=LOG):
    rows = [json.loads(line) for line in open(path)]
    print(f"{'task':<16} {'tasks':>5} {'calls':>5} {'total':>9}"
          f" {'per call':>9} {'per task':>9}")
    for name, t in summary(rows).items():
        print(f"{name:<16} {t['runs']:>5} {t['calls']:>5}"
              f" ${t['dollars']:>8.5f} ${t['dollars'] / t['calls']:>8.5f}"
              f" ${t['dollars'] / t['runs']:>8.5f}")
    total = sum(row["dollars"] for row in rows)
    print(f"{len(rows)} calls, ${total:.5f}")


if __name__ == "__main__":
    report()
