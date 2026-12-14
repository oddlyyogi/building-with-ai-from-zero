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
    assert [t["name"] for t in tools.TOOLS] == list(tools.FUNCTIONS)


def test_runner_tool_raises_tool_error(shop_db):
    with pytest.raises(ToolError):
        runner_demo.check_stock.call({"book_id": "B99"})
