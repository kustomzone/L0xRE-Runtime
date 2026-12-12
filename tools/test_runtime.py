"""Offline tests for release metadata and the local client."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

from check_release import ROOT, validate


class TestCatalog(unittest.TestCase):
    def test_rejects_stale_profile_or_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "install").mkdir()
            for path in ("MANIFEST.json", "MODEL-SHA256SUMS"):
                shutil.copy(ROOT / path, root / path)
            for field in ("url", "sha256", "profile"):
                with self.subTest(field=field):
                    catalog = json.loads((ROOT / "install/catalog.json").read_text())
                    package = catalog["packages"]["windows"]["sm89"]
                    if field == "profile":
                        package["model_assets"]["qwen4-mid-512k"].pop()
                    else:
                        package[field] = "stale"
                    (root / "install/catalog.json").write_text(json.dumps(catalog))
                    with self.assertRaises(ValueError):
                        validate(root)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.paths.append(self.path)
        self.send_response(self.server.status)
        self.end_headers()
        self.wfile.write(self.server.models)

    def do_POST(self):
        self.server.paths.append(self.path)
        self.server.chat = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(self.server.reply)


class TestClient(unittest.TestCase):
    def setUp(self):
        server = self.server = HTTPServer(("127.0.0.1", 0), Handler)
        server.models = b'{"data":[{"id":"fixture"}]}'
        server.status = 200
        server.paths = []
        server.reply = b'{"choices":[{"message":{"content":"ready"}}]}'
        worker = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(server.shutdown)

    def client(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "examples/check_api.py"),
                               "--port", str(self.server.server_port), *args],
                              capture_output=True, text=True, timeout=15)

    def test_discovery_only(self):
        result = self.client()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("fixture", result.stdout)
        self.assertEqual(self.server.paths, ["/v1/models"])

    def test_chat_uses_discovered_id(self):
        result = self.client("--chat")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.server.paths, ["/v1/models", "/v1/chat/completions"])
        self.assertEqual(self.server.chat["model"], "fixture")
        self.assertIn("ready", result.stdout)

    def test_invalid_responses(self):
        self.server.reply = b'{"choices":[]}'
        self.assertEqual(self.client("--chat").returncode, 1)
        for data in (b'{}', b'{"data":[]}', b'garbage'):
            self.server.models = data
            self.assertEqual(self.client().returncode, 1)
        self.server.status = 503
        result = self.client()
        self.assertEqual(result.returncode, 1)
        self.assertIn("loading", result.stderr)


if __name__ == "__main__":
    unittest.main()
