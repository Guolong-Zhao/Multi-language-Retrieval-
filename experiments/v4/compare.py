"""Compare the released V3 run against V4 on frozen validation only."""
import argparse
import csv
import json
import math
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("run", type=Path)
p.add_argument("--baseline", type=Path, default=Path("results"))
a = p.parse_args()
out = a.run
def load(path):
    return json.loads(path.read_text())
def metrics(directory):
    r = load(directory / "metrics.json")
    per = [json.loads(x) for x in (directory / "per_query.jsonl").read_text().splitlines() if x]
    assert r["split"] == "val" and r["pool"] == "all" and r["pool_size"] == 126 and len(per) == 21
    assert len({x["query_id"] for x in per}) == 21 and r["mixed"]["n"] == 21
    for k in ("hit@1", "hit@5", "mrr"):
        assert math.isclose(sum(x[k] for x in per) / 21, r["mixed"][k], abs_tol=1e-12)
    return r["mixed"], per
v3, p3 = metrics(a.baseline / "unixcoder-ft-v3_val")
v4, p4 = metrics(out / "v4_val")
assert round(v3["hit@1"] * 21) == 11 and round(v3["hit@5"] * 21) == 18
assert math.isclose(v3["mrr"], 0.6516106442577031, abs_tol=1e-12)
history = load(out / "train_log.json")
best = max(history, key=lambda r: r["val_mrr"])
assert math.isclose(best["val_mrr"], v4["mrr"], abs_tol=1e-12)
assert math.isclose(history[0]["val_mrr"], 0.611008039579468, abs_tol=0.000002), history[0]
rec = "V4" if (v4["hit@5"], v4["mrr"]) > (v3["hit@5"], v3["mrr"]) else "V3"
summary = []
for name, epoch, d in [("V3", 1, v3), ("V4", best["epoch"], v4)]:
    summary.append({"model": name, "best_epoch": epoch, "hit_at_1_count": round(d["hit@1"] * 21),
                    "hit_at_5_count": round(d["hit@5"] * 21), "hit_at_1": d["hit@1"],
                    "hit_at_5": d["hit@5"], "mrr": d["mrr"], "validation_queries": 21})
def save_csv(path, data):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)
save_csv(out / "comparison.csv", summary)
p4 = {r["query_id"]: r for r in p4}
ranks = []
for old in p3:
    cur = p4[old["query_id"]]
    assert cur["query"] == old["query"] and cur["task_id"] == old["task_id"]
    a3, a4 = old["first_rank"], cur["first_rank"]
    ranks.append({"query_id": old["query_id"], "query": old["query"], "v3_rank": a3, "v4_rank": a4,
                  "movement": "entered_top5" if a3 > 5 >= a4 else ("left_top5" if a4 > 5 >= a3 else "unchanged_top5_status")})
save_csv(out / "rank_changes.csv", ranks)
results = {"summary": summary, "recommendation": rec, "top5_changes":[r for r in ranks if r["movement"] != "unchanged_top5_status"]}
(out / "comparison.json").write_text(json.dumps(results, indent=2) + "\n")
print(json.dumps(results, indent=2))
