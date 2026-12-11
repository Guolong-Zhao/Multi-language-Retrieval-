"""Compare frozen searches on a new query suite with fixed function catalogs."""

import argparse
import csv
import hashlib
import json
import re
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

import cs441_v5 as v5

def slurp(p): return [json.loads(l) for l in p.read_text().splitlines() if l]
def normalize(s):return " ".join(re.findall(r"[a-z0-9]+",s.casefold()))
def build_queries(core, extra, ds, functions, frozen_dir):
    by=defaultdict(list)
    symbols=defaultdict(set)
    for f in functions:
        by[f.task_id].append(f.doc_id)
        if "#" in f.doc_id:
            symbols[f.doc_id.rsplit("#",1)[-1].split(":",1)[0]].add(f.task_id)
    orig_queries={normalize(q.text) for s in ("train","val") for q in ds.queries_in(s)}
    seen=set(orig_queries)
    rows=[]
    for mark, path in [("core",core),("new",extra)]:
        if path is None: continue
        for line in path.read_text().splitlines():
            if not line or line.startswith("#"): continue
            task,*qs=line.split("|")
            if task not in by:
                found=symbols[task]
                assert len(found)==1,(task,found)
                task=next(iter(found))
            if mark=="core": assert ds.split[task] in ("train","val")
            else: assert task not in ds.split
            assert len(qs)==(5 if mark=="core" else 2),(task,qs)
            for i,q in enumerate(qs):
                sig=normalize(q);assert sig and sig not in seen,(task,q)
                seen.add(sig)
                group=f"core_{ds.split[task]}_function" if mark=="core" else "added_function"
                rows.append(dict(id=f"{mark}:{task}#{i+1}",query=q,group=group,task_id=task,relevant=by[task]))
    assert len([r for r in rows if r["group"].startswith("core")])==170
    for group,n in [("core_train_function",135),("core_val_function",35)]:
        assert sum(r["group"]==group for r in rows)==n
    return rows

def evaluate(a, docs, queries, dense_cls, tokenize):
    model=v5.Pipeline(SimpleNamespace(functions=docs), str(a.checkpoint),str(a.reranker),
                      a.device,dense_cls,tokenize)
    model.search("Locate behavior described by the query in a standalone function.") # unlabeled warmup
    rows=[]
    for i,q in enumerate(queries):
        results,union,short,lex=model.search(q["query"])
        v={m:v5.rank(docs,r,q["relevant"]) for m,(r,_) in results.items()}
        row=q|{"ranks":v,"top5":{m:[docs[j].doc_id for j in r[:5]] for m,(r,_) in results.items()},
            "latency_ms":{m:ms for m,(_,ms) in results.items()},
            "shortlist_has_positive":v5.rank(docs,short,q["relevant"])<=len(short)}
        rows.append(row)
        if (i+1)%30==0: print(f"scored {i+1}/{len(queries)}",flush=True)
    reports={}
    subsets={"all":rows,"same_170_core_queries":[r for r in rows if r["group"].startswith("core")]}
    subsets.update({group:[r for r in rows if r["group"]==group] for group in sorted({r["group"] for r in rows})})
    for group,rs in subsets.items():
        item={"distinct_target_tasks":len({r["task_id"] for r in rs}),
              "shortlist_hit_count":sum(r["shortlist_has_positive"] for r in rs)}
        for method in rows[0]["ranks"]:
            ranks=[r["ranks"][method] for r in rs]
            per_task=defaultdict(list)
            for r in rs: per_task[r["task_id"]].append(r["ranks"][method]<=5)
            item[method]=v5.metrics(ranks)|{"median_warm_ms":statistics.median(r["latency_ms"][method] for r in rs),
                "macro_task_hit@5":statistics.mean(statistics.mean(v) for v in per_task.values())}
        reports[group]=item
    return rows,reports

def main():
    p=argparse.ArgumentParser()
    for field in ("repo","frozen","checkpoint","reranker"):
        p.add_argument("--"+field,type=Path,required=True)
    for field in ("core","extra","catalog","out"):
        p.add_argument("--"+field,type=Path)
    p.add_argument("--expected-count",type=int,required=True,choices=[126,500,1500])
    p.add_argument("--device",choices=["cpu","cuda"],default="cuda")
    p.add_argument("--k",type=int,default=20)
    p.add_argument("--query")
    p.add_argument("--quick",action="store_true")
    a=p.parse_args()
    sys.path.insert(0,str(a.repo))
    from codesearch.data import Dataset,Function
    from codesearch.text import tokenize
    from codesearch.models.dense import DenseRetriever
    v5.DENSE_K,v5.RERANK_K=a.k,a.k
    ds=Dataset(a.frozen)
    assert len(ds.functions)==126
    docs=ds.functions if not a.catalog else [Function(**x) for x in slurp(a.catalog)]
    assert len(docs)==a.expected_count and docs[:126]==ds.functions
    if a.query:
        model=v5.Pipeline(SimpleNamespace(functions=docs),str(a.checkpoint),
            None if a.quick else str(a.reranker),a.device,DenseRetriever,tokenize)
        result,*_=model.search(a.query,not a.quick,not a.quick)
        key="v4_dense" if a.quick else "hybrid_qwen_rerank"
        rr,ms=result[key]
        print(json.dumps({"library_count":len(docs),"method":key,"query_ms":ms,
             "results":[{"doc_id":docs[i].doc_id,"language":docs[i].language,"code":docs[i].code}
                        for i in rr[:5]]},indent=2))
        return
    assert a.core and a.out and (not a.extra or a.catalog)
    queries=build_queries(a.core,a.extra,ds,docs,a.frozen)
    a.out.mkdir(exist_ok=False)
    payload="".join(json.dumps(x,ensure_ascii=False)+"\n" for x in queries)
    (a.out/"frozen_queries.jsonl").write_text(payload)
    h=hashlib.sha256(payload.encode()).hexdigest()
    print(f"frozen BEFORE scoring: {len(queries)} queries, sha256 {h}, {len(docs)} candidates; original test queries not scored",flush=True)
    rows, reports=evaluate(a,docs,queries,DenseRetriever,tokenize)
    summary={"catalog_size":len(docs),"frozen_query_sha256":h,"shortlist_k":a.k,
      "qwen_revision":v5.PIN,"gpu":v5.torch.cuda.get_device_name(0) if a.device=="cuda" else None,
      "groups":reports}
    (a.out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    (a.out/"per_query.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows))
    with (a.out/"summary.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(("group","model","n","Hit@1","Hit@3","Hit@5","Hit@20","MRR","median_warm_ms"))
        for subset,d in reports.items():
            for m in rows[0]["ranks"]:
                x=d[m]
                w.writerow((subset,m,x["n"],x["hit@1_count"],x["hit@3_count"],x["hit@5_count"],x["hit@20_count"],x["mrr"],x["median_warm_ms"]))
    print(json.dumps(summary,indent=2))
if __name__=="__main__": main()
