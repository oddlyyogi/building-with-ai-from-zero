# Building with AI: building-with-ai-from-zero

[![ci](https://github.com/oddlyyogi/building-with-ai-from-zero/actions/workflows/ci.yml/badge.svg)](https://github.com/oddlyyogi/building-with-ai-from-zero/actions/workflows/ci.yml)

The code for the **Building with AI** video course. One project, **Shelf Help** (a support assistant for a made-up
online bookshop), grows chapter by chapter: a first Claude API call, prompts and structured JSON, tool use, an agent
that finishes, answers from our own docs (RAG), better retrieval, evals, caching and batching, defences against prompt
injection, and shipping it safely. Python 3.14 and the Anthropic Python SDK 2.20.0; the default model is Claude Haiku 5.5.

The root of this repository is the newest version of Shelf Help; each chapter's version is in `chapters/`:

- [1. Your First Claude API Call](chapters/01-your-first-claude-api-call)
- [2. Prompts and JSON You Trust](chapters/02-prompts-and-json-you-trust)
- [3. Let Claude Call Your Code](chapters/03-let-claude-call-your-code)
- [4. Build an Agent That Finishes](chapters/04-build-an-agent-that-finishes)
- [5. Answer From Your Own Docs](chapters/05-answer-from-your-own-docs)
- [6. Fix Retrieval That Misses](chapters/06-fix-retrieval-that-misses)
- [7. Know If It Actually Works](chapters/07-know-if-it-actually-works)
- [8. Cut the Bill With Caching](chapters/08-cut-the-bill-with-caching)
- [9. Defend Against Prompt Injection](chapters/09-defend-against-prompt-injection)
- [10. Ship It Without Surprises](chapters/10-ship-it-without-surprises)

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # then put your own key in .env (never commit it)
```

Every chapter folder is a complete project: `cd chapters/03-let-claude-call-your-code` and run the same commands.
The tests run on recorded responses, so `pytest -q` needs no API key and costs nothing; that is also what CI runs.

## License

MIT
