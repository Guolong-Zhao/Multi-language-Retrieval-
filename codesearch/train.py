"""Contrastive fine-tuning of a bi-encoder on (query, function) pairs.

Loss: InfoNCE with in-batch negatives (+ optional hard negatives from
task.json "hard_negatives"). Functions from the *same task* as the query are
masked out of the negatives so a correct Java version of the same function is
never pushed away from a Python-targeted query.

Model selection: after every epoch we compute validation MRR and keep the best
checkpoint (early stopping with `patience`).
"""
from __future__ import annotations

import json
import random
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from .data import Dataset
from .evaluate import evaluate
from .models.dense import DenseRetriever, Encoder, pick_device


@dataclass
class TrainConfig:
    model_name: str = "microsoft/unixcoder-base"
    pooling: str = "mean"
    epochs: int = 10
    batch_size: int = 16
    lr: float = 2e-5
    weight_decay: float = 0.01
    warmup_ratio: float = 0.1
    temperature: float = 0.05
    hard_negatives: bool = True     # add one hard negative per pair
    symmetric: bool = True          # also code->query loss
    query_max_len: int = 64
    code_max_len: int = 256
    patience: int = 3
    seed: int = 441
    out_dir: str = "checkpoints/run"
    pool: str = "all"


def set_seed(s):
    random.seed(s); np.random.seed(s); torch.manual_seed(s)


def build_pairs(ds: Dataset, split: str = "train"):
    """(query_text, positive_doc_id, task_id) for every relevant function."""
    pairs = []
    for q in ds.queries_in(split):
        for d in q.relevant:
            pairs.append((q.text, d, q.task_id))
    return pairs


def make_batches(pairs, bs, rng):
    """Shuffle, and avoid two pairs from the same task in one batch when possible
    (they would be false negatives for each other; we also mask them in the loss)."""
    pairs = pairs[:]
    rng.shuffle(pairs)
    batches, cur, seen = [], [], set()
    leftovers = []
    for p in pairs:
        if p[2] in seen:
            leftovers.append(p)
            continue
        cur.append(p); seen.add(p[2])
        if len(cur) == bs:
            batches.append(cur); cur, seen = [], set()
    for p in leftovers:  # leftovers go wherever; the loss mask handles them
        cur.append(p)
        if len(cur) == bs:
            batches.append(cur); cur = []
    if cur:
        batches.append(cur)
    return batches


def info_nce(q, d, q_tasks, d_tasks, temp, symmetric):
    """q: (B, H), d: (B+H', H). Positive for row i is column i."""
    logits = q @ d.T / temp
    B = q.size(0)
    same = torch.tensor([[qt == dt for dt in d_tasks] for qt in q_tasks], device=q.device)
    eye = torch.zeros_like(same)
    eye[torch.arange(B), torch.arange(B)] = True
    logits = logits.masked_fill(same & ~eye, float("-inf"))
    target = torch.arange(B, device=q.device)
    loss = F.cross_entropy(logits, target)
    if symmetric:
        l2 = (d[:B] @ q.T / temp).masked_fill((same[:, :B] & ~eye[:, :B]).T, float("-inf"))
        loss = (loss + F.cross_entropy(l2, target)) / 2
    return loss


def train(cfg: TrainConfig, processed_dir="data/processed"):
    set_seed(cfg.seed)
    rng = random.Random(cfg.seed)
    ds = Dataset(processed_dir)
    dev = pick_device()
    enc = Encoder(cfg.model_name, cfg.pooling).to(dev)

    pairs = build_pairs(ds, "train")
    if not pairs:
        raise RuntimeError("no training pairs: add queries to train tasks")
    docs_by_task: dict[str, list[str]] = {}
    for f in ds.functions:
        docs_by_task.setdefault(f.task_id, []).append(f.doc_id)

    steps = cfg.epochs * ((len(pairs) + cfg.batch_size - 1) // cfg.batch_size)
    opt = torch.optim.AdamW(enc.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    warm = max(1, int(steps * cfg.warmup_ratio))
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / warm) * max(0.0, (steps - s) / max(1, steps - warm)))

    out = Path(cfg.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "train_config.json").write_text(json.dumps(asdict(cfg), indent=2))

    def val_mrr():
        enc.eval()
        r = DenseRetriever.__new__(DenseRetriever)
        r.enc, r.device = enc, dev
        r.qlen, r.clen, r.bs = cfg.query_max_len, cfg.code_max_len, 32
        s = evaluate(r, ds, "val", cfg.pool)["summary"]["mixed"]
        enc.train()
        return s

    log = []
    v0 = val_mrr()
    best, bad = v0["mrr"], 0
    enc.save(out / "best")  # zero-shot model is the fallback if tuning never helps
    log.append({"epoch": 0, "loss": None, **{f"val_{k}": v for k, v in v0.items()}})
    print(f"epoch 0  val MRR={v0['mrr']:.3f} Hit@5={v0['hit@5']:.3f}")
    enc.train()
    for ep in range(1, cfg.epochs + 1):
        t0, losses = time.time(), []
        for batch in make_batches(pairs, cfg.batch_size, rng):
            qs = [p[0] for p in batch]
            ds_ids = [p[1] for p in batch]
            q_tasks = [p[2] for p in batch]
            d_tasks = list(q_tasks)
            if cfg.hard_negatives:
                for t in q_tasks:
                    hn = ds.meta[t].get("hard_negatives", [])
                    hn = [h for h in hn if ds.split.get(h) == "train" and docs_by_task.get(h)]
                    if hn:
                        h = rng.choice(hn)
                        ds_ids.append(rng.choice(docs_by_task[h])); d_tasks.append(h)
            qe = enc(qs, cfg.query_max_len)
            de = enc([ds.by_id[d].code for d in ds_ids], cfg.code_max_len)
            loss = info_nce(qe, de, q_tasks, d_tasks, cfg.temperature, cfg.symmetric)
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(enc.parameters(), 1.0)
            opt.step(); sched.step()
            losses.append(loss.item())
        v = val_mrr()
        log.append({"epoch": ep, "loss": float(np.mean(losses)),
                    **{f"val_{k}": x for k, x in v.items()}})
        print(f"epoch {ep}  loss={np.mean(losses):.4f}  val MRR={v['mrr']:.3f} "
              f"Hit@5={v['hit@5']:.3f}  ({time.time()-t0:.0f}s)")
        if v["mrr"] > best:
            best, bad = v["mrr"], 0
            enc.save(out / "best")
        else:
            bad += 1
            if bad >= cfg.patience:
                print("early stop"); break
    (out / "train_log.json").write_text(json.dumps(log, indent=2))
    print(f"best val MRR={best:.3f}; checkpoint at {out/'best'}")
    return out / "best"
