"""reliable.py: our client settings and what to do when a call fails."""
import json
from pathlib import Path

import anthropic

ERRORS = Path("logs/errors.jsonl")

# Worth trying again later (the SDK already retried a few times).
# A timeout is an APIConnectionError; 529 is an InternalServerError.
TRY_LATER = (anthropic.RateLimitError, anthropic.InternalServerError,
             anthropic.APIConnectionError)


def make_client(**options):
    """Production settings: a timeout and a few retries, said out loud."""
    settings = {"timeout": 30.0, "max_retries": 3}
    settings.update(options)
    return anthropic.Anthropic(**settings)


def log_error(error, advice, path=ERRORS):
    """One line per failure, with the request id support will ask for."""
    row = {"error": type(error).__name__,
           "status": getattr(error, "status_code", None),
           "request_id": getattr(error, "request_id", None),
           "advice": advice}
    print(f"{row['error']} {row['status']} request_id={row['request_id']}"
          f" -> {advice}")
    path.parent.mkdir(exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(row) + "\n")


def create(client, **params):
    """messages.create with typed error handling, narrowest class first.

    Returns the Message, or None when we should try later. Raises when
    the request itself is wrong: retrying would fail the same way."""
    try:
        return client.messages.create(**params)
    except anthropic.EnforcedSpendLimitReachedError as error:  # a 429 too
        log_error(error, "stop: monthly spend limit, retries won't help")
    except anthropic.RateLimitError as error:  # 429
        log_error(error, "busy: try later")
    except anthropic.InternalServerError as error:  # 500, 529 overloaded
        log_error(error, "Claude had a problem: try later")
    except anthropic.APITimeoutError as error:  # no answer in time
        log_error(error, "too slow: try later")
    except anthropic.APIConnectionError as error:  # network trouble
        log_error(error, "no connection: try later")
    except anthropic.BadRequestError as error:  # 400
        log_error(error, "fix the request")
        raise
    except anthropic.AuthenticationError as error:  # 401
        log_error(error, "check ANTHROPIC_API_KEY")
        raise
    except (anthropic.PermissionDeniedError,  # 403
            anthropic.NotFoundError,  # 404
            anthropic.ContentTooLargeError) as error:  # 413
        log_error(error, "fix the request")
        raise
    except anthropic.APIStatusError as error:  # any other status
        log_error(error, "unexpected status: look at it")
        raise
    return None
