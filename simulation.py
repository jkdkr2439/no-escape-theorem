"""
No-Escape Theorem: Monte Carlo Verification Engine
===================================================
Hệ tích lũy D(t) = Σ dᵢ·exp(-λ(t-tᵢ)) - repair_feedback(t)
với injection events Poisson(rate=1/dt_mean), damage d ~ U(0.5·d_mean, 1.5·d_mean).

Claims:
1. Steady-state: E[D(∞)] = (d_mean/dt_mean)/λ khi γ_R=0, source constant
2. No-Escape: P(D≥θ) → 1 as T→∞ khi source constant
3. Escape: source_decay > 0 ⟹ D→0, P(cross)<1
4. Critical threshold: γ_R = injection_rate là phase transition
"""
from __future__ import annotations

import numpy as np
from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class SimConfig:
    T_max: float = 5000
    lam: float = 0.1          # decay rate (natural repair)
    dt_mean: float = 2.0      # mean inter-event time
    d_mean: float = 0.3       # mean damage per event
    gamma_R: float = 0.0      # repair feedback rate
    theta: float = 2.0        # crisis threshold
    n_trials: int = 500
    source_decay: Optional[float] = None  # None = constant source
    seed: int = 2024
    max_grid_points: int = 2000  # cap memory/time


@dataclass
class SimResult:
    config: dict
    n_trials: int
    crossed_fraction: float
    mean_crossing_time: Optional[float]
    median_crossing_time: Optional[float]
    mean_final_D: float
    std_final_D: float
    crossing_times: list  # raw crossing times for analysis


def simulate(cfg: SimConfig) -> SimResult:
    """
    Run Monte Carlo simulation of the accumulation system.
    
    Uses event-driven computation: at each event time, update D analytically
    using decay since last event. Much faster than grid-based for large T_max.
    Also checks grid points for threshold crossing.
    """
    rng = np.random.default_rng(cfg.seed)

    # Grid for checking crossings — cap at max_grid_points
    ideal_step = min(1.0, 0.5 / cfg.lam) if cfg.lam > 0 else 1.0
    n_points = min(int(cfg.T_max / ideal_step) + 1, cfg.max_grid_points)
    time_grid = np.linspace(0, cfg.T_max, n_points)

    crossed_count = 0
    crossing_times = []
    final_D = []

    for _ in range(cfg.n_trials):
        # Generate Poisson events
        n_events_est = int(cfg.T_max / cfg.dt_mean * 1.5) + 20
        gaps = rng.exponential(cfg.dt_mean, size=n_events_est)
        event_times = np.cumsum(gaps)
        event_times = event_times[event_times < cfg.T_max]
        n_ev = len(event_times)

        if n_ev == 0:
            final_D.append(0.0)
            continue

        # Damage magnitudes
        d_vals = rng.uniform(0.5 * cfg.d_mean, 1.5 * cfg.d_mean, size=n_ev)

        # Apply source decay if specified
        if cfg.source_decay is not None and cfg.source_decay > 0:
            decay_factor = np.exp(-np.clip(cfg.source_decay * event_times, 0, 500))
            d_vals = d_vals * decay_factor

        # Event-driven D computation at grid points
        # For each grid point t: D(t) = Σ_{t_i <= t} d_i * exp(-λ*(t - t_i))
        # Efficient: sort events (already sorted), use cumulative approach
        
        # For moderate sizes, use chunked vectorized approach
        if n_ev * n_points <= 20_000_000:  # ~150MB memory cap
            D_signal = np.zeros(n_points)
            chunk_size = max(1, 20_000_000 // n_points)
            for start in range(0, n_ev, chunk_size):
                end = min(start + chunk_size, n_ev)
                diff = time_grid[:, None] - event_times[None, start:end]
                mask = diff >= 0
                exponent = np.where(mask, -cfg.lam * diff, 0.0)
                exponent = np.clip(exponent, -500, 0)
                contrib = np.where(mask, d_vals[start:end][None, :] * np.exp(exponent), 0.0)
                D_signal += contrib.sum(axis=1)
        else:
            # For very large cases: event-driven sequential with early exit
            D_signal = np.zeros(n_points)
            ev_idx = 0  # pointer into events
            running_terms = []  # list of (d_i, t_i) active terms
            
            crossed_early = False
            for gi in range(n_points):
                t = time_grid[gi]
                # Add new events up to current time
                while ev_idx < n_ev and event_times[ev_idx] <= t:
                    running_terms.append((d_vals[ev_idx], event_times[ev_idx]))
                    ev_idx += 1
                # Compute D(t) from active terms
                d_sum = 0.0
                for (d_i, t_i) in running_terms:
                    d_sum += d_i * np.exp(-cfg.lam * (t - t_i))
                D_signal[gi] = d_sum
                
                # Early exit on crossing
                repair_val = 0.0
                if cfg.gamma_R > 0:
                    if cfg.lam > 0:
                        repair_val = (cfg.gamma_R / cfg.lam) * (1 - np.exp(-cfg.lam * t))
                    else:
                        repair_val = cfg.gamma_R * t
                if d_sum - repair_val >= cfg.theta:
                    crossed_count += 1
                    crossing_times.append(float(t))
                    crossed_early = True
                    break
                
                # Prune negligible terms (exp(-500) ≈ 0)
                if len(running_terms) > 100:
                    running_terms = [(d, ti) for (d, ti) in running_terms 
                                     if cfg.lam * (t - ti) < 500]
            
            if crossed_early:
                final_D.append(float(D_signal[gi] if gi < n_points else 0))
                continue
            # Compute final value
            final_D.append(float(D_signal[-1]))
            continue

        # Repair feedback
        if cfg.gamma_R > 0:
            if cfg.lam > 0:
                feedback = (cfg.gamma_R / cfg.lam) * (1 - np.exp(-np.clip(cfg.lam * time_grid, 0, 500)))
            else:
                feedback = cfg.gamma_R * time_grid
            D_vals = D_signal - feedback
        else:
            D_vals = D_signal

        # Check threshold crossing
        crossing_mask = D_vals >= cfg.theta
        if np.any(crossing_mask):
            cross_idx = np.argmax(crossing_mask)
            crossed_count += 1
            crossing_times.append(float(time_grid[cross_idx]))

        final_D.append(float(D_vals[-1]))

    return SimResult(
        config=asdict(cfg),
        n_trials=cfg.n_trials,
        crossed_fraction=crossed_count / cfg.n_trials,
        mean_crossing_time=float(np.mean(crossing_times)) if crossing_times else None,
        median_crossing_time=float(np.median(crossing_times)) if crossing_times else None,
        mean_final_D=float(np.mean(final_D)),
        std_final_D=float(np.std(final_D)),
        crossing_times=crossing_times,
    )


def theory_D_inf(cfg: SimConfig) -> float:
    """Theoretical steady-state E[D(∞)] = (d_mean/dt_mean)/λ for constant source, no repair."""
    if cfg.lam <= 0:
        return float('inf')
    return (cfg.d_mean / cfg.dt_mean) / cfg.lam
