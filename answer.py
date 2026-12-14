"""answer.py: answer from our own help pages, with citations."""
import argparse

import anthropic
from dotenv import load_dotenv

MODEL = "claude-haiku-5-5"

SYSTEM = (
    "You are the support assistant for Shelf Help, a small online "
    "bookshop. Answer in at most three short sentences."
)

DOCS_RULE = (
    " Answer only from the help-center documents. If they do not "
    "answer the question, say so and that a person will reply within "
    "one working day."
)

ADD_BOOK = "Can I add another book to the order I placed this morning?"


def document_blocks(hits):
    """One document block per retrieved chunk, citations switched on."""
    return [
        {
            "type": "document",
            "source": {"type": "text", "media_type": "text/plain",
                       "data": hit["text"]},
            "title": hit["title"],
            "citations": {"enabled": True},
        }
        for hit in hits
    ]


def ask(client, question, hits=None):
    """Ask Claude. With hits, the chunks go in as documents first."""
    system, content = SYSTEM, question
    if hits:
        system += DOCS_RULE
        content = document_blocks(hits) + [
            {"type": "text", "text": question}]
    return client.messages.create(
        model=MODEL,
        max_tokens=1000,
        output_config={"effort": "low"},
        system=system,
        messages=[{"role": "user", "content": content}],
    )


def with_citations(message):
    """The answer text with [n] markers, and the list of sources."""
    text, sources = "", []
    for block in message.content:
        if block.type != "text":
            continue  # skip thinking blocks
        text += block.text
        for cite in block.citations or []:
            quote = " ".join(cite.cited_text.split())
            source = f'{cite.document_title}: "{quote}"'
            if source not in sources:
                sources.append(source)
            text += f" [{sources.index(source) + 1}]"
    return text, sources


def show(message):
    text, sources = with_citations(message)
    print(text.strip())
    for n, source in enumerate(sources, 1):
        print(f"  [{n}] {source}")
    u = message.usage
    print(f"[{message.stop_reason}] in {u.input_tokens},"
          f" out {u.output_tokens}")


if __name__ == "__main__":
    from rag.search import Searcher  # loads the embedding model

    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="?", default=ADD_BOOK)
    parser.add_argument("--no-docs", action="store_true")
    args = parser.parse_args()
    load_dotenv()
    client = anthropic.Anthropic()
    if args.no_docs:
        show(ask(client, args.question))
    else:
        hits = Searcher().search(args.question)
        for hit in hits:
            print(f"found {hit['id']} ({hit['score']:.2f})")
        show(ask(client, args.question, hits))
