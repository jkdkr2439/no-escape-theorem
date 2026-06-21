# No-Escape Theorem

Computational verification of the No-Escape Theorem for accumulative systems with decay.

## Core Result

A system accumulating damage D(t) with constant (non-decaying) source **will inevitably breach any finite crisis threshold**, regardless of the natural repair/decay rate λ. The only escape is the source itself decaying to zero.

## Structure

```
simulation.py              Monte Carlo engine (SimConfig → SimResult)
test_verification.py       Full verification suite (Groups A–D)
results/                   Raw JSON output from benchmark runs
report.md                  Results summary with verdicts
plan.md                    Test design and methodology
no_escape_theorem.pdf      Paper (original)
```

## Quick Start

```bash
python test_verification.py
```

Requires Python 3.10+ and NumPy.

## Claims Verified

1. **Steady-state:** E[D(∞)] = (d_mean/dt_mean)/λ — confirmed within 4%
2. **No-Escape:** P(D ≥ θ) → 1 as T → ∞ for constant source — confirmed (λ ≤ 0.2)
3. **Escape clause:** Source self-decay (α > 0) prevents collapse — strongly confirmed
4. **Critical threshold:** γ_R = injection_rate is the phase transition — confirmed

See `report.md` for full results with numbers.
