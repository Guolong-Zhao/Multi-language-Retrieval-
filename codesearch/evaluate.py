"""Evaluate a retriever on one split.

Two settings are reported:
  * mixed:     search all languages at once (the real use case). A query is a
               hit if ANY correct implementation, in any language, is in the top k.
  * per-language (python / java / javascript): restrict both the pool and the
               relevant set to one language. This shows whether the model works
               equally well for every language.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .data import LANGS, Dataset
from .metrics import aggregate, per_query_metrics


def rank_ids(scores: np.ndarray, ids: list[str], mask: np.ndarray | None = None) -> list[str]:
    s = scores.copy()
    if mask is not None:
        s[~mask] = -np.inf
        order = [i for i in np.argsort(-s, kind="stable") if mask[i]]
    else:
        order = np.argsort(-s, kind="stable")
    return [ids[i] for i in order]


def evaluate(retriever, ds: Dataset, split: str = "test", pool_mode: str = "all",
             top_k_log: int = 10) -> dict:
    queries = ds.queries_in(split)
    pool = ds.pool(split, pool_mode)
    ids = [f.doc_id for f in pool]
    langs = np.array([f.language for f in pool])
    scores = retriever.score([q.text for q in queries], pool)

    rows = []
    per_lang_rows: dict[str, list[dict]] = {l: [] for l in LANGS}
    for qi, q in enumerate(queries):
        rel = set(q.relevant) & set(ids)
        ranked = rank_ids(scores[qi], ids)
        row = {"query_id": q.query_id, "query": q.text, "task_id": q.task_id,
               **per_query_metrics(ranked, rel),
               "top": ranked[:top_k_log]}
        for lang in LANGS:
            rel_l = {d for d in rel if ds.by_id[d].language == lang}
            if not rel_l:
                continue  # this task has no implementation in this language
            ranked_l = rank_ids(scores[qi], ids, langs == lang)
            m = per_query_metrics(ranked_l, rel_l)
            row[f"{lang}_mrr"] = m["mrr"]
            row[f"{lang}_hit@5"] = m["hit@5"]
            per_lang_rows[lang].append({"query_id": q.query_id, **m})
        rows.append(row)

    summary = {"split": split, "pool": pool_mode, "pool_size": len(pool),
               "mixed": aggregate(rows),
               **{lang: aggregate(r) for lang, r in per_lang_rows.items()}}
    return {"summary": summary, "per_query": rows}


def save(result: dict, out_dir: str | Path) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(result["summary"], indent=2))
    with open(out / "per_query.jsonl", "w") as f:
        for r in result["per_query"]:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def format_summary(name: str, s: dict) -> str:
    m = s["mixed"]
    line = (f"{name:<28} n={m['n']:<4} Hit@1={m['hit@1']:.3f} Hit@5={m['hit@5']:.3f} "
            f"MRR={m['mrr']:.3f} R@5={m['recall@5']:.3f}")
    ABBR = {"python": "py", "java": "java", "javascript": "js"}
    langs = "  ".join(f"{ABBR[l]}:MRR={s[l]['mrr']:.3f}" for l in LANGS if s[l]["n"])
    return line + "  | " + langs
