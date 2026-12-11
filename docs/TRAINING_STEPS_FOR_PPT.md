# Training Steps for the Presentation

## Slide 1 · Data and controlled setup

- **Task:** English description to ranked Python, Java or JavaScript functions.
- **Freeze the benchmark:** 42 task groups and 126 functions; split by functionality into 27/7/8 training/validation/test groups (81/21/24 queries).
- **Collect labels:** Each original query maps to the three implementations of the same functionality. Keep matching implementations together and do not use validation/test labels to form training pairs.
- **Run baselines:** TF-IDF with identifier splitting, BM25, then zero-shot `microsoft/unixcoder-base`. Compare everything on the same 21 validation queries against the same 126 candidate functions.
- **Separate coverage from evaluation:** The expanded search catalog has 1,756 entries. The holdout protocol still uses the frozen 126 candidates.

## Slide 2 · Contrastive fine-tuning and selection

1. Encode each query and function with a shared UniXcoder encoder. Apply attention-masked mean pooling and normalize each vector.
2. Construct each training batch from query/code positives. Use other task groups as in-batch negatives and include training-only hard negatives; mask same-task alternatives.
3. Optimize the average of query-to-code and code-to-query InfoNCE; temperature 0.05, AdamW at 2e-5, weight decay 0.01, linear warmup/decay, batch 8, seed 441. Token limits: query 64, code 256.
4. Score before training (epoch 0) and after each epoch. Save the checkpoint with highest **validation MRR**; stop after two rounds without improvement. Both original and expanded runs selected epoch 1 and stopped after epoch 3.
5. Compare the selected experiments on **Hit@5**, our product goal. Among the first two runs, V1 (17/21) beats V2 (15/21) at that cutoff; the third run adds a higher-scoring checkpoint below. Test scoring waits for blind human label review.

### Speaker notes

- V1: 81 queries, 243 positive pairs (three languages). V2: 117 queries, 351 pairs after adding 12 tasks, 36 queries, and 36 functions to training only. The original validation pool stays identical.
- Original fine-tune improved Hit@5 from 16/21 to 17/21 and MRR from 0.568 to 0.611. The experiment does not show conclusive improvement on the held-out test.
- ICRN A100-SXM4 MIG 2g.20gb, Python 3.13.16, PyTorch 2.11.0+cu128, CUDA 12.8, Transformers 5.27.0.
- Report approved independent test numbers only after two reviewers independently annotate, adjudicate and freeze the labels. The 85% target requires 21/24.

### Exact training and evidence paths

- `scripts/reproduce_validation.sh`: pinned split check, metric unit test, lexical baselines, zero-shot, V1 training and validation, comparison.
- `provenance/REPRODUCE_V2.md`: expanded training, unchanged validation snapshot, and explicit checkpoint selection.
- `results/`: per-query rankings, metric tables, environment, and console logs. The full package also includes training configuration and per-epoch logs with the model weights.

## Slide 3 · Larger-scale training experiment

- **V3 data:** Add 323 weakly labeled query-function pairs from the curated open-source catalog (83 Python, 154 Java, 86 JavaScript). Draft queries from upstream behavior descriptions, remove target identifiers from the text, keep one positive per API, and exclude overlaps with held-out benchmark functions. Audit 18 examples and record edge conditions. These are weak labels, not reviewed test labels.
- **Combined training:** V2 plus the new pairs: 440 training queries and 674 positive query-function pairs. Keep the 21 validation queries and 126-function pool exactly as before. The 1,756-candidate catalog is independent of this validation protocol.
- **V3 experiment:** Warm-start from V1's selected checkpoint. Lower the learning rate from 2e-5 to 5e-6, train up to three epochs at batch 8 (seed 441; other contrastive settings unchanged), keep epoch 0 as an option, and compare the best validation-MRR checkpoint with V1/V2 on exact top-five counts.
- **Evidence and reproducibility:** `data/weak-v3/` records schema, exact source hashes and the audit; `provenance/merge_v3.py` refuses overlapping IDs, duplicate query text, and nontraining additions; `provenance/run_v3_icrn.sh` is the actual launch script.

### Recorded V3 result

- V3 epoch 1: Hit@1 52.4%; Hit@5 85.7% (18/21); MRR 0.652. Recommended: unixcoder-ft-v3 (18/21, MRR 0.652).
- No held-out test queries scored.
