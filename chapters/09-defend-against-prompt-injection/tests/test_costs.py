import json
from types import SimpleNamespace

import pytest
from fakes import FakeClient

import costs
import help_desk
import nightly
import triage


def usage(i=0, o=0, write=0, read=0):
    return SimpleNamespace(input_tokens=i, output_tokens=o,
                           cache_creation_input_tokens=write,
                           cache_read_input_tokens=read)


def test_cache_reads_are_a_tenth_on_haiku_a_twentieth_on_opus():
    million = usage(read=1_000_000)
    haiku = costs.cost("claude-haiku-5-5", million)
    opus = costs.cost("claude-opus-5-5", million)
    assert haiku == pytest.approx(0.10 * 0.1)  # input price x 0.1
    assert opus == pytest.approx(4.0 * 0.05)  # input price x 0.05


def test_batch_halves_the_price():
    both = usage(i=1_000_000, o=1_000_000)
    dollars = costs.cost("claude-haiku-5-5", both, batch=True)
    assert dollars == pytest.approx((0.10 + 0.50) / 2)


def test_help_center_is_the_cached_end_of_the_system_prompt():
    rules, pages = help_desk.system_blocks()
    assert rules["text"] == help_desk.SYSTEM
    assert pages["text"].startswith("<help_center>")
    assert pages["cache_control"] == {"type": "ephemeral"}
    assert "cache_control" not in help_desk.system_blocks(cache=False)[1]


def test_second_question_reads_what_the_first_wrote():
    client = FakeClient("help_desk_1.json", "help_desk_2.json")
    first = help_desk.ask(client, help_desk.QUESTIONS[0]).usage
    second = help_desk.ask(client, help_desk.QUESTIONS[1]).usage
    assert first.cache_creation_input_tokens > 512
    assert second.cache_read_input_tokens == (
        first.cache_creation_input_tokens)
    one, two = client.messages.calls
    assert one["system"] == two["system"]  # same prefix, byte for byte


def test_logged_client_writes_one_line_per_call(tmp_path):
    log = tmp_path / "usage.jsonl"
    client = costs.LoggedClient(FakeClient("help_desk_1.json"),
                                task="help-center", path=log)
    help_desk.ask(client, help_desk.QUESTIONS[0])
    [row] = [json.loads(line) for line in log.read_text().splitlines()]
    assert row["task"] == "help-center"
    assert row["write"] > 512 and row["read"] == 0
    assert row["dollars"] > 0


def test_summary_counts_tasks_and_calls():
    rows = [{"task": "agent", "run": "a", "dollars": 0.2},
            {"task": "agent", "run": "a", "dollars": 0.1},
            {"task": "agent", "run": "b", "dollars": 0.3}]
    agent = costs.summary(rows)["agent"]
    assert (agent["runs"], agent["calls"]) == (2, 3)


def test_batch_request_is_the_triage_call_as_json():
    request = nightly.ticket_request({"id": "mail-01", "text": "Hi"})
    assert request["custom_id"] == "mail-01"
    params = request["params"]
    assert params["system"] == triage.CACHED_SYSTEM
    assert params["output_config"]["format"]["type"] == "json_schema"
    assert params["messages"][0]["content"] == "<email>\nHi\n</email>"
    assert "temperature" not in params


def test_batch_results_become_tickets_at_half_price(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # the usage log goes to tmp_path/logs
    text = ('{"category": "other", "urgency": "low", "order_id": null,'
            ' "summary": "Asks about gift cards."}')
    message = SimpleNamespace(
        content=[SimpleNamespace(type="text", text=text)],
        usage=usage(i=40, o=60, read=1060))
    result = SimpleNamespace(custom_id="mail-07", result=SimpleNamespace(
        type="succeeded", message=message))
    batches = SimpleNamespace(results=lambda batch_id: [result])
    client = SimpleNamespace(messages=SimpleNamespace(batches=batches))
    tickets = nightly.collect_tickets(client, SimpleNamespace(id="b1"))
    assert tickets["mail-07"].category == "other"
    row = json.loads((tmp_path / costs.LOG).read_text())
    assert row["batch"] is True
    full = costs.cost("claude-haiku-5-5", message.usage)
    assert row["dollars"] == pytest.approx(full / 2)
