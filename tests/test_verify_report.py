import json
import tempfile
import unittest
from pathlib import Path

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from verify_report import validate  # noqa: E402


REGISTRY = {
    "sources": [
        {
            "id": "S1",
            "title": "Official source",
            "url": "https://example.com/source",
            "date": "2026-08-10",
            "source_type": "official_docs",
        }
    ]
}


def report(*, count=1, citation="[S1]", source_id="S1", source_url="https://example.com/source", status="unverified_gaps", verification="passed", deterministic="pending"):
    return f"""---
status: {status}
topic: Example
rounds: 1
sources_count: {count}
verification: {verification}
deterministic_validation: {deterministic}
---
# Example

## Key Findings
The stable release is version 1.2.3 {citation}

## Sources
[{source_id}] Official source — {source_url} (2026-08-10, official_docs; access: ok)
"""


class ValidatorTests(unittest.TestCase):
    def run_validation(self, report_text, registry=REGISTRY):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            report_path = tmp / "report.md"
            registry_path = tmp / "source_registry.json"
            report_path.write_text(report_text, encoding="utf-8")
            registry_path.write_text(json.dumps(registry), encoding="utf-8")
            return validate(report_path, registry_path)

    def test_valid_report_passes(self):
        self.assertEqual(self.run_validation(report()), [])

    def test_uncited_paragraph_fails(self):
        errors = self.run_validation(report(citation=""))
        self.assertTrue(any("uncited factual prose" in error for error in errors))

    def test_unknown_citation_fails(self):
        errors = self.run_validation(report(citation="[S9]"))
        self.assertTrue(any("unknown citation IDs" in error for error in errors))

    def test_source_count_mismatch_fails(self):
        errors = self.run_validation(report(count=18))
        self.assertTrue(any("sources_count mismatch" in error for error in errors))

    def test_invented_source_url_fails(self):
        errors = self.run_validation(report(source_url="https://example.com/invented"))
        self.assertTrue(any("source URL mismatch" in error for error in errors))

    def test_raw_url_in_narrative_fails(self):
        text = report().replace(
            "The stable release is version 1.2.3 [S1]",
            "The stable release is at https://example.com/source and is version 1.2.3 [S1]",
        )
        errors = self.run_validation(text)
        self.assertTrue(any("raw URLs found outside Sources" in error for error in errors))

    def test_confirmed_requires_validator_passed_metadata(self):
        errors = self.run_validation(report(status="confirmed", deterministic="pending"))
        self.assertTrue(any("status is confirmed" in error for error in errors))

    def test_confirmed_requires_semantic_verification_passed(self):
        errors = self.run_validation(
            report(status="confirmed", verification="failed", deterministic="passed")
        )
        self.assertTrue(any("semantic verification" in error for error in errors))

    def test_confirmed_with_passed_metadata_is_structurally_valid(self):
        self.assertEqual(
            self.run_validation(report(status="confirmed", deterministic="passed")),
            [],
        )


if __name__ == "__main__":
    unittest.main()
