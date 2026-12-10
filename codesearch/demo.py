"""Local inference for both the controlled benchmark and a larger standalone corpus."""
import json
from pathlib import Path

import numpy as np

from .data import Dataset, Function, LANGS
from .models import build
from .text import EN_STOPWORDS, tokenize

ROOT = Path(__file__).resolve().parents[1]
_app_config = ROOT / "configs" / "application_model.json"
DEFAULT_MODEL = ROOT / (json.loads(_app_config.read_text())["checkpoint"] if _app_config.is_file()
                        else "checkpoints/recommended-v1/best")
BROAD_CORPUS = ROOT / "data" / "broad" / "corpus.jsonl"


def catalog_tokens(text):
    # Keep words such as "array" and "size" in the catalog description/name
    # channel. The fixed benchmark tokenizer remains completely unchanged.
    terms = []
    for term in tokenize(text, drop_stop=False):
        if term in EN_STOPWORDS:
            continue
        if len(term) > 4 and term.endswith("ies"):
            term = term[:-3] + "y"
        elif len(term) > 3 and term.endswith("s") and not term.endswith(("ss", "us", "is")):
            term = term[:-1]
        terms.append(term)
    return terms


class CodeSearch:
    """Benchmark dense exhaustively; on large corpora optionally rerank a lexical shortlist."""

    def __init__(self, method="dense", checkpoint=DEFAULT_MODEL, data=ROOT / "data/processed",
                 device=None, corpus=None, shortlist=64):
        if method not in {"dense", "hybrid", "tfidf", "bm25"}:
            raise ValueError("method must be dense, hybrid, tfidf, or bm25")
        if type(shortlist) is not int or not 20 <= shortlist <= 256:
            raise ValueError("shortlist must be an integer between 20 and 256")
        self.dataset = Dataset(data)
        self.method = method
        self.shortlist = shortlist
        self.sources = {}
        self.external_corpus = corpus is not None
        if corpus is None:
            self.docs = self.dataset.functions
        else:
            corpus = Path(corpus)
            with corpus.open(encoding="utf-8") as f:
                self.docs = []
                for line in f:
                    if not line.strip():
                        continue
                    row = json.loads(line)
                    entry = Function(**{k: row[k] for k in ("doc_id", "task_id", "language", "code")},
                                     category=row.get("category", ""))
                    self.docs.append(entry)
                    if row.get("source"):
                        self.sources[entry.doc_id] = row["source"]
            if not self.docs or len({f.doc_id for f in self.docs}) != len(self.docs):
                raise ValueError("The corpus must contain at least one function and no duplicate IDs.")
            if any(f.language not in LANGS or not f.code.strip() for f in self.docs):
                raise ValueError("Corpus contains an unsupported language or empty code.")
            source_file = corpus.with_name("provenance.jsonl") if corpus.with_name("provenance.jsonl").exists() else corpus.with_name("sources.jsonl")
            if source_file.is_file():
                with source_file.open(encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            item = json.loads(line)
                            if item.get("doc_id"):
                                self.sources[item["doc_id"]] = item
            doc_summaries = corpus.with_name("doc_summaries.jsonl")
            if doc_summaries.is_file():
                with doc_summaries.open(encoding="utf-8") as f:
                    for line in f:
                        if not line.strip():
                            continue
                        row = json.loads(line)
                        ident = row.get("doc_id")
                        summary = row.get("summary") or row.get("description")
                        if ident in self.sources and summary:
                            self.sources[ident]["summary"] = summary
        if method in {"dense", "hybrid"}:
            path = Path(checkpoint)
            if not (path / "config.json").is_file() or not any(path.glob("*.safetensors")):
                raise FileNotFoundError("Fine-tuned checkpoint missing. Extract the full bundle or choose TF-IDF.")
            if method == "dense" and len(self.docs) > 500:
                raise ValueError("For over 500 functions, choose hybrid (dense rerank) or TF-IDF.")
            self.dense = build("dense", model_name=str(path.resolve()), device=device, batch_size=8)
            if method == "dense":
                self.vectors = self.dense.embed([f.code for f in self.docs], self.dense.clen)
        if method != "dense":
            self.lexical = build("tfidf" if method == "hybrid" else method)
            self.lexical.fit(self.docs, self.dataset.queries_in("train"))
            if method in {"tfidf", "hybrid"}:
                self.lexical_index = self.lexical.vec.transform([f.code for f in self.docs])
                if self.external_corpus:
                    from sklearn.feature_extraction.text import TfidfVectorizer
                    from sklearn.preprocessing import normalize

                    self.symbol_vec = TfidfVectorizer(tokenizer=catalog_tokens, token_pattern=None, lowercase=False)
                    symbols = []
                    for f in self.docs:
                        source = self.sources.get(f.doc_id) or {}
                        name = source.get("name", "") or f.doc_id
                        desc = source.get("summary") or source.get("description") or ""
                        symbols.append(f"{name} {name} {desc}")
                    if any(catalog_tokens(sym) for sym in symbols):
                        self.symbol_index = normalize(self.symbol_vec.fit_transform(symbols))
                    else:
                        self.symbol_index = None

    def search(self, query, language="all", k=5):
        if not isinstance(query, str) or not query.strip() or len(query) > 2500:
            raise ValueError("Enter an English description of 1 to 2500 characters.")
        if language not in ("all", *LANGS) or type(k) is not int or not 1 <= k <= 20:
            raise ValueError("Choose all, python, java, or javascript and an integer k from 1 to 20.")
        indexes = [i for i, f in enumerate(self.docs) if language == "all" or f.language == language]
        query = query.strip()
        if not indexes:
            return []
        if self.method == "dense":
            q = self.dense.embed([query], self.dense.qlen)
            scores = (q @ self.vectors[indexes].T)[0]
        elif self.method == "bm25":
            scores = self.lexical.score([query], [self.docs[i] for i in indexes])[0]
        else:
            term = self.lexical.vec.transform([query])
            scores = (term @ self.lexical_index[indexes].T).toarray()[0]
            if self.external_corpus and self.symbol_index is not None:
                symbol_q = self.symbol_vec.transform([query])
                symbol_scores = (symbol_q @ self.symbol_index[indexes].T).toarray()[0]
                scores = 0.65 * scores + 0.35 * symbol_scores
            if self.method == "hybrid":
                # Keep score ties stable and label this mode separately in any report.
                eligible = np.argsort(-scores, kind="stable")[:self.shortlist]
                indexes = [indexes[j] for j in eligible]
                prior = scores[eligible]
                dense = self.dense.score([query], [self.docs[j] for j in indexes])[0]
                scores = 0.85 * dense + 0.15 * prior
        rows = []
        for rank, j in enumerate(np.argsort(-scores, kind="stable")[:k], 1):
            f = self.docs[indexes[j]]
            rows.append(dict(rank=rank, id=f.doc_id, language=f.language,
                             score=float(scores[j]), code=f.code.strip(), source=self.sources.get(f.doc_id)))
        return rows
