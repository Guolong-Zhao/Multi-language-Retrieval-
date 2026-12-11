"""Uses stand-ins for model components to validate reporting without a GPU."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType, SimpleNamespace
import sys
import unittest

sys.modules["catalog_eval"] = ModuleType("catalog_eval")
v5 = ModuleType("cs441_v5")
sys.modules["cs441_v5"] = v5
import recall_sweep as s

v5.rank = lambda docs,ids,gold: next((r for r,i in enumerate(ids,1) if docs[i].doc_id in gold),len(docs)+1)
v5.metrics = lambda ranks: {"hit@5_count":sum(x<=5 for x in ranks), "mrr":sum(1/x for x in ranks)/len(ranks)}
class SearchDouble:
    docs = [SimpleNamespace(doc_id=str(i)) for i in range(6)]
    def search(self, query):
        config = v5.DENSE_K,v5.LEX_K,v5.RERANK_K
        ids = list(range(6))
        if config==s.CONFIGS["depth30"]:
            ids=ids[::-1]
        return {s.KEY:(ids,20+v5.RERANK_K)},ids,ids[:5],[]

class SweepTest(unittest.TestCase):
    def test_paired_changes_and_baseline_audit(self):
        qs = [{"id":"a","query":"A","relevant":["5"]},{"id":"b","query":"B","relevant":["0"]}]
        prior = {k:{"ranks":{s.KEY:r}} for k,r in (("a",6),("b",1))}
        with TemporaryDirectory() as d:
            result=s.run_group(SearchDouble(),qs,["base20","depth30"],Path(d)/"results.jsonl",prior)
        self.assertEqual(result["prior_baseline_rank_matches"],2)
        self.assertEqual(result["methods"]["base20"]["shortlist_hits"],1)
        self.assertEqual(result["methods"]["depth30"]["entered"][0]["id"],"a")
        self.assertEqual(result["methods"]["depth30"]["exited"][0]["id"],"b")
        self.assertEqual(result["methods"]["depth30"]["median_ms"],50)
if __name__=="__main__":
    unittest.main()
