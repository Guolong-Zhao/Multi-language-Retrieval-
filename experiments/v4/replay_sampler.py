"""Audit added hard-negative draws by replaying the unmodified trainer's Python RNG."""
import argparse
import ast
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from codesearch.data import Dataset

p = argparse.ArgumentParser()
p.add_argument("work", type=Path)
p.add_argument("epochs", type=int)
a = p.parse_args()
# Use the exact source functions without importing torch on an audit-only machine.
ast_train = ast.parse((root / "codesearch/train.py").read_text())
subset = ast.Module(body=[f for f in ast_train.body if isinstance(f, ast.FunctionDef)
                          and f.name in ("make_batches", "build_pairs")], type_ignores=[])
ns = {"Dataset": Dataset}
exec(compile(subset, "codesearch/train.py", "exec"), ns)
data = Dataset(a.work / "v4_data")
weak = set(json.loads((a.work / "weak/splits.json").read_text()))
by_task = defaultdict(list)
for d in data.functions:
    by_task[d.task_id].append(d.doc_id)
rng = random.Random(441)
selected = Counter()
each = []
for ep in range(a.epochs):
    weak_count = 0
    for batch in ns["make_batches"](ns["build_pairs"](data), 8, rng):
        for _, _, t in batch:
            options = [h for h in data.meta[t].get("hard_negatives", [])
                       if data.split.get(h) == "train" and by_task.get(h)]
            if options:
                h = rng.choice(options)
                rng.choice(by_task[h])
                if t in weak:
                    weak_count += 1
                    selected[(t, h)] += 1
    each.append({"epoch": ep + 1, "added_draws": weak_count, "unique_approved_pairs_seen_so_far": len(selected)})
print(json.dumps(each, indent=2))
