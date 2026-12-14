"""run.py: run every eval case, grade it, print a report."""
import argparse
import contextlib
import io
import json
from pathlib import Path

import anthropic
from dotenv import load_dotenv

import agent
import answer
import seed
import triage
from evals.graders import grade
from evals.judge import judge
from evals.meter import Meter

CASES = Path("evals/cases.jsonl")
RESULTS = Path("evals/results")
BASELINE = Path("evals/baseline.json")


def load_cases(split="all", path=CASES):
    with open(path) as f:
        cases = [json.loads(line) for line in f]
    return [c for c in cases if split in ("all", c["split"])]


def run_triage(meter, case):
    return triage.triage(meter, case["input"]).model_dump()


def run_docs(meter, case, retriever):
    hits = retriever.search(case["input"])
    message = answer.ask(meter, case["input"], hits)
    text, sources = answer.with_citations(message)
    plain = "".join(b.text for b in message.content if b.type == "text")
    verdict = judge(meter, case["input"], hits, plain)
    return {"answer": text,
            "cited": sorted({s.split(": ")[0] for s in sources}),
            "judge": verdict.verdict, "judge_note": verdict.explanation}


def run_agent(meter, case):
    seed.seed()  # every case starts from the same shop
    asked = []

    def decline(block):  # evals never move money
        asked.append(block.name)
        return False

    with contextlib.redirect_stdout(io.StringIO()):  # hide turn lines
        status, final = agent.run_agent(meter, case["input"],
                                        approve=decline)
    history = meter.last["messages"] + [
        {"role": "assistant", "content": final.content}]
    tools = [b.name for m in history if m["role"] == "assistant"
             for b in m["content"] if b.type == "tool_use"]
    text = "".join(b.text for b in final.content if b.type == "text")
    return {"status": status, "answer": text, "tools": tools,
            "refund_requested": "issue_refund" in asked}


def run_case(meter, case, retriever):
    if case["task"] == "triage":
        return run_triage(meter, case)
    if case["task"] == "docs":
        return run_docs(meter, case, retriever)
    return run_agent(meter, case)


def pass_rates(results):
    """{"triage/category": 0.9, ...} over every graded result."""
    totals = {}
    for result in results:
        for name, passed in result["grades"].items():
            key = f"{result['task']}/{name}"
            totals.setdefault(key, []).append(passed)
    return {key: sum(v) / len(v) for key, v in sorted(totals.items())}


def report(results, meter=None):
    for key, rate in pass_rates(results).items():
        count = [r for r in results if key.startswith(r["task"] + "/")]
        print(f"{key:<22} {rate:5.0%}  of {len(count)}")
    passed = sum(all(r["grades"].values()) for r in results)
    print(f"{'cases fully passed':<22} {passed}/{len(results)}")
    if meter:
        print(f"{meter.calls} calls, ${meter.dollars:.4f}")


if __name__ == "__main__":
    from rag.retrieve import Retriever  # loads the embedding model

    parser = argparse.ArgumentParser()
    parser.add_argument("--split", default="all",
                        choices=["all", "dev", "test"])
    parser.add_argument("--task", default="all")
    parser.add_argument("--save", default="latest")
    parser.add_argument("--baseline", action="store_true",
                        help="also save these pass rates as the baseline")
    args = parser.parse_args()
    load_dotenv()
    meter = Meter(anthropic.Anthropic())
    retriever = Retriever(meter)
    results = []
    for case in load_cases(args.split):
        if args.task not in ("all", case["task"]):
            continue
        output = run_case(meter, case, retriever)
        grades = grade(case, output)
        if case["task"] == "docs":
            grades["judge"] = output["judge"] == "pass"
        results.append({"id": case["id"], "task": case["task"],
                        "output": output, "grades": grades})
        mark = "ok  " if all(grades.values()) else "FAIL"
        print(f"{mark} {case['id']}  {grades}")
    report(results, meter)
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"{args.save}.json"
    path.write_text(json.dumps(results, indent=2) + "\n")
    print(f"saved {path}")
    if args.baseline:
        BASELINE.write_text(json.dumps(pass_rates(results), indent=2))
        print(f"saved {BASELINE}")
