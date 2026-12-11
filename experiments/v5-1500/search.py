"""Search the 1,500-function catalog with the measured V5 configurations."""
import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--reranker", required=True, type=Path)
    parser.add_argument("--catalog", type=Path, default=here / "benchmark/functions1500.jsonl")
    parser.add_argument("--query", required=True)
    parser.add_argument("--mode", choices=["accuracy", "fast"], default="accuracy")
    args = parser.parse_args()
    for path in (args.checkpoint, args.reranker, args.catalog):
        if not path.exists():
            parser.error(f"File or model directory not found: {path}")
    sys.path.insert(0, str(here.parents[1]))
    import cs441_v5 as v5
    from codesearch.data import Function
    from codesearch.models.dense import DenseRetriever
    from codesearch.text import tokenize

    if not v5.torch.cuda.is_available():
        parser.error("This released configuration requires a CUDA GPU.")
    config = (40, 20, 40) if args.mode == "accuracy" else (30, 15, 30)
    v5.DENSE_K, v5.LEX_K, v5.RERANK_K = config
    with args.catalog.open(encoding="utf-8") as f:
        docs = [Function(**json.loads(line)) for line in f if line.strip()]
    if len(docs) != 1500 or len({d.doc_id for d in docs}) != 1500:
        parser.error("Expected the released catalog of 1,500 unique functions.")
    model = v5.Pipeline(SimpleNamespace(functions=docs), str(args.checkpoint),
                        str(args.reranker), "cuda", DenseRetriever, tokenize)
    results, *_ = model.search(args.query)
    ranked, elapsed_ms = results["hybrid_qwen_rerank"]
    print(json.dumps({"mode": args.mode, "catalog_size": len(docs),
                      "query_ms_after_index_build": elapsed_ms,
                      "results": [{"id": docs[i].doc_id, "language": docs[i].language,
                                   "code": docs[i].code} for i in ranked[:5]]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
