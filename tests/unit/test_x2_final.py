"""X2 final-analysis helper scripts: the descriptive Welch interval, and the audit's outcome-blindness."""

from __future__ import annotations

import ast
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

import x2_final_descriptive as D  # noqa: E402


def test_welch_interval_brackets_the_difference_and_is_symmetric_on_log_scale() -> None:
    a = [0.08, 0.06, 0.07, 0.09, 0.05, 0.07]
    b = [0.00, 0.01, -0.01, 0.00, 0.02, -0.02, 0.01]
    w = D.welch(a, b)
    d = sum(a) / len(a) - sum(b) / len(b)
    assert math.isclose(w["ratio_of_ratios"], math.exp(d))
    lo, hi = (math.log(x) for x in w["ci95"])
    assert lo < d < hi and math.isclose(d - lo, hi - d)
    assert 5 < w["df"] < len(a) + len(b) - 2 + 1e-9
    assert D.welch(b, b)["ratio_of_ratios"] == 1.0


def test_audit_never_reads_outcome_columns_or_manifest_outcome_keys() -> None:
    """The audit may read only identity / validity keys and the null-ness of the analysis inputs."""
    src = (REPO / "scripts" / "x2_final_audit.py").read_text()
    tree = ast.parse(src)
    subscripts = {n.slice.value for n in ast.walk(tree)
                  if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str)}
    gets = {n.args[0].value for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "get"
            and n.args and isinstance(n.args[0], ast.Constant)}
    for forbidden in ("analysis", "per_seed", "secondary", "log_ratio", "ratio"):
        assert forbidden not in subscripts | gets, forbidden
    # the only use of the analysis-input columns is their null count
    assert "df[c].isna().sum()" in src
    assert ".mean()" not in src and "describe(" not in src
