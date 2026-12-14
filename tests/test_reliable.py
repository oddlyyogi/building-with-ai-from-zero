import json
from pathlib import Path
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
from fakes import FakeClient

import reliable
import shelf_help
from guards import SAFE_REPLY
from rag.chunk import load_chunks

HELLO = {"model": "claude-haiku-5-5", "max_tokens": 50,
         "messages": [{"role": "user", "content": "Say hello."}]}


def client_answering(status, body, headers=None):
    """A real SDK client whose HTTP answers come from this function."""

    def answer(request):
        return httpx2.Response(status, json=body, headers={
            "request-id": "req_test", **(headers or {})})

    return reliable.make_client(
        api_key="test-key", base_url="http://test", max_retries=0,
        http_client=httpx2.Client(transport=httpx2.MockTransport(answer)))


def error(kind, code=None):
    body = {"type": "error", "error": {"type": kind, "message": kind}}
    if code:
        body["error"]["details"] = {"error_code": code}
    return body


def test_client_has_a_timeout_and_retries():
    client = reliable.make_client(api_key="test-key")
    assert (client.timeout, client.max_retries) == (30.0, 3)


@pytest.mark.parametrize("status, kind, cls", [
    (400, "invalid_request_error", anthropic.BadRequestError),
    (401, "authentication_error", anthropic.AuthenticationError),
    (404, "not_found_error", anthropic.NotFoundError),
])
def test_wrong_requests_raise_and_are_logged(tmp_path, monkeypatch,
                                             status, kind, cls):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(cls):
        reliable.create(client_answering(status, error(kind)), **HELLO)
    row = json.loads(Path(reliable.ERRORS).read_text())
    assert (row["status"], row["request_id"]) == (status, "req_test")


@pytest.mark.parametrize("status, body, advice", [
    (429, error("rate_limit_error"), "busy: try later"),
    (529, error("overloaded_error"), "Claude had a problem: try later"),
    (429, error("rate_limit_error", "enforced_spend_limit_reached"),
     "stop: monthly spend limit, retries won't help"),
])
def test_busy_errors_return_none(tmp_path, monkeypatch, status, body,
                                 advice):
    monkeypatch.chdir(tmp_path)
    assert reliable.create(client_answering(status, body), **HELLO) is None
    row = json.loads(Path(reliable.ERRORS).read_text())
    assert row["advice"] == advice


def test_a_good_answer_keeps_its_request_id():
    recorded = json.loads(
        (Path("tests/recordings") / "help_desk_1.json").read_text())
    message = reliable.create(client_answering(200, recorded), **HELLO)
    assert message._request_id == "req_test"


def test_docs_question_goes_to_the_help_pages(shop_db):
    gift_cards = [c for c in load_chunks() if c["page"] == "gift-cards"]
    retriever = SimpleNamespace(search=lambda question: gift_cards)
    client = FakeClient("gift_card_ticket.json", "gift_card_answer.json")
    status, reply = shelf_help.handle(client, retriever,
                                      shelf_help.INBOX[2])
    assert status == "done"
    assert "24 months" in reply and "[1]" in reply


def test_an_outage_still_gets_the_customer_an_answer(tmp_path,
                                                     monkeypatch):
    monkeypatch.chdir(tmp_path)

    class Down:
        def parse(self, **params):
            raise anthropic.APIConnectionError(
                request=httpx2.Request("POST", "http://test"))

    client = SimpleNamespace(messages=Down())
    retriever = SimpleNamespace(client=None)
    status, reply = shelf_help.handle_safely(client, retriever,
                                             shelf_help.INBOX[0])
    assert (status, reply) == ("try later", SAFE_REPLY)


def test_ci_runs_pytest_without_a_key():
    root = Path(__file__).parent.parent
    workflow = (root / ".github/workflows/ci.yml").read_text()
    assert "pytest -q" in workflow
    assert "ANTHROPIC_API_KEY" not in workflow
    lines = (root / "requirements-ci.txt").read_text().splitlines()
    packages = [line.split("==")[0] for line in lines
                if line and not line.startswith("#")]
    assert "torch" not in packages and "anthropic" in packages
