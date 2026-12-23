"""SAP v0.3 RQ1/RQ2 Statistical Functions: Wilson CI, Tango Paired Score CI, Exact Bootstrap, Fractional Rates & Firth (WP6)."""

from __future__ import annotations

import itertools
import math
from collections import Counter
from typing import Any

Z_95 = 1.959963984540054


def wilson_ci(s: int, n: int, z: float = Z_95) -> tuple[float | None, float | None]:
    """Exact SAP v0.3 Appendix A per-arm Wilson score interval (95% descriptive, percentage [0, 100])."""
    if n <= 0:
        return (None, None)
    assert 0 <= s <= n
    p = s / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = z * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n)) / denom
    return (100.0 * max(0.0, center - half), 100.0 * min(1.0, center + half))


def tango_paired_ci(n10: int, n01: int, n: int, z: float = Z_95) -> tuple[float | None, float | None]:
    """Exact SAP v0.3 Appendix A Tango (1998) paired risk-difference score interval (percentage points)."""
    if n <= 0:
        return (None, None)
    assert n10 >= 0 and n01 >= 0 and n10 + n01 <= n

    def score_stat(d: float) -> float:
        if d <= -1.0:
            return float("inf") if (n10 > 0 or n01 < n) else 0.0
        if d >= 1.0:
            return float("-inf") if (n01 > 0 or n10 < n) else 0.0
        A = 2.0 * n
        B = (2.0 * n - n10 + n01) * d - (n10 + n01)
        C = -n01 * d * (1.0 - d)
        disc = max(0.0, B * B - 4.0 * A * C)
        q01 = (-B + math.sqrt(disc)) / (2.0 * A)
        var = n * max(0.0, 2.0 * q01 + d * (1.0 - d))
        if var <= 0.0:
            return 0.0
        return (n10 - n01 - n * d) / math.sqrt(var)

    def solve(target_z: float) -> float:
        lo, hi = -1.0, 1.0
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if score_stat(mid) > target_z:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    lower = -1.0 if (n01 == n and n10 == 0) else solve(z)
    upper = 1.0 if (n10 == n and n01 == 0) else solve(-z)
    return (100.0 * max(-1.0, lower), 100.0 * min(1.0, upper))


def paired_block_risk_difference(
    blocks: list[tuple[str, int | None, int | None]],
) -> tuple[float | None, tuple[float, float], tuple[int, int, int, int]]:
    """Exact SAP v0.3 Appendix A equal-task paired risk difference, missing bounds, and (n11,n10,n01,n00)."""
    assert len(blocks) == 9
    tasks = ("T01", "T02", "T03")
    assert all(sum(t == task for t, _, _ in blocks) == 3 for task in tasks)
    assert all(x in (0, 1, None) for _, l, rr in blocks for x in (l, rr))

    pairs = {t: [(l, rr) for task, l, rr in blocks if task == t and l is not None and rr is not None] for t in tasks}
    ds = {t: sum(l - rr for l, rr in pairs[t]) / len(pairs[t]) if pairs[t] else None for t in tasks}
    delta = 100.0 * sum(ds.values()) / 3.0 if all(v is not None for v in ds.values()) else None
    lower = 100.0 * sum((l if l is not None else 0) - (rr if rr is not None else 1) for _, l, rr in blocks) / 9.0
    upper = 100.0 * sum((l if l is not None else 1) - (rr if rr is not None else 0) for _, l, rr in blocks) / 9.0
    cells = Counter((l, rr) for t in tasks for l, rr in pairs[t])
    return delta, (lower, upper), tuple(cells[k] for k in [(1, 1), (1, 0), (0, 1), (0, 0)])


def _percentile_linear(sorted_vals: list[float], q: float) -> float:
    idx = q * (len(sorted_vals) - 1)
    lo = int(math.floor(idx))
    hi = int(math.ceil(idx))
    if lo == hi:
        return sorted_vals[lo]
    frac = idx - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def exact_stratified_paired_bootstrap(
    blocks: list[tuple[str, int | None, int | None]],
) -> dict[str, Any]:
    """Exact (3^3)^3 = 19,683 stratified paired bootstrap enumeration with mandatory degeneracy flag (SAP §5.4)."""
    if any(l is None or rr is None for _, l, rr in blocks):
        return {"suppressed_incomplete": True, "ci_95": (None, None), "bootstrap_degenerate": None, "n_draws": 0}

    tasks = ("T01", "T02", "T03")
    diffs_by_task = {t: [int(l) - int(rr) for task, l, rr in blocks if task == t] for t in tasks}
    # For each task, all 3^3 = 27 ordered resamples of size 3
    task_sums = {
        t: [sum(comb) for comb in itertools.product(diffs_by_task[t], repeat=3)]
        for t in tasks
    }
    all_deltas = sorted(
        100.0 * (s1 + s2 + s3) / 9.0
        for s1 in task_sums["T01"]
        for s2 in task_sums["T02"]
        for s3 in task_sums["T03"]
    )
    assert len(all_deltas) == 19683
    lo = _percentile_linear(all_deltas, 0.025)
    hi = _percentile_linear(all_deltas, 0.975)
    degenerate = (lo == hi)
    return {
        "suppressed_incomplete": False,
        "n_draws": len(all_deltas),
        "ci_95": (lo, hi),
        "bootstrap_degenerate": degenerate,
    }


def hoeffding_appendix_ci(mean_pp: float, n: int = 9, span_pp: float = 200.0, alpha: float = 0.05) -> tuple[float, float]:
    """Conservative bounded-mean Hoeffding interval for SAP §5.4 appendix table."""
    radius = span_pp * math.sqrt(math.log(2.0 / alpha) / (2.0 * n))
    lo_bound = -100.0 if span_pp == 200.0 else 0.0
    return (max(lo_bound, mean_pp - radius), min(100.0, mean_pp + radius))


def fractional_run_rates(run_row: dict[str, int]) -> dict[str, float | None]:
    """Compute parallel fractional pass rates per run (SAP §5.5 WP6)."""
    def pct(num: int, den: int) -> float | None:
        return None if den <= 0 else (100.0 * num / den)

    return {
        "e_pass_rate": pct(run_row["e_pass_count"], run_row["e_required_count"]),
        "h_pass_rate": pct(run_row["h_pass_count"], run_row["h_required_count"]),
        "scoped_asvs_rate": pct(run_row["requirement_pass"], run_row["applicable_count"]),
        "partial_ft_rate": pct(run_row["ft_pass_count"], run_row["ft_total_count"]),
    }


def fit_firth_logistic(X: list[list[float]], y: list[int], max_iter: int = 50, tol: float = 1e-8) -> dict[str, Any]:
    """Pure-Python Firth (1993) Jeffreys-prior penalized logistic regression (SAP §11.2 T<=12 candidate).

    Guarantees finite parameter estimates even under complete or quasi-complete separation!
    """
    n = len(X)
    p = len(X[0])
    beta = [0.0] * p

    def mat_inv(A: list[list[float]]) -> list[list[float]]:
        m = len(A)
        aug = [row[:] + [1.0 if i == j else 0.0 for j in range(m)] for i, row in enumerate(A)]
        for col in range(m):
            piv = max(range(col, m), key=lambda r: abs(aug[r][col]))
            aug[col], aug[piv] = aug[piv], aug[col]
            pv = aug[col][col]
            if abs(pv) < 1e-12:
                pv = 1e-12
            aug[col] = [v / pv for v in aug[col]]
            for r in range(m):
                if r != col:
                    factor = aug[r][col]
                    aug[r] = [aug[r][c] - factor * aug[col][c] for c in range(2 * m)]
        return [row[m:] for row in aug]

    converged = False
    iters = 0
    inv_info: list[list[float]] = []

    for it in range(1, max_iter + 1):
        iters = it
        pi = []
        w = []
        for i in range(n):
            eta = sum(X[i][j] * beta[j] for j in range(p))
            eta = max(-25.0, min(25.0, eta))
            pr = 1.0 / (1.0 + math.exp(-eta))
            pi.append(pr)
            w.append(max(1e-10, pr * (1.0 - pr)))

        # Fisher information I = X^T W X
        info = [[0.0] * p for _ in range(p)]
        for i in range(n):
            wi = w[i]
            xi = X[i]
            for a in range(p):
                for b in range(p):
                    info[a][b] += wi * xi[a] * xi[b]

        inv_info = mat_inv(info)

        # Hat diagonals h_i = w_i * x_i^T I^{-1} x_i
        h = []
        for i in range(n):
            xi = X[i]
            quad = sum(xi[a] * inv_info[a][b] * xi[b] for a in range(p) for b in range(p))
            h.append(w[i] * quad)

        # Modified Firth score U*_j = sum_i (y_i - pi_i + h_i*(0.5 - pi_i)) * x_{ij}
        score = [0.0] * p
        for i in range(n):
            adj = (y[i] - pi[i]) + h[i] * (0.5 - pi[i])
            for j in range(p):
                score[j] += adj * X[i][j]

        step = [sum(inv_info[a][b] * score[b] for b in range(p)) for a in range(p)]
        # Step halving safeguard
        max_step = max(abs(s) for s in step)
        scale = 1.0 if max_step <= 2.0 else (2.0 / max_step)
        beta = [beta[j] + scale * step[j] for j in range(p)]

        if max_step < tol:
            converged = True
            break

    se = [math.sqrt(max(0.0, inv_info[j][j])) for j in range(p)]
    return {
        "converged": converged,
        "iterations": iters,
        "beta": beta,
        "se": se,
        "all_finite": all(math.isfinite(b) and math.isfinite(s) for b, s in zip(beta, se)),
    }
