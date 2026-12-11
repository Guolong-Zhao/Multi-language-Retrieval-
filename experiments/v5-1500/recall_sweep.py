"""Paired 1,500-function V5 shortlist ablation, no training or final-test access."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
from types import SimpleNamespace

import catalog_eval as ce
import cs441_v5 as v5

CONFIGS = {"base20": (20, 10, 20), "depth30": (30, 15, 30),
           "depth40": (40, 20, 40), "wide20": (40, 20, 20)}
KEY = "hybrid_qwen_rerank"

def run_method(model, query, name):
    v5.DENSE_K, v5.LEX_K, v5.RERANK_K = CONFIGS[name]
    ranked, _, short, _ = model.search(query["query"])
    ids, ms = ranked[KEY]
    gold = set(query["relevant"])
    return {"rank": v5.rank(model.docs, ids, gold),
            "top5": [model.docs[i].doc_id for i in ids[:5]],
            "shortlist_hit": any(model.docs[i].doc_id in gold for i in short),
            "shortlist_size":len(short), "warm_ms":ms}

def run_group(model, queries, names, path, reference):
    for name in names:
        run_method(model, {"query":"Locate behavior described by an English query.", "relevant":[]}, name)
    rows=[]
    with path.open("x") as f:
        for i, q in enumerate(queries):
            # Rotate the order to reduce systematic thermal/position effects.
            shift = i % len(names)
            results = {name:run_method(model,q,name) for name in names[shift:]+names[:shift]}
            old=reference[q["id"]]
            row=q|{"methods":results,"base_rank_matches_prior":results["base20"]["rank"]==old["ranks"][KEY]}
            rows.append(row)
            f.write(json.dumps(row,ensure_ascii=False)+"\n")
            if (i+1)%25==0:
                print(path.stem, i+1, "/", len(queries), flush=True)
                f.flush()
    summary={}
    for name in names:
        rs = [r["methods"][name] for r in rows]
        lat = sorted(r["warm_ms"] for r in rs)
        changes = {tag:[{"id":r["id"],"query":r["query"],"baseline_rank":r["methods"]["base20"]["rank"],
                        "new_rank":m["rank"]} for r,m in zip(rows,rs)
                        if (r["methods"]["base20"]["rank"]<=5)==a and (m["rank"]<=5)==b]
                   for tag,a,b in [("entered",False,True),("exited",True,False)]}
        summary[name]=v5.metrics([r["rank"] for r in rs])|{
            "shortlist_hits":sum(r["shortlist_hit"] for r in rs),"median_ms":median(lat),
            "p95_ms":lat[(95*len(lat)+99)//100-1],**changes}
    return {"prior_baseline_rank_matches":sum(r["base_rank_matches_prior"] for r in rows),"methods":summary}

def main():
    p=argparse.ArgumentParser()
    for k in ("repo","checkpoint","reranker","out"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--inputs",type=Path,default=Path("."))
    a=p.parse_args()
    sys.path.insert(0,str(a.repo))
    from codesearch.data import Function
    from codesearch.models.dense import DenseRetriever
    from codesearch.text import tokenize
    import transformers
    root=a.inputs
    queries=ce.slurp(root/"queries1500.jsonl")
    docs=[Function(**d) for d in ce.slurp(root/"functions1500.jsonl")]
    prior={d["id"]:d for d in ce.slurp(root/"results1500/per_query.jsonl")}
    doc_ids={d.doc_id for d in docs}
    assert len(queries)==len(prior)==1000 and len(docs)==len(doc_ids)==1500
    assert queries[:266]==ce.slurp(root/"results-500-v5/frozen_queries.jsonl")
    assert all(q["query"]==prior[q["id"]]["query"] and set(q["relevant"])<=doc_ids for q in queries)
    assert all(q["group"].startswith("github_doc_") for q in queries[266:])
    assert v5.torch.cuda.is_available()
    a.out.mkdir(parents=True,exist_ok=False)
    out={"gpu":v5.torch.cuda.get_device_name(0),"torch":str(v5.torch.__version__),
        "cuda":v5.torch.version.cuda,"transformers":transformers.__version__,"qwen_revision":v5.PIN,
        "configs_dense_lexical_rerank":CONFIGS,"sha256":{name:hashlib.sha256((root/name).read_bytes()).hexdigest()
        for name in ["queries1500.jsonl","functions1500.jsonl"]}}
    print(json.dumps(out),flush=True)
    model=v5.Pipeline(SimpleNamespace(functions=docs),str(a.checkpoint),str(a.reranker),"cuda",DenseRetriever,tokenize)
    diag=run_group(model, queries[:266],list(CONFIGS),a.out/"diagnostic.jsonl",prior)
    out["diagnostic"]=diag
    # Select an optimized variant only if it improves Hits@5, or ties and improves MRR.
    # Otherwise test the strongest experiment on the weak-label set but retain the baseline.
    ms=diag["methods"]
    key=lambda k:(ms[k]["hit@5_count"],ms[k]["mrr"])
    best=max(CONFIGS,key=key)
    alternate=max((k for k in CONFIGS if k!="base20"),key=key)
    out["diagnostic_recommendation"]=best
    out["crosscheck_variant"]=alternate
    path=a.out/"summary.json"
    path.write_text(json.dumps(out,indent=2,ensure_ascii=False))
    print("DIAGNOSTIC SUMMARY SAVED", best, flush=True)
    out["github_weak"]=run_group(model,queries[266:],["base20",alternate],a.out/"github_weak.jsonl",prior)
    path.write_text(json.dumps(out,indent=2,ensure_ascii=False))
    for group in ["diagnostic","github_weak"]:
        for cfg,x in out[group]["methods"].items():
            print(group,cfg,x["hit@5_count"],x["n"],x["mrr"],x["shortlist_hits"],x["median_ms"],x["p95_ms"],flush=True)

if __name__=="__main__":
    main()
