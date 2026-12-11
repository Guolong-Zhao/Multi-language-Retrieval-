"""Persist and integrity-check the V4 checkpoint plus evidence on the same filesystem."""
import hashlib
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

work = Path(sys.argv[1])
output = work.parent / "CS441_V4_Weights_and_Results.zip"
temp = output.with_suffix(".partial")
assert not output.exists()
with ZipFile(temp, "w", ZIP_DEFLATED, compresslevel=1) as z:
    for rel in ["checkpoints/unixcoder-ft-v4", "results"]:
        for path in sorted((work / rel).rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(work))
with ZipFile(temp) as z:
    assert z.testzip() is None
    assert {"checkpoints/unixcoder-ft-v4/best/" + f for f in ("model.safetensors", "tokenizer.json", "config.json")} <= set(z.namelist())
temp.rename(output)
with output.open("rb") as f:
    digest = hashlib.file_digest(f, "sha256").hexdigest()
output.with_suffix(".sha256").write_text(f"{digest}  {output.name}\n")
print(f"Verified persistent archive: {output.name}, {output.stat().st_size} bytes, SHA-256 {digest}")
