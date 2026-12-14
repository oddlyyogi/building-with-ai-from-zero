import json

import pytest
from anthropic.lib.tools import ToolError

import runner_demo
import tools


def test_get_order(shop_db):
    assert tools.get_order("SH-1042")["status"] == "shipped"


def test_unknown_order_is_an_error_for_claude(shop_db):
    text, is_error = tools.run_tool("get_order", {"order_id": "SH-9999"})
    assert is_error
    assert text == "LookupError: No order with id SH-9999"


def test_search_books_matches_title_or_author(shop_db):
    text, is_error = tools.run_tool("search_books", {"text": "june hale"})
    assert not is_error
    assert [b["id"] for b in json.loads(text)] == ["B04", "B05"]


def test_every_tool_has_a_function():
    names = [t["name"] for t in tools.AGENT_TOOLS + [tools.NOTES_TOOL]]
    assert names == list(tools.FUNCTIONS)


def test_runner_tool_raises_tool_error(shop_db):
    with pytest.raises(ToolError):
        runner_demo.check_stock.call({"book_id": "B99"})


def test_refund_only_once_and_only_when_delivered(shop_db):
    assert tools.issue_refund("SH-1077", "damaged") == {
        "order_id": "SH-1077", "refunded": 9.5}
    with pytest.raises(ValueError, match="already refunded"):
        tools.issue_refund("SH-1077", "damaged")
    with pytest.raises(ValueError, match="not delivered"):
        tools.issue_refund("SH-1042", "late")
