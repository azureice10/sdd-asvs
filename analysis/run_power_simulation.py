"""Standalone Zero-Dependency Monte Carlo Power Simulation for Main Study Planning (SAP v0.3 §11).

Reproduces `data/tables/main_study_simulation_grid.csv` deterministically using
pinned `randomization_seeds.main_simulation = 2026121603` (2,000 replicates per scenario).
"""

from __future__ import annotations

import csv
import math
import random
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sap_v03_stats import tango_paired_ci  # noqa: E402

MAIN_SIM_SEED = 2026121603
N_SIMS = 2000


def sap_quantile(vals: list[float], q: float) -> float:
    xs = sorted(vals)
    n = len(xs)
    h = (n - 1) * q
    j = int(math.floor(h))
    rem = h - j
    return float(xs[j] + rem * (xs[min(j + 1, n - 1)] - xs[j]))


def run_simulation(seed: int = MAIN_SIM_SEED, n_sims: int = N_SIMS) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    z_05 = 1.959963984540054
    z_holm4 = 2.497705474411374

    configs = [
        ("UNREFINED_2OF3_CEILING", 6, 3, 20.0),
        ("UNREFINED_2OF3_CEILING", 9, 3, 20.0),
        ("REFINED_DISCRIMINATIVE", 6, 3, 25.0),
        ("REFINED_DISCRIMINATIVE", 8, 3, 25.0),
        ("REFINED_DISCRIMINATIVE", 8, 3, 35.0),
        ("REFINED_DISCRIMINATIVE", 8, 5, 25.0),
        ("REFINED_DISCRIMINATIVE", 10, 3, 30.0),
        ("REFINED_DISCRIMINATIVE", 12, 3, 25.0),
        ("REFINED_DISCRIMINATIVE", 12, 3, 35.0),
        ("REFINED_MULTIMODEL_2x12", 12, 6, 20.0),
        ("REFINED_MULTIMODEL_2x12", 12, 6, 25.0),
        ("REFINED_MULTIMODEL_3x10", 10, 9, 20.0),
    ]

    scenarios: list[dict[str, Any]] = []
    for suite_mode, n_tasks, n_reps, target_delta_pp in configs:
        n_pairs = n_tasks * n_reps
        total_runs_4arms = 4 * n_pairs
        rej_nominal = 0
        rej_holm_step1 = 0
        half_widths: list[float] = []
        est_deltas: list[float] = []
        sep_count = 0

        for _ in range(n_sims):
            n10 = n01 = n11 = n00 = 0
            for t_idx in range(n_tasks):
                if suite_mode == "UNREFINED_2OF3_CEILING":
                    if t_idx % 3 != 0:
                        p_base, p_trt = 0.97, 0.98
                    else:
                        p_base = 0.12
                        p_trt = min(0.88, p_base + 3.0 * (target_delta_pp / 100.0))
                else:
                    p_base = 0.35 + 0.30 * (t_idx / max(1, n_tasks - 1))
                    p_trt = min(0.96, p_base + (target_delta_pp / 100.0))

                for _r in range(n_reps):
                    r_val = 1 if rng.random() < p_base else 0
                    l_val = 1 if rng.random() < p_trt else 0
                    if l_val == 1 and r_val == 1:
                        n11 += 1
                    elif l_val == 1 and r_val == 0:
                        n10 += 1
                    elif l_val == 0 and r_val == 1:
                        n01 += 1
                    else:
                        n00 += 1

            if (n10 + n11) in (0, n_pairs) or (n01 + n11) in (0, n_pairs):
                sep_count += 1
            denom = n10 + n01
            z = abs((n10 - n01) / math.sqrt(denom)) if denom > 0 else 0.0
            if z >= z_05:
                rej_nominal += 1
            if z >= z_holm4:
                rej_holm_step1 += 1
            lo, hi = tango_paired_ci(n10, n01, n_pairs)
            if lo is not None and hi is not None:
                half_widths.append(0.5 * (hi - lo))
            est_deltas.append(100.0 * (n10 - n01) / n_pairs)

        scenarios.append({
            "suite_mode": suite_mode,
            "tasks_T": n_tasks,
            "reps_R": n_reps,
            "pairs_per_contrast_n": n_pairs,
            "total_4arm_runs_N": total_runs_4arms,
            "target_macro_delta_pp": target_delta_pp,
            "realized_mean_delta_pp": round(sum(est_deltas) / len(est_deltas), 2),
            "power_nominal_alpha05_pct": round(100.0 * rej_nominal / n_sims, 1),
            "power_holm_fwer05_worst_step1_pct": round(100.0 * rej_holm_step1 / n_sims, 1),
            "median_tango_ci95_halfwidth_pp": round(sap_quantile(half_widths, 0.5), 2),
            "arm_boundary_separation_pct": round(100.0 * sep_count / n_sims, 1),
            "n_sims": n_sims,
        })
    return scenarios


def main() -> None:
    print(f"=== RUNNING MAIN STUDY POWER SIMULATION (seed={MAIN_SIM_SEED}, n_sims={N_SIMS}) ===")
    sim_rows = run_simulation()
    ref_path = ROOT / "data" / "tables" / "main_study_simulation_grid.csv"
    with ref_path.open("r", encoding="utf-8-sig", newline="") as f:
        ref_rows = list(csv.DictReader(f))
    assert len(sim_rows) == len(ref_rows)
    for sim, ref in zip(sim_rows, ref_rows):
        assert sim["suite_mode"] == ref["suite_mode"]
        assert abs(sim["power_nominal_alpha05_pct"] - float(ref["power_nominal_alpha05_pct"])) < 1e-6
        assert abs(sim["power_holm_fwer05_worst_step1_pct"] - float(ref["power_holm_fwer05_worst_step1_pct"])) < 1e-6
        assert abs(sim["median_tango_ci95_halfwidth_pp"] - float(ref["median_tango_ci95_halfwidth_pp"])) < 1e-6
        print(
            f"  [MATCH] {sim['suite_mode']:23s} T={sim['tasks_T']:2d} R={sim['reps_R']} (N={sim['total_4arm_runs_N']:3d}) "
            f"d=+{sim['target_macro_delta_pp']:.0f}pp -> Pow(.05)={sim['power_nominal_alpha05_pct']:5.1f}% "
            f"Pow(Holm)={sim['power_holm_fwer05_worst_step1_pct']:5.1f}% HalfWidth=+/-{sim['median_tango_ci95_halfwidth_pp']:.1f}pp"
        )
    print("[PASS] 12/12 simulation scenarios reproduced bit-for-bit against locked CSV.")


if __name__ == "__main__":
    main()
