"""fake_api.py: a tiny local stand-in for the API that fails on purpose.

Run it in a second terminal: python fake_api.py
Point a client at http://127.0.0.1:9437/<scenario>, for example
.../busy. Nothing here talks to Anthropic and nothing costs money.
"""
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 9437

REPLY = {
    "id": "msg_fake", "type": "message", "role": "assistant",
    "model": "claude-haiku-5-5",
    "content": [{"type": "text", "text": "Hello from the fake server."}],
    "stop_reason": "end_turn", "stop_sequence": None,
    "usage": {"input_tokens": 10, "output_tokens": 6},
}


def error(kind, message, code=None):
    body = {"type": "error", "error": {"type": kind, "message": message},
            "request_id": "req_fake"}
    if code:
        body["error"]["details"] = {"error_code": code}
    return body


# scenario -> the answers it gives, in turn (then it starts again)
SCENARIOS = {
    "bad-key": [(401, {}, error("authentication_error",
                                "invalid x-api-key"))],
    "busy": [(429, {"retry-after": "2"},
              error("rate_limit_error", "Number of requests has exceeded "
                    "your rate limit")),
             (200, {}, REPLY)],
    "overloaded": [(529, {}, error("overloaded_error", "Overloaded"))],
    "spend-cap": [(429, {},
                   error("rate_limit_error", "Monthly spend limit reached",
                         "enforced_spend_limit_reached"))],
    "slow": [(200, {"delay": "5"}, REPLY)],
}
seen = {}


class FakeAPI(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get("content-length", 0)))
        scenario = self.path.split("/")[1]
        answers = SCENARIOS.get(scenario, [(404, {}, error(
            "not_found_error", f"no scenario {scenario}"))])
        n = seen.get(scenario, 0)
        seen[scenario] = n + 1
        status, headers, body = answers[n % len(answers)]
        print(f"{scenario} request {n + 1} -> {status}", flush=True)
        headers = dict(headers)
        time.sleep(float(headers.pop("delay", 0)))
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("request-id", f"req_fake_{scenario}_{n + 1}")
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):  # we print our own line
        pass


if __name__ == "__main__":
    print(f"fake API on http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), FakeAPI).serve_forever()
