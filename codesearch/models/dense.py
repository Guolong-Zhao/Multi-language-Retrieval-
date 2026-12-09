"""Bi-encoder retrieval with a pretrained code LM (CodeBERT / UniXcoder / ...).

Zero-shot: load a pretrained checkpoint and use pooled hidden states.
Fine-tuned: load a checkpoint produced by codesearch/train.py.
"""
from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer


def pick_device():
    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


class Encoder(torch.nn.Module):
    def __init__(self, model_name: str, pooling: str = "mean"):
        super().__init__()
        self.tok = AutoTokenizer.from_pretrained(model_name)
        self.lm = AutoModel.from_pretrained(model_name)
        self.pooling = pooling

    def forward(self, texts: list[str], max_len: int):
        dev = next(self.lm.parameters()).device
        b = self.tok(texts, padding=True, truncation=True, max_length=max_len,
                     return_tensors="pt").to(dev)
        h = self.lm(**b).last_hidden_state
        if self.pooling == "cls":
            e = h[:, 0]
        else:
            m = b["attention_mask"].unsqueeze(-1).float()
            e = (h * m).sum(1) / m.sum(1).clamp(min=1e-6)
        return F.normalize(e, dim=-1)

    def save(self, path):
        self.lm.save_pretrained(path)
        self.tok.save_pretrained(path)


class DenseRetriever:
    def __init__(self, model_name: str = "microsoft/unixcoder-base", pooling: str = "mean",
                 query_max_len: int = 64, code_max_len: int = 256, batch_size: int = 32,
                 device: str | None = None):
        self.device = device or pick_device()
        self.enc = Encoder(model_name, pooling).to(self.device).eval()
        self.qlen, self.clen, self.bs = query_max_len, code_max_len, batch_size

    def fit(self, *_, **__):
        return self  # use codesearch/train.py for fine-tuning

    @torch.no_grad()
    def embed(self, texts: list[str], max_len: int) -> np.ndarray:
        out = []
        for i in range(0, len(texts), self.bs):
            out.append(self.enc(texts[i:i + self.bs], max_len).cpu())
        return torch.cat(out).numpy()

    def score(self, query_texts, functions) -> np.ndarray:
        Q = self.embed(query_texts, self.qlen)
        D = self.embed([f.code for f in functions], self.clen)
        return Q @ D.T
