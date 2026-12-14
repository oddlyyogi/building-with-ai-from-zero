"""compare.py: the same 20 triage cases on Haiku, Sonnet and Opus."""
import json

import anthropic
from dotenv import load_dotenv

import triage
from evals.graders import grade
from evals.meter import Meter
from evals.run import RESULTS, load_cases

MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]


def compare(client, model, cases):
    meter = Meter(client)
    passed = 0
    for case in cases:
        ticket = triage.triage(meter, case["input"], model=model)
        passed += all(grade(case, ticket.model_dump()).values())
    return {"model": model, "accuracy": passed / len(cases),
            "dollars": meter.dollars,
            "seconds_per_case": meter.seconds / len(cases)}


if __name__ == "__main__":
    load_dotenv()
    client = anthropic.Anthropic()
    cases = [c for c in load_cases() if c["task"] == "triage"]
    rows = [compare(client, model, cases) for model in MODELS]
    print(f"{len(cases)} cases     accuracy   cost     latency")
    for row in rows:
        print(f"{row['model']:<18} {row['accuracy']:5.0%}"
              f"   ${row['dollars']:.4f}   {row['seconds_per_case']:.1f}s")
    (RESULTS / "compare.json").write_text(json.dumps(rows, indent=2))
