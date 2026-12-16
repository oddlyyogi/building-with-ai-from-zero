import json
from types import SimpleNamespace

from fakes import FakeClient

from evals import graders
from evals.judge import judge
from evals.meter import Meter, cost
from evals.run import BASELINE, RESULTS, load_cases, pass_rates
from rag.chunk import load_chunks


def test_enum_values_match_without_case():
    assert graders.same("Late_Delivery", "late_delivery")
    assert graders.same(None, None)
    assert not graders.same("SH 2013", "SH-2013")


def test_says_any_ignores_case_and_curly_quotes():
    assert graders.says_any("You don’t need to", ["don't need"])
    assert not graders.says_any("Gift cards last a year", ["24 months"])


def test_docs_question_without_a_page_must_cite_nothing():
    case = {"page": None, "facts": ["working day"]}
    output = {"answer": "A person replies within one working day.",
              "cited": ["Preorders"]}
    assert graders.grade_docs(output, case) == {
        "facts": True, "cites_page": False}


def test_cases_cover_every_task_and_split():
    cases = load_cases()
    assert len(cases) == 40
    tasks = {c["task"] for c in cases}
    assert tasks == {"triage", "docs", "agent"}
    assert len(load_cases("test")) == 20


def test_judge_fails_a_wrong_answer():
    client = FakeClient("judge_wrong_answer.json")
    chunk = [c for c in load_chunks() if c["id"] == "gift-cards-3"]
    verdict = judge(client, "Do gift cards expire?", chunk,
                    "No, Shelf Help gift cards never expire.")
    assert verdict.verdict == "fail"
    assert 1 in verdict.broken_rules
    sent = client.messages.calls[0]
    assert sent["thinking"] == {"type": "adaptive"}
    assert "temperature" not in sent


def test_meter_prices_cache_reads_at_a_tenth():
    usage = SimpleNamespace(input_tokens=1000, output_tokens=0,
                            cache_creation_input_tokens=0,
                            cache_read_input_tokens=1000)
    assert cost("claude-haiku-5-5", usage) == (100 + 10) / 1e6
    assert set(Meter(None).__dict__) >= {"calls", "dollars", "seconds"}


def test_no_grader_got_worse_than_the_baseline():
    """The regression gate: re-grade the saved outputs, no API calls."""
    cases = {c["id"]: c for c in load_cases()}
    results = json.loads((RESULTS / "latest.json").read_text())
    for result in results:
        judged = result["grades"].get("judge")  # can't redo offline
        result["grades"] = graders.grade(cases[result["id"]],
                                         result["output"])
        if judged is not None:
            result["grades"]["judge"] = judged
    baseline = json.loads(BASELINE.read_text())
    for key, rate in pass_rates(results).items():
        assert rate >= baseline[key], f"{key} fell to {rate:.0%}"
