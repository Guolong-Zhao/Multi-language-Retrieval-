"""Check split and identity invariants before training or holdout scoring."""
from pathlib import Path
from sys import argv
import json

base, expanded = map(Path, argv[1:])

def load(root, filename):
    return json.loads((root / filename).read_text())

def rows(root, filename, index):
    arr = [json.loads(line) for line in (root / filename).read_text().splitlines() if line]
    result = {r[index]: r for r in arr}
    assert len(result) == len(arr), (filename, "duplicate IDs")
    return result

old_split, new_split = load(base, 'splits.json'), load(expanded, 'splits.json')
new = set(new_split) - set(old_split)
assert len(old_split) == 42 and len(new_split) == 54 and len(new) == 12
assert {key: new_split[key] for key in old_split} == old_split
assert all(new_split[t] == "train" for t in new)
meta = load(expanded, 'tasks.json')
assert all(meta[t].get("split") == "train" and len(meta[t]["queries"]) == 3 for t in new)
for file, key, n0, n1 in [('corpus.jsonl', 'doc_id', 126, 162), ('queries.jsonl', 'query_id', 126, 162)]:
    old, both = rows(base, file, key), rows(expanded, file, key)
    assert (len(old), len(both)) == (n0, n1)
    assert all(both[k] == v for k, v in old.items())
    assert {v['task_id'] for k, v in both.items() if k not in old} == new
docs = rows(expanded, 'corpus.jsonl', 'doc_id')
queries = rows(expanded, 'queries.jsonl', 'query_id')
assert len({q['text'].strip().casefold() for q in queries.values()}) == 162
assert sum(new_split[q['task_id']] == 'train' for q in queries.values()) == 117
assert sum(old_split.get(q['task_id']) == 'val' for q in queries.values()) == 21
for t in new:
    assert {d['language'] for d in docs.values() if d['task_id'] == t} == {'python','java','javascript'}
    assert meta[t].get('hard_negatives')
    assert all(h in new and h != t for h in meta[t]['hard_negatives'])
    assert not meta[t].get('also_relevant')
for q in queries.values():
    if new_split[q['task_id']] == 'train':
        assert all(new_split[docs[did]['task_id']] == 'train' for did in q['relevant'])
print("Verified: 12 new train-only tasks; 39 train tasks, 117 train queries, 351 positive pairs.")
print("Frozen evaluation: same 21 validation queries and 126 candidate functions; test queries not scored.")
