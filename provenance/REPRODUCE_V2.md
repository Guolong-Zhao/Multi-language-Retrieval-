# Expanded-training experiment (exploratory)
Run in a disposable extracted copy. Keep the original mixed-language validation pool
of 126 documents, 21 validation queries, and the 24 held-out queries unchanged.

```sh
mkdir data/processed-v2
cp configs/frozen-v1-splits.json data/processed-v2/splits.json
python -m tarfile -e provenance/cs441_v2_data.tar.gz .
python scripts/build_dataset.py --out data/processed-v2
python provenance/verify_v2.py data/processed data/processed-v2
python provenance/prepare_v2.py
python scripts/train.py --model-name microsoft/unixcoder-base --batch-size 8 \
  --epochs 8 --patience 2 --seed 441 --out-dir checkpoints/reproduced-v2 \
  --data data/processed-v2 --validation-data data/processed
python scripts/evaluate.py --models dense --model-name checkpoints/reproduced-v2/best \
  --tag reproduced-v2 --split val --data data/processed
```

The harness adds train-only examples. The checked archive and fixture validation summary are
kept here. It must not replace the original candidate pool during epoch selection or evaluation.
The primary model remains the original-data checkpoint.
