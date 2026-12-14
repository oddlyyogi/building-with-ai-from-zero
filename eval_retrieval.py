"""eval_retrieval.py: how often does the right chunk come back?"""
import argparse
import json
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from rag.bm25 import Bm25Search
from rag.chunk import load_chunks, with_context
from rag.hybrid import rrf
from rag.index import CONTEXT_INDEX, CONTEXTS, load_model
from rag.rerank import rerank
from rag.search import Searcher

QUESTIONS = "data/retrieval_qs.jsonl"
DEPTH = 10  # how many candidates each method returns


def load_questions(path=QUESTIONS):
    with open(path) as f:
        return [json.loads(line) for line in f]


def recall_at(rankings, labels, k):
    """Share of questions whose right chunk is in the top k."""
    found = [label in ranking[:k] for ranking, label in
             zip(rankings, labels)]
    return sum(found) / len(found)


def report(name, rankings, labels):
    scores = "  ".join(f"{recall_at(rankings, labels, k):.2f}"
                       for k in (1, 3, 5))
    print(f"{name:<27} {scores}")


def ids(hits):
    return [hit[0] if isinstance(hit, tuple) else hit["id"]
            for hit in hits]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rerank", action="store_true")
    parser.add_argument("--misses", action="store_true")
    args = parser.parse_args()
    questions = load_questions()
    asked = [q["question"] for q in questions]
    labels = [q["chunk"] for q in questions]
    chunks = load_chunks()
    model = load_model()

    dense = Searcher(model=model)
    keyword = Bm25Search(chunks)
    results = {
        "dense": [ids(dense.search(q, DEPTH)) for q in asked],
        "bm25": [ids(keyword.search(q, DEPTH)) for q in asked],
    }
    results["hybrid"] = [rrf([d, b])[:DEPTH] for d, b in
                         zip(results["dense"], results["bm25"])]

    if Path(CONTEXTS).exists():
        contexts = json.loads(Path(CONTEXTS).read_text())
        dense_ctx = Searcher(CONTEXT_INDEX, model=model)
        keyword_ctx = Bm25Search(
            chunks, [with_context(c, contexts) for c in chunks])
        results["contextual hybrid"] = [
            rrf([ids(dense_ctx.search(q, DEPTH)),
                 ids(keyword_ctx.search(q, DEPTH))])[:DEPTH]
            for q in asked]

    if args.rerank:
        load_dotenv()
        client = anthropic.Anthropic()
        by_id = {chunk["id"]: chunk for chunk in chunks}
        best = list(results)[-1]
        results[f"{best} + rerank"] = [
            rerank(client, q, [by_id[i] for i in ranking])
            for q, ranking in zip(asked, results[best])]

    print(f"{'recall@k':<27} k=1   k=3   k=5   ({len(asked)} questions)")
    for name, rankings in results.items():
        report(name, rankings, labels)
        if args.misses:
            for q, ranking, label in zip(asked, rankings, labels):
                if label not in ranking[:3]:
                    print(f"   miss: {q!r} wanted {label},"
                          f" got {ranking[:3]}")
