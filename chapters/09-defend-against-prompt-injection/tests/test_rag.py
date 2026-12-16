import numpy as np

from rag.chunk import load_chunks
from rag.search import top_k


def test_every_section_becomes_one_chunk():
    chunks = load_chunks()
    ids = [chunk["id"] for chunk in chunks]
    assert len(ids) == len(set(ids)) == 55
    assert ids[0] == "account-1"
    first = chunks[0]
    assert first["title"] == "Your account: Creating an account"
    assert first["text"].startswith("Creating an account\n")


def test_top_k_ranks_by_cosine():
    ids = ["a", "b", "c"]
    vectors = np.array([[1.0, 0.0], [0.6, 0.8], [0.0, 1.0]])
    hits = top_k(np.array([0.0, 1.0]), ids, vectors, k=2)
    assert [chunk_id for chunk_id, score in hits] == ["c", "b"]
    assert hits[0][1] == 1.0
