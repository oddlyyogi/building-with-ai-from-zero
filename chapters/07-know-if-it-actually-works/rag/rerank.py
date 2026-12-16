"""rerank.py: let Claude put the candidate chunks in the best order."""
from pydantic import BaseModel, Field

MODEL = "claude-haiku-5-5"

SYSTEM = (
    "You rank help-center passages for the support team of Shelf Help, "
    "a small online bookshop."
)


class Ranking(BaseModel):
    ids: list[str] = Field(description="Passage ids, most useful first")


def rerank_prompt(question, chunks):
    passages = "\n".join(
        f'<passage id="{c["id"]}">\n{c["title"]}\n{c["text"]}\n</passage>'
        for c in chunks
    )
    return (f"<passages>\n{passages}\n</passages>\n\n"
            f"<question>{question}</question>\n\n"
            "List the ids of the passages that help answer the question, "
            "most useful first. Leave out passages that don't help.")


def rerank(client, question, chunks):
    """Return chunk ids, Claude's order first, then any it left out."""
    message = client.messages.parse(
        model=MODEL,
        max_tokens=1000,
        output_config={"effort": "low"},
        system=SYSTEM,
        messages=[{"role": "user",
                   "content": rerank_prompt(question, chunks)}],
        output_format=Ranking,
    )
    ids = [chunk["id"] for chunk in chunks]
    ranked = []
    for chunk_id in message.parsed_output.ids:
        if chunk_id in ids and chunk_id not in ranked:
            ranked.append(chunk_id)  # ignore ids Claude made up
    return ranked + [i for i in ids if i not in ranked]
