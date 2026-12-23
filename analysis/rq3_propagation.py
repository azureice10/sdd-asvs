"""SAP v0.3 §6 & Appendix A RQ3 Propagation, Stage-of-Entry Transition & Inter-Rater Reliability Metrics (WP6)."""

from __future__ import annotations

from collections import Counter
from typing import Any

SUBSTANTIVE = {"P", "W", "O", "C"}
PROBLEMATIC = {"W", "O", "C"}


def nominal_pair_metrics(
    pairs: list[tuple[str, str]],
    categories: tuple[str, ...] = ("P", "W", "O", "C"),
) -> tuple[float | None, float | None, float | None]:
    """Exact SAP v0.3 Appendix A two-coder nominal agreement: (po, krippendorff_alpha, gwet_ac1)."""
    n = len(pairs)
    if not n:
        return (None, None, None)
    k = len(categories)
    assert k >= 2 and all(x in categories and y in categories for x, y in pairs)
    po = sum(x == y for x, y in pairs) / n
    if n < 2:
        return (po, None, None)
    counts = [sum(int(x == c) + int(y == c) for x, y in pairs) for c in categories]
    N = 2 * n
    de = 1.0 - sum(v * (v - 1) for v in counts) / (N * (N - 1))
    pe = sum((v / N) * (1.0 - v / N) for v in counts) / (k - 1)
    alpha = None if de <= 0 else 1.0 - (1.0 - po) / de
    ac1 = None if (1.0 - pe) <= 0 else (po - pe) / (1.0 - pe)
    return (po, alpha, ac1)


def stage_metrics(codes: list[str]) -> dict[str, Any]:
    """Exact SAP v0.3 §6.2 run-stage observability, Full Preservation Rate, RPS, and extreme U bounds."""
    c = Counter(codes)
    n_p, n_w, n_o, n_c, n_u, n_na = c["P"], c["W"], c["O"], c["C"], c["U"], c["NA"]
    n_obs = n_p + n_w + n_o + n_c
    n_exp = n_obs + n_u

    if n_exp == 0:
        return {
            "N_obs": 0, "N_exp": 0, "N_NA": n_na,
            "coverage_pct": None, "full_preservation_pct": None,
            "rps_pct": None, "rps_lower_pct": None, "rps_upper_pct": None,
            "undefined_reason": "all_NA_or_empty_denominator",
        }

    coverage_pct = 100.0 * n_obs / n_exp
    rps_lower = 100.0 * (2 * n_p + n_w) / (2 * n_exp)
    rps_upper = 100.0 * (2 * n_p + n_w + 2 * n_u) / (2 * n_exp)

    if n_obs == 0:
        return {
            "N_obs": 0, "N_exp": n_exp, "N_NA": n_na,
            "coverage_pct": coverage_pct, "full_preservation_pct": None,
            "rps_pct": None, "rps_lower_pct": rps_lower, "rps_upper_pct": rps_upper,
            "undefined_reason": "zero_observed_all_U",
        }

    return {
        "N_obs": n_obs, "N_exp": n_exp, "N_NA": n_na,
        "coverage_pct": coverage_pct,
        "full_preservation_pct": 100.0 * n_p / n_obs,
        "rps_pct": 100.0 * (2 * n_p + n_w) / (2 * n_obs),
        "rps_lower_pct": rps_lower,
        "rps_upper_pct": rps_upper,
        "undefined_reason": None,
    }


def transition_metrics(pairs: list[tuple[str, str]]) -> dict[str, Any]:
    """Exact SAP v0.3 §6.3 transition analyzer separating Stage-of-Entry (NA->*) from True Loss & True Recovery."""
    substantive_pairs = [(a, b) for a, b in pairs if a in SUBSTANTIVE and b in SUBSTANTIVE]
    stage_of_entry_pairs = [(a, b) for a, b in pairs if a == "NA" and b in SUBSTANTIVE]
    u_gap_pairs = [(a, b) for a, b in pairs if "U" in (a, b)]

    from_p = [b for a, b in substantive_pairs if a == "P"]
    from_prob = [b for a, b in substantive_pairs if a in PROBLEMATIC]

    loss_count = sum(1 for b in from_p if b in PROBLEMATIC)
    recovery_count = sum(1 for b in from_prob if b == "P")

    return {
        "substantive_pair_count": len(substantive_pairs),
        "stage_of_entry_na_to_substantive_count": len(stage_of_entry_pairs),
        "u_gap_pair_count": len(u_gap_pairs),
        "true_loss_count": loss_count,
        "true_loss_denom": len(from_p),
        "loss_rate_pct": (100.0 * loss_count / len(from_p)) if from_p else None,
        "true_recovery_count": recovery_count,
        "true_recovery_denom": len(from_prob),
        "recovery_rate_pct": (100.0 * recovery_count / len(from_prob)) if from_prob else None,
    }
