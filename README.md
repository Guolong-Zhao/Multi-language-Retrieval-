# Multi-language Semantic Code Retrieval

CS 441 (Fall 2026) final project. Given a natural-language description, retrieve
functions that implement it from a corpus written in **Python, Java and JavaScript**.

* **Baseline:** TF-IDF + cosine similarity (plus BM25 and a no-identifier-splitting TF-IDF as extra lexical baselines)
* **Zero-shot dense:** pretrained code encoders (CodeBERT, UniXcoder) as bi-encoders, no training
* **Proposed:** bi-encoder fine-tuned with contrastive learning (InfoNCE, in-batch + hard negatives) on our own query–function pairs
* **Metrics:** Hit@1, **Hit@5** (target ≥ 0.85), MRR, Recall@5, for the mixed-language pool and per language; paired significance tests

## Layout

```
data/raw/<task>/            hand-written tasks: task.json + solution.{py,java,js}   (see data/README.md)
data/processed/             built by scripts/build_dataset.py (corpus, queries, frozen split)
codesearch/
  data.py                   loading, task-level split (no functionality leaks across splits)
  text.py                   code-aware tokenizer (camelCase / snake_case splitting)
  models/lexical.py         TF-IDF, BM25
  models/dense.py           bi-encoder (mean/CLS pooling) on any HF model
  train.py                  contrastive fine-tuning, val-based early stopping
  evaluate.py               mixed + per-language evaluation, per-query logs
  metrics.py, stats.py      Hit@k / MRR / Recall@k; bootstrap CI, permutation test, McNemar
scripts/
  build_dataset.py          validate data + split stats
  evaluate.py               evaluate model(s) -> results/<tag>_<split>/
  train.py                  fine-tune
  compare.py                results table with 95% CIs + pairwise significance
  plot.py                   report figures
  search.py                 interactive demo (the "application")
  run_all.sh                full experiment grid
tests/test_metrics.py
```

## Run everything on Colab (recommended)

Open [`notebooks/run_experiments.ipynb`](notebooks/run_experiments.ipynb) in Colab
([direct link](https://colab.research.google.com/github/Guolong-Zhao/Multi-language-Retrieval-/blob/main/notebooks/run_experiments.ipynb)),
set `Runtime → Change runtime type → GPU`, then `Runtime → Run all`. Set `QUICK = True` in the config cell for a
fast smoke test. It clones the repo, runs every experiment, selects the model on val, reports test results with
significance tests, draws the figures, shows error analysis and a demo, and downloads `results.zip`.

## Quick start (command line)

```bash
pip install -r requirements.txt
python scripts/build_dataset.py
python scripts/evaluate.py --models tfidf bm25                       # baselines
python scripts/evaluate.py --models dense --tag unixcoder-zs          # zero-shot
python scripts/train.py --out-dir checkpoints/unixcoder-ft            # fine-tune (GPU recommended; CPU works for small data)
python scripts/evaluate.py --models dense --model-name checkpoints/unixcoder-ft/best --tag unixcoder-ft
python scripts/compare.py results/tfidf_test results/unixcoder-zs_test results/unixcoder-ft_test
python scripts/plot.py    results/tfidf_test results/unixcoder-zs_test results/unixcoder-ft_test
python scripts/search.py --model dense --model-name checkpoints/unixcoder-ft/best
```

Or run everything: `bash scripts/run_all.sh`.

## Experimental protocol

1. **Split by functionality** (task), ~70/15/15, stratified by category. Test tasks never appear in training.
2. **Model selection on val only**: training keeps the epoch with best val MRR; ablations (hard negatives on/off, temperature, pooling, CodeBERT vs UniXcoder) are compared on val.
3. **Final numbers on test**, once, for: TF-IDF, BM25, zero-shot CodeBERT/UniXcoder, fine-tuned CodeBERT/UniXcoder.
4. **Retrieval pool** = all functions in the dataset (`--pool all`, default). Report the pool size: Hit@5 depends on it.
5. **Significance**: paired permutation test on per-query MRR and exact McNemar test on Hit@5 (`scripts/compare.py`); 95% bootstrap CIs on every metric.
6. **Per-language analysis**: pool and relevant set restricted to one language.
7. **Error analysis**: `results/<tag>_test/per_query.jsonl` logs the top-10 for every query; look at hard-negative confusions.

## Mapping to the grading rubric

| rubric item | where |
|---|---|
| Baseline + approach, justified | TF-IDF/BM25 vs zero-shot vs fine-tuned bi-encoder |
| Training approach & hyperparameters | `codesearch/train.py` `TrainConfig`; saved to `checkpoints/*/train_config.json` |
| Data collection & curation | `data/README.md`, `scripts/build_dataset.py` stats table |
| Results clearly presented | `scripts/compare.py` tables, `scripts/plot.py` figures |
| Statistical significance | `codesearch/stats.py` |
| Code link (−30 if missing!) | this repository |

## Group contributions

| member | contributions |
|---|---|
| TODO | |
