import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from codesearch.demo import CodeSearch


class TestDemo(unittest.TestCase):
    def test_language_and_stable_order(self):
        engine = CodeSearch("tfidf")
        q = "gcd Euclidean algorithm"
        rows = engine.search(q, "java", 5)
        self.assertEqual(rows, engine.search(q, "java", 5))
        self.assertEqual([r["rank"] for r in rows], list(range(1, 6)))
        self.assertTrue(all(r["language"] == "java" and r["code"] for r in rows))
        self.assertGreaterEqual(len({r["language"] for r in engine.search(q, k=20)}), 2)

    def test_invalid_and_missing_weights(self):
        engine = CodeSearch("bm25")
        for q, l, k in [("  ", "all", 5), ("anything", "ruby", 5), ("anything", "all", 0)]:
            with self.assertRaises(ValueError):
                engine.search(q, l, k)
        with self.assertRaises(FileNotFoundError):
            CodeSearch("dense", ROOT / "missing")

    def test_cli(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/demo.py"),
                                 "gcd Euclidean algorithm",
                                 "--method", "tfidf", "--lang", "javascript", "--json"],
                                cwd=ROOT.parent, capture_output=True, text=True, check=True)
        rows = json.loads(result.stdout)
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(r["language"] == "javascript" for r in rows))


if __name__ == "__main__":
    unittest.main()
