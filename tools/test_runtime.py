"""Offline tests for release metadata, sync generator, and the local client."""
import copy
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

from check_release import ROOT, validate
from sync_release_files import CURRENT_BEGIN, CURRENT_END, main as sync_main, parse_model_sha256sums, sync_files


def copy_release_fixture(dst: Path) -> Path:
    (dst / "install").mkdir(parents=True, exist_ok=True)
    for rel in ("MANIFEST.json", "MODEL-SHA256SUMS", "install/catalog.json"):
        shutil.copy(ROOT / rel, dst / rel)
    return dst


class TestCatalog(unittest.TestCase):
    def test_live_repo_validates_all_families(self):
        validate(ROOT)
        manifest = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(manifest["hf_models"]), 9)

    def test_rejects_stale_profile_or_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "install").mkdir()
            for path in ("MANIFEST.json", "MODEL-SHA256SUMS"):
                shutil.copy(ROOT / path, root / path)
            for field in ("url", "sha256", "profile"):
                with self.subTest(field=field):
                    catalog = json.loads((ROOT / "install/catalog.json").read_text(encoding="utf-8"))
                    package = catalog["packages"]["windows"]["sm89"]
                    if field == "profile":
                        package["model_assets"]["qwen4-mid-512k"].pop()
                    else:
                        package[field] = "stale"
                    (root / "install/catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        validate(root)

    def test_accepts_new_family_with_aliases_and_mixed_file_commits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_release_fixture(Path(tmp))
            manifest = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
            commit_a = "a" * 40
            commit_b = "b" * 40
            sha_m = "1" * 64
            sha_d = "2" * 64
            manifest["hf_models"]["future_model"] = {
                "repo_id": "YourHighnessLA/Future-Model",
                "commit": commit_a,
                "aliases": ["future-low", "future-alt"],
                "files": {
                    "Future-Model.gguf": {
                        "filename": "Future-Model.gguf",
                        "bytes": 1234,
                        "sha256": sha_m,
                        "url": f"https://huggingface.co/YourHighnessLA/Future-Model/resolve/{commit_a}/Future-Model.gguf",
                        "repo_id": "YourHighnessLA/Future-Model",
                        "commit": commit_a,
                    },
                    "dflash-Future-Model-Q2K.gguf": {
                        "filename": "dflash-Future-Model-Q2K.gguf",
                        "bytes": 567,
                        "sha256": sha_d,
                        "url": f"https://huggingface.co/YourHighnessLA/Future-Model/resolve/{commit_b}/dflash-Future-Model-Q2K.gguf",
                        "repo_id": "YourHighnessLA/Future-Model",
                        "commit": commit_b,
                    },
                },
            }
            (root / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            sync_files(root)
            validate(root)
            catalog = json.loads((root / "install/catalog.json").read_text(encoding="utf-8"))
            for alias in ("future-low", "future-alt"):
                self.assertEqual(
                    [r["key"] for r in catalog["packages"]["linux"]["sm86"]["model_assets"][alias]],
                    ["model", "draft"],
                )

    def test_rejects_missing_or_mismatched_current_pin_while_allowing_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_release_fixture(Path(tmp))
            original = (root / "MODEL-SHA256SUMS").read_text(encoding="utf-8")
            with_legacy = original + "\n# Legacy test\n" + ("f" * 64) + "  Old-Artifact.gguf\n"
            (root / "MODEL-SHA256SUMS").write_text(with_legacy, encoding="utf-8")
            validate(root)

            # Drop one line from the current-release block.
            lines = original.splitlines()
            start = lines.index(CURRENT_BEGIN)
            end = lines.index(CURRENT_END)
            drop_idx = next(i for i in range(start + 1, end) if lines[i] and not lines[i].startswith("#"))
            dropped = lines[:drop_idx] + lines[drop_idx + 1:]
            (root / "MODEL-SHA256SUMS").write_text("\n".join(dropped) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                validate(root)

            # Corrupt a hash inside the current-release block.
            corrupted = list(lines)
            digest, fname = corrupted[drop_idx].split()
            flipped = ("0" if digest[0] != "0" else "1") + digest[1:]
            corrupted[drop_idx] = f"{flipped}  {fname}"
            (root / "MODEL-SHA256SUMS").write_text("\n".join(corrupted) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                validate(root)


class TestReleaseSync(unittest.TestCase):
    def test_check_passes_on_live_repo_and_detects_drift(self):
        self.assertEqual(sync_main(["--root", str(ROOT), "--check"]), 0)
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_release_fixture(Path(tmp))
            self.assertEqual(sync_main(["--root", str(root), "--check"]), 0)

            cat_path = root / "install/catalog.json"
            cat_text = cat_path.read_text(encoding="utf-8")
            cat_path.write_text(cat_text + "\n", encoding="utf-8")
            self.assertEqual(sync_main(["--root", str(root), "--check"]), 1)
            cat_path.write_text(cat_text, encoding="utf-8")

            sums_path = root / "MODEL-SHA256SUMS"
            sums_path.write_text(sums_path.read_text(encoding="utf-8") + "# drift\n", encoding="utf-8")
            self.assertEqual(sync_main(["--root", str(root), "--check"]), 1)

    def test_upgrade_archives_superseded_pin_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_release_fixture(Path(tmp))
            manifest = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
            old_name = next(k for k in manifest["hf_models"]["glimmer_mid"]["files"] if "dflash" in k.lower())
            old_draft = manifest["hf_models"]["glimmer_mid"]["files"].pop(old_name)
            new_commit = "c" * 40
            new_sha = "d" * 64
            new_name = "dflash-Muse-Glimmer-1.5-30B-TEST-v9.gguf"
            manifest["release"] = "l0xre-v9.9.9"
            manifest["hf_models"]["glimmer_mid"]["files"][new_name] = {
                "filename": new_name,
                "bytes": 999999,
                "sha256": new_sha,
                "url": f"https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA/resolve/{new_commit}/{new_name}",
                "repo_id": "YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Mid-16GB-QSA",
                "commit": new_commit,
            }
            for asset in manifest["assets"]:
                asset["filename"] = re.sub(r"v\d+\.\d+\.\d+", "v9.9.9", asset["filename"])
            raw_manifest = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
            (root / "MANIFEST.json").write_bytes(raw_manifest)

            sync_files(root)
            first_catalog = (root / "install/catalog.json").read_text(encoding="utf-8")
            first_sums = (root / "MODEL-SHA256SUMS").read_text(encoding="utf-8")
            # Running twice must be byte-for-byte idempotent.
            self.assertEqual(sync_files(root), [])
            self.assertEqual((root / "install/catalog.json").read_text(encoding="utf-8"), first_catalog)
            self.assertEqual((root / "MODEL-SHA256SUMS").read_text(encoding="utf-8"), first_sums)
            self.assertEqual(sync_main(["--root", str(root), "--check"]), 0)
            validate(root)

            catalog = json.loads(first_catalog)
            self.assertEqual(catalog["release"], "l0xre-v9.9.9")
            self.assertEqual(
                catalog["packages"]["linux"]["sm86"]["manifest_sha256"],
                hashlib.sha256(raw_manifest).hexdigest(),
            )
            _, current_entries, legacy_entries = parse_model_sha256sums(first_sums)
            self.assertIn((new_sha, new_name), current_entries)
            # Old draft stays current via glimmer_sweetspot; verify legacy pins kept intact.
            self.assertIn((old_draft["sha256"], old_draft["filename"]), current_entries)
            # Replace glimmer_sweetspot too so the old draft must move into legacy.
            manifest["hf_models"]["glimmer_sweetspot"]["files"].pop(old_name)
            manifest["hf_models"]["glimmer_sweetspot"]["files"][new_name] = copy.deepcopy(
                manifest["hf_models"]["glimmer_mid"]["files"][new_name]
            )
            (root / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            sync_files(root)
            _, current_after, legacy_after = parse_model_sha256sums((root / "MODEL-SHA256SUMS").read_text(encoding="utf-8"))
            self.assertNotIn((old_draft["sha256"], old_draft["filename"]), current_after)
            self.assertIn((old_draft["sha256"], old_draft["filename"]), legacy_after)
            self.assertEqual(sync_files(root), [])
            validate(root)

    def test_from_assets_imports_mixed_commits_and_rejects_alias_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_release_fixture(Path(tmp))
            manifest = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
            assets_json = {}
            prof_map = {
                "inkling": ("inkling-1m", "inkling-512k"),
                "qwen4": ("qwen4-1m", "qwen4-512k"),
                "qwen4_mid": ("qwen4-mid-1m",),
                "qwen4_high": ("qwen4-high-1m",),
                "glimmer_low": ("glimmer-low",),
                "glimmer_mid": ("glimmer-mid",),
                "glimmer_sweetspot": ("glimmer-high",),
                "qwen38_low": ("qwen38-low",),
                "qwen38_mid": ("qwen38-mid",),
            }
            for fam, profs in prof_map.items():
                role_map = {}
                for fname, rec in manifest["hf_models"][fam]["files"].items():
                    key = "mmproj" if fname.startswith("mmproj-") else (
                        "draft_head" if fname.startswith("draft-head-") else (
                            "draft" if "dflash" in fname.lower() else (
                                "model_2" if "00002-of-00002" in fname else "model"
                            )
                        )
                    )
                    role_map[key] = {
                        "filename": rec["filename"],
                        "bytes": rec["bytes"],
                        "sha256": rec["sha256"],
                        "url": rec["url"],
                    }
                for prof in profs:
                    assets_json[prof] = copy.deepcopy(role_map)

            new_commit = "e" * 40
            new_sha = "a" * 64
            new_name = "dflash-Muse-Glimmer-1.5-30B-Q2K-FFN-v2.gguf"
            assets_json["glimmer-low"]["draft"] = {
                "filename": new_name,
                "bytes": 777777,
                "sha256": new_sha,
                "url": f"https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA/resolve/{new_commit}/{new_name}",
            }
            assets_path = root / "assets.json"
            assets_path.write_text(json.dumps(assets_json, indent=2), encoding="utf-8")

            self.assertEqual(sync_main(["--root", str(root), "--from-assets", str(assets_path)]), 0)
            self.assertEqual(sync_main(["--root", str(root), "--check"]), 0)
            validate(root)
            updated = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
            self.assertEqual(updated["hf_models"]["glimmer_low"]["files"][new_name]["commit"], new_commit)
            self.assertEqual(
                updated["hf_models"]["glimmer_low"]["commit"],
                manifest["hf_models"]["glimmer_low"]["commit"],
            )

            # Alias disagreement inside assets.json must fail cleanly.
            assets_json["inkling-512k"]["draft"]["bytes"] += 1
            assets_path.write_text(json.dumps(assets_json, indent=2), encoding="utf-8")
            self.assertEqual(sync_main(["--root", str(root), "--from-assets", str(assets_path)]), 1)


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
