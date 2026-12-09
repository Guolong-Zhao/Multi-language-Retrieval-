"""Tokenisation for lexical baselines (TF-IDF / BM25)."""
from __future__ import annotations

import re

_WORD = re.compile(r"[A-Za-z]+|\d+")
_CAMEL = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+")

# Language keywords / boilerplate that carry no task meaning.
CODE_STOPWORDS = set("""
def return if else elif for while in not and or is none true false null
public private protected static final void int long double float boolean char
string class new this self var let const function import from package
try catch except finally throw throws raise lambda yield async await of
list map set array arraylist hashmap length size get put add push
""".split())

EN_STOPWORDS = set("""
a an the of to and or in on for with that this is are be by as it its from
which given return returns into each all any at than then given whose
""".split())


def split_identifier(tok: str) -> list[str]:
    """getMaxValue -> [get, max, value]; parse_int -> [parse, int]."""
    out = []
    for part in tok.split("_"):
        out.extend(m.group(0) for m in _CAMEL.finditer(part))
    return out


def tokenize(text: str, split_ids: bool = True, drop_stop: bool = True) -> list[str]:
    toks = []
    for raw in re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\d+", text):
        parts = split_identifier(raw) if split_ids else [raw]
        for p in parts:
            p = p.lower()
            if not p:
                continue
            if drop_stop and (p in CODE_STOPWORDS or p in EN_STOPWORDS):
                continue
            toks.append(p)
    return toks
