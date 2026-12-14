"""hybrid.py: merge several rankings with reciprocal rank fusion."""


def rrf(rankings, k=60):
    """Each list votes 1 / (k + rank) for its ids; most votes first."""
    scores = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking, 1):
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (k + rank)
    return sorted(scores, key=lambda chunk_id: -scores[chunk_id])
