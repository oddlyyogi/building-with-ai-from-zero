from fakes import FakeClient

import agent
import tools


def recordings(name, count):
    return [f"{name}_{n}.json" for n in range(1, count + 1)]


def refunds():
    return tools.query("SELECT order_id, amount FROM refunds", ())


def test_approved_refund_runs_and_finishes(shop_db):
    client = FakeClient(*recordings("refund_approved", 3))
    asked = []
    status, final = agent.run_agent(
        client, agent.DAMAGED, approve=lambda b: asked.append(b) or True)
    assert status == "done"
    assert [b.name for b in asked] == ["issue_refund"]
    assert refunds() == [{"order_id": "SH-1077", "amount": 9.5}]


def test_declined_refund_never_runs(shop_db):
    client = FakeClient(*recordings("refund_declined", 3))
    status, final = agent.run_agent(client, agent.LOOSE_PAGES,
                                    approve=lambda b: False)
    assert status == "done"
    assert refunds() == []
    result = client.messages.calls[-1]["messages"][-1]["content"][0]
    assert result["is_error"] is True


def test_turn_limit_stops_before_running_tools(shop_db):
    client = FakeClient("refund_approved_1.json")
    status, final = agent.run_agent(client, agent.DAMAGED,
                                    approve=lambda b: True, max_turns=1)
    assert status == "out of turns"
    assert final.stop_reason == "tool_use"
    assert len(client.messages.calls) == 1


def test_stable_prefix_is_marked_for_caching():
    assert agent.SYSTEM[-1]["cache_control"] == {"type": "ephemeral"}


def test_cache_is_written_then_read():
    client = FakeClient(*recordings("refund_approved", 2))
    first = client.messages.create().usage
    second = client.messages.create().usage
    assert first.cache_creation_input_tokens > 512
    assert second.cache_read_input_tokens == (
        first.cache_creation_input_tokens)
