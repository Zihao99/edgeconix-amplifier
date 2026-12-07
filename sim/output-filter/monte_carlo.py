#!/usr/bin/env python3
"""
Purpose:  Monte Carlo tolerance analysis (N=1000) of the ECA-1 BTL output LC
          filter (10uH + 0.68uF + 47nF HF bypass per half-bridge, plus
          15 ohm + 0.47uF differential Zobel) across 8 ohm, 4 ohm, and open
          loads with independent +/-10% L/C tolerances on + and - legs.
Inputs:   Nominal component values and tolerance distributions (seed=42)
Outputs:  Worst-case & 99th-percentile audio-band peaking/droop (20Hz-20kHz),
          450kHz carrier attenuation, open-load resonant peak, and Zobel
          resistor power estimates. Optional plot via --plot <file.png>.
Gate:     - 8 ohm worst-case 20Hz-20kHz peaking <= +2.0 dB
          - 4 ohm worst-case 20Hz-20kHz droop >= -2.0 dB
          - 450kHz worst-case attenuation >= 33.0 dB (8 ohm & 4 ohm)
          - Open-load worst-case resonant peak <= +12.0 dB
Model:    Exact 2-node complex nodal analysis of asymmetric BTL LC network
Source:   ECA-1 docs/02-system-architecture.md Section 2.4 & 6.2
"""
from __future__ import annotations

import argparse
import math
import sys
import numpy as np


def simulate_btl_filter(
    freqs: np.ndarray,
    lp: float,
    ln: float,
    dcr_p: float,
    dcr_n: float,
    cp: float,
    cn: float,
    esr_p: float,
    esr_n: float,
    chf_p: float,
    chf_n: float,
    r_zob: float,
    c_zob: float,
    r_load: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (gain_db, zobel_current_per_volt) across frequencies."""
    w = 2.0 * math.pi * freqs
    jw = 1j * w

    y_lp = 1.0 / (dcr_p + jw * lp)
    y_ln = 1.0 / (dcr_n + jw * ln)
    y_cp = 1.0 / (esr_p + 1.0 / (jw * cp)) + jw * chf_p
    y_cn = 1.0 / (esr_n + 1.0 / (jw * cn)) + jw * chf_n

    z_zob = r_zob + 1.0 / (jw * c_zob)
    y_zob = 1.0 / z_zob
    y_diff = (1.0 / r_load) + y_zob

    # 2x2 nodal equations for Vp, Vn driven by +0.5V and -0.5V differential:
    #   a * Vp - y_diff * Vn = +0.5 * y_lp
    #  -y_diff * Vp + d * Vn = -0.5 * y_ln
    a = y_lp + y_cp + y_diff
    d = y_ln + y_cn + y_diff
    det = a * d - y_diff * y_diff

    rhs_p = 0.5 * y_lp
    rhs_n = -0.5 * y_ln

    vp = (d * rhs_p + y_diff * rhs_n) / det
    vn = (y_diff * rhs_p + a * rhs_n) / det
    v_diff = vp - vn

    gain_db = 20.0 * np.log10(np.abs(v_diff))
    i_zob_per_v = np.abs(v_diff / z_zob)
    return gain_db, i_zob_per_v


def run_monte_carlo(n_runs: int, seed: int, plot_path: str | None) -> int:
    rng = np.random.default_rng(seed)

    # Fine log grid covering audio band, resonance, and 450kHz switching carrier
    freqs = np.logspace(math.log10(20.0), math.log10(1.0e6), 800)
    idx_audio = freqs <= 20.0e3
    idx_open = freqs <= 200.0e3
    idx_20k = int(np.argmin(np.abs(freqs - 20.0e3)))
    idx_450k = int(np.argmin(np.abs(freqs - 450.0e3)))

    # Nominal values (synced with sim/output-filter/lc_filter.sp)
    nom = dict(
        l=10.0e-6,
        dcr=10.0e-3,
        c=0.68e-6,
        esr=10.0e-3,
        chf=47.0e-9,
        rz=15.0,
        cz=0.47e-6,
    )

    def sample_uniform(val: float, tol: float) -> float:
        return val * rng.uniform(1.0 - tol, 1.0 + tol)

    g8_max20 = np.empty(n_runs)
    g8_min20 = np.empty(n_runs)
    g8_450k = np.empty(n_runs)
    g4_max20 = np.empty(n_runs)
    g4_min20 = np.empty(n_runs)
    g4_450k = np.empty(n_runs)
    g0_peak = np.empty(n_runs)
    g0_fpeak = np.empty(n_runs)

    curves_8 = []
    curves_4 = []
    curves_0 = []

    for i in range(n_runs):
        params = dict(
            lp=sample_uniform(nom["l"], 0.10),
            ln=sample_uniform(nom["l"], 0.10),
            dcr_p=sample_uniform(nom["dcr"], 0.20),
            dcr_n=sample_uniform(nom["dcr"], 0.20),
            cp=sample_uniform(nom["c"], 0.10),
            cn=sample_uniform(nom["c"], 0.10),
            esr_p=sample_uniform(nom["esr"], 0.30),
            esr_n=sample_uniform(nom["esr"], 0.30),
            chf_p=sample_uniform(nom["chf"], 0.10),
            chf_n=sample_uniform(nom["chf"], 0.10),
            r_zob=sample_uniform(nom["rz"], 0.05),
            c_zob=sample_uniform(nom["cz"], 0.10),
        )

        h8, _ = simulate_btl_filter(freqs, r_load=8.0, **params)
        h4, _ = simulate_btl_filter(freqs, r_load=4.0, **params)
        h0, _ = simulate_btl_filter(freqs, r_load=100e3, **params)

        g8_max20[i] = float(np.max(h8[idx_audio]))
        g8_min20[i] = float(np.min(h8[idx_audio]))
        g8_450k[i] = float(h8[idx_450k])

        g4_max20[i] = float(np.max(h4[idx_audio]))
        g4_min20[i] = float(np.min(h4[idx_audio]))
        g4_450k[i] = float(h4[idx_450k])

        h0_band = h0[idx_open]
        p_idx = int(np.argmax(h0_band))
        g0_peak[i] = float(h0_band[p_idx])
        g0_fpeak[i] = float(freqs[idx_open][p_idx])

        if plot_path is not None and i < 100:
            curves_8.append(h8)
            curves_4.append(h4)
            curves_0.append(h0)

    # Nominal Zobel resistor dissipation checks (at 15.5Vrms = 30W/8ohm)
    _, iz_nom_8 = simulate_btl_filter(
        freqs,
        lp=nom["l"],
        ln=nom["l"],
        dcr_p=nom["dcr"],
        dcr_n=nom["dcr"],
        cp=nom["c"],
        cn=nom["c"],
        esr_p=nom["esr"],
        esr_n=nom["esr"],
        chf_p=nom["chf"],
        chf_n=nom["chf"],
        r_zob=nom["rz"],
        c_zob=nom["cz"],
        r_load=8.0,
    )
    idx_1k = int(np.argmin(np.abs(freqs - 1.0e3)))
    v_rms_rated = 15.5  # ~30W into 8 ohm
    p_zob_1k = (iz_nom_8[idx_1k] * v_rms_rated) ** 2 * nom["rz"]
    # Music has ~-20 dB energy at 20kHz vs 1kHz; also report -10 dB worst-case HF test
    p_zob_20k_m10db = (iz_nom_8[idx_20k] * (v_rms_rated * 0.316)) ** 2 * nom["rz"]
    p_zob_20k_full = (iz_nom_8[idx_20k] * v_rms_rated) ** 2 * nom["rz"]

    print(f"=== ECA-1 Output LC Filter Monte Carlo (N={n_runs}, +/-10% L/C, +/-5% R_zob) ===")
    print(
        f"8 ohm 20Hz-20kHz peak : median={np.median(g8_max20):+.2f} dB | "
        f"p99={np.percentile(g8_max20, 99):+.2f} dB | worst={np.max(g8_max20):+.2f} dB (gate <= +2.00 dB)"
    )
    print(
        f"4 ohm 20Hz-20kHz droop: median={np.median(g4_min20):+.2f} dB | "
        f"p01={np.percentile(g4_min20, 1):+.2f} dB | worst={np.min(g4_min20):+.2f} dB (gate >= -2.00 dB)"
    )
    print(
        f"8 ohm @ 450kHz        : median={np.median(g8_450k):.2f} dB | "
        f"worst={np.max(g8_450k):.2f} dB (gate <= -33.0 dB)"
    )
    print(
        f"4 ohm @ 450kHz        : median={np.median(g4_450k):.2f} dB | "
        f"worst={np.max(g4_450k):.2f} dB (gate <= -33.0 dB)"
    )
    print(
        f"Open-load peak        : median={np.median(g0_peak):+.2f} dB @ {np.median(g0_fpeak)/1e3:.1f} kHz | "
        f"worst={np.max(g0_peak):+.2f} dB (gate <= +12.0 dB)"
    )
    print(
        f"Zobel 15R dissipation : 1kHz@30W={p_zob_1k:.3f} W | "
        f"20kHz@-10dB={p_zob_20k_m10db:.2f} W | 20kHz@full-sine={p_zob_20k_full:.2f} W (use >=2W pulse resistor)"
    )

    if plot_path is not None:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(8, 4.8))
        for c8 in curves_8:
            ax.semilogx(freqs, c8, color="tab:blue", alpha=0.06, lw=0.7)
        for c4 in curves_4:
            ax.semilogx(freqs, c4, color="tab:green", alpha=0.06, lw=0.7)
        for c0 in curves_0:
            ax.semilogx(freqs, c0, color="tab:red", alpha=0.05, lw=0.7)
        ax.semilogx(freqs, np.median(curves_8, axis=0), color="tab:blue", lw=1.8, label="8 ohm (median)")
        ax.semilogx(freqs, np.median(curves_4, axis=0), color="tab:green", lw=1.8, label="4 ohm (median)")
        ax.semilogx(freqs, np.median(curves_0, axis=0), color="tab:red", lw=1.5, label="Open load (median)")
        ax.axvline(20e3, color="gray", ls="--", lw=0.8)
        ax.axvline(450e3, color="gray", ls=":", lw=0.8)
        ax.set_xlim(20, 1e6)
        ax.set_ylim(-45, 15)
        ax.set_xlabel("Frequency (Hz)")
        ax.set_ylabel("Differential Gain (dB)")
        ax.set_title(f"ECA-1 BTL LC Filter Monte Carlo (N={n_runs}, +/-10% L/C)")
        ax.grid(True, which="both", ls=":", alpha=0.5)
        ax.legend()
        fig.tight_layout()
        fig.savefig(plot_path, dpi=150)
        print(f"Saved plot to {plot_path}")

    failed = False
    if float(np.max(g8_max20)) > 2.0:
        print(f"FAIL: Worst-case 8 ohm peaking > +2.0 dB ({np.max(g8_max20):+.2f} dB)", file=sys.stderr)
        failed = True
    if float(np.min(g4_min20)) < -2.0:
        print(f"FAIL: Worst-case 4 ohm droop < -2.0 dB ({np.min(g4_min20):+.2f} dB)", file=sys.stderr)
        failed = True
    if float(np.max(g8_450k)) > -33.0:
        print(f"FAIL: Worst-case 8 ohm 450kHz attenuation < 33 dB ({np.max(g8_450k):.2f} dB)", file=sys.stderr)
        failed = True
    if float(np.max(g4_450k)) > -33.0:
        print(f"FAIL: Worst-case 4 ohm 450kHz attenuation < 33 dB ({np.max(g4_450k):.2f} dB)", file=sys.stderr)
        failed = True
    if float(np.max(g0_peak)) > 12.0:
        print(f"FAIL: Worst-case open-load peak > +12.0 dB ({np.max(g0_peak):+.2f} dB)", file=sys.stderr)
        failed = True

    if failed:
        return 1
    print("PASS: LC filter Monte Carlo meets all Phase 1 tolerance gates.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="ECA-1 LC output filter Monte Carlo analysis")
    parser.add_argument("--runs", type=int, default=1000, help="Number of Monte Carlo iterations")
    parser.add_argument("--seed", type=int, default=42, help="PRNG seed for reproducibility")
    parser.add_argument("--plot", type=str, default=None, help="Optional output PNG path")
    args = parser.parse_args()
    return run_monte_carlo(args.runs, args.seed, args.plot)


if __name__ == "__main__":
    raise SystemExit(main())
