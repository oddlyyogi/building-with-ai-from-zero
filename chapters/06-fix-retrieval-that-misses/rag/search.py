"""search.py: find the chunks closest in meaning to a question."""
import sys

import numpy as np

from rag.chunk import load_chunks
from rag.index import INDEX, load_model


def load_index(path=INDEX):
    data = np.load(path)
    return list(data["ids"]), data["vectors"]


def top_k(query_vector, ids, vectors, k=3):
    """Cosine similarity = dot product, because vectors are normalized."""
    scores = vectors @ query_vector
    best = np.argsort(-scores, kind="stable")[:k]
    return [(ids[i], float(scores[i])) for i in best]


class Searcher:
    """Holds the model, the index and the chunks, ready for questions."""

    def __init__(self, path=INDEX, model=None):
        self.model = model or load_model()
        self.ids, self.vectors = load_index(path)
        self.chunks = {chunk["id"]: chunk for chunk in load_chunks()}

    def search(self, question, k=3):
        vector = self.model.encode_query(question,
                                         normalize_embeddings=True)
        hits = top_k(vector, self.ids, self.vectors, k)
        return [self.chunks[chunk_id] | {"score": score}
                for chunk_id, score in hits]


if __name__ == "__main__":
    searcher = Searcher()
    question = " ".join(sys.argv[1:]) or "Do gift cards expire?"
    for hit in searcher.search(question):
        print(f"{hit['score']:.3f}  {hit['id']:<16} {hit['title']}")
