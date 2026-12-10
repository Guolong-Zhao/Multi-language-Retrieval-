"""Score training-only queries and functions with V3 epoch 1."""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from codesearch.data import Dataset, write_jsonl
from codesearch.models.dense import DenseRetriever
import numpy as np
import torch

p = argparse.ArgumentParser()
p.add_argument("work", type=Path)
p.add_argument("checkpoint", type=Path)
a = p.parse_args()
ds = Dataset(a.work / "v3_data")
weak = set(json.loads((a.work / "weak/splits.json").read_text()))
trainq = ds.queries_in("train")
queries = [q for q in trainq if q.task_id in weak]
docs = ds.functions_in("train")
by_task = defaultdict(list)
for d in docs:
    by_task[d.task_id].append(d.doc_id)
assert (len(weak), len(queries), len(trainq), sum(len(q.relevant) for q in trainq), len(docs)) == (323, 323, 440, 440+234, 440)
assert all(not ds.meta[q.task_id].get("hard_negatives") for q in queries)
assert len({q.task_id for q in queries}) == len(weak) and all(len(q.relevant) == 1 for q in queries)
assert torch.cuda.is_available(), "CUDA required for this experiment"
model = DenseRetriever(str(a.checkpoint))
score = model.score([q.text for q in queries], docs)
assert score.shape == (323, 440) and np.isfinite(score).all()
rows = []
for q, s in zip(queries, score):
    order = np.argsort(-s, kind="stable")
    pos = next(i for i, j in enumerate(order) if docs[j].doc_id in q.relevant)
    seen = {q.task_id, *ds.meta[q.task_id].get("also_relevant", [])}
    above = []
    for i, j in enumerate(order[:pos]):
        fn = docs[j]
        if fn.task_id in seen:
            continue
        seen.add(fn.task_id)
        above.append({"task_id": fn.task_id, "doc_id": fn.doc_id, "rank": i + 1,
                      "score": float(s[j]), "implementations": by_task[fn.task_id]})
    rows.append({"query_id": q.query_id, "task_id": q.task_id, "query": q.text,
                 "positive_doc_id": q.relevant[0], "positive_rank": pos + 1,
                 "positive_score": float(s[order[pos]]), "above": above})
write_jsonl(a.work / "mined_training_ranks.jsonl", rows)
print(json.dumps({"query_count": len(rows), "candidate_count": len(docs),
                  "queries_with_outranking_other_tasks": sum(bool(x["above"]) for x in rows),
                  "candidate_task_pairs": sum(len(x["above"]) for x in rows)}))
