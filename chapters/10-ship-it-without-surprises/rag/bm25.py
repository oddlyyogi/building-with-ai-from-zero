"""bm25.py: keyword search, good at exact codes like EB-410."""
import re
import sys

from rank_bm25 import BM25Okapi

from rag.chunk import load_chunks


# Words that say nothing about the topic. In a small corpus they are
# rare enough to look important, so we drop them.
STOPWORDS = set("""a an and are as at be but by can do does for from how i
if in is it me my of on or our so that the this to was we what when
where which who why will with you your""".split())


def tokenize(text):
    """Lowercase words; codes like eb-410 or shelf-7kq2-m9xd stay whole."""
    words = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", text.lower())
    return [word for word in words if word not in STOPWORDS]


class Bm25Search:
    def __init__(self, chunks, texts=None):
        self.ids = [chunk["id"] for chunk in chunks]
        texts = texts or [chunk["text"] for chunk in chunks]
        self.bm25 = BM25Okapi([tokenize(text) for text in texts])

    def search(self, question, k=3):
        scores = self.bm25.get_scores(tokenize(question))
        best = sorted(range(len(scores)), key=lambda i: -scores[i])[:k]
        return [(self.ids[i], float(scores[i])) for i in best]


if __name__ == "__main__":
    index = Bm25Search(load_chunks())
    question = " ".join(sys.argv[1:]) or "My download page shows EB-410"
    print(tokenize(question))
    for chunk_id, score in index.search(question):
        print(f"{score:6.2f}  {chunk_id}")
