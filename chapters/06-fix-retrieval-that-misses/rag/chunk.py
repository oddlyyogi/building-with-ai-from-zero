"""chunk.py: split the help-center pages into one chunk per section."""
from pathlib import Path

DOCS = Path("docs")


def chunk_page(path):
    """Yield one dict per "## " section of a markdown page."""
    lines = path.read_text().splitlines()
    title = lines[0].removeprefix("# ")
    sections = []
    for line in lines[1:]:
        if line.startswith("## "):
            sections.append([line.removeprefix("## ")])
        elif sections and line.strip():
            sections[-1].append(line)
    for n, (heading, *body) in enumerate(sections, 1):
        yield {
            "id": f"{path.stem}-{n}",
            "page": path.stem,
            "title": f"{title}: {heading}",
            "text": f"{heading}\n" + " ".join(body),
        }


def load_chunks(folder=DOCS):
    """Every chunk of every page, in a stable order."""
    return [chunk for path in sorted(folder.glob("*.md"))
            for chunk in chunk_page(path)]


def with_context(chunk, contexts):
    """The chunk text with its generated context in front, if we have one."""
    context = contexts.get(chunk["id"])
    return f"{context}\n{chunk['text']}" if context else chunk["text"]


if __name__ == "__main__":
    chunks = load_chunks()
    pages = {chunk["page"] for chunk in chunks}
    print(f"{len(pages)} pages -> {len(chunks)} chunks")
    longest = max(chunks, key=lambda c: len(c["text"].split()))
    print(f"longest: {longest['id']} ({len(longest['text'].split())} words)")
    print(chunks[0])
