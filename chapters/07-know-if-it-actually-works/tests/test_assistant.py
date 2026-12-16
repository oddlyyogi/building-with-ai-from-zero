from fakes import FakeClient

import assistant


def recordings(name, count):
    return [f"{name}_{n}.json" for n in range(1, count + 1)]


def test_parallel_results_go_back_in_one_message(shop_db):
    client = FakeClient(*recordings("order_and_stock", 3))
    final = assistant.answer(client, assistant.ORDER_AND_STOCK)
    assert final.stop_reason == "end_turn"
    sent = client.messages.calls[-1]["messages"]
    # user, assistant (2 tool_use), user (2 results), assistant, user
    assert [m["role"] for m in sent] == [
        "user", "assistant", "user", "assistant", "user"]
    first_results = sent[2]["content"]
    assert [r["type"] for r in first_results] == ["tool_result"] * 2
    tool_ids = [b.id for b in sent[1]["content"] if b.type == "tool_use"]
    assert [r["tool_use_id"] for r in first_results] == tool_ids


def test_unknown_order_is_sent_back_as_an_error(shop_db):
    client = FakeClient(*recordings("unknown_order", 2))
    final = assistant.answer(client, assistant.UNKNOWN_ORDER)
    result = client.messages.calls[-1]["messages"][2]["content"][0]
    assert result["is_error"] is True
    assert "SH-9999" in "".join(b.text for b in final.content
                                if b.type == "text")
