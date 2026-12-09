import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from codesearch.metrics import per_query_metrics  # noqa: E402
from codesearch.stats import mcnemar_exact, permutation_test  # noqa: E402
from codesearch.text import split_identifier, tokenize  # noqa: E402


def test_metrics():
    m = per_query_metrics(["a", "b", "c", "d", "e", "f"], {"c", "f"})
    assert m["hit@1"] == 0 and m["hit@5"] == 1
    assert abs(m["mrr"] - 1 / 3) < 1e-9
    assert m["recall@5"] == 0.5
    assert per_query_metrics(["a"], {"z"})["mrr"] == 0


def test_tokenize():
    assert split_identifier("getMaxValue") == ["get", "Max", "Value"]
    assert split_identifier("parse_HTTPResponse") == ["parse", "HTTP", "Response"]
    assert "max" in tokenize("int getMaxValue()")


def test_stats():
    a = np.ones(30); b = np.zeros(30)
    assert permutation_test(a, b) < 0.01
    assert mcnemar_exact(a, b) < 0.01
    assert permutation_test(a, a) == 1.0


if __name__ == "__main__":
    test_metrics(); test_tokenize(); test_stats(); print("ok")
