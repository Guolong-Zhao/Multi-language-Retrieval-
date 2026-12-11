# Reproduce the expanded V3 experiment

The run continues training from the best V1 checkpoint with added V2 and
weakly labeled V3 training samples. Run in a fresh extracted copy; do not reuse
an already modified run directory.

1. Use an ICRN Jupyter Python session with the A100 20 GB GPU profile.
2. Install the recorded PyTorch CUDA build and matching packages. Example:
   ```
   python -m venv .venv
   source .venv/bin/activate
   python -m pip install 'torch==2.11.0+cu128' --index-url https://download.pytorch.org/whl/cu128
   python -m pip install 'transformers==5.27.0' 'numpy==2.5.4' 'scipy==1.16.3' 'pandas==2.3.3' 'scikit-learn==1.9.1' matplotlib
   ```
3. Have the original model's `best/` directory available with weights and tokenizer. Regenerate the processed original corpus first if using a Git checkout.
4. Set the paths and run (reuse the cache prepared during V1/V2 so the official activation kernel is available offline):
   ```
   HF_HOME="/absolute/path/to/existing-hf-cache" \
   WEAK_DATA="$PWD/data/weak-v3" \
   V1_CHECKPOINT="/absolute/path/to/original/best" \
   bash provenance/run_v3_icrn.sh
   ```
   The script copies the original 126-candidate processed snapshot before adding
   training data. It applies the frozen-validation patch, warm-starts the model,
   evaluates only on validation, saves epoch and per-query results, and emits a
   checkpoint ZIP after an integrity check. Logs are in `results/`.
5. Confirm `v3.exit` is 0 and inspect all artifacts. Attempting to run this
   script in a previously patched or in-progress directory fails rather than
   overwriting the frozen experiment.

The V3 weak data are one positive per source API. They are not human-labeled
test queries or trilingual equivalents; the weak labels can be noisy at
behavioral boundaries. For public redistribution, preserve the included
third-party source and model notices.
