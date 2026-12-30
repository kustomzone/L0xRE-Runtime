#!/usr/bin/env python3
"""Synchronize install/catalog.json and MODEL-SHA256SUMS from MANIFEST.json."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
REPO = "seanyourhighness/L0xRE-Runtime"
EXPECTED_PLATFORMS = ("linux", "windows")
EXPECTED_ARCHES = ("sm86", "sm89", "sm120")

CURRENT_BEGIN = "# --- BEGIN CURRENT RELEASE PINS ---"
CURRENT_END = "# --- END CURRENT RELEASE PINS ---"
LEGACY_HEADER = "# --- LEGACY PINNED ARTIFACTS (preserved for older releases) ---"

DEFAULT_FAMILY_ALIASES = {
    "inkling": ("inkling", "inkling-1m", "inkling-512k"),
    "qwen4": ("qwen", "qwen4", "qwen4-1m", "qwen4-512k", "qwen4-8gb", "qwen4-reduced-12gb"),
    "qwen4_mid": ("qwen4-mid", "qwen4-mid-1m", "qwen4-mid-512k", "qwen4-mid-12gb"),
    "qwen4_high": ("qwen4-high", "qwen4-high-1m", "qwen4-high-512k", "qwen4-high-16gb"),
    "glimmer_low": ("glimmer-low",),
    "glimmer_mid": ("glimmer-mid",),
    "glimmer_sweetspot": ("glimmer-high",),
    "qwen38_low": ("qwen38-low",),
    "qwen38_mid": ("qwen38-mid",),
}

DEFAULT_FAMILY_ASSETS_PROFILE = {
    "inkling": "inkling-1m",
    "qwen4": "qwen4-1m",
    "qwen4_mid": "qwen4-mid-1m",
    "qwen4_high": "qwen4-high-1m",
    "glimmer_low": "glimmer-low",
    "glimmer_mid": "glimmer-mid",
    "glimmer_sweetspot": "glimmer-high",
    "qwen38_low": "qwen38-low",
    "qwen38_mid": "qwen38-mid",
}

_SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
_SHA64_RE = re.compile(r"^[0-9a-f]{64}$")
_SHARD_RE = re.compile(r"-(\d{5})-of-(\d{5})\.gguf$")
_HF_URL_RE = re.compile(r"^https://huggingface\.co/([^/]+/[^/]+)/resolve/([0-9a-f]{40})/(.+)$")
_SUM_LINE_RE = re.compile(r"^([0-9a-f]{64})\s+(\S+)$")

_GENERATED_BANNERS = (
    "# L0xRE ",
    "# Generated current-release section ",
    "# Do not hand-edit the current-release section",
)


def expected_routes() -> set[tuple[str, str]]:
    return {(os_name, arch) for os_name in EXPECTED_PLATFORMS for arch in EXPECTED_ARCHES}


def family_aliases(family: str, model: dict) -> tuple[str, ...]:
    if "aliases" in model:
        aliases = model["aliases"]
        if not isinstance(aliases, list) or not aliases or not all(isinstance(a, str) and a for a in aliases):
            raise ValueError(f"Invalid aliases list for family {family}")
        if len(set(aliases)) != len(aliases):
            raise ValueError(f"Duplicate alias inside family {family}")
        return tuple(aliases)
    if family in DEFAULT_FAMILY_ALIASES:
        return DEFAULT_FAMILY_ALIASES[family]
    return (family.replace("_", "-"),)


def family_assets_profile(family: str, model: dict) -> str:
    if isinstance(model.get("assets_profile"), str) and model["assets_profile"]:
        return model["assets_profile"]
    if family in DEFAULT_FAMILY_ASSETS_PROFILE:
        return DEFAULT_FAMILY_ASSETS_PROFILE[family]
    return family_aliases(family, model)[0]


def infer_asset_key(filename: str, record: dict | None = None) -> str:
    if record and isinstance(record.get("key"), str) and record["key"]:
        return record["key"]
    lower = filename.lower()
    if lower.startswith("mmproj-"):
        return "mmproj"
    if lower.startswith("draft-head-"):
        return "draft_head"
    if "dflash" in lower:
        return "draft"
    match = _SHARD_RE.search(lower)
    if match:
        shard = int(match.group(1))
        return "model" if shard == 1 else f"model_{shard}"
    return "model"


def file_hf_origin(model: dict, record: dict) -> tuple[str, str]:
    repo_id = record.get("repo_id", model["repo_id"])
    commit = record.get("commit", model["commit"])
    return repo_id, commit


def build_model_assets(manifest: dict) -> dict[str, list[dict]]:
    hf_models = manifest.get("hf_models")
    if not isinstance(hf_models, dict) or not hf_models:
        raise ValueError("MANIFEST.json hf_models must be a non-empty object")
    model_assets: dict[str, list[dict]] = {}
    for family, model in hf_models.items():
        files = model.get("files")
        if not isinstance(files, dict) or not files:
            raise ValueError(f"MANIFEST.json hf_models.{family}.files must be a non-empty object")
        rows: list[dict] = []
        seen_keys: set[str] = set()
        for name, record in files.items():
            key = infer_asset_key(name, record)
            if key in seen_keys:
                raise ValueError(f"Duplicate asset key {key!r} in family {family}")
            seen_keys.add(key)
            rows.append({
                "key": key,
                "filename": record["filename"],
                "bytes": record["bytes"],
                "sha256": record["sha256"],
                "url": record["url"],
            })
        for alias in family_aliases(family, model):
            if alias in model_assets:
                raise ValueError(f"Duplicate profile alias {alias!r} across families")
            model_assets[alias] = copy.deepcopy(rows)
    return model_assets


def parse_model_sha256sums(text: str) -> tuple[bool, list[tuple[str, str]], list[tuple[str, str]]]:
    """Return (has_markers, current_entries, legacy_entries) from MODEL-SHA256SUMS text."""
    lines = text.splitlines()
    begin_count = sum(1 for line in lines if line.strip() == CURRENT_BEGIN)
    end_count = sum(1 for line in lines if line.strip() == CURRENT_END)
    if begin_count != end_count or begin_count > 1:
        raise ValueError("MODEL-SHA256SUMS has malformed current-release section markers")
    has_markers = begin_count == 1
    in_current = False
    saw_end = False
    current_entries: list[tuple[str, str]] = []
    legacy_entries: list[tuple[str, str]] = []
    for lineno, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()
        if not line:
            continue
        if line == CURRENT_BEGIN:
            if saw_end:
                raise ValueError("MODEL-SHA256SUMS has out-of-order current-release markers")
            in_current = True
            continue
        if line == CURRENT_END:
            if not in_current:
                raise ValueError("MODEL-SHA256SUMS has stray end marker")
            in_current = False
            saw_end = True
            continue
        if line.startswith("#"):
            continue
        match = _SUM_LINE_RE.match(line)
        if not match:
            raise ValueError(f"MODEL-SHA256SUMS:{lineno}: invalid checksum line: {line!r}")
        entry = (match.group(1), match.group(2))
        if in_current:
            current_entries.append(entry)
        else:
            legacy_entries.append(entry)
    return has_markers, current_entries, legacy_entries


def render_catalog(
    manifest_raw: bytes,
    manifest: dict,
    existing_catalog: dict,
    artifact_build_commit: str | None = None,
) -> str:
    if artifact_build_commit is not None and not _SHA40_RE.fullmatch(artifact_build_commit):
        raise ValueError(f"Invalid --artifact-build-commit (expected 40 lowercase hex): {artifact_build_commit!r}")
    catalog = copy.deepcopy(existing_catalog)
    tag = manifest["release"]
    catalog["release"] = tag
    catalog["release_source_commit"] = manifest["source_commit"]
    manifest_sha = hashlib.sha256(manifest_raw).hexdigest()
    model_assets = build_model_assets(manifest)

    routes = expected_routes()
    seen: set[tuple[str, str]] = set()
    for asset in manifest["assets"]:
        os_name, arch = asset["platform"], asset["arch"]
        route = (os_name, arch)
        if route not in routes or route in seen:
            raise ValueError(f"Unexpected or duplicate route {os_name}/{arch} in MANIFEST.json")
        seen.add(route)
        try:
            package = catalog["packages"][os_name][arch]
        except KeyError as exc:
            raise ValueError(f"install/catalog.json missing package route {os_name}/{arch}") from exc
        filename = asset["filename"]
        package["filename"] = filename
        package["bytes"] = asset["bytes"]
        package["sha256"] = asset["sha256"]
        package["url"] = f"https://github.com/{REPO}/releases/download/{tag}/{filename}"
        package["artifact_build_tag"] = tag
        if artifact_build_commit is not None:
            package["artifact_build_commit"] = artifact_build_commit
        package["manifest_sha256"] = manifest_sha
        package["model_assets"] = copy.deepcopy(model_assets)
    if seen != routes:
        raise ValueError(f"MANIFEST.json missing release archives for routes: {sorted(routes - seen)}")
    return json.dumps(catalog, indent=2) + "\n"


def _is_banner_comment(line: str) -> bool:
    if line in (CURRENT_BEGIN, CURRENT_END, LEGACY_HEADER):
        return True
    return any(line.startswith(prefix) for prefix in _GENERATED_BANNERS)


def render_model_sha256sums(manifest: dict, existing_text: str) -> str:
    tag = manifest["release"]
    display_ver = tag.removeprefix("l0xre-")

    current_groups: dict[tuple[str, str], list[tuple[str, str]]] = {}
    current_pairs: set[tuple[str, str]] = set()
    for model in manifest["hf_models"].values():
        for name, record in model["files"].items():
            repo_id, commit = file_hf_origin(model, record)
            group_key = (repo_id, commit)
            pair = (record["sha256"], name)
            current_pairs.add(pair)
            entries = current_groups.setdefault(group_key, [])
            if pair not in entries:
                entries.append(pair)

    legacy_groups: dict[str, list[tuple[str, str]]] = {}
    legacy_seen: set[tuple[str, str]] = set()
    current_comment = "# Preserved legacy artifacts"
    for raw_line in existing_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            if not _is_banner_comment(line):
                current_comment = line
            continue
        match = _SUM_LINE_RE.match(line)
        if not match:
            raise ValueError(f"MODEL-SHA256SUMS contains invalid checksum line: {line!r}")
        pair = (match.group(1), match.group(2))
        if pair in current_pairs or pair in legacy_seen:
            continue
        legacy_seen.add(pair)
        legacy_groups.setdefault(current_comment, []).append(pair)

    out: list[str] = [
        f"# L0xRE {display_ver} pinned model artifacts",
        "# Generated current-release section from MANIFEST.json by tools/sync_release_files.py.",
        "# Do not hand-edit the current-release section; run: python3 tools/sync_release_files.py",
        CURRENT_BEGIN,
    ]
    for group_idx, ((repo_id, commit), entries) in enumerate(current_groups.items()):
        if group_idx > 0:
            out.append("")
        out.append(f"# {repo_id} @ {commit}")
        for digest, filename in entries:
            out.append(f"{digest}  {filename}")
    out.append(CURRENT_END)

    if legacy_groups:
        out.append("")
        out.append(LEGACY_HEADER)
        for group_idx, (header, entries) in enumerate(legacy_groups.items()):
            if group_idx > 0:
                out.append("")
            out.append(header)
            for digest, filename in entries:
                out.append(f"{digest}  {filename}")

    return "\n".join(out) + "\n"


def apply_assets_json(manifest: dict, assets_data: dict) -> None:
    """Update manifest['hf_models'] in place from a launcher assets.json payload."""
    hf_models = manifest.get("hf_models")
    if not isinstance(hf_models, dict) or not hf_models:
        raise ValueError("MANIFEST.json hf_models must be a non-empty object")
    for family, model in hf_models.items():
        primary = family_assets_profile(family, model)
        if primary not in assets_data:
            raise ValueError(f"assets.json missing profile {primary!r} for family {family}")
        expected_map = assets_data[primary]
        for alias in family_aliases(family, model):
            if alias in assets_data and assets_data[alias] != expected_map:
                raise ValueError(
                    f"assets.json alias {alias!r} disagrees with primary profile {primary!r} for family {family}"
                )
        new_files: dict[str, dict] = {}
        model_origin: tuple[str, str] | None = None
        first_origin: tuple[str, str] | None = None
        for role_key, entry in expected_map.items():
            url = entry["url"]
            match = _HF_URL_RE.match(url)
            if not match:
                raise ValueError(f"assets.json[{primary}].{role_key} URL must be pinned to a 40-hex HF commit: {url!r}")
            repo_id, commit, url_name = match.groups()
            filename = entry["filename"]
            if url_name != filename:
                raise ValueError(f"assets.json[{primary}].{role_key} filename {filename!r} != URL tail {url_name!r}")
            size = entry["bytes"]
            digest = entry["sha256"]
            if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
                raise ValueError(f"assets.json[{primary}].{role_key} invalid byte size: {size!r}")
            if not _SHA64_RE.fullmatch(digest):
                raise ValueError(f"assets.json[{primary}].{role_key} invalid sha256: {digest!r}")
            record = {
                "filename": filename,
                "bytes": size,
                "sha256": digest,
                "url": url,
                "repo_id": repo_id,
                "commit": commit,
            }
            if infer_asset_key(filename) != role_key:
                record["key"] = role_key
            if filename in new_files:
                raise ValueError(f"assets.json[{primary}] contains duplicate filename {filename!r}")
            new_files[filename] = record
            if first_origin is None:
                first_origin = (repo_id, commit)
            if role_key == "model":
                model_origin = (repo_id, commit)
        origin = model_origin or first_origin
        if origin is None:
            raise ValueError(f"assets.json[{primary}] has no files")
        model["repo_id"], model["commit"] = origin
        model["files"] = new_files


def apply_release_manifest(manifest: dict, release_manifest: dict) -> None:
    """Import release metadata and archive entries from release-manifest-vX.Y.Z.json."""
    for field in ("release", "source_commit", "l0xre_kv_commit", "timestamp_utc", "assets"):
        if field in release_manifest:
            manifest[field] = copy.deepcopy(release_manifest[field])


def sync_files(
    root: Path = ROOT,
    *,
    check_only: bool = False,
    from_assets: Path | None = None,
    release_manifest: Path | None = None,
    artifact_build_commit: str | None = None,
) -> list[str]:
    """Generate or check install/catalog.json and MODEL-SHA256SUMS. Return list of drifted paths."""
    manifest_path = root / "MANIFEST.json"
    catalog_path = root / "install/catalog.json"
    sums_path = root / "MODEL-SHA256SUMS"

    manifest_raw = manifest_path.read_bytes()
    manifest = json.loads(manifest_raw)
    manifest_changed = False

    if release_manifest is not None:
        apply_release_manifest(manifest, json.loads(release_manifest.read_text(encoding="utf-8")))
        manifest_changed = True
    if from_assets is not None:
        apply_assets_json(manifest, json.loads(from_assets.read_text(encoding="utf-8")))
        manifest_changed = True
    if manifest_changed:
        manifest_raw = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")

    existing_catalog_text = catalog_path.read_text(encoding="utf-8")
    existing_sums_text = sums_path.read_text(encoding="utf-8")
    expected_catalog_text = render_catalog(
        manifest_raw,
        manifest,
        json.loads(existing_catalog_text),
        artifact_build_commit=artifact_build_commit,
    )
    expected_sums_text = render_model_sha256sums(manifest, existing_sums_text)

    drifted: list[str] = []
    if manifest_changed:
        drifted.append("MANIFEST.json")
    if existing_catalog_text != expected_catalog_text:
        drifted.append("install/catalog.json")
    if existing_sums_text != expected_sums_text:
        drifted.append("MODEL-SHA256SUMS")

    if not check_only:
        if manifest_changed:
            manifest_path.write_bytes(manifest_raw)
        if existing_catalog_text != expected_catalog_text:
            catalog_path.write_text(expected_catalog_text, encoding="utf-8")
        if existing_sums_text != expected_sums_text:
            sums_path.write_text(expected_sums_text, encoding="utf-8")
    return drifted


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root containing MANIFEST.json")
    parser.add_argument("--check", action="store_true", help="Fail if generated files differ from disk")
    parser.add_argument("--from-assets", type=Path, help="Import hf_models pins from a launcher assets.json")
    parser.add_argument("--release-manifest", type=Path, help="Import release metadata/assets from release-manifest-vX.Y.Z.json")
    parser.add_argument("--artifact-build-commit", help="Set packages[*][*].artifact_build_commit (40-hex SHA)")
    args = parser.parse_args(argv)

    if args.check and (args.from_assets or args.release_manifest or args.artifact_build_commit):
        print("Error: --check cannot be combined with --from-assets, --release-manifest, or --artifact-build-commit", file=sys.stderr)
        return 2

    try:
        drifted = sync_files(
            args.root,
            check_only=args.check,
            from_assets=args.from_assets,
            release_manifest=args.release_manifest,
            artifact_build_commit=args.artifact_build_commit,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.check:
        if drifted:
            print(
                f"Out of sync with MANIFEST.json: {', '.join(drifted)}. "
                "Run: python3 tools/sync_release_files.py",
                file=sys.stderr,
            )
            return 1
        print("install/catalog.json and MODEL-SHA256SUMS match MANIFEST.json.")
        return 0

    if drifted:
        print(f"Updated from MANIFEST.json: {', '.join(drifted)}")
    else:
        print("Already in sync with MANIFEST.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
