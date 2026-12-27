import json
import os
import unittest
from pathlib import Path

from claimpier import Auditor, InputError, Scores, audit
from claimpier.retrieval import Index
from claimpier.schema import Source


class FakeScorer:
    name = "fixture"
    revision = "fixture-v1"

    def __init__(self, scores):
        self.scores = scores
        self.calls = []

    def predict(self, premise, hypothesis):
        self.calls.append((premise, hypothesis))
        return self.scores


def case(answer, *texts):
    return {
        "answer": answer,
        "sources": [{"id": str(i), "text": text} for i, text in enumerate(texts, 1)],
    }


def result(answer, *texts, scorer=None, k=5):
    return audit(case(answer, *texts), scorer=scorer, top_k=k)["claims"][0]


class AuditTests(unittest.TestCase):
    def test_matching_once_per_interval_statements(self):
        for answer, source in [
            ("The shuttle departs once a day.", "The shuttle departs once a week."),
            ("服務每月備份一次。", "服務每季備份一次。"),
            ("系统每周重启一次。", "系统每月重启一次。"),
        ]:
            row = result(answer, source, scorer=FakeScorer(Scores(0.99, 0.01, 0)))
            self.assertEqual(row["verdict"], "contradicted")
            self.assertEqual(row["evidence"][0]["reason"], "frequency_change")
        for answer, source in [
            ("Members may visit once a day.", "Members may visit once a week."),
            ("服務每週備份一次。", "服務每星期備份一次。"),
            ("可每週申請一次。", "可每月申請一次。"),
            ("每天巡查十一次。", "每周巡查十一次。"),
            ("A report once a week.", "A reminder once a month."),
        ]:
            self.assertEqual(result(answer, source)["verdict"], "insufficient")

    def test_reservation_is_not_an_approximation(self):
        for clause in ["可預約", "可预约", "本合約為"]:
            self.assertEqual(
                result(f"{clause} 6 小時。", f"{clause} 4 小時。")["verdict"], "contradicted"
            )
        for clause in ["大約", "约", "所需時間約為"]:
            self.assertEqual(
                result(f"{clause} 6 小時。", f"{clause} 4 小時。")["verdict"], "insufficient"
            )

    def test_document_operations_are_distinct(self):
        model = FakeScorer(Scores(0.998, 0.001, 0.001))
        for answer, source in [
            ("訪客可編輯逐字稿。", "使用者可以匯出逐字稿。"),
            ("Guests can delete files.", "Guests can read files."),
            ("允许上传。", "用户可以下载。"),
        ]:
            row = result(answer, source, scorer=model)
            self.assertEqual(row["verdict"], "insufficient")
            self.assertEqual(row["evidence"][0]["reason"], "changed_operation")
        self.assertEqual(
            result("I can edit files.", "I can view and edit files.", scorer=model)["verdict"],
            "supported",
        )

    def test_critical_word_swap_vetoes_false_support(self):
        for text, source in [
            ("议事厅在楼下。", "议事厅在楼上。"),
            ("The west entrance.", "The north entrance."),
            ("The office closes on Tuesday.", "The office closes on Friday."),
        ]:
            with self.subTest(answer=text):
                row = result(text, source, scorer=FakeScorer(Scores(0.99, 0.01, 0)))
                self.assertEqual(row["verdict"], "insufficient")
                self.assertEqual(row["evidence"][0]["reason"], "changed_anchor")

    def test_numbered_subjects_are_not_counts(self):
        for text, source in [
            ("The route 8 goes here.", "The route 3 goes here."),
            ("2 路车经过公园。", "3 路车经过公园。"),
            ("Version 4 is supported.", "Version 6 is supported."),
        ]:
            self.assertEqual(result(text, source)["verdict"], "insufficient")

    def test_verified_and_uncited_are_different(self):
        source = "The library has maps."
        for ref, status in [(" [1]", "verified"), ("", "uncited"), (" [2]", "unknown")]:
            row = result("The library has maps" + ref + ".", source)
            self.assertEqual(row["verdict"], "supported")
            self.assertEqual(row["attribution"], status)
            self.assertEqual(row["suggestion"], None if status == "verified" else "1")

    def test_global_search_recovers_a_wrong_source_with_k_one(self):
        row = result(
            "There are two exits [1].", "Please speak softly.", "There are two exits.", k=1
        )
        self.assertEqual(row["attribution"], "misattributed")
        self.assertEqual(row["suggestion"], "2")
        self.assertEqual(row["unsupported_refs"], ["1"])
        self.assertEqual({r["source_id"] for r in row["evidence"]}, {"1", "2"})

    def test_no_cherry_picking_when_sources_disagree(self):
        row = result("容量为 8 GB [1]。", "容量为 8 GB。", "容量为 16 GB。")
        self.assertEqual(row["verdict"], "disputed")
        self.assertEqual(row["attribution"], "unverified")
        self.assertIsNone(row["suggestion"])

    def test_partial_reference_set_never_auto_replaced(self):
        row = result("Data exports [1,2].", "Data exports.", "Import guide.")
        self.assertEqual(row["attribution"], "partial")
        self.assertIsNone(row["suggestion"])
        self.assertEqual(row["unsupported_refs"], ["2"])

    def test_no_suggestion_where_two_sources_support(self):
        row = result("Trees grow.", "Trees grow.", "Trees grow.")
        self.assertEqual(row["attribution"], "uncited")
        self.assertIsNone(row["suggestion"])

    def test_wrong_numbers_override_optimistic_model(self):
        scorer = FakeScorer(Scores(0.96, 0.03, 0.01))
        row = result("The fee is 100 [1].", "The fee is 10.", scorer=scorer)
        self.assertEqual(row["verdict"], "contradicted")
        self.assertEqual(row["evidence"][0]["reason"], "numeric_change")
        self.assertEqual(row["evidence"][0]["new_numbers"], ["100"])

    def test_numeric_rule_avoids_bounds_precision_and_multiple_slots(self):
        for answer, source in [
            ("At least 5 days.", "At least 10 days."),
            ("The bill is 1.00.", "The bill is 1."),
            ("A 12 by 3 panel.", "A 3 by 12 panel."),
            ("The rate is 10%.", "The rate is 10."),
            ("最多 10 张。", "最多 20 张。"),
            ("超過 10 人。", "超過 20 人。"),
        ]:
            with self.subTest(answer=answer):
                self.assertEqual(result(answer, source)["verdict"], "insufficient")

    def test_unsupported_added_number_blocks_entailment(self):
        scorer = FakeScorer(Scores(0.99, 0.01, 0))
        row = result(
            "The workshop lasts 3 hours.", "The workshop lasts all afternoon.", scorer=scorer
        )
        self.assertEqual(row["verdict"], "insufficient")
        self.assertEqual(row["evidence"][0]["reason"], "new_number")

    def test_model_uses_source_as_premise(self):
        scorer = FakeScorer(Scores(0.91, 0.06, 0.03))
        row = result("The event is free [1].", "The event costs nothing.", scorer=scorer)
        self.assertEqual(scorer.calls, [("The event costs nothing.", "The event is free.")])
        self.assertEqual(row["attribution"], "verified")
        self.assertEqual(row["evidence"][0]["scores"]["entailment"], 0.91)

    def test_irrelevant_contradiction_does_not_poison_answer(self):
        scorer = FakeScorer(Scores(0.01, 0.01, 0.98))
        row = result("Parents can join.", "Packages arrive tomorrow.", scorer=scorer)
        self.assertEqual(row["verdict"], "insufficient")
        self.assertEqual(row["evidence"][0]["reason"], "low_overlap")
        row = result("Parents can join.", "Parents cannot join.", scorer=scorer)
        self.assertEqual(row["verdict"], "contradicted")

    def test_long_pairs_do_not_silently_truncate(self):
        row = result("Blue.", "Red.", scorer=FakeScorer(None))
        self.assertEqual(row["evidence"][0]["reason"], "too_long")
        self.assertEqual(row["verdict"], "insufficient")

    def test_rules_only_is_labelled_and_conservative(self):
        out = Auditor("rules").audit(case("The guest gets a seat [1].", "One seat per guest."))
        self.assertEqual(out["engine"]["name"], "rules")
        first = out["claims"][0]["evidence"][0]
        self.assertEqual(first["reason"], "rules_only")
        self.assertIsNone(first["scores"])

    def test_exact_offsets_even_with_long_windows(self):
        source = "😀 " + "长文" * 510 + "。导出可用。"
        row = result("导出可用。", source)
        for item in row["evidence"]:
            self.assertEqual(item["quote"], source[slice(*item["span"])])
        self.assertEqual(row["evidence"][0]["quote"], "导出可用。")

    def test_top_k_validation_and_passage_limit(self):
        for k in [False, 0, 13, 1.1]:
            with self.assertRaises(InputError):
                result("X", "X", k=k)
        with self.assertRaises(InputError):
            Index((Source("a", "a", "X. " * 2001),))

    def test_empty_retrieval_is_insufficient(self):
        row = result("No evidence.", "!!!")
        self.assertEqual(row["evidence"], [])
        self.assertEqual(row["verdict"], "insufficient")

    def test_demo_stays_in_sync(self):
        base = Path(__file__).resolve().parents[1]
        examples = json.loads((base / "claimpier/web/samples.json").read_text(encoding="utf8"))
        for lang, items in examples.items():
            expected = json.loads(
                (base / f"examples/tidedb.{lang}.json").read_text(encoding="utf8")
            )
            self.assertEqual(items[0], expected)
            first = Auditor("rules").audit(items[0])
            self.assertEqual(first["claims"][1]["verdict"], "contradicted")
            self.assertEqual(first["claims"][2]["suggestion"], "3")
            self.assertEqual(first["summary"]["total"], 5)
            second = Auditor("rules").audit(items[1])
            self.assertEqual(second["claims"][0]["verdict"], "disputed")


@unittest.skipUnless(os.getenv("CLAIMPIER_TEST_MODEL"), "Set CLAIMPIER_TEST_MODEL for real weights")
class InferenceTests(unittest.TestCase):
    def test_real_model(self):
        auditor = Auditor(os.environ["CLAIMPIER_TEST_MODEL"])
        output = auditor.audit(case("The cat is asleep [1].", "A cat is sleeping."))
        evidence = output["claims"][0]["evidence"][0]
        self.assertAlmostEqual(sum(evidence["scores"].values()), 1, places=4)
        self.assertGreater(evidence["scores"]["entailment"], evidence["scores"]["contradiction"])
        self.assertIsNone(auditor.scorer.predict("A quiet day. " * 600, "No."))
        self.assertTrue(output["engine"]["revision"])
