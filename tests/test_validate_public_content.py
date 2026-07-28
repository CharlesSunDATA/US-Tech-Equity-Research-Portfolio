from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import validate_public_content


class ValidateManifestTests(unittest.TestCase):
    def validate(self, manifest: object, files: tuple[str, ...] = ()) -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative_path in files:
                target = root / relative_path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("public research", encoding="utf-8")
            manifest_path = root / "sync" / "manifest.json"
            manifest_path.parent.mkdir(parents=True)
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            errors: list[str] = []
            with (
                patch.object(validate_public_content, "ROOT", root),
                patch.object(validate_public_content, "MANIFEST", manifest_path),
            ):
                validate_public_content.validate_manifest(errors)
            return errors

    def test_accepts_valid_empty_manifest(self) -> None:
        errors = self.validate({"schema_version": 1, "approved_items": []})
        self.assertEqual(errors, [])

    def test_rejects_non_object_manifest(self) -> None:
        errors = self.validate([])
        self.assertIn("top-level value must be an object", errors[0])

    def test_requires_supported_schema_version(self) -> None:
        errors = self.validate({"schema_version": 2, "approved_items": []})
        self.assertIn("schema_version must be 1", errors[0])

    def test_requires_approved_items_list(self) -> None:
        errors = self.validate({"schema_version": 1, "approved_items": {}})
        self.assertIn("approved_items must be a list", errors[0])

    def test_rejects_non_object_item(self) -> None:
        errors = self.validate({"schema_version": 1, "approved_items": ["docs/report.md"]})
        self.assertIn("Manifest item must be an object", errors[0])

    def test_rejects_duplicate_resolved_path(self) -> None:
        manifest = {
            "schema_version": 1,
            "approved_items": [
                {"path": "docs/report.md", "approved": True},
                {"path": "docs/./report.md", "approved": True},
            ],
        }
        errors = self.validate(manifest, ("docs/report.md",))
        self.assertIn("Approved path is duplicated", errors[0])


class ValidateBilingualPagesTests(unittest.TestCase):
    def validate(self, pages: dict[str, str]) -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative_path, content in pages.items():
                target = root / relative_path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")

            errors: list[str] = []
            with patch.object(validate_public_content, "ROOT", root):
                validate_public_content.validate_bilingual_pages(errors)
            return errors

    def test_accepts_complete_reciprocal_pairs(self) -> None:
        pages = {
            "docs/index.html": (
                '<html lang="en"><link hreflang="zh-Hant">'
                '<nav class="language-switch"><a href="zh/index.html">中文</a></nav>'
            ),
            "docs/zh/index.html": (
                '<html lang="zh-Hant"><link hreflang="en">'
                '<nav class="language-switch"><a href="../index.html">EN</a></nav>'
            ),
            "docs/reports/example.html": (
                '<html lang="en"><link hreflang="zh-Hant">'
                '<nav class="language-switch"><a href="../zh/reports/example.html">中文</a></nav>'
            ),
            "docs/zh/reports/example.html": (
                '<html lang="zh-Hant"><link hreflang="en">'
                '<nav class="language-switch"><a href="../../reports/example.html">EN</a></nav>'
            ),
        }
        self.assertEqual(self.validate(pages), [])

    def test_rejects_missing_chinese_report(self) -> None:
        pages = {
            "docs/index.html": (
                '<html lang="en"><link hreflang="zh-Hant">'
                '<nav class="language-switch"><a href="zh/index.html">中文</a></nav>'
            ),
            "docs/zh/index.html": (
                '<html lang="zh-Hant"><link hreflang="en">'
                '<nav class="language-switch"><a href="../index.html">EN</a></nav>'
            ),
            "docs/reports/example.html": '<html lang="en">',
        }
        errors = self.validate(pages)
        self.assertIn(
            "Traditional Chinese page is missing: docs/zh/reports/example.html",
            errors,
        )


if __name__ == "__main__":
    unittest.main()
