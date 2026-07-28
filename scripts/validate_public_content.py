#!/usr/bin/env python3
"""Fail-closed checks for the public research portfolio."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "sync" / "manifest.json"

IGNORED_PARTS = {".git", "__pycache__", ".sync-state"}
BLOCKED_PARTS = {
    "private",
    "licensed",
    "broker-research",
    "raw-exports",
    "source-documents",
    "transcripts",
    "models-private",
}
BLOCKED_SUFFIXES = {".key", ".pem", ".p12"}
TEXT_SUFFIXES = {
    ".css",
    ".csv",
    ".html",
    ".json",
    ".md",
    ".py",
    ".txt",
    ".yaml",
    ".yml",
}
SECRET_PATTERNS = {
    "API credential": re.compile(
        r"(?i)(api[_-]?key|client[_-]?secret|access[_-]?token|password)"
        r"\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{12,}"
    ),
    "Private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "Private Drive link": re.compile(r"https://drive\.google\.com/(?:drive/)?folders/"),
    "Private Notion link": re.compile(r"https://(?:www\.)?notion\.so/|https://app\.notion\.com/"),
}


def iter_files() -> list[Path]:
    return [
        path
        for path in ROOT.rglob("*")
        if path.is_file() and not any(part in IGNORED_PARTS for part in path.parts)
    ]


def validate_manifest(errors: list[str]) -> None:
    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"Invalid manifest: {exc}")
        return

    if not isinstance(manifest, dict):
        errors.append("Invalid manifest: top-level value must be an object")
        return
    if manifest.get("schema_version") != 1:
        errors.append("Invalid manifest: schema_version must be 1")

    approved_items = manifest.get("approved_items")
    if not isinstance(approved_items, list):
        errors.append("Invalid manifest: approved_items must be a list")
        return

    approved_targets: set[Path] = set()
    for item in approved_items:
        if not isinstance(item, dict):
            errors.append(f"Manifest item must be an object: {item!r}")
            continue
        relative_path = item.get("path")
        if (
            not isinstance(relative_path, str)
            or not relative_path.strip()
            or item.get("approved") is not True
        ):
            errors.append(f"Manifest item is not explicitly approved: {item!r}")
            continue
        resolved_root = ROOT.resolve()
        target = (resolved_root / relative_path).resolve()
        if resolved_root not in target.parents or not target.is_file():
            errors.append(f"Approved path is missing or outside repository: {relative_path}")
            continue
        if target in approved_targets:
            errors.append(f"Approved path is duplicated: {relative_path}")
            continue
        approved_targets.add(target)


def main() -> int:
    errors: list[str] = []
    validate_manifest(errors)

    for path in iter_files():
        relative = path.relative_to(ROOT)
        if any(part.lower() in BLOCKED_PARTS for part in relative.parts):
            errors.append(f"Blocked directory contains a file: {relative}")
        if path.suffix.lower() in BLOCKED_SUFFIXES:
            errors.append(f"Blocked credential file type: {relative}")
        if path.stat().st_size > 10 * 1024 * 1024:
            errors.append(f"File exceeds 10 MB public limit: {relative}")
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"Text-designated file is not UTF-8: {relative}")
            continue
        for label, pattern in SECRET_PATTERNS.items():
            if pattern.search(text):
                errors.append(f"{label} detected in {relative}")

    if errors:
        print("Public-content validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print("Public-content validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
