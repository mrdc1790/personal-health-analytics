from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import inspect_export


class ExportInspectorTests(unittest.TestCase):
    def test_directory_reads_only_selected_header_and_preserves_source(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "sample.csv"
            original = b'metadata line\n"event","estimated, value"\nprivate event,sensitive value\n'
            source.write_bytes(original)
            (root / "sidecar.json").write_text('{"private": "value"}', encoding="utf-8")
            basic = inspect_export.inspect(root)
            self.assertEqual(basic["formats"], {"csv": 1, "json": 1})
            self.assertNotIn("columns", basic["files"][0])
            inspected = inspect_export.inspect(root, header_row=2)
            self.assertEqual(inspected["files"][0]["columns"], ["event", "estimated, value"])
            self.assertNotIn("sensitive value", str(inspected))
            self.assertEqual(source.read_bytes(), original)

    def test_zip_reads_headers_without_extraction_and_reports_unknown_encoding(self):
        with TemporaryDirectory() as temp:
            src = Path(temp) / "export.zip"
            with ZipFile(src, "w") as archive:
                archive.writestr("data/events.tsv", "date\tmetric\n2026-01-01\tvalue")
                archive.writestr("data/bad.csv", b"\xff")
                archive.writestr("activity.fit", b"synthetic")
            result = inspect_export.inspect(src, header_row=1)
            self.assertEqual(result["formats"], {"tsv": 1, "csv": 1, "fit": 1})
            self.assertEqual(result["files"][0]["columns"], ["date", "metric"])
            self.assertEqual(result["files"][1]["header_status"], "invalid_delimited_header")
            self.assertFalse((src.parent / "data").exists())

    def test_summary_excludes_member_and_header_text(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "private-person.csv").write_text("private-column\nprivate-row\n", encoding="utf-8")
            (root / "route.private-extension").touch()
            summary = inspect_export.summarize_inventory(inspect_export.inspect(root, header_row=1))
            self.assertEqual(summary, {
                "format_version": 1, "input_kind": "directory", "csv_header_row": 1,
                "formats": {"csv": 1, "other": 1}, "header_statuses": {"observed": 1}, "issue_count": 0,
            })
