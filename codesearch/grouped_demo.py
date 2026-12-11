"""Group search results for display using the catalog's existing identities."""

from collections import defaultdict


def _group_key(doc, source, external_corpus):
    if not external_corpus:
        return ("task", doc.task_id)
    symbol = tuple(source.get(field) for field in ("repository", "path", "name"))
    if all(isinstance(value, str) and value.strip() for value in symbol):
        return ("symbol", doc.language, *symbol)
    return ("document", doc.doc_id)


def grouped_search(engine, query, language="all", limit=5):
    """Show up to ``limit`` groups in the order of their first top-20 match."""
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("Results must be an integer between 1 and 20.")
    ranked = engine.search(query, language, k=20)
    if not ranked:
        return []

    members = defaultdict(list)
    keys = {}
    for doc in engine.docs:
        if language != "all" and doc.language != language:
            continue
        source = engine.sources.get(doc.doc_id)
        key = _group_key(doc, source or {}, engine.external_corpus)
        keys[doc.doc_id] = key
        members[key].append(doc)

    results = []
    shown = set()
    for best in ranked:
        key = keys[best["id"]]
        if key in shown:
            continue
        shown.add(key)
        name = key[-1].replace("_", " ") if key[0] == "task" else key[-1]
        alternatives = [
            dict(id=doc.doc_id, language=doc.language, code=doc.code.strip(),
                 source=engine.sources.get(doc.doc_id))
            for doc in members[key]
            if doc.doc_id != best["id"]
        ]
        results.append(dict(name=name, best=best, alternatives=alternatives))
        if len(results) == limit:
            break
    return results
