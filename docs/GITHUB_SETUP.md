# Running the GitHub branch

The tracked raw data and frozen split are sufficient to regenerate the benchmark. No newly reviewed test labels or evaluation artifact is in this branch.

```sh
python -m pip install -r requirements-lexical.txt
python scripts/build_dataset.py
python -m tarfile -e data/catalog_release.tar.gz data/broad
python -m tarfile -e data/weak_train_release.tar.gz data/weak-v3
python scripts/demo.py --broad --stats
python scripts/demo.py "Split an array into chunks of a given size." --broad --lang javascript --method tfidf
```

For the recommended fine-tuned model put its `best/` checkpoint at `checkpoints/unixcoder-ft-v3/best/`, with the tokenizer files alongside the model. The export includes training logs and configuration; weights are not ordinary Git files. If you do not have that export, run `bash scripts/reproduce_validation.sh` in a CUDA environment then follow [the V3 steps](REPRODUCE_V3.md) to warm-start from the original-model checkpoint. 
