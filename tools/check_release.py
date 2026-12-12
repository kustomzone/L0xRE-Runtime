"""Cross-check the offline installer catalog against the published manifest and model pins."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
REPO = "seanyourhighness/L0xRE-Runtime"
FAMILIES = {
    "inkling": ("inkling", "inkling-1m", "inkling-512k"),
    "qwen4": ("qwen", "qwen4", "qwen4-1m", "qwen4-512k"),
    "qwen4_mid": ("qwen4-mid", "qwen4-mid-1m", "qwen4-mid-512k"),
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def validate(root=ROOT):
    raw = (root / "MANIFEST.json").read_bytes()
    manifest = json.loads(raw)
    catalog = json.loads((root / "install/catalog.json").read_bytes())
    tag = manifest["release"]
    check(tag == catalog["release"], "Wrong release tag")
    check(catalog["release_source_commit"] == manifest["source_commit"], "Source commit differs")
    expected = {(os, arch) for os in ("linux", "windows") for arch in ("sm86", "sm89", "sm120")}
    routes = {(os, arch) for os, group in catalog["packages"].items() for arch in group}
    check(routes == expected, "Incomplete or unexpected installer routes")
    checksums = []
    profiles = {}
    for family, aliases in FAMILIES.items():
        model = manifest["hf_models"][family]
        check(re.fullmatch("[0-9a-f]{40}", model["commit"]), f"Unpinned revision for {family}")
        for name, record in model["files"].items():
            url = f"https://huggingface.co/{model['repo_id']}/resolve/{model['commit']}/{name}"
            check(record["url"] == url and record["filename"] == name, f"Wrong model URL for {name}")
            checksums.append((record["sha256"], name))
        for alias in aliases:
            profiles[alias] = model["files"]
    pins = (root / "MODEL-SHA256SUMS").read_text().splitlines()
    actual = [tuple(line.split()) for line in pins if line.strip() and not line.startswith("#")]
    check(sorted(actual) == sorted(checksums), "MODEL-SHA256SUMS differs from manifest")
    for asset in manifest["assets"]:
        os, arch = asset["platform"], asset["arch"]
        check((os, arch) in expected, f"Unexpected or duplicate route {os}/{arch}")
        expected.remove((os, arch))
        package = catalog["packages"][os][arch]
        name = asset["filename"]
        url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"
        check(package["url"] == url, f"Incorrect download route for {name}")
        check(package["manifest_sha256"] == hashlib.sha256(raw).hexdigest(), f"Manifest digest for {name}")
        for field in ("bytes", "filename", "sha256"):
            check(package[field] == asset[field], f"Incorrect {field} for {name}")
        assets = package["model_assets"]
        check(assets.keys() == profiles.keys(), f"Profile mismatch for {name}")
        for alias, files in profiles.items():
            rows = assets[alias]
            keys = ["model", "draft", "mmproj"] if alias.startswith("inkling") else ["model", "model_2", "draft", "mmproj"]
            check([row["key"] for row in rows] == keys, f"Wrong model parts for {name}/{alias}")
            check([row["filename"] for row in rows] == list(files), f"Wrong files for {name}/{alias}")
            for row in rows:
                for field in ("bytes", "sha256", "url"):
                    check(row[field] == files[row["filename"]][field], f"Wrong {field} for {name}/{alias}/{row['key']}")
    check(not expected, f"Missing release archives {expected}")


if __name__ == "__main__":
    validate()
    print("Release manifest, installer routes, profiles and model checksums agree.")
