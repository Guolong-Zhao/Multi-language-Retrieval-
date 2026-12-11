# V4: V3-mined, behavior-reviewed hard-negative ablation

**Pinned parent**: `fefde53194594d8d56405e03d829ad552a06aad2` (V3 release).
Train V4 from the **V1 best** checkpoint in the V3 release archive. Use the
**V3 epoch-1** checkpoint only to mine training candidates and independently
replay its frozen validation control. The inputs have 440 training queries,
674 positive pairs, the same three-language corpus, and the original split.

## Reproduce on ICRN

Use a Jupyter Python A100 20-GB CUDA session. Match the versions recorded in
`results/v4/environment.txt` and set `HF_HOME` to the cache used in V3;
it must contain the activation kernel when running offline. In a fresh V4
checkout, extract only `checkpoints/recommended-v1/best/` and
`checkpoints/unixcoder-ft-v3/best/` from `CS441_CodeSearch_Full.zip`.
Do not overwrite the V3 files.

```sh
export HF_HOME=/path/to/v3-cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export OMP_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false
work=/path/to/new/v4-work
v1=/path/to/extracted/checkpoints/recommended-v1/best
v3=/path/to/extracted/checkpoints/unixcoder-ft-v3/best
bash experiments/v4/prepare.sh "$work"
python experiments/v4/mine.py "$work" "$v3"
bash experiments/v4/run.sh "$work" "$v1" "$v3"
```

`prepare.sh` reconstructs the V3 inputs from the pinned catalog deltas,
copies the original 126-document snapshot separately, and checks that the
V2 and V3 additions are train-only. The ICRN run compared all four rebuilt
V3 data files byte-for-byte with the original V3 run.

## Mining and screening

- V3 scores all 323 weak queries against **440 train-only functions**.
  For each query, collect only candidates above its known positive, ordered
  by their original 1-based document ranks. For duplicate task IDs, keep the
  highest-ranked document and expand that task to all its implementations.
- Review original queries and the positive and candidate functions. Use
  clear contrast (opposite direction, wrong return, wrong operation or a
  counterexample for a behavioral constraint). Keep at most two per query.
  A ranked candidate that is not in the review file is **not approved**;
  this includes plausible equivalents, underspecified cases and unreviewed
  alternatives. For example, windowed vs sliding_window and the two
  format-duration variants were not treated as negatives.
- `review.tsv` is the AI-assisted source inspection decision file, not
  additional human-labeled ground truth. The approved JSONL adds exact
  ranking, both scores, query text, and reviewed document IDs. 77 approved
  query–negative-task pairs over 69 queries; 61 unique negative tasks.
  There are eight queries with two approved candidates. All implementations
  of a selected multi-implementation task were checked before admitting it.
- The only training-data change is adding task-level `hard_negatives`
  entries. Original positives, distractors, partitions, and legacy
  negatives are unchanged. The sampler still picks one task and one
  implementation per positive when applicable. New RNG draws can change
  later shuffle order under the same seeded trainer; this is a single-seed
  pipeline ablation, not an estimate of performance across seeds.

## Evaluation

V4 is trained with batch 8, learning rate 5e-6, maximum 3 epochs, patience 2,
seed 441, using the original V3 trainer and the same frozen-validation
adapter. Best validation MRR can occur at epoch 0. V3 and V4 are compared
on the same 21 queries and 126 mixed-language candidates. Deployment
recommendation prioritizes Hit@5, with MRR as tiebreaker. No final test
queries are scored. The persistent ICRN ZIP contains only V4 model
weights and experiment evidence; the Git branch omits the weights.

## Verified ICRN result

| Model | Best epoch | Hit@1 | Hit@5 | Mixed MRR |
|---|---:|---:|---:|---:|
| V3 | 1 | 11/21 | 18/21 | 0.651611 |
| V4 | 2 | 13/21 | 18/21 | 0.716128 |

V4 is preferred by the predeclared rule: equal Hit@5, higher MRR.
No query crossed the top-five boundary in either direction; the exact
per-query rank changes are in `results/v4/rank_changes.csv`. Neither
this run nor model selection used any of the 24 final test queries.
This is descriptive validation evidence on just 21 queries, not a
claim of unseen test accuracy.
