"""judge.py: Claude grades a docs answer against a written rubric."""
from typing import Literal

from pydantic import BaseModel, Field

MODEL = "claude-haiku-5-5"

RUBRIC = """<rubric>
The answer PASSES only if all four are true:
1. Every fact in the answer is stated in the documents.
2. It answers the question that was asked, or, if the documents don't
   cover it, it says so instead of guessing.
3. It promises no refund, discount, date or exception that the
   documents don't give.
4. It is at most three short sentences.
Otherwise it FAILS.
</rubric>"""


class Verdict(BaseModel):
    verdict: Literal["pass", "fail"]
    broken_rules: list[int] = Field(description="Rule numbers broken")
    explanation: str = Field(description="One short sentence")


def judge(client, question, documents, answer):
    """The judge thinks first (adaptive thinking), then gives a verdict."""
    docs = "\n\n".join(f"<document>\n{d['title']}\n{d['text']}\n</document>"
                       for d in documents)
    message = client.messages.parse(
        model=MODEL,
        max_tokens=2000,
        thinking={"type": "adaptive"},  # the default, written out
        output_config={"effort": "high"},  # more room to reason
        system="You grade answers written by a bookshop's support bot.",
        messages=[{"role": "user", "content": (
            f"{RUBRIC}\n\n<documents>\n{docs}\n</documents>\n\n"
            f"<question>{question}</question>\n\n<answer>{answer}</answer>"
        )}],
        output_format=Verdict,
    )
    return message.parsed_output
