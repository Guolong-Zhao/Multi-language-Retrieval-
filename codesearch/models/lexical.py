"""Lexical baselines: TF-IDF + cosine (proposal baseline) and BM25 (extra)."""
from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ..text import tokenize


class TfidfRetriever:
    """TF-IDF vectors for queries and code, ranked by cosine similarity.

    split_ids=True splits camelCase / snake_case identifiers, which is the
    single most important design choice for a lexical code-search baseline;
    split_ids=False ("tfidf-raw") is kept as an ablation.
    """

    def __init__(self, split_ids: bool = True, ngram_max: int = 1, sublinear_tf: bool = True):
        self.split_ids = split_ids
        self.vec = TfidfVectorizer(
            tokenizer=lambda s: tokenize(s, split_ids=self.split_ids),
            preprocessor=None, lowercase=False, token_pattern=None,
            ngram_range=(1, ngram_max), sublinear_tf=sublinear_tf)

    def fit(self, functions, train_queries=None, **_):
        # IDF statistics are estimated from code + (optionally) training queries.
        texts = [f.code for f in functions]
        if train_queries:
            texts += [q.text for q in train_queries]
        self.vec.fit(texts)
        return self

    def score(self, query_texts: list[str], functions) -> np.ndarray:
        if not hasattr(self.vec, "vocabulary_"):
            self.fit(functions)
        Q = self.vec.transform(query_texts)
        D = self.vec.transform([f.code for f in functions])
        return cosine_similarity(Q, D)


class BM25Retriever:
    def __init__(self, k1: float = 1.2, b: float = 0.75):
        self.k1, self.b = k1, b

    def fit(self, functions, *_, **__):
        return self

    def score(self, query_texts, functions) -> np.ndarray:
        docs = [tokenize(f.code) for f in functions]
        N = len(docs)
        avgdl = np.mean([len(d) for d in docs]) or 1.0
        df: dict[str, int] = {}
        tfs = []
        for d in docs:
            tf: dict[str, int] = {}
            for t in d:
                tf[t] = tf.get(t, 0) + 1
            tfs.append(tf)
            for t in tf:
                df[t] = df.get(t, 0) + 1
        idf = {t: np.log(1 + (N - n + 0.5) / (n + 0.5)) for t, n in df.items()}
        out = np.zeros((len(query_texts), N))
        for qi, q in enumerate(query_texts):
            for t in set(tokenize(q)):
                if t not in idf:
                    continue
                for di, tf in enumerate(tfs):
                    f = tf.get(t, 0)
                    if f:
                        dl = len(docs[di])
                        out[qi, di] += idf[t] * f * (self.k1 + 1) / (
                            f + self.k1 * (1 - self.b + self.b * dl / avgdl))
        return out
