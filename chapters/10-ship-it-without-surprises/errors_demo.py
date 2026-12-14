"""errors_demo.py: real errors from bad requests, then the fake server's.

python errors_demo.py real   # bad requests to the real API (not billed)
python errors_demo.py fake   # 401/429/529/timeout from fake_api.py
"""
import logging
import sys

import anthropic
from dotenv import load_dotenv

from reliable import create, make_client

FAKE = "http://127.0.0.1:9437"

GOOD = {
    "model": "claude-haiku-5-5",
    "max_tokens": 300,
    "output_config": {"effort": "low"},
    "messages": [{"role": "user", "content": "Say hello."}],
}

BAD = {
    "a wrong model id": {**GOOD, "model": "claude-haiku-5-5-latest"},
    "a bad effort value": {**GOOD, "output_config": {"effort": "fastest"}},
}

FAKE_RUNS = {  # scenario -> client options
    "bad-key": {},
    "busy": {},
    "overloaded": {"max_retries": 2},
    "spend-cap": {"max_retries": 1},
    "slow": {"timeout": 2.0, "max_retries": 0},
}


def attempt(client, params):
    try:
        message = create(client, **params)
    except anthropic.APIStatusError as error:
        print(f"    message: {error.body['error']['message']}")
        return
    if message:
        text = "".join(b.text for b in message.content if b.type == "text")
        print(f"    ok: {text!r} request_id={message._request_id}")


def real_errors():
    client = make_client()
    print("--- a good request")
    attempt(client, GOOD)
    for name, params in BAD.items():
        print(f"--- {name}")
        attempt(client, params)


def fake_errors():
    logging.basicConfig(format="    sdk: %(message)s")
    logging.getLogger("anthropic").setLevel(logging.INFO)  # show retries
    for scenario, options in FAKE_RUNS.items():
        print(f"--- {scenario} (local fake server) {options}")
        client = make_client(base_url=f"{FAKE}/{scenario}", **options)
        attempt(client, GOOD)


if __name__ == "__main__":
    load_dotenv()
    if sys.argv[1:] == ["fake"]:
        fake_errors()
    else:
        real_errors()
