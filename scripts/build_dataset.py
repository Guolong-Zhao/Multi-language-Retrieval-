"""Validate data/raw and write data/processed/{corpus,queries,splits,tasks}.json(l).

    python scripts/build_dataset.py              # keeps an existing splits.json
    python scripts/build_dataset.py --resplit    # re-draw the split (do this once!)
"""
import argparse, json, sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from codesearch.data import LANGS, load_raw, make_splits, write_jsonl  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--raw", default="data/raw")
ap.add_argument("--out", default="data/processed")
ap.add_argument("--resplit", action="store_true")
ap.add_argument("--seed", type=int, default=441)
a = ap.parse_args()

functions, queries, meta = load_raw(a.raw)
out = Path(a.out)

# ---- validation ------------------------------------------------------------
problems = []
langs_by_task = {}
for f in functions:
    langs_by_task.setdefault(f.task_id, set()).add(f.language)
for t, info in meta.items():
    if t not in langs_by_task:
        problems.append(f"{t}: no code files")
    for h in info.get("hard_negatives", []) + info.get("also_relevant", []):
        if h not in meta:
            problems.append(f"{t}: references unknown task {h}")
    if info.get("queries") and len(info["queries"]) < 2:
        problems.append(f"{t}: only {len(info['queries'])} query (aim for >=3)")
    missing = set(LANGS) - langs_by_task.get(t, set())
    if info.get("queries") and missing:
        problems.append(f"{t}: missing languages {sorted(missing)}")
dup = [q for q, c in Counter(q.text.strip().lower() for q in queries).items() if c > 1]
problems += [f"duplicate query: {q!r}" for q in dup]
for p in problems:
    print("WARN", p)

# ---- split (frozen once written) --------------------------------------------
split_path = out / "splits.json"
old = json.loads(split_path.read_text()) if split_path.exists() and not a.resplit else {}
new_tasks = [t for t in meta if t not in old]
if new_tasks:
    fresh = make_splits(list(meta), meta, seed=a.seed)
    for t in new_tasks:
        old[t] = fresh[t]  # new tasks are assigned; existing ones never move
split = {t: old[t] for t in sorted(meta)}

write_jsonl(out / "corpus.jsonl", (asdict(f) for f in functions))
write_jsonl(out / "queries.jsonl", (asdict(q) for q in queries))
split_path.write_text(json.dumps(split, indent=2))
(out / "tasks.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))

# ---- report ------------------------------------------------------------------
print(f"\n{len(meta)} tasks, {len(functions)} functions, {len(queries)} queries")
print(f"{'split':<6} {'tasks':>5} {'funcs':>5} {'queries':>7}  " + " ".join(f"{l:>10}" for l in LANGS))
for s in ("train", "val", "test"):
    ts = {t for t, v in split.items() if v == s}
    fs = [f for f in functions if f.task_id in ts]
    qs = [q for q in queries if q.task_id in ts]
    lc = Counter(f.language for f in fs)
    print(f"{s:<6} {len(ts):>5} {len(fs):>5} {len(qs):>7}  " + " ".join(f"{lc[l]:>10}" for l in LANGS))
