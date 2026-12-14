"""retrieve.py: the retrieval answer.py uses: hybrid, then rerank."""
from rag.bm25 import Bm25Search
from rag.chunk import load_chunks
from rag.hybrid import rrf
from rag.rerank import rerank
from rag.search import Searcher

DEPTH = 10  # candidates for the reranker


class Retriever:
    def __init__(self, client):
        self.client = client
        self.chunks = {chunk["id"]: chunk for chunk in load_chunks()}
        self.dense = Searcher()
        self.keyword = Bm25Search(list(self.chunks.values()))

    def search(self, question, k=3):
        dense = [hit["id"] for hit in self.dense.search(question, DEPTH)]
        keyword = [i for i, score in self.keyword.search(question, DEPTH)]
        candidates = [self.chunks[i] for i in rrf([dense, keyword])[:DEPTH]]
        ranked = rerank(self.client, question, candidates)
        return [self.chunks[i] for i in ranked[:k]]
