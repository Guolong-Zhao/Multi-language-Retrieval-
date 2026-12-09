"""Retrievers share one interface: score(queries, functions) -> (Q, N) array."""
from __future__ import annotations


def build(name: str, **kw):
    if name in ("tfidf", "tfidf-raw"):
        from .lexical import TfidfRetriever
        return TfidfRetriever(split_ids=(name == "tfidf"), **kw)
    if name == "bm25":
        from .lexical import BM25Retriever
        return BM25Retriever(**kw)
    if name.startswith("dense"):
        from .dense import DenseRetriever
        return DenseRetriever(**kw)
    raise ValueError(f"unknown model {name}")
