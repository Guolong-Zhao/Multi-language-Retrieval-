# UniXcoder model attribution

- Base model: [Microsoft UniXcoder](https://huggingface.co/microsoft/unixcoder-base). The model card identifies Apache 2.0.
- Changes: the model weights were fine-tuned for natural language to source retrieval using the described project data. The two new training runs save their own model, tokenizer, configuration and logs.
- Runtime artifacts are not executable packages. Load the provided `model.safetensors` with the bundled compatible Transformers runtime or reproduce training from the project scripts.
- Corpus-specific third-party notices: `data/sources/`, `data/broad/licenses/` and `data/weak-v3/licenses/`. No claim is made that individual source excerpts are standalone programs.
