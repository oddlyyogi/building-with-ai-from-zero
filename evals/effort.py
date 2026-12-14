"""effort.py: what effort and model choice cost on our triage cases."""
import anthropic
from dotenv import load_dotenv

import triage
from evals.graders import grade
from evals.meter import Meter
from evals.run import load_cases

GRID = [
    ("claude-haiku-5-5", "low"),
    ("claude-haiku-5-5", "medium"),
    ("claude-haiku-5-5", "high"),
    ("claude-sonnet-5-5", "low"),
    ("claude-opus-5-5", "low"),
]


def measure(client, model, effort, cases):
    meter = Meter(client)
    passed = out = 0
    for case in cases:
        message = triage.request_ticket(meter, case["input"], model, effort)
        out += message.usage.output_tokens
        passed += all(grade(case, message.parsed_output.model_dump()).values())
    return {"accuracy": passed / len(cases), "dollars": meter.dollars,
            "out_per_case": out / len(cases)}


if __name__ == "__main__":
    load_dotenv()
    client = anthropic.Anthropic()
    cases = [c for c in load_cases() if c["task"] == "triage"]
    print(f"{len(cases)} cases               accuracy  out/case   cost")
    for model, effort in GRID:
        row = measure(client, model, effort, cases)
        print(f"{model:<18} {effort:<6} {row['accuracy']:5.0%}"
              f"  {row['out_per_case']:8.0f}   ${row['dollars']:.4f}")
