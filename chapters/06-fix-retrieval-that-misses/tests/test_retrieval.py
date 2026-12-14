from types import SimpleNamespace

from fakes import FakeClient

import eval_retrieval
from rag import context
from rag.bm25 import Bm25Search, tokenize
from rag.chunk import load_chunks, with_context
from rag.hybrid import rrf
from rag.rerank import rerank


def test_tokenize_keeps_codes_and_drops_stopwords():
    assert tokenize("What is EB-410?") == ["eb-410"]


def test_bm25_finds_the_exact_code():
    hits = Bm25Search(load_chunks()).search("LOGIN-423", k=1)
    assert hits[0][0] == "account-2"


def test_rrf_rewards_ids_both_lists_agree_on():
    # b is 2nd in one list and 1st in the other: it beats a and c
    assert rrf([["a", "b"], ["b", "c"]]) == ["b", "a", "c"]


def test_recall_at_k():
    rankings = [["a", "b"], ["c", "a"], ["d", "e"]]
    assert eval_retrieval.recall_at(rankings, ["a", "a", "a"], 1) == 1 / 3
    assert eval_retrieval.recall_at(rankings, ["a", "a", "a"], 2) == 2 / 3


def test_rerank_puts_claudes_order_first():
    chunks = {chunk["id"]: chunk for chunk in load_chunks()}
    ids = ["stock-1", "discounts-1", "orders-4", "payments-2"]
    client = FakeClient("rerank_add_book.json")
    ranked = rerank(client, "Can I add a book?", [chunks[i] for i in ids])
    assert ranked == ["orders-4", "payments-2", "discounts-1", "stock-1"]
    sent = client.messages.calls[0]["messages"][0]["content"]
    assert '<passage id="orders-4">' in sent


def test_context_goes_in_front_of_the_chunk():
    chunk = load_chunks()[0]
    assert with_context(chunk, {}) == chunk["text"]
    text = with_context(chunk, {chunk["id"]: "From the account page."})
    assert text == "From the account page.\n" + chunk["text"]


def test_context_requests_share_a_cached_document():
    document = context.help_center()
    assert document.count("\n# ") == 13  # 14 pages
    chunk = load_chunks()[0]
    request = context.context_request(document, chunk)
    assert request["custom_id"] == "account-1"
    first, second = request["params"]["messages"][0]["content"]
    assert first["cache_control"] == {"type": "ephemeral"}
    assert chunk["text"] in second["text"]
    assert "temperature" not in request["params"]


class FakeBatches:
    """Two polls, then results in a different order than sent."""

    def __init__(self):
        self.states = ["in_progress", "ended"]

    def batch(self, status):
        counts = SimpleNamespace(processing=0, succeeded=2)
        return SimpleNamespace(id="b1", processing_status=status,
                               request_counts=counts)

    def create(self, requests):
        return self.batch("in_progress")

    def retrieve(self, batch_id):
        return self.batch(self.states.pop(0))

    def results(self, batch_id):
        for custom_id in ["orders-4", "account-1"]:
            usage = SimpleNamespace(
                input_tokens=60, cache_creation_input_tokens=0,
                cache_read_input_tokens=2000, output_tokens=40)
            text = SimpleNamespace(type="text", text=f" {custom_id} ")
            message = SimpleNamespace(content=[text], usage=usage)
            yield SimpleNamespace(custom_id=custom_id, result=SimpleNamespace(
                type="succeeded", message=message))


def test_batch_polls_until_ended_and_matches_by_id(monkeypatch):
    monkeypatch.setattr(context, "POLL_SECONDS", 0)
    batches = FakeBatches()
    client = SimpleNamespace(messages=SimpleNamespace(batches=batches))
    batch = context.run_batch(client, [])
    assert batch.processing_status == "ended"
    contexts, usage = context.collect(client, batch)
    assert list(contexts) == ["account-1", "orders-4"]
    assert contexts["orders-4"] == "orders-4"
    assert usage["read"] == 4000


def test_every_chunk_has_a_saved_context():
    import json
    from pathlib import Path

    contexts = json.loads(Path("data/contexts.json").read_text())
    assert sorted(contexts) == sorted(c["id"] for c in load_chunks())
    assert all(text.strip() for text in contexts.values())
