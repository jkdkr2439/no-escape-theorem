"""
No-Escape Theorem: Full Verification Suite
===========================================
Runs all test groups (A-D) from plan.md.
Each test maps directly to a paper claim.
Results saved raw — no filtering, no cherry-picking.

Usage:
    python test_verification.py
"""
from __future__ import annotations

import json
import time
import sys
from pathlib import Path

from simulation import SimConfig, SimResult, simulate, theory_D_inf

RESULTS_DIR = Path(__file__).parent / "results"
RESULTS_DIR.mkdir(exist_ok=True)


def result_to_dict(res: SimResult) -> dict:
    """Convert SimResult to JSON-serializable dict (drop raw crossing_times for brevity)."""
    return {
        "n_trials": res.n_trials,
        "crossed_fraction": res.crossed_fraction,
        "mean_crossing_time": res.mean_crossing_time,
        "median_crossing_time": res.median_crossing_time,
        "mean_final_D": res.mean_final_D,
        "std_final_D": res.std_final_D,
        "n_crossings": len(res.crossing_times),
    }


# ════════════════════════════════════════════════════════════════
# GROUP A: Steady-state convergence (Claim 1)
# E[D(∞)] = (d_mean/dt_mean)/λ
# ════════════════════════════════════════════════════════════════

def run_group_a():
    print("=" * 60)
    print("  GROUP A: Steady-state convergence (Claim 1)")
    print("=" * 60)

    configs = [
        {"lam": 0.05, "dt_mean": 5, "d_mean": 0.3, "T_max": 1000, "n_trials": 300},
        {"lam": 0.1,  "dt_mean": 2, "d_mean": 0.3, "T_max": 500,  "n_trials": 300},
        {"lam": 0.1,  "dt_mean": 3, "d_mean": 0.3, "T_max": 500,  "n_trials": 300},
        {"lam": 0.2,  "dt_mean": 2, "d_mean": 0.3, "T_max": 300,  "n_trials": 300},
        {"lam": 0.5,  "dt_mean": 5, "d_mean": 0.3, "T_max": 100,  "n_trials": 300},
    ]

    results = []
    for i, params in enumerate(configs):
        cfg = SimConfig(gamma_R=0, theta=1e12, source_decay=None, **params)
        t0 = time.time()
        res = simulate(cfg)
        elapsed = time.time() - t0

        D_theory = theory_D_inf(cfg)
        rel_error = abs(res.mean_final_D - D_theory) / D_theory * 100 if D_theory > 0 else 0

        row = {
            "id": f"A{i+1}",
            "lambda": cfg.lam,
            "dt_mean": cfg.dt_mean,
            "d_mean": cfg.d_mean,
            "T_max": cfg.T_max,
            "theory_D_inf": D_theory,
            "sim_mean_D": res.mean_final_D,
            "sim_std_D": res.std_final_D,
            "rel_error_pct": rel_error,
            "elapsed_s": elapsed,
        }
        results.append(row)
        print(f"  {row['id']}: λ={cfg.lam}, theory={D_theory:.3f}, "
              f"sim={res.mean_final_D:.3f}±{res.std_final_D:.3f}, "
              f"err={rel_error:.1f}%, {elapsed:.1f}s", flush=True)

    return results


# ════════════════════════════════════════════════════════════════
# GROUP B: No-Escape (Claim 2)
# Constant source, P(cross) → 1 as T → ∞
# ════════════════════════════════════════════════════════════════

def run_group_b():
    print("\n" + "=" * 60)
    print("  GROUP B: No-Escape theorem (Claim 2)")
    print("=" * 60)

    theta = 2.0
    scenarios = [
        {"lam": 0.05, "T_maxes": [100, 500, 2000, 5000], "n_trials": 200},
        {"lam": 0.1,  "T_maxes": [100, 500, 2000, 5000], "n_trials": 200},
        {"lam": 0.2,  "T_maxes": [500, 2000, 5000, 10000], "n_trials": 150},
        {"lam": 0.5,  "T_maxes": [1000, 5000, 10000, 20000], "n_trials": 100},
    ]

    results = []
    idx = 1
    for scenario in scenarios:
        lam = scenario["lam"]
        n_trials = scenario["n_trials"]
        print(f"\n  λ = {lam}:")
        for T_max in scenario["T_maxes"]:
            cfg = SimConfig(
                T_max=T_max, lam=lam, dt_mean=2, d_mean=0.3,
                gamma_R=0, theta=theta, n_trials=n_trials,
                source_decay=None,
            )
            t0 = time.time()
            res = simulate(cfg)
            elapsed = time.time() - t0

            row = {
                "id": f"B{idx}",
                "lambda": lam,
                "T_max": T_max,
                "theta": theta,
                **result_to_dict(res),
                "elapsed_s": elapsed,
            }
            results.append(row)
            print(f"    T={T_max:>7}: crossed={res.crossed_fraction:.3f}, "
                  f"mean_cross_t={res.mean_crossing_time or 'N/A'}, {elapsed:.1f}s")
            idx += 1

    return results


# ════════════════════════════════════════════════════════════════
# GROUP C: Escape via source decay (Claim 3)
# source_decay > 0 ⟹ D→0, P(cross) < 1
# ════════════════════════════════════════════════════════════════

def run_group_c():
    print("\n" + "=" * 60)
    print("  GROUP C: Escape via source decay (Claim 3)")
    print("=" * 60)

    decay_rates = [0.0, 0.001, 0.005, 0.01, 0.02, 0.05, 0.1]
    results = []

    for i, sd in enumerate(decay_rates):
        cfg = SimConfig(
            T_max=5000, lam=0.1, dt_mean=2, d_mean=0.3,
            gamma_R=0, theta=2.0, n_trials=300,
            source_decay=sd if sd > 0 else None,
        )
        t0 = time.time()
        res = simulate(cfg)
        elapsed = time.time() - t0

        row = {
            "id": f"C{i+1}",
            "source_decay": sd,
            **result_to_dict(res),
            "elapsed_s": elapsed,
        }
        results.append(row)
        print(f"  C{i+1}: decay={sd}, crossed={res.crossed_fraction:.3f}, "
              f"final_D={res.mean_final_D:.6g}, {elapsed:.1f}s")

    return results


# ════════════════════════════════════════════════════════════════
# GROUP D: Critical repair threshold (Claims 4 & 5)
# γ_R = injection_rate is the phase transition
# ════════════════════════════════════════════════════════════════

def run_group_d():
    print("\n" + "=" * 60)
    print("  GROUP D: Repair threshold (Claims 4 & 5)")
    print("=" * 60)

    injection_rate = 0.3 / 2  # d_mean/dt_mean = 0.15
    gamma_R_factors = [0.0, 0.33, 0.67, 0.80, 0.93, 1.0, 1.07, 1.20, 1.33, 2.0]
    results = []

    for i, factor in enumerate(gamma_R_factors):
        gamma_R = injection_rate * factor
        cfg = SimConfig(
            T_max=10000, lam=0.1, dt_mean=2, d_mean=0.3,
            gamma_R=gamma_R, theta=2.0, n_trials=300,
            source_decay=None,
        )
        t0 = time.time()
        res = simulate(cfg)
        elapsed = time.time() - t0

        row = {
            "id": f"D{i+1}",
            "gamma_R": gamma_R,
            "gamma_R_over_rate": factor,
            "injection_rate": injection_rate,
            **result_to_dict(res),
            "elapsed_s": elapsed,
        }
        results.append(row)
        print(f"  D{i+1}: γ_R/rate={factor:.2f} (γ_R={gamma_R:.4f}), "
              f"crossed={res.crossed_fraction:.3f}, final_D={res.mean_final_D:.3f}, {elapsed:.1f}s")

    return results


# ════════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════════

def main():
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  NO-ESCAPE THEOREM — VERIFICATION SUITE                 ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print()

    t_total = time.time()

    group_a = run_group_a()
    group_b = run_group_b()
    group_c = run_group_c()
    group_d = run_group_d()

    total_time = time.time() - t_total

    # Save results
    all_results = {
        "group_a_steady_state": group_a,
        "group_b_no_escape": group_b,
        "group_c_source_decay": group_c,
        "group_d_repair_threshold": group_d,
        "total_runtime_s": total_time,
    }

    output_path = RESULTS_DIR / "verification_results.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)

    print(f"\n{'='*60}")
    print(f"  COMPLETE — Total time: {total_time:.1f}s")
    print(f"  Results saved to: {output_path}")
    print(f"{'='*60}")

    return all_results


if __name__ == "__main__":
    main()
