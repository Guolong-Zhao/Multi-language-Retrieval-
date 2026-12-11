"""Parse named Python, Java, and JavaScript functions from local source without executing them."""
import argparse
import ast
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

EXT = {".py": "python", ".java": "java", ".js": "javascript", ".cjs": "javascript", ".mjs": "javascript"}
IGNORE = {"node_modules", "vendor", "dist", "build", "__pycache__", "target", "tests", "test", "coverage", "venv"}
MAX_FILE_BYTES = 2 * 1024 * 1024


def python_spans(source):
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            start = min([node.lineno, *[d.lineno for d in node.decorator_list]])
            yield node.name, start, node.end_lineno, None


def parser_factory(language):
    from tree_sitter import Language, Parser
    if language == "java":
        import tree_sitter_java as grammar
    else:
        import tree_sitter_javascript as grammar
    return Parser(Language(grammar.language()))


def tree_spans(source, parser, language):
    data = source.encode()
    stack = [parser.parse(data).root_node]
    named = {"method_declaration"} if language == "java" else {
        "function_declaration", "generator_function_declaration", "method_definition"
    }
    while stack:
        n = stack.pop()
        stack.extend(reversed(n.named_children))
        label = n.child_by_field_name("name")
        if language == "javascript" and n.type in {"variable_declarator", "pair"}:
            val = n.child_by_field_name("value")
            label = label or n.child_by_field_name("key")
            if not val or val.type not in {"arrow_function", "function_expression", "generator_function"}:
                continue
        elif n.type not in named:
            continue
        if label is None or n.has_error:
            continue
        name = data[label.start_byte:label.end_byte].decode()
        yield name, n.start_point.row + 1, n.end_point.row + 1, data[n.start_byte:n.end_byte].decode()


def index(root, out, corpus_name):
    parsers, counts, skipped = {}, Counter(), Counter()
    path = out.resolve()
    if path.exists():
        raise FileExistsError(f"{out} already exists; choose a new filename.")
    if not root.is_dir():
        raise ValueError("The source root must be an existing directory.")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".partial")
    created = False
    try:
        with tmp.open("x", encoding="utf-8") as dest:
            created = True
            seen = set()
            for directory, dirs, files in os.walk(root, followlinks=False):
                dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in IGNORE and not (Path(directory)/d).is_symlink())
                for filename in sorted(files):
                    f = Path(directory) / filename
                    lang = EXT.get(f.suffix.lower())
                    if not lang or f.is_symlink() or not f.is_file() or filename.startswith(".") or f.name.endswith(".min.js"):
                        continue
                    try:
                        if f.stat().st_size > MAX_FILE_BYTES:
                            skipped["large_files"] += 1
                            continue
                        source = f.read_text(encoding="utf-8-sig")
                        if lang == "python":
                            spans = python_spans(source)
                        else:
                            if lang not in parsers:
                                parsers[lang] = parser_factory(lang)
                            spans = tree_spans(source, parsers[lang], lang)
                        lines = source.splitlines()
                        rel = f.relative_to(root).as_posix()
                        for name, start, end, raw in spans:
                            snippet = raw or "\n".join(lines[start-1:end])
                            if not snippet.strip() or len(snippet) > 24000:
                                skipped["oversize_snippets"] += 1
                                continue
                            key = (rel, name, start)
                            if key in seen:
                                continue
                            seen.add(key)
                            ident = f"{corpus_name}/{rel}:{start}:{name}"
                            data = dict(doc_id=ident, task_id=f"{corpus_name}/{rel}", language=lang,
                                        category="local-repository", code=snippet,
                                        source=dict(path=rel, start_line=start, end_line=end, name=name))
                            dest.write(json.dumps(data, ensure_ascii=False) + "\n")
                            counts[lang] += 1
                    except (UnicodeError, OSError, SyntaxError):
                        skipped["unreadable_or_invalid"] += 1
        if not counts:
            raise ValueError("No supported functions were found; no index was created.")
        tmp.replace(path)
    finally:
        if created and tmp.exists():
            tmp.unlink()
    return {"languages": dict(counts), "total": sum(counts.values()), "skipped": dict(skipped)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--name", default="local")
    a = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,50}", a.name):
        ap.error("--name must use 1–50 letters, digits, dots, hyphens or underscores")
    try:
        result = index(a.root.resolve(), a.out, a.name)
    except ModuleNotFoundError:
        ap.error("Install the optional parser dependencies with: python -m pip install -r requirements-index.txt")
    except (OSError, ValueError) as e:
        ap.error(str(e))
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
