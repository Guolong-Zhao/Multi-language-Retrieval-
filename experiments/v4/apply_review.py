"""Apply only approved task-level hard negatives; require rank and all-implementation evidence."""
import argparse
import csv
import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("work", type=Path)
p.add_argument("review", type=Path)
args = p.parse_args()
work = args.work
base = work / "v3_data"
out = work / "v4_data"
def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line]
ranks = {r["query_id"]: r for r in rows(work / "mined_training_ranks.jsonl")}
meta = json.loads((base / "tasks.json").read_text())
splits = json.loads((base / "splits.json").read_text())
weak = json.loads((work / "weak/splits.json").read_text())
docs = defaultdict(list)
for d in rows(base / "corpus.jsonl"):
    docs[d["task_id"]].append(d["doc_id"])
kept = defaultdict(list)
seen = set()
evidence = []
with args.review.open(newline="") as f:
    for a in csv.DictReader(f, delimiter="\t"):
        row = ranks[a["query_id"]]
        t, h = row["task_id"], a["negative_task_id"]
        assert t in weak and t != h and splits[t] == splits[h] == "train"
        assert not meta[t].get("hard_negatives")
        assert h not in meta[t].get("also_relevant", [])
        assert (t, h) not in seen and len(kept[t]) < 2
        assert a["reason"].strip() and a["reviewed_doc_ids"].split(";") == docs[h]
        candidate = next(c for c in row["above"] if c["task_id"] == h)
        assert candidate["rank"] < row["positive_rank"] and set(candidate["implementations"]) == set(docs[h])
        kept[t].append(h)
        seen.add((t, h))
        evidence.append({
            "query_id": row["query_id"], "query_task_id": t, "query": row["query"],
            "positive_doc_id": row["positive_doc_id"], "positive_rank": row["positive_rank"],
            "negative_task_id": h, "negative_doc_id": candidate["doc_id"], "negative_rank": candidate["rank"],
            "positive_score": row["positive_score"], "negative_score": candidate["score"],
            "reviewed_doc_ids": docs[h], "reason": a["reason"],
        })
assert len(ranks) == len(weak) == 323 and seen, "Ranking missing or no approved negatives"
for t, hn in kept.items():
    meta[t]["hard_negatives"] = hn
original = json.loads((base / "tasks.json").read_text())
assert set(meta) == set(original)
for t, data in meta.items():
    assert data == (original[t] | {"hard_negatives": kept[t]} if t in kept else original[t])
out.mkdir()
for name in ("corpus.jsonl", "queries.jsonl", "splits.json"):
    shutil.copyfile(base / name, out / name)
    assert (base / name).read_bytes() == (out / name).read_bytes()
(out / "tasks.json").write_text(json.dumps(meta, indent=2) + "\n")
(work / "approved_hard_negatives.jsonl").write_text(
    "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in evidence))
counts = Counter(map(len, kept.values()))
stats = {"approved_query_negative_pairs": len(evidence), "queries_with_new_negatives": len(kept),
         "unique_negative_tasks": len({h for _, h in seen}), "one_negative": counts[1], "two_negatives": counts[2],
         "weak_query_count": len(weak), "unchanged_train_queries": 440, "unchanged_positive_pairs": 674}
(work / "review_counts.json").write_text(json.dumps(stats, indent=2) + "\n")
print(json.dumps(stats))
