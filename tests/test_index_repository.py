import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


class TestIndexer(unittest.TestCase):
    def test_three_languages_ignore_and_cli(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "fixture"
            root.mkdir()
            (root / "x.py").write_text("async def greatest(x, y):\n    return max(x, y)\n")
            (root / "Hello.java").write_text("public class Hello { static int max(int a, int b) { return Math.max(a,b); } }")
            (root / "lib.js").write_text("export const largest = (a,b) => Math.max(a,b);")
            (root / "node_modules").mkdir()
            (root / "node_modules/lib.js").write_text("function notIndexed(){}")
            (root / "not-included.min.js").write_text("function notIndexed(){}")
            (root / "bad.py").write_text("def not parse:(")
            out = Path(td) / "catalog.jsonl"
            proc = subprocess.run([sys.executable, str(ROOT / "scripts/index_repository.py"),
                                   str(root), "--out", str(out), "--name", "fixture"],
                                  text=True, capture_output=True, check=True)
            stat = json.loads(proc.stdout)
            self.assertEqual(stat["languages"], {"python":1,"java":1,"javascript":1})
            self.assertEqual(stat["skipped"]["unreadable_or_invalid"], 1)
            rows = [json.loads(l) for l in out.read_text().splitlines()]
            self.assertEqual(len({r["doc_id"] for r in rows}), 3)
            self.assertEqual({r["source"]["name"] for r in rows}, {"greatest","max","largest"})
            search = subprocess.run([sys.executable,str(ROOT/"scripts/demo.py"),
                                     "largest", "--corpus",str(out), "--method","tfidf",
                                     "--lang","javascript","--json"], capture_output=True,text=True,check=True)
            self.assertEqual(json.loads(search.stdout)[0]["source"]["name"], "largest")


if __name__ == "__main__":
    unittest.main()
