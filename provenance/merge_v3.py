"""Add externally sourced train-only pairs without moving benchmark tasks or labels."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

base, extra, out = [Path(x) for x in sys.argv[1:4]]
def read(p): return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]
def files(p):
    return (read(p/"corpus.jsonl"), read(p/"queries.jsonl"),
            json.loads((p/"tasks.json").read_text()), json.loads((p/"splits.json").read_text()))
a,b,c,d=files(base); A,B,C,D=files(extra)
assert set(C).isdisjoint(c) and set(D).isdisjoint(d) and set(C)==set(D)
assert all(x=="train" for x in D.values())
assert {r["task_id"] for r in A}==set(D)=={r["task_id"] for r in B}
assert len({r["doc_id"] for r in a+A})==len(a)+len(A)
assert len({r["query_id"] for r in b+B})==len(b)+len(B)
assert len({r["text"].strip().casefold() for r in b+B})==len(b)+len(B)
by=defaultdict(set)
for doc in A:
    by[doc["task_id"]].add(doc["doc_id"])
    assert set(doc)=={"doc_id","task_id","language","code","category"}
for q in B:
    assert set(q)=={"query_id","task_id","text","relevant"}
    assert q["relevant"] and set(q["relevant"]) <= by[q["task_id"]]
for task,m in C.items():
    assert not m.get("also_relevant")
    assert all((D.get(n) or d.get(n))=="train" and n!=task for n in m.get("hard_negatives", []))
out.mkdir()
for name,rows in (("corpus",a+A),("queries",b+B)):
    (out/(name+".jsonl")).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows))
(out/"tasks.json").write_text(json.dumps(c|C,indent=2))
(out/"splits.json").write_text(json.dumps(d|D,indent=2))
print(json.dumps({"added_tasks":len(D),"added_queries":len(B),"added_functions":len(A),
                  "training_queries":sum((d|D)[x["task_id"]]=="train" for x in b+B),
                  "added_languages":Counter(x["language"] for x in A),
                  "added_positive_pairs":sum(len(x["relevant"]) for x in B)},indent=2))
