# No-Escape Theorem — Verification Plan

## Paper Claims (rút từ simulation structure)

**Theorem chính:** Hệ tích lũy D(t) = Σ dᵢ·exp(-λ(t-tᵢ)) với:
- Injection events Poisson(rate = 1/dt_mean)
- Mỗi event gây damage d ~ Uniform(0.5·d_mean, 1.5·d_mean)
- Decay rate λ > 0 (natural repair)
- Optional: repair feedback γ_R, source decay

**Claim 1 — Steady-state convergence:** Khi source constant, E[D(∞)] = (d_mean/dt_mean)/λ

**Claim 2 — No-Escape:** Với source constant (không decay), P(D(t) ≥ θ for some t) → 1 khi T → ∞, bất kể λ. Hệ tất yếu vượt ngưỡng.

**Claim 3 — Escape via source decay:** Nếu source tự suy giảm exp(-α·t) với α > 0, thì D(t) → 0 và P(cross) < 1. Nguồn duy nhất thoát.

**Claim 4 — Bounded repair insufficient:** γ_R < injection_rate ⟹ vẫn crosses. γ_R ≥ injection_rate ⟹ D trung bình giảm, có thể thoát.

**Claim 5 — Critical threshold:** Tồn tại ngưỡng γ_R* = injection_rate. Dưới ngưỡng: sụp đổ. Trên ngưỡng: tồn tại.

---

## Test Design

Mỗi test chạy simulation thật, ghi kết quả raw. Không filter, không cherry-pick.

### Group A: Verify Claim 1 (Steady-state)

Chạy simulation đủ lâu (T_max >> 1/λ), đo mean D(T_max), so sánh với lý thuyết.

| ID | λ | dt_mean | d_mean | T_max | n_trials | Theory D_inf |
|----|---|---------|--------|-------|----------|--------------|
| A1 | 0.05 | 5 | 0.3 | 2000 | 1000 | 1.20 |
| A2 | 0.1 | 2 | 0.3 | 1000 | 1000 | 1.50 |
| A3 | 0.1 | 3 | 0.3 | 1000 | 1000 | 1.00 |
| A4 | 0.2 | 2 | 0.3 | 500 | 1000 | 0.75 |
| A5 | 0.5 | 5 | 0.3 | 200 | 1000 | 0.12 |
| A6 | 0.01 | 1 | 0.5 | 10000 | 500 | 50.0 |

Report: mean D(T), std, relative error so với theory. Không cần error < x% để "pass" — ghi thật.

### Group B: Verify Claim 2 (No-Escape)

Fix θ, tăng T_max. Với source constant, crossed_fraction phải tăng dần → 1.

| ID | λ | dt_mean | d_mean | θ | T_max values | n_trials |
|----|---|---------|--------|---|-------------|----------|
| B1 | 0.05 | 2 | 0.3 | 2.0 | 100, 500, 2000, 10000, 50000 | 500 |
| B2 | 0.1 | 2 | 0.3 | 2.0 | 100, 500, 2000, 10000, 50000 | 500 |
| B3 | 0.2 | 2 | 0.3 | 2.0 | 500, 2000, 10000, 50000, 200000 | 500 |
| B4 | 0.5 | 2 | 0.3 | 2.0 | 1000, 10000, 100000, 500000 | 300 |
| B5 | 1.0 | 2 | 0.3 | 2.0 | 5000, 50000, 500000 | 200 |

Key insight: λ lớn ⟹ D_inf nhỏ ⟹ crossing chỉ xảy ra bởi fluctuation hiếm. Theorem vẫn đúng nhưng expected crossing time có thể rất lớn. Report crossing_fraction + mean_crossing_time thật.

**Lưu ý grid resolution:** Khi T_max lớn, grid_step phải đủ nhỏ so với 1/λ. Fix: `grid_step = min(1.0, 1/(2*λ))` hoặc event-driven simulation.

### Group C: Verify Claim 3 (Escape via source decay)

Fix T_max đủ lớn, so sánh source_decay=0 vs source_decay>0.

| ID | source_decay | λ | T_max | θ | n_trials |
|----|-------------|---|-------|---|----------|
| C1 | 0.0 | 0.1 | 10000 | 2.0 | 500 |
| C2 | 0.001 | 0.1 | 10000 | 2.0 | 500 |
| C3 | 0.005 | 0.1 | 10000 | 2.0 | 500 |
| C4 | 0.01 | 0.1 | 10000 | 2.0 | 500 |
| C5 | 0.05 | 0.1 | 10000 | 2.0 | 500 |
| C6 | 0.1 | 0.1 | 10000 | 2.0 | 500 |

Report: crossed_fraction, mean_final_D. Expect C1 ≈ 1.0, C3+ giảm dần.

### Group D: Verify Claim 4 & 5 (Repair threshold)

injection_rate = d_mean/dt_mean = 0.15. Sweep γ_R around this value.

| ID | γ_R | γ_R/rate | T_max | n_trials |
|----|-----|----------|-------|----------|
| D1 | 0.0 | 0.0 | 20000 | 500 |
| D2 | 0.05 | 0.33 | 20000 | 500 |
| D3 | 0.10 | 0.67 | 20000 | 500 |
| D4 | 0.12 | 0.80 | 20000 | 500 |
| D5 | 0.14 | 0.93 | 20000 | 500 |
| D6 | 0.15 | 1.00 | 20000 | 500 |
| D7 | 0.16 | 1.07 | 20000 | 500 |
| D8 | 0.18 | 1.20 | 20000 | 500 |
| D9 | 0.20 | 1.33 | 20000 | 500 |
| D10 | 0.30 | 2.00 | 20000 | 500 |

Report: crossed_fraction, mean_final_D, mean_crossing_time. Expect phase transition around D5-D7.

---

## Fixes cần thiết cho simulation.py

1. **Grid resolution**: Hiện tại `grid_step = max(1.0, T_max/500)`. Với T_max=50000 thì step=100, miss crossing events. Sửa: `grid_step = min(1.0, 0.5/λ)` hoặc tối đa 10000 grid points.
2. **Output path**: Hardcoded `/home/claude/paper/`. Sửa relative path.
3. **n_trials**: Tăng lên 500-1000 cho statistical significance.
4. **Seed handling**: Cho phép config seed, mặc định 2024.

---

## Deliverables

1. `test_verification.py` — chạy tất cả Group A-D, output JSON raw
2. `results/` — JSON cho từng group
3. `report.md` — bảng kết quả thật, pass/fail dựa trên paper claims
4. Figures (optional): crossed_fraction vs T_max, vs γ_R/rate

---

## Nguyên tắc

- Chạy thật, ghi thật. Số ra bao nhiêu ghi bấy nhiêu.
- Nếu claim không confirm ở horizon hữu hạn (VD: λ=1.0, T_max=500000 mà crossed_fraction < 0.5), ghi nhận là **"chưa đủ horizon"**, không sửa parameter để ép pass.
- Analytical bound cho expected crossing time (nếu derivable) sẽ giải thích tại sao simulation horizon chưa đủ.
