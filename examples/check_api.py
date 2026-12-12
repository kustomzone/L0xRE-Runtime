"""Check a local L0xRE server with Python 3.10+ and no dependencies."""
import argparse
from http.client import HTTPConnection, HTTPException
import json
import sys


def request(port, path, payload=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=90 if payload else 10)
    try:
        body = json.dumps(payload) if payload else None
        connection.request("POST" if payload else "GET", "/v1/" + path, body,
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status == 503:
            raise ValueError("Server is busy or loading the model. Wait and retry.")
        if response.status != 200:
            raise ValueError(f"HTTP {response.status} on /v1/{path}. Check the port and API settings.")
        return json.loads(response.read())
    finally:
        connection.close()


def probe(port, chat):
    models = request(port, "models")
    rows = models.get("data") if isinstance(models, dict) else None
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
        raise ValueError("No models returned. Check the server window and retry.")
    model = rows[0].get("id")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("The server returned no model ID.")
    print(f"Base URL  http://127.0.0.1:{port}/v1")
    print(f"Model ID  {model}")
    if chat:
        reply = request(port, "chat/completions", {
            "model": model, "messages": [{"role": "user", "content": "Reply with the word ready."}],
            "max_tokens": 128, "stream": False, "temperature": 0,
            "chat_template_kwargs": {"enable_thinking": False},
        })
        try:
            content = reply["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            content = None
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Chat returned no text. Check the server log and chat template.")
        print("Reply    ", content.strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080, help="Local server port (default 8080)")
    parser.add_argument("--chat", action="store_true", help="Also generate a short test reply")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Port must be between 1 and 65535")
    try:
        probe(args.port, args.chat)
    except (HTTPException, OSError, ValueError) as error:
        print(f"Check failed on 127.0.0.1:{args.port} — {error}", file=sys.stderr)
        print("Keep the launcher running and check --port.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
