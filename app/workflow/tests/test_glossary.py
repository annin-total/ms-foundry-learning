# 参考実装・デプロイ未検証・確認日 2026-12-20
import tempfile
import unittest
from pathlib import Path

from workflow.glossary import load_glossary, match_terms, parse_terms

REPO_GLOSSARY = Path(__file__).resolve().parents[3] / "data" / "glossary"


class GlossaryTest(unittest.TestCase):
    def setUp(self) -> None:
        self.glossary = load_glossary(REPO_GLOSSARY)

    def test_parse_aliases(self) -> None:
        terms = parse_terms("# t\n\n## 売上高\n\n- 用語：売上高（別名：売上、revenue）\n\n## 地域\n\n- 用語：地域\n")
        self.assertEqual([t.name for t in terms], ["売上高", "地域"])
        self.assertEqual(terms[0].aliases, ("売上", "revenue"))
        self.assertEqual(terms[1].aliases, ())

    def test_required_question_terms(self) -> None:
        cases = {
            "1995 年の地域別の売上高（割引後）を多い順に教えて": {"売上高", "地域"},
            "納期遅れの多いサプライヤー上位 10 社は？": {"納期遅れ", "サプライヤー"},
            "市場セグメント別の顧客数と平均注文額は？": {"市場セグメント", "顧客数", "注文額"},
            "1994 年の返品率を出荷モード別に": {"返品率", "出荷モード"},
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                names = set(match_terms(self.glossary, question).term_names)
                self.assertTrue(expected <= names, names)

    def test_no_match_returns_full_text(self) -> None:
        matched = match_terms(self.glossary, "こんにちは")
        self.assertEqual(matched.term_names, [])
        self.assertEqual(matched.excerpt, self.glossary.full_text)

    def test_missing_files_fail_fast(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(FileNotFoundError):
            load_glossary(Path(tmp))


if __name__ == "__main__":
    unittest.main()
