import json
import tempfile
import unittest
from pathlib import Path

from benchmarks import evaluate, rag

HERE = Path(rag.__file__).parent


class DiagnosticTests(unittest.TestCase):
    def test_rules_reports_are_reproducible(self):
        for name, report in [
            ("rag", rag.evaluate("rules", 5)),
            ("rag-zh-TW", rag.evaluate("rules", 5, HERE / "rag.zh-TW.jsonl")),
            ("check", evaluate.evaluate("rules", "check")),
        ]:
            with self.subTest(name=name):
                stored = HERE / "results" / f"{name}-rules.json"
                self.assertEqual(report, json.loads(stored.read_text(encoding="utf-8")))

    def test_custom_labels_match_sentence_count_and_sources(self):
        case = {
            "id": "guide",
            "answer": "A map is available [A].",
            "sources": [{"id": "A", "text": "A map is available."}],
        }
        label = {"verdict": "supported", "attribution": "verified", "evidence": "A"}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.jsonl"
            valid = json.dumps({**case, "expected": [label]})
            path.write_text("\n" + valid, encoding="utf-8-sig")
            self.assertEqual(rag.evaluate("rules", 5, path)["summary"]["both_correct"], 1)
            for bad in (
                [],
                [label, label],
                [{**label, "evidence": "B"}],
                [{**label, "verdict": "OK"}],
            ):
                path.write_text(json.dumps({**case, "expected": bad}), encoding="utf-8")
                with self.subTest(labels=bad), self.assertRaisesRegex(ValueError, "Line 1"):
                    rag.evaluate("rules", 5, path)
            path.write_text(valid + "\n" + valid, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unique case ID"):
                rag.evaluate("rules", 5, path)
