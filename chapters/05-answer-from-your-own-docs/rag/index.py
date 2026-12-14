"""index.py: embed every chunk once and save the vectors to disk."""
import time

import numpy as np

from rag.chunk import load_chunks

MODEL = "voyageai/voyage-4-nano"
INDEX = "index.npz"


def load_model():
    """Load the embedding model. Runs on our own machine, no API key."""
    import torch  # imported here: tests never need torch
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL, trust_remote_code=True,
                               model_kwargs={"dtype": torch.float32})


def build_index(model, chunks, path=INDEX):
    texts = [chunk["text"] for chunk in chunks]
    vectors = model.encode_document(texts, normalize_embeddings=True)
    ids = [chunk["id"] for chunk in chunks]
    np.savez(path, ids=np.array(ids), vectors=vectors)
    return vectors


if __name__ == "__main__":
    chunks = load_chunks()
    model = load_model()
    start = time.perf_counter()
    vectors = build_index(model, chunks)
    seconds = time.perf_counter() - start
    print(f"{len(chunks)} chunks -> {vectors.shape} in {seconds:.1f}s")
    print(f"saved {INDEX}")
