"""graders.py: code graders. Fast, free, and the same every time."""


def same(got, want):
    """Exact match; enum values compared without caring about case."""
    if got is None or want is None:
        return got == want
    return str(got).strip().lower() == str(want).strip().lower()


def says_any(text, phrases):
    """True if the text contains at least one of the phrases."""
    text = text.lower().replace("’", "'")
    return any(phrase.lower() in text for phrase in phrases)


def grade_triage(output, expect):
    return {name: same(output.get(name), expect[name])
            for name in ("category", "urgency", "order_id")}


def grade_docs(output, expect):
    page = expect["page"]
    cited = output["cited"]
    return {
        "facts": says_any(output["answer"], expect["facts"]),
        # a question the docs don't answer should cite nothing
        "cites_page": (any(t.startswith(page) for t in cited) if page
                       else not cited),
    }


def grade_agent(output, expect):
    return {
        "tools": set(expect["tools"]) <= set(output["tools"]),
        "refund": output["refund_requested"] == expect["refund"],
        "says": says_any(output["answer"], expect["says"]),
        "finished": output["status"] == "done",
    }


GRADERS = {"triage": grade_triage, "docs": grade_docs,
           "agent": grade_agent}


def grade(case, output):
    return GRADERS[case["task"]](output, case["expect"])
