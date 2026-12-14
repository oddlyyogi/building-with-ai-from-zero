"""context.py: a short context for every chunk, made in one batch."""
import json
import time

import anthropic
from dotenv import load_dotenv

from rag.chunk import DOCS, load_chunks
from rag.index import CONTEXTS

MODEL = "claude-haiku-5-5"
POLL_SECONDS = 15

# Adapted from Anthropic's Contextual Retrieval post.
CHUNK_PROMPT = """Here is the chunk we want to situate within the whole
document
<chunk>
{chunk}
</chunk>
Please give a short succinct context to situate this chunk within the
overall document for the purposes of improving search retrieval of the
chunk. Answer only with the succinct context and nothing else."""


def help_center(folder=DOCS):
    """All pages as one document: the same prefix for every request."""
    pages = [path.read_text().strip() for path in sorted(folder.glob("*.md"))]
    return "\n\n".join(pages)


def context_request(document, chunk):
    return {
        "custom_id": chunk["id"],
        "params": {
            "model": MODEL,
            "max_tokens": 1000,
            "output_config": {"effort": "low"},
            "messages": [{"role": "user", "content": [
                {"type": "text",
                 "text": f"<document>\n{document}\n</document>",
                 "cache_control": {"type": "ephemeral"}},
                {"type": "text",
                 "text": CHUNK_PROMPT.format(chunk=chunk["text"])},
            ]}],
        },
    }


def run_batch(client, requests):
    """Send every request at once, then wait until the batch has ended."""
    batch = client.messages.batches.create(requests=requests)
    print(f"batch created: {len(requests)} requests")
    while batch.processing_status != "ended":
        time.sleep(POLL_SECONDS)
        batch = client.messages.batches.retrieve(batch.id)
        counts = batch.request_counts
        print(f"{batch.processing_status}: {counts.processing} processing,"
              f" {counts.succeeded} succeeded")
    return batch


def collect(client, batch):
    """Results come back in any order: match them by custom_id."""
    contexts, usage = {}, {"in": 0, "write": 0, "read": 0, "out": 0}
    for result in client.messages.batches.results(batch.id):
        if result.result.type != "succeeded":
            print(f"{result.custom_id}: {result.result.type}")
            continue
        message = result.result.message
        contexts[result.custom_id] = "".join(
            b.text for b in message.content if b.type == "text").strip()
        u = message.usage
        usage["in"] += u.input_tokens
        usage["write"] += u.cache_creation_input_tokens or 0
        usage["read"] += u.cache_read_input_tokens or 0
        usage["out"] += u.output_tokens
    return dict(sorted(contexts.items())), usage


if __name__ == "__main__":
    load_dotenv()
    client = anthropic.Anthropic()
    document = help_center()
    requests = [context_request(document, c) for c in load_chunks()]
    batch = run_batch(client, requests)
    contexts, usage = collect(client, batch)
    with open(CONTEXTS, "w") as f:
        json.dump(contexts, f, indent=2)
    print(f"saved {len(contexts)} contexts to {CONTEXTS}")
    print("tokens:", usage)
