"""Command-line entry point for the same code used in the Jupyter app."""
import argparse
import json
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from codesearch.demo import CodeSearch, DEFAULT_MODEL, BROAD_CORPUS


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("query", nargs="?")
    p.add_argument("--corpus", type=Path, help="External corpus JSONL; omit for 126-document benchmark.")
    p.add_argument("--broad", action="store_true", help="Search the bundled large catalog.")
    p.add_argument("--stats", action="store_true", help="List corpus counts without loading a dense model.")
    p.add_argument("--method", choices=["dense", "hybrid", "tfidf", "bm25"])
    p.add_argument("--checkpoint", type=Path, default=DEFAULT_MODEL)
    p.add_argument("--lang", choices=["all", "python", "java", "javascript"], default="all")
    p.add_argument("--top", type=int, default=5)
    p.add_argument("--device", choices=["cpu", "cuda", "mps"])
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    try:
        if a.broad and a.corpus:
            p.error("choose --broad or --corpus, not both")
        corpus = BROAD_CORPUS if a.broad else a.corpus
        method = a.method or ("hybrid" if corpus else "dense")
        if a.stats:
            engine = CodeSearch("tfidf", corpus=corpus)
            print(json.dumps({"total": len(engine.docs), "languages": Counter(f.language for f in engine.docs)}, sort_keys=True))
            return
        rows = CodeSearch(method, a.checkpoint, device=a.device, corpus=corpus).search(a.query, a.lang, a.top)
    except (ValueError, FileNotFoundError) as e:
        p.error(str(e))
    if a.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    else:
        for r in rows:
            print(f"#{r['rank']}  {r['language']} | {r['id']} | score {r['score']:.4f}")
            if r["source"]:
                print(json.dumps(r["source"], ensure_ascii=False))
            print(r["code"] + "\n")


if __name__ == "__main__":
    main()
