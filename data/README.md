# Data contribution guide

Every **task** is one functionality, in one folder under `data/raw/`:

```
data/raw/dedupe_preserve_order/
├── task.json
├── solution.py
├── Solution.java
└── solution.js
```

## task.json

```json
{
  "category": "list",
  "author": "alice",
  "queries": [
    "remove duplicate elements from a list while keeping the original order",
    "keep only the first occurrence of each item",
    "get unique values without sorting them"
  ],
  "hard_negatives": ["sort_unique"],
  "also_relevant": [],
  "split": null
}
```

| field | meaning |
|---|---|
| `category` | `list`, `string`, `math`, `file`, `dict`, `date`, ... (used to stratify the split) |
| `author` | who wrote it, for the group-contribution section of the report |
| `queries` | **3–5** natural-language descriptions. Mix styles: direct ("reverse a string"), paraphrase, example-based ("turn [[1],[2]] into [1,2]"), behavioural constraint ("... ignoring case") |
| `hard_negatives` | task ids that look similar but behave differently (e.g. `gcd` ↔ `lcm`, dedupe vs sort-unique). Used during training and for error analysis |
| `also_relevant` | task ids whose functions *also* correctly answer this task's queries |
| `split` | leave `null`; set `"test"` only to force a task into the test set |
| `queries: []` | allowed: a pure **distractor** function that only enlarges the search pool |

## Code files

* Every `.py`, `.java`, `.js` file in the folder is one corpus entry; all of them are correct answers for the task's queries.
* Add `alt_*.py` etc. for extra implementations (different algorithm / style).
* **Every task with queries needs all three languages.**
* Write realistic code. Avoid names that just copy the query (`remove_duplicates_keep_order`); use what a real codebase would use (`uniq`, `dedupe`, `helpers.first_seen`). No comments or docstrings that restate the query: this is what makes the task hard for keyword search.
* Do not copy from benchmarks (CodeSearchNet, HumanEval, MBPP, etc.): the assignment forbids ML datasets for evaluation. Writing your own, or adapting code from ordinary open-source projects, is fine (note the source in `task.json` as `"source": "url"`).

## Writing queries for test tasks

Whoever writes a task's code should ideally **not** write its test queries (avoids copying identifier names into the query). Swap tasks with a teammate for queries.

## After adding data

```bash
python scripts/build_dataset.py
```

This validates the data (missing languages, unknown references, duplicate queries) and prints split statistics. The split is stored in `data/processed/splits.json`; existing tasks never move, new tasks are assigned automatically. Commit `splits.json` so everyone uses the same split. Use `--resplit` only once, when the dataset is final.

> `data/processed/splits.json` is committed (everything else in `data/processed/` is git-ignored), so the whole team shares one split.

## Current dataset

The dataset contains the original 15 example tasks and 27 tasks collected from Google's diff-match-patch and Open Location Code libraries. Each task has one Python, Java and JavaScript implementation and three English queries, for a total of 126 functions and 126 queries.

| Split | Tasks | Functions | Queries |
| --- | ---: | ---: | ---: |
| Train | 27 | 81 | 81 |
| Validation | 7 | 21 | 21 |
| Test | 8 | 24 | 24 |

The [source manifest](sources/provenance.json) records the upstream revision and line range for each of the 81 collected functions. The [attribution notes](sources/README.md) describe how the snippets were extracted. The 81 new query descriptions are AI-drafted pilot annotations. The team should review the held-out descriptions and relevance labels before the final evaluation.
