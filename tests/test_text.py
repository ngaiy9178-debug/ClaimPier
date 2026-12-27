import unittest

from claimpier.schema import InputError, Source, validate
from claimpier.text import numbers, parse_claims, sentences, surface, tokens


class ParseTests(unittest.TestCase):
    def test_mixed_language_markers_and_offsets(self):
        text = "  📦 离线运行【文】 [A, B]。  Export as CSV. [B][C]\n- Use version 2.4.1 [^2].  "
        rows = parse_claims(text)
        self.assertEqual([r.refs for r in rows], [("A", "B"), ("B", "C"), ("2",)])
        self.assertEqual(rows[0].text, "📦 离线运行【文】。")
        self.assertEqual(rows[2].text, "Use version 2.4.1.")
        self.assertEqual(text[slice(*rows[0].span)], "📦 离线运行【文】 [A, B]。")
        self.assertEqual([text[slice(*m)] for m in rows[1].markers], ["[B]", "[C]"])

    def test_ideographic_brackets_and_deduplication(self):
        rows = parse_claims("可用【x，y、z】[x]。另见[ref_2][api:v1.0]！")
        self.assertEqual(rows[0].refs, ("x", "y", "z"))
        self.assertEqual(rows[1].refs, ("ref_2", "api:v1.0"))

    def test_abbreviations_and_lists(self):
        text = "1. Dr. Lee arrived at 8.45 [1].\r\n2. The fee was $3.50. [2]"
        rows = parse_claims(text)
        self.assertEqual(
            [(r.text, r.refs) for r in rows],
            [("Dr. Lee arrived at 8.45.", ("1",)), ("The fee was $3.50.", ("2",))],
        )

    def test_tail_markers_and_quotes(self):
        text = "“你好！”【A】下一句[2]。 Third? [Q] Last"
        rows = parse_claims(text)
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0].refs, ("A",))
        self.assertEqual(rows[2].refs, ("Q",))
        self.assertEqual(rows[3].text, "Last")

    def test_markdown_link_is_not_a_citation(self):
        rows = parse_claims("See [guide](https://local.test/docs) [1].")
        self.assertEqual(rows[0].refs, ("1",))

    def test_no_empty_claims(self):
        for text in ["[A]", " \n！  \r\n...", "【a】。[1]"]:
            with self.subTest(text=text), self.assertRaises(InputError):
                parse_claims(text)

    def test_claim_limit_is_explicit(self):
        self.assertEqual(len(parse_claims("One. " * 64)), 64)
        with self.assertRaises(InputError):
            parse_claims("One. " * 65)
        with self.assertRaises(InputError):
            parse_claims("Many [1,2,3,4,5,6,7,8,9].")

    def test_lossless_span_slicing(self):
        text = "  音频。🎵 可用！\n  Price: 1,250.50.  "
        self.assertEqual(
            [text[slice(*s)] for s in sentences(text)], ["音频。", "🎵 可用！", "Price: 1,250.50."]
        )

    def test_tokens_and_numbers(self):
        self.assertIn("检索", tokens("向量检索"))
        self.assertIn("offline", tokens("The OFFLINE API"))
        self.assertNotIn("the", tokens("The OFFLINE API"))
        self.assertEqual(numbers("１，０００，０００、−2.40 及 15 %"), ("1000000", "-2.4", "15%"))
        self.assertEqual(numbers("v2.0 +10.00"), ("2", "10"))
        self.assertEqual(surface("  API  v1.2!"), "api v1.2")


class InputTests(unittest.TestCase):
    def test_validation_preserves_original_text(self):
        case = validate({"answer": " A ", "sources": [{"id": "abc", "text": " X \n"}]})
        self.assertEqual(case.sources, (Source("abc", "abc", " X \n"),))

    def test_rejects_ambiguous_or_malformed_inputs(self):
        source = {"id": "a", "text": "X"}
        invalid = [
            None,
            "",
            [],
            [None],
            [source, source],
            [{"id": 1, "text": "a"}],
            [{"id": "x y", "text": "a"}],
            [{"id": "1", "text": "\ud800"}],
            [{"id": "#", "text": "a"}],
            [{"id": "x", "text": "  "}],
            [{"id": "x", "text": "7" * 150001}],
            [{"id": str(i), "text": "x"} for i in range(41)],
        ]
        for sources in invalid:
            with self.subTest(kind=type(sources)), self.assertRaises(InputError):
                validate({"answer": "Example.", "sources": sources})
        for value in [False, " ", "\x00", "A" * 12001]:
            with self.subTest(kind=type(value)), self.assertRaises(InputError):
                validate({"answer": value, "sources": [source]})
