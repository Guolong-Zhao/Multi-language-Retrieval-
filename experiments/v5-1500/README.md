# CS 441: multilingual code retrieval (V5, 1,500-function release)

Search a fixed catalog of 1,500 Python, Java, and JavaScript implementations with
an English query. Selects the highest measured Hit@5 configuration for this
catalog: V4 UniXcoder dense retrieval and BM25, rank fusion, and a frozen
Qwen3-Reranker-0.6B over up to 40 candidates. It retrieves source excerpts;
it does not generate or execute them. No new model training was performed for
this configuration.

## Results

| Configuration | Diagnostic Hit@1 | Diagnostic Hit@5 | Diagnostic MRR | Median warm latency |
|---|---:|---:|---:|---:|
| Fixed 20 | 151/266 | 223/266 (83.8%) | 0.68093 | 355 ms |
| Fixed 30 | 157/266 | 227/266 (85.3%) | 0.69945 | 530 ms |
| **Fixed 40 (default)** | **159/266** | **232/266 (87.2%)** | **0.70780** | **736 ms** |

On the separate 734-query source-documentation set, fixed 40 yielded Hit@1
479/734, Hit@5 678/734 (92.4%), and MRR 0.77700. These are weak labels, not
independent human relevance judgments; equivalent functions may be unlabeled.
The 266-query diagnostic suite was used to select settings, so it is not a
held-out score. The original 24 final-test queries were not evaluated. The
adaptive comparison is in [adaptive-summary.json](adaptive-summary.json);
fixed 40 was highest by diagnostic Hit@5.

Benchmarked on NVIDIA A100-SXM4-80GB MIG 2g.20gb, PyTorch 2.11.0+cu128,
CUDA 12.8, Transformers 5.27.0. Timings exclude startup and index construction.

## Run a search

From the root of this branch, install the project dependencies in a CUDA
environment using versions compatible with the benchmark above. Obtain the
fine-tuned UniXcoder V4 checkpoint and tokenizer from the team, or reproduce
it using the [V4 experiment](../v4/README.md) starting from its documented
checkpoints. The team copy is in the ICRN V4 weights-and-results archive
(`checkpoints/unixcoder-ft-v4/best`); it is not included in this GitHub branch.
Download the public [Qwen checkpoint](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/tree/e61197ed45024b0ed8a2d74b80b4d909f1255473)
at the pinned revision. Pass local directories containing weights and tokenizer.

```sh
cd experiments/v5-1500
unzip -n benchmark.zip -d benchmark
python search.py --checkpoint /path/to/v4/best --reranker /path/to/qwen-snapshot \
  --query "Add two fractions without losing exactness"
```

Add `--mode fast` for fixed 30. From the same directory, reproduce the paired
sweep into a fresh output directory:

```sh
python recall_sweep.py --repo ../.. --checkpoint /path/to/v4/best \
  --reranker /path/to/qwen-snapshot --inputs benchmark --out /path/to/fresh-run
```

[benchmark.zip](benchmark.zip) includes the exact catalog, 1,000 benchmark
queries, per-query results, upstream provenance, and third-party licenses.
See [REDISTRIBUTION.md](REDISTRIBUTION.md) for excerpt and notice conditions.
[results.json](results.json) is the original paired-sweep summary.
