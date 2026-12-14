"""index.py: embed every chunk once and save the vectors to disk."""
import json
import sys
import time

import numpy as np

from rag.chunk import load_chunks, with_context

MODEL = "voyageai/voyage-4-nano"
INDEX = "index.npz"
CONTEXT_INDEX = "index_ctx.npz"
CONTEXTS = "data/contexts.json"


def load_model():
    """Load the embedding model. Runs on our own machine, no API key."""
    import torch  # imported here: tests never need torch
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL, trust_remote_code=True,
                               model_kwargs={"dtype": torch.float32})


def build_index(model, chunks, path=INDEX, contexts=None):
    texts = [with_context(chunk, contexts or {}) for chunk in chunks]
    vectors = model.encode_document(texts, normalize_embeddings=True)
    ids = [chunk["id"] for chunk in chunks]
    np.savez(path, ids=np.array(ids), vectors=vectors)
    return vectors


if __name__ == "__main__":
    chunks = load_chunks()
    path, contexts = INDEX, None
    if sys.argv[1:] == ["--contexts"]:
        with open(CONTEXTS) as f:
            path, contexts = CONTEXT_INDEX, json.load(f)
    model = load_model()
    start = time.perf_counter()
    vectors = build_index(model, chunks, path, contexts)
    seconds = time.perf_counter() - start
    print(f"{len(chunks)} chunks -> {vectors.shape} in {seconds:.1f}s")
    print(f"saved {path}")
