"""Dataset loading.

Raw layout (written by hand, one folder per *functionality* / task):

    data/raw/<task_id>/
        task.json          # {"category": ..., "queries": [...], "hard_negatives": [...]}
        solution.py        # every .py/.java/.js file is one corpus entry
        solution.java
        solution.js
        alt_recursive.py   # optional extra implementations (also relevant)

`scripts/build_dataset.py` turns this into data/processed/{corpus,queries}.jsonl
plus a task-level split file, so the split is frozen and shared by the team.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path

LANG_BY_EXT = {".py": "python", ".java": "java", ".js": "javascript"}
LANGS = ("python", "java", "javascript")


@dataclass
class Function:
    doc_id: str          # "<task_id>/<filename>"
    task_id: str
    language: str
    code: str
    category: str = ""


@dataclass
class Query:
    query_id: str
    task_id: str
    text: str
    relevant: list[str] = field(default_factory=list)  # doc_ids


# --------------------------------------------------------------------------- raw
def load_raw(raw_dir: str | Path) -> tuple[list[Function], list[Query], dict]:
    """Read data/raw. Returns (functions, queries, task_meta)."""
    raw_dir = Path(raw_dir)
    functions: list[Function] = []
    queries: list[Query] = []
    meta: dict[str, dict] = {}

    for tdir in sorted(p for p in raw_dir.iterdir() if p.is_dir()):
        tid = tdir.name
        if tid == ".ipynb_checkpoints":
            continue
        tj = tdir / "task.json"
        if not tj.exists():
            raise FileNotFoundError(f"{tj} missing")
        info = json.loads(tj.read_text())
        meta[tid] = info
        for f in sorted(tdir.iterdir()):
            lang = LANG_BY_EXT.get(f.suffix)
            if lang is None:
                continue
            functions.append(Function(f"{tid}/{f.name}", tid, lang,
                                      f.read_text(), info.get("category", "")))

    docs_by_task: dict[str, list[str]] = {}
    for fn in functions:
        docs_by_task.setdefault(fn.task_id, []).append(fn.doc_id)

    for tid, info in meta.items():
        # A task may declare other tasks whose functions also satisfy its queries.
        rel_tasks = [tid] + list(info.get("also_relevant", []))
        rel = [d for t in rel_tasks for d in docs_by_task.get(t, [])]
        for i, q in enumerate(info.get("queries", [])):
            queries.append(Query(f"{tid}#{i}", tid, q, rel))
    return functions, queries, meta


def make_splits(task_ids: list[str], meta: dict, ratios=(0.7, 0.15, 0.15),
                seed: int = 441) -> dict[str, str]:
    """Split by *task* (functionality) so no functionality leaks across splits.

    A task may pin itself with "split": "test" in task.json. Tasks with no
    queries (pure distractors) are put in train so they never count as targets
    but are still in the retrieval pool.
    """
    rng = random.Random(seed)
    split: dict[str, str] = {}
    free = []
    for t in sorted(task_ids):
        if meta[t].get("split"):
            split[t] = meta[t]["split"]
        elif not meta[t].get("queries"):
            split[t] = "train"
        else:
            free.append(t)
    # Rough stratification: shuffle inside each category, interleave categories
    # round-robin, then cut. Every split ends up with a mix of categories.
    by_cat: dict[str, list[str]] = {}
    for t in free:
        by_cat.setdefault(meta[t].get("category", ""), []).append(t)
    for ts in by_cat.values():
        rng.shuffle(ts)
    order: list[str] = []
    cats = [by_cat[c] for c in sorted(by_cat)]
    while any(cats):
        for ts in cats:
            if ts:
                order.append(ts.pop())
    n = len(order)
    n_test = max(1, round(n * ratios[2])) if n >= 3 else 0
    n_val = max(1, round(n * ratios[1])) if n >= 3 else 0
    for i, t in enumerate(order):
        split[t] = "test" if i < n_test else "val" if i < n_test + n_val else "train"
    return split


# --------------------------------------------------------------------- processed
def write_jsonl(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


class Dataset:
    """Processed dataset with split helpers."""

    def __init__(self, processed_dir: str | Path = "data/processed"):
        d = Path(processed_dir)
        self.functions = [Function(**r) for r in read_jsonl(d / "corpus.jsonl")]
        self.queries = [Query(**r) for r in read_jsonl(d / "queries.jsonl")]
        self.split = json.loads((d / "splits.json").read_text())
        self.meta = json.loads((d / "tasks.json").read_text())
        self.by_id = {f.doc_id: f for f in self.functions}

    def queries_in(self, split: str) -> list[Query]:
        return [q for q in self.queries if self.split[q.task_id] == split]

    def functions_in(self, split: str) -> list[Function]:
        return [f for f in self.functions if self.split[f.task_id] == split]

    def pool(self, split: str, mode: str = "all") -> list[Function]:
        """Candidate pool searched at evaluation time.

        mode="all":   every function in the dataset (harder, more realistic)
        mode="split": only functions from that split
        """
        return list(self.functions) if mode == "all" else self.functions_in(split)
