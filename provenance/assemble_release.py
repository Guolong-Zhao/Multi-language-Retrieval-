"""Create one integrity-checked submission ZIP from the UI handoff and completed run directories."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--project",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--v1",type=Path,required=True)
    p.add_argument("--v2",type=Path,required=True)
    p.add_argument("--v3",type=Path,required=True)
    p.add_argument("--v3-evidence",type=Path,required=True)
    a=p.parse_args()
    tmp=a.output.with_suffix(".partial")
    if a.output.exists() or tmp.exists():
        p.error("Refusing to overwrite an existing artifact.")
    with ZipFile(tmp,"x",ZIP_DEFLATED,compresslevel=1) as z:
        names=set()
        def add(root, prefix="", logs_only=False):
            for f in sorted(root.rglob("*")):
                if not f.is_file():
                    continue
                rel=f.relative_to(root)
                if any(x.startswith(".") or x=="__pycache__" for x in rel.parts):
                    continue
                if logs_only and (f.name not in {"train_config.json","train_log.json"}):
                    continue
                name=f"{prefix}{rel.as_posix()}"
                if name in names:
                    continue
                z.write(f,name)
                names.add(name)
        add(a.project)
        add(a.v1,"checkpoints/recommended-v1/")
        add(a.v2,"checkpoints/unixcoder-ft-v2/",True)
        add(a.v3,"checkpoints/unixcoder-ft-v3/")
        add(a.v3_evidence,"results/")
    with ZipFile(tmp) as z:
        assert z.testzip() is None
        n=set(z.namelist())
        required={"docs/REPORT.pdf","docs/CS441_Demo.mp4","notebooks/CodeSearch.ipynb","data/broad/corpus.jsonl",
                  "data/weak-v3/queries.jsonl","checksums.txt","review/README.md",
                  "results/unixcoder-ft-v3_val/metrics.json"}
        assert required <= n, sorted(required-n)
        for version in ("recommended-v1","unixcoder-ft-v3"):
            prefix=f"checkpoints/{version}/best/"
            assert prefix+"config.json" in n and any(x.startswith(prefix) and x.endswith(".safetensors") for x in n)
            assert any(x.startswith(prefix) and "tokenizer" in x for x in n)
    tmp.rename(a.output)
    with a.output.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    a.output.with_suffix(".sha256").write_text(f"{digest}  {a.output.name}\n")
    print("VERIFIED",a.output.name,a.output.stat().st_size,digest)

if __name__=="__main__":
    main()
