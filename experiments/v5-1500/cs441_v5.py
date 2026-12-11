"""Fixed-corpus multilingual code search: V4, hybrid BM25 and optional neural rerank.

No fine-tuning, external inference, or final-test scoring. Code is read as text.
"""
import argparse
import csv
import hashlib
import json
import sys
import time
from pathlib import Path
from collections import Counter

import numpy as np
import torch

PIN = "e61197ed45024b0ed8a2d74b80b4d909f1255473"
DENSE_K, LEX_K, RERANK_K, RRF_K = 20, 10, 20, 20
MAX_TOKENS, BATCH = 768, 8
FUSION_WEIGHT, NEURAL_WEIGHT = 0.70, 0.75
PREFIX = ('<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. '
          'Note that the answer can only be "yes" or "no".<|im_end|>\n<|im_start|>user\n')
SUFFIX = '<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
INSTRUCTION = ('Retrieve a function that implements the requested behavior. Check the actual operation, '
               'arguments, result, direction, and constraints. Any programming language is acceptable unless specified.')

def descending(x):
    return np.argsort(-np.asarray(x), kind="stable").tolist()

def union(a, b):
    return list(dict.fromkeys([*a, *b]))

def rrf(indices, primary, secondary, weight):
    p = {i: rank for rank, i in enumerate(primary, 1)}
    s = {i: rank for rank, i in enumerate(secondary, 1)}
    return sorted(indices, key=lambda i: -((weight / (RRF_K + p[i]) if i in p else 0)
                                          + ((1 - weight) / (RRF_K + s[i]) if i in s else 0)))

class Lexical:
    """Build per-term BM25 vectors once, as opposed to retokenizing the corpus per request."""
    def __init__(self, functions, tokenize):
        self.tokens = tokenize
        counts = [Counter(tokenize(f.code)) for f in functions]
        avg = np.mean([sum(c.values()) for c in counts]) or 1.0
        df = Counter(t for c in counts for t in c)
        self.n = len(counts)
        self.vectors = {}
        for i, c in enumerate(counts):
            dl = sum(c.values())
            for t, f in c.items():
                if t not in self.vectors:
                    self.vectors[t] = np.zeros(self.n, dtype=np.float64)
                idf = np.log1p((self.n - df[t] + .5) / (df[t] + .5))
                self.vectors[t][i] = idf * f * 2.2 / (f + 1.2 * (.25 + .75 * dl / avg))
    def scores(self, q):
        s = np.zeros(self.n, dtype=np.float64)
        for t in sorted(set(self.tokens(q))):
            if t in self.vectors:
                s += self.vectors[t]
        return s

class Neural:
    def __init__(self, path, device):
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.device = device
        self.tokenizer = AutoTokenizer.from_pretrained(path, padding_side="left", local_files_only=True, trust_remote_code=False)
        self.model = AutoModelForCausalLM.from_pretrained(path, local_files_only=True, trust_remote_code=False,
             use_safetensors=True, dtype=torch.bfloat16 if device == "cuda" else torch.float32).to(device).eval()
        self.prefix = self.tokenizer.encode(PREFIX, add_special_tokens=False)
        self.suffix = self.tokenizer.encode(SUFFIX, add_special_tokens=False)
        self.yes, self.no = (self.tokenizer.convert_tokens_to_ids(t) for t in ("yes", "no"))
        assert self.yes != self.no and self.yes is not None and self.no is not None
    @torch.inference_mode()
    def score(self, q, docs):
        vals = []
        for i in range(0, len(docs), BATCH):
            texts = [f"<Instruct>: {INSTRUCTION}\n<Query>: {q}\n<Document>: {d.language}\n{d.code}" for d in docs[i:i+BATCH]]
            ids = self.tokenizer(texts, add_special_tokens=False, truncation=True,
                          max_length=MAX_TOKENS-len(self.prefix)-len(self.suffix))["input_ids"]
            batch = self.tokenizer.pad({"input_ids":[self.prefix+x+self.suffix for x in ids]},return_tensors="pt").to(self.device)
            v = self.model(**batch, use_cache=False, logits_to_keep=1).logits[:, -1, [self.yes, self.no]].float()
            vals.extend((v[:,0]-v[:,1]).cpu().tolist())
        assert np.isfinite(vals).all()
        return vals

def metrics(ranks):
    n = len(ranks)
    ans = {"n": n, "mrr": sum(1/r for r in ranks)/n}
    for k in (1,3,5,10,20):
        ans[f"hit@{k}_count"] = sum(r<=k for r in ranks)
        ans[f"hit@{k}"] = ans[f"hit@{k}_count"]/n
    return ans

def rank(docs, ids, relevant):
    return next((r for r,i in enumerate(ids,1) if docs[i].doc_id in relevant), len(docs)+1)

def unique_query(q):
    return q.strip().replace("<|","< |")

class Pipeline:
    def __init__(self, ds, checkpoint, neural, device, dense_cls, tokenize):
        self.docs = list(ds.functions)
        self.dev = device
        self.dense = dense_cls(checkpoint, device=device)
        self.idx = self.dense.embed([f.code for f in self.docs], self.dense.clen)
        self.lex = Lexical(self.docs, tokenize)
        self.neural = Neural(neural, device) if neural else None
    def search(self, q, hybrid=True, rerank=True):
        q = unique_query(q)
        def sync():
            if self.dev=="cuda":
                torch.cuda.synchronize()
        sync()
        start = time.perf_counter()
        d = descending(self.dense.embed([q], self.dense.qlen)[0] @ self.idx.T)
        sync()
        t1 = time.perf_counter()
        result = {"v4_dense":(d, (t1-start)*1000)}
        if not hybrid:
            return result, [], [], []
        bm = self.lex.scores(q)
        lx = [i for i in descending(bm) if bm[i] > 0][:LEX_K]
        candidates = union(d[:DENSE_K], lx)
        fused = rrf(candidates, d, lx, FUSION_WEIGHT)
        hybrid_rank = union(fused, d)
        t2 = time.perf_counter()
        result["hybrid_rrf"] = hybrid_rank, (t2-start)*1000
        short = fused[:RERANK_K]
        if rerank and self.neural:
            scores = self.neural.score(q, [self.docs[i] for i in short])
            neural_rank = [short[i] for i in descending(scores)]
            reorder = rrf(short, neural_rank, short, NEURAL_WEIGHT)
            result["hybrid_qwen_rerank"] = union(reorder,hybrid_rank), (time.perf_counter()-start)*1000
        return result, candidates, short, lx

def run(a):
    sys.path.insert(0, str(a.repo))
    from codesearch.data import Dataset
    from codesearch.models.dense import DenseRetriever
    from codesearch.text import tokenize
    ds=Dataset(a.frozen)
    assert len(ds.functions)==126, "This experiment is fixed at 126 candidate functions."
    model=Pipeline(ds, str(a.checkpoint), (str(a.reranker) if a.reranker else None),
                   a.device, DenseRetriever, tokenize)
    if a.query:
        result, _, _, _=model.search(a.query, a.method!="v4_dense", a.method=="hybrid_qwen_rerank")
        rows,time_ms=result[a.method]
        top=[{"rank":i+1,"doc_id":model.docs[di].doc_id,"language":model.docs[di].language,
              "code":model.docs[di].code} for i,di in enumerate(rows[:a.top_k])]
        print(json.dumps({"method":a.method,"latency_ms":time_ms,"results":top},ensure_ascii=False,indent=2))
        return
    qs=ds.queries_in("val")
    assert len(qs)==21
    assert a.reference
    ref={r["query_id"]:r["first_rank"] for r in map(json.loads,a.reference.read_text().splitlines())}
    assert set(ref)=={q.query_id for q in qs}
    model.search("Return a function's result for the supplied input.")  # warm once, no labels
    rows=[]
    for q in qs:
        result, candidates, shortlist, lex = model.search(q.text)
        v={method:rank(model.docs, rr,q.relevant) for method,(rr,_) in result.items()}
        assert v["v4_dense"]==ref[q.query_id], (q.query_id,v,ref[q.query_id])
        rows.append({"id":q.query_id,"query":q.text,"relevant":q.relevant,"ranks":v,
            "dense_candidate_hit":v["v4_dense"]<=DENSE_K,
            "lexical_candidate_hit":rank(model.docs,lex,q.relevant)<=len(lex),
            "candidate_union_hit":rank(model.docs,candidates,q.relevant)<=len(candidates),
            "reranker_shortlist_hit":rank(model.docs,shortlist,q.relevant)<=len(shortlist),
            "top5":{m:[model.docs[i].doc_id for i in rr[:5]] for m,(rr,_) in result.items()},
            "warm_query_ms":{m:ms for m,(_,ms) in result.items()}})
    summary={}
    for m in rows[0]["ranks"]:
        rr=[x["ranks"][m] for x in rows]
        ts=[x["warm_query_ms"][m] for x in rows]
        summary[m]=metrics(rr)|{"warm_latency_p50_ms":float(np.median(ts)),"warm_latency_p95_ms":float(np.quantile(ts,.95))}
    selected=max(summary,key=lambda m:(summary[m]["hit@5"],summary[m]["mrr"],-summary[m]["warm_latency_p50_ms"]))
    diag={k:sum(x[k] for x in rows) for k in ("dense_candidate_hit","lexical_candidate_hit",
                                                "candidate_union_hit","reranker_shortlist_hit")}
    changes=[{"id":x["id"],"query":x["query"],"ranks":x["ranks"]} for x in rows
             if any((r<=5)!=(x["ranks"]["v4_dense"]<=5) for r in x["ranks"].values())]
    out={"protocol":"minimize corpus size changes; fixed V4 validation only","candidates":126,"validation_queries":21,
        "reranker_revision": PIN if a.reranker else None,"gpu":torch.cuda.get_device_name(0) if a.device=="cuda" else None,
        "pytorch":torch.__version__,"candidate_recall_counts":diag,"summary":summary,
        "preferred_on_validation":selected,"top5_boundary_changes":changes}
    a.out.mkdir(parents=True,exist_ok=False)
    for path,data in [("summary.json",out),("per_query.json",rows)]:
        (a.out/path).write_text(json.dumps(data,indent=2)+"\n")
    with (a.out/"rank_changes.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["query_id","query",*summary])
        w.writerows([[x["id"],x["query"],*(x["ranks"][m] for m in summary)] for x in rows])
    print(json.dumps(out,indent=2))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--frozen",type=Path,required=True)
    p.add_argument("--checkpoint",type=Path,required=True)
    p.add_argument("--reranker",type=Path)
    p.add_argument("--reference",type=Path)
    p.add_argument("--device",choices=["cpu","cuda"],default="cuda")
    p.add_argument("--out",type=Path,default=Path("results-v5"))
    p.add_argument("--query")
    p.add_argument("--method",choices=["v4_dense","hybrid_rrf","hybrid_qwen_rerank"],default="v4_dense")
    p.add_argument("--top-k",type=int,default=5)
    a=p.parse_args()
    if a.device=="cuda" and not torch.cuda.is_available():
        p.error("CUDA unavailable")
    if a.query and a.method=="hybrid_qwen_rerank" and not a.reranker:
        p.error("Neural rerank requires --reranker")
    run(a)

if __name__=="__main__":
    main()
