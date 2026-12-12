> **Latest benchmark release:** [V5 with 1,500 functions and fixed-40 reranking](experiments/v5-1500/README.md).

# Multi-language Semantic Code Retrieval
**CS 441 · Fall 2026 · Team 3**

Search Python, Java, and JavaScript implementations using an English description. The app returns ranked code, language, and a relevance score. For the original 126-function notebook, the recommended model is the **V3 warm-start checkpoint, epoch 1**. See the [V3 evaluation](#v3-evaluation) for validation and held-out test results.

## Demo: V5 search over 1,500 functions

![Recorded V5 search for a file line count: Python, Java, and JavaScript at ranks 1 to 3](experiments/v5-1500/demo.svg)

**Input:** `Given a pathname, return a single integer for its line count, not the individual lines.`

**Recorded output:** The fixed-40 configuration ranked these matching implementations first in the published diagnostic run:

| Rank | Language | Retrieved function ID |
|---:|---|---|
| 1 | Python | `count_lines_file/solution.py` |
| 2 | Java | `count_lines_file/Solution.java` |
| 3 | JavaScript | `count_lines_file/solution.js` |

The demo prints the top five as JSON, including the language and code excerpt for each result. The example above is from the benchmark, not the held-out test.

### Run the demo

Use a CUDA environment with the [V5 dependencies and checkpoints](experiments/v5-1500/README.md#run-a-search). The fine-tuned UniXcoder V4 weights and tokenizer are available from the team and are not bundled in GitHub; Qwen's reranker is a separate public download.

```sh
git clone --branch cs441/v5-1500-fixed40 https://github.com/shengganda/Multi-language-Retrieval.git
cd Multi-language-Retrieval/experiments/v5-1500
unzip -n benchmark.zip -d benchmark
python search.py --checkpoint /path/to/v4/best --reranker /path/to/qwen-snapshot \
  --query "Given a pathname, return a single integer for its line count, not the individual lines."
```

The default is **fixed 40**. Add `--mode fast` for fixed 30. For performance numbers and the reproducible sweep, see the [V5 release notes](experiments/v5-1500/README.md).

## Run the original 126-function notebook

Use Python 3.12 or 3.13. From the extracted project folder. If using a Git checkout, run [the GitHub setup steps](docs/GITHUB_SETUP.md) to build and extract the datasets first:

```sh
python -m pip install -r requirements.txt ipywidgets jupyterlab
python -m jupyterlab
```

Open `notebooks/CodeSearch.ipynb` and run the application cell. Choose the model and a language, enter a request, and click **Search**. A first dense query loads the model and indexes the fixed 126-function corpus for exhaustive dense mode; broad hybrid mode instead reranks a lexical shortlist. CPU is supported, but can take longer to start.

```sh
python scripts/demo.py "Find the largest integer that divides both inputs exactly." --lang python
python scripts/demo.py "Find the largest integer that divides both inputs exactly." --lang java --method tfidf
```

The full archive contains `checkpoints/unixcoder-ft-v3/best/` (weights, config, tokenizer). For the small archive, either copy the checkpoint from the full archive into that path, or use `--method tfidf` or `--method bm25`. Do not substitute the untouched pretrained model when claiming fine-tuned results. The corpus includes source excerpts; some require upstream helpers and should not be copied as standalone drop-in implementations.

### Grouped search

In [`notebooks/CodeSearch.ipynb`](notebooks/CodeSearch.ipynb), run the application cell first, then run the **Grouped search** cell at the bottom. Enter an English query such as `Count the number of lines in a text file.`, select a corpus, model, and language, then click **Search groups**.

| Corpus | Available models | How results are grouped |
|---|---|---|
| Fixed benchmark pool (126 functions) | TF-IDF, BM25, Hybrid, UniXcoder | Implementations of the same benchmark task across Python, Java, and JavaScript when **Language** is set to `all` |
| Bundled large catalog (1,756 entries) | TF-IDF, BM25, Hybrid | Versions of the same function or method by language, repository, source file, and name |

Each group shows its highest-ranked match from the first 20 results. Expand **Other implementations** to see the remaining versions within the selected language scope. For the large catalog, follow the [GitHub setup steps](docs/GITHUB_SETUP.md) to unpack `data/catalog_release.tar.gz` into `data/broad/`.

TF-IDF and BM25 work with the source bundle. Hybrid uses TF-IDF to shortlist candidates and the fine-tuned V3 UniXcoder to rerank them. The standalone UniXcoder option searches the fixed pool with V3. For either V3 mode, keep `config.json`, `model.safetensors`, `tokenizer.json`, and `tokenizer_config.json` together in `checkpoints/unixcoder-ft-v3/best/`, or enter your extracted checkpoint directory in **Checkpoint**.

## Reproduce validation only

```sh
python tests/test_metrics.py
python tests/test_demo.py
bash scripts/reproduce_validation.sh
```

The script runs on a CUDA machine such as ICRN, uses seed 441 and a frozen 126-document pool, and writes to a new directory. It does not score the test set. See `docs/REPORT.pdf` for configurations, results, limitations and links. For the second and third experiments, see `provenance/REPRODUCE_V2.md` and `docs/REPRODUCE_V3.md`. Exact results, software versions, logs, and comparisons are organized under `results/`. V3 uses 440 training queries and 674 positive pairs. V1 and V3 weights and tokenizer files are in the full archive.

## V3 evaluation

### Validation

The [V3 validation run](results/unixcoder-ft-v3_val/metrics.json) evaluated 21 queries. The mixed setting searches all 126 candidate functions. Each language-specific setting restricts both candidates and relevant answers to that language.

| Search scope | Queries | Hit@1 | Hit@5 | Hit@10 | MRR | Recall@5 |
|---|---:|---:|---:|---:|---:|---:|
| **Mixed** | 21 | 52.4% | **85.7% (18/21)** | 95.2% | 0.6516 | 63.5% |
| Python | 21 | 47.6% | 90.5% (19/21) | 100.0% | 0.6429 | 90.5% |
| Java | 21 | 42.9% | 90.5% (19/21) | 100.0% | 0.6397 | 90.5% |
| JavaScript | 21 | 47.6% | 95.2% (20/21) | 100.0% | 0.6782 | 95.2% |

On the same mixed-language validation split, [V1 reached 17/21 at Hit@5](results/comparison_exact_val.csv).

### Held-out test

The follow-up ICRN run evaluated the selected V3 checkpoint on 24 held-out queries against the same 126-function pool. Using the dataset's original relevance labels, V3 reached **22/24 (91.7%) Hit@5**, exceeding the 85% target. The ICRN run wrote `metrics.json` and `per_query.jsonl` to `results/holdout/v3_test/`.

## Source and contributions

[Project repository](https://github.com/shengganda/Multi-language-Retrieval/tree/394f8934046653f978fda2821c8ea6a8217b02b4). This handoff additionally contains the runnable notebook, expanded-training experiment, evidence, and review tooling. Repository history attributes the initial experiment code to Guolong and the pinned data expansion to the repository account `shengganda`. The group should verify the full roster and individual role statements before uploading; see `docs/SUBMISSION_CHECKLIST.md`. Code excerpts, modifications, origin revisions and licenses are documented in `data/sources/`.

## Search more functions or index a repository

The **large catalog** contains 1,756 function and method entries: 235 Python, 996 Java, and 525 JavaScript. Java overloads count separately; there are 1,285 distinct file-qualified names in total. Entries come from pinned versions of toolz, more-itertools, Apache Commons Lang, and Lodash. Each result links back to the original source and exact lines. See `data/broad/` for revisions, licenses, source manifests, and the catalog builder.

```sh
python scripts/demo.py --broad --stats
python scripts/demo.py "Split an array into chunks of a given size." --broad --lang javascript
python scripts/demo.py "Split an array into chunks of a given size." --broad --lang javascript --method tfidf
python -m pip install -r requirements-index.txt
python scripts/index_repository.py /path/to/your/checkout --out my-catalog.jsonl --name my-repo
python scripts/demo.py "Find the largest matching value." --corpus my-catalog.jsonl --method hybrid
```

The larger catalog uses lexical candidate selection across every eligible function and up to 64 UniXcoder reranks. In the catalog, code and symbol/documentation signals are weighted 65/35 for shortlisting; hybrid scoring combines 85% dense cosine and 15% lexical relevance. Both are ranking scores, not probabilities. Hybrid settings were not evaluated on the formal holdout; the larger catalog is not a redefinition of the validated 126-document pool. The optional local indexer parses source without executing it; it covers named Python definitions, Java methods, and common named JavaScript declarations and arrow functions, skipping generated, test and vendor directories. It does not cover every language construct or guarantee that retrieved excerpts run standalone.
