"""Cross-check the offline installer catalog against the published manifest and model pins."""
import hashlib
import json
from pathlib import Path
import re

from sync_release_files import (
    REPO,
    ROOT,
    build_model_assets,
    expected_routes,
    file_hf_origin,
    parse_model_sha256sums,
)

_SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
_SHA64_RE = re.compile(r"^[0-9a-f]{64}$")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def validate(root=ROOT):
    root = Path(root)
    raw = (root / "MANIFEST.json").read_bytes()
    manifest = json.loads(raw)
    catalog = json.loads((root / "install/catalog.json").read_bytes())
    tag = manifest["release"]
    check(tag == catalog["release"], "Wrong release tag")
    check(catalog["release_source_commit"] == manifest["source_commit"], "Source commit differs")

    expected = expected_routes()
    routes = {(os_name, arch) for os_name, group in catalog["packages"].items() for arch in group}
    check(routes == expected, "Incomplete or unexpected installer routes")

    hf_models = manifest.get("hf_models")
    check(isinstance(hf_models, dict) and bool(hf_models), "Missing hf_models in MANIFEST.json")

    expected_current_pins = set()
    for family, model in hf_models.items():
        check(_SHA40_RE.fullmatch(model["commit"]), f"Unpinned revision for {family}")
        files = model.get("files")
        check(isinstance(files, dict) and bool(files), f"Missing files for {family}")
        for name, record in files.items():
            file_repo, file_commit = file_hf_origin(model, record)
            check(_SHA40_RE.fullmatch(file_commit), f"Unpinned revision for {family}/{name}")
            check(_SHA64_RE.fullmatch(record["sha256"]), f"Invalid sha256 for {family}/{name}")
            check(
                isinstance(record["bytes"], int) and not isinstance(record["bytes"], bool) and record["bytes"] > 0,
                f"Invalid byte size for {family}/{name}",
            )
            url = f"https://huggingface.co/{file_repo}/resolve/{file_commit}/{name}"
            check(record["url"] == url and record["filename"] == name, f"Wrong model URL for {name}")
            expected_current_pins.add((record["sha256"], name))

    profiles = build_model_assets(manifest)

    sums_text = (root / "MODEL-SHA256SUMS").read_text(encoding="utf-8")
    has_markers, current_entries, legacy_entries = parse_model_sha256sums(sums_text)
    if has_markers:
        current_by_name = {}
        for digest, name in current_entries:
            prev = current_by_name.get(name)
            check(prev is None or prev == digest, f"Conflicting current-release hashes in MODEL-SHA256SUMS for {name}")
            current_by_name[name] = digest
        check(
            set(current_entries) == expected_current_pins,
            "MODEL-SHA256SUMS current-release section differs from manifest",
        )
    else:
        all_entries = set(current_entries) | set(legacy_entries)
        missing_pins = sorted(expected_current_pins - all_entries)
        check(not missing_pins, f"MODEL-SHA256SUMS missing manifest pins: {missing_pins}")

    manifest_sha = hashlib.sha256(raw).hexdigest()
    remaining = set(expected)
    for asset in manifest["assets"]:
        os_name, arch = asset["platform"], asset["arch"]
        check((os_name, arch) in remaining, f"Unexpected or duplicate route {os_name}/{arch}")
        remaining.remove((os_name, arch))
        package = catalog["packages"][os_name][arch]
        name = asset["filename"]
        url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"
        check(package["url"] == url, f"Incorrect download route for {name}")
        check(package["manifest_sha256"] == manifest_sha, f"Manifest digest for {name}")
        check(package.get("artifact_build_tag") == tag, f"Incorrect artifact_build_tag for {name}")
        for field in ("bytes", "filename", "sha256"):
            check(package[field] == asset[field], f"Incorrect {field} for {name}")
        assets = package["model_assets"]
        check(assets.keys() == profiles.keys(), f"Profile mismatch for {name}")
        for alias, expected_rows in profiles.items():
            rows = assets[alias]
            check([row["key"] for row in rows] == [row["key"] for row in expected_rows], f"Wrong model parts for {name}/{alias}")
            check([row["filename"] for row in rows] == [row["filename"] for row in expected_rows], f"Wrong files for {name}/{alias}")
            for row, expected_row in zip(rows, expected_rows):
                for field in ("bytes", "sha256", "url"):
                    check(row[field] == expected_row[field], f"Wrong {field} for {name}/{alias}/{row['key']}")
    check(not remaining, f"Missing release archives {remaining}")


if __name__ == "__main__":
    validate()
    print("Release manifest, installer routes, profiles and model checksums agree.")
