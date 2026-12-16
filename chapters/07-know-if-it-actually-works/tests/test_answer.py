from fakes import FakeClient

import answer
from rag.chunk import load_chunks


def hits(*ids):
    chunks = {chunk["id"]: chunk for chunk in load_chunks()}
    return [chunks[chunk_id] for chunk_id in ids]


def test_documents_go_first_with_citations_on():
    client = FakeClient("add_book_docs.json")
    answer.ask(client, answer.ADD_BOOK, hits("orders-4", "stock-1"))
    content = client.messages.calls[0]["messages"][0]["content"]
    assert [block["type"] for block in content] == [
        "document", "document", "text"]
    assert all(block["citations"] == {"enabled": True}
               for block in content[:2])
    assert content[-1]["text"] == answer.ADD_BOOK


def test_answer_cites_the_help_page():
    client = FakeClient("add_book_docs.json")
    message = answer.ask(client, answer.ADD_BOOK, hits("orders-4"))
    text, sources = answer.with_citations(message)
    assert "[1]" in text
    assert sources[0].startswith("Changing or cancelling an order")


def test_without_docs_there_is_nothing_to_cite():
    client = FakeClient("add_book_no_docs.json")
    message = answer.ask(client, answer.ADD_BOOK)
    text, sources = answer.with_citations(message)
    assert sources == []
    assert client.messages.calls[0]["messages"][0]["content"] == (
        answer.ADD_BOOK)
