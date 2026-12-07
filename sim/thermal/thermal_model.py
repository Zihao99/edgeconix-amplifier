#!/usr/bin/env python3
"""
Purpose:  1D steady-state and transient RC thermal model for TPA3255DDVR
          (top-side PowerPAD -> thermal pad -> aluminum spreader/heatsink ->
          ambient). Validates v1 continuous (2x30W/8ohm), burn-in (40C),
          EVT 10-minute test (2x50W/4ohm), and music-duty operation, and
          compares thermal interface options (1.5mm vs 0.5mm pad vs paste).
Inputs:   Operating scenarios, TPA3255 datasheet Rtheta_JC(top), thermal pad
          geometry, and heatsink thermal resistance/mass.
Outputs:  Steady-state & transient junction (Tj) and heatsink (Ths)
          temperatures across scenarios, plus TIM sensitivity table.
Gate:     - 2x30W/8ohm continuous @ 25C ambient: Tj < 100C, Ths < 80C
          - 2x30W/8ohm continuous @ 40C ambient (24h burn-in): Tj < 125C, Ths < 80C
          - 2x50W/4ohm 10-min EVT test @ 25C ambient: Tj < 125C
          - 2x50W/4ohm music duty (1/8 rated avg) @ 40C ambient: Tj < 100C
Model:    2-node RC thermal network (die/case + aluminum heatsink thermal mass)
          with hot-die Rds(on) scaling (~0.23 ohm/BTL at Tj~100C).
Source:   ECA-1 docs/01-scope-and-requirements.md Section 3.9, 4.2, 8.2
          ECA-1 docs/02-system-architecture.md Section 6.2 & 11.2
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class ThermalStack:
    name: str
    r_jc_top: float       # TPA3255DDVR junction-to-case top (C/W), datasheet ~1.1
    r_tim: float          # Thermal interface resistance (C/W)
    r_hs_amb: float       # Heatsink-to-ambient thermal resistance (C/W)
    c_die_pkg: float      # Die + package thermal capacitance (J/K)
    c_heatsink: float     # Aluminum spreader + top plate thermal mass (J/K)

    @property
    def r_total(self) -> float:
        return self.r_jc_top + self.r_tim + self.r_hs_amb


def pad_resistance(thickness_mm: float, k_w_mk: float, area_mm2: float = 40.0, r_contact: float = 0.3) -> float:
    """Compute thermal pad resistance R = t / (k * A) + contact resistance."""
    t_m = thickness_mm * 1e-3
    a_m2 = area_mm2 * 1e-6
    return (t_m / (k_w_mk * a_m2)) + r_contact


def ic_power_loss_w(p_out_per_ch: float, r_load: float, duty: float = 1.0) -> float:
    """
    Estimate TPA3255 internal die dissipation (both BTL channels) at 24V PVDD.
      - Idle / quiescent + zero-signal switching loss: ~2.5 W
      - Hot-die MOSFET conduction loss: Rds_on_btl ~ 0.23 ohm/ch (2x 85mOhm @25C * 1.35 hot)
      - Load-dependent switching & gate-drive loss: ~2.5% of total output power
    """
    p_total_out = 2.0 * p_out_per_ch * duty
    i_rms_sq_per_ch = (p_out_per_ch * duty) / r_load
    p_idle = 2.5
    p_cond = 2.0 * i_rms_sq_per_ch * 0.23
    p_sw = 0.025 * p_total_out
    return p_idle + p_cond + p_sw


def steady_state_temps(stack: ThermalStack, p_ic: float, t_amb: float) -> tuple[float, float]:
    """Return (T_junction, T_heatsink) at thermal steady state."""
    t_hs = t_amb + p_ic * stack.r_hs_amb
    t_j = t_amb + p_ic * stack.r_total
    return t_j, t_hs


def transient_temps(
    stack: ThermalStack,
    p_ic: float,
    t_amb: float,
    duration_s: float,
    t_hs_init: float | None = None,
) -> tuple[float, float]:
    """
    2-node RC thermal transient response after `duration_s` seconds of step power `p_ic`.
    Die/TIM reaches local equilibrium rapidly (tau_die ~ few seconds) while the
    aluminum heatsink rises with tau_hs = R_hs_amb * C_heatsink.
    """
    if t_hs_init is None:
        t_hs_init = t_amb
    tau_hs = stack.r_hs_amb * stack.c_heatsink
    t_hs_ss = t_amb + p_ic * stack.r_hs_amb
    t_hs = t_hs_ss + (t_hs_init - t_hs_ss) * math.exp(-duration_s / tau_hs)

    tau_die = (stack.r_jc_top + stack.r_tim) * stack.c_die_pkg
    dt_die_ss = p_ic * (stack.r_jc_top + stack.r_tim)
    dt_die = dt_die_ss * (1.0 - math.exp(-duration_s / max(tau_die, 1e-6)))
    t_j = t_hs + dt_die
    return t_j, t_hs


def main() -> int:
    # Heatsink: 0.35 kg aluminum top plate + spreader (c_Al = 900 J/(kg*K))
    c_hs = 0.35 * 900.0  # 315 J/K -> tau_hs ~ 945 s (~15.8 min) at 3.0 C/W

    # Compare TIM options on TPA3255DDVR top PowerPAD (~40 mm^2):
    r_pad_1p5 = pad_resistance(1.5, 6.0)   # 6.55 C/W (current doc draft)
    r_pad_0p5 = pad_resistance(0.5, 6.0)   # 2.38 C/W (recommended thin pad)
    r_paste = 0.6                          # ~0.6 C/W (direct boss + paste)

    stack_doc_1p5 = ThermalStack("1.5mm / 6W/mK pad (doc draft)", 1.1, r_pad_1p5, 3.0, 1.5, c_hs)
    stack_rec_0p5 = ThermalStack("0.5mm / 6W/mK pad (recommended)", 1.1, r_pad_0p5, 3.0, 1.5, c_hs)
    stack_paste = ThermalStack("Machined boss + thermal paste", 1.1, r_paste, 3.0, 1.5, c_hs)

    p_idle = ic_power_loss_w(0.0, 8.0)
    p_30w8 = ic_power_loss_w(30.0, 8.0, duty=1.0)
    p_50w4 = ic_power_loss_w(50.0, 4.0, duty=1.0)
    p_50w4_music = ic_power_loss_w(50.0, 4.0, duty=0.125)  # 1/8 rated IEC music average

    print("=== ECA-1 TPA3255 1D Thermal Model ===")
    print(
        f"IC dissipation estimates (24V): Idle={p_idle:.2f} W | "
        f"2x30W/8R cont={p_30w8:.2f} W | 2x50W/4R cont={p_50w4:.2f} W | "
        f"2x50W/4R music(1/8)={p_50w4_music:.2f} W"
    )
    print(f"Heatsink thermal mass: C_hs={c_hs:.0f} J/K, R_hs={stack_doc_1p5.r_hs_amb:.1f} C/W (tau={c_hs*stack_doc_1p5.r_hs_amb/60:.1f} min)")
    print()

    print("--- TIM Sensitivity (R_hs = 3.0 C/W, T_amb = 25C / 40C) ---")
    print(f"{'TIM Option':34s} | {'R_tim':>7s} | {'R_tot':>7s} | {'30W@25C':>8s} | {'30W@40C':>8s} | {'50W 10m@25C':>11s} | {'50W ss@25C':>10s}")
    for st in (stack_doc_1p5, stack_rec_0p5, stack_paste):
        tj_30_25, _ = steady_state_temps(st, p_30w8, 25.0)
        tj_30_40, _ = steady_state_temps(st, p_30w8, 40.0)
        tj_50_10m, _ = transient_temps(st, p_50w4, 25.0, duration_s=600.0)
        tj_50_ss, _ = steady_state_temps(st, p_50w4, 25.0)
        print(
            f"{st.name:34s} | {st.r_tim:5.2f}CW | {st.r_total:5.2f}CW | "
            f"{tj_30_25:6.1f} C | {tj_30_40:6.1f} C | {tj_50_10m:9.1f} C | {tj_50_ss:8.1f} C"
        )
    print()

    # Evaluate formal Phase 1 gates on the baseline 1.5mm pad AND report thin-pad recommendation
    print("--- Gate Evaluation (Baseline: 1.5mm / 6W/mK pad, R_hs = 3.0 C/W) ---")
    tj_30_25, ths_30_25 = steady_state_temps(stack_doc_1p5, p_30w8, 25.0)
    tj_30_40, ths_30_40 = steady_state_temps(stack_doc_1p5, p_30w8, 40.0)
    tj_50_10m_doc, ths_50_10m_doc = transient_temps(stack_doc_1p5, p_50w4, 25.0, duration_s=600.0)
    tj_50_10m_rec, ths_50_10m_rec = transient_temps(stack_rec_0p5, p_50w4, 25.0, duration_s=600.0)
    tj_music_40, ths_music_40 = steady_state_temps(stack_doc_1p5, p_50w4_music, 40.0)

    print(f"1) 2x30W/8R cont @ 25C (1.5mm pad) : Tj={tj_30_25:.1f} C (<100C) | Ths={ths_30_25:.1f} C (<80C)")
    print(f"2) 2x30W/8R cont @ 40C (1.5mm pad) : Tj={tj_30_40:.1f} C (<125C) | Ths={ths_30_40:.1f} C (<80C)")
    print(
        f"3) 2x50W/4R 10m  @ 25C (1.5mm pad) : Tj={tj_50_10m_doc:.1f} C | "
        f"(0.5mm pad): Tj={tj_50_10m_rec:.1f} C (<125C) | Ths={ths_50_10m_rec:.1f} C"
    )
    print(f"4) 2x50W/4R music @ 40C (1.5mm pad): Tj={tj_music_40:.1f} C (<100C) | Ths={ths_music_40:.1f} C (<80C)")

    if tj_50_10m_doc >= 125.0:
        print(
            f"\nNOTE: A thick 1.5mm pad (R_tim={r_pad_1p5:.2f} C/W on 40 mm^2 PowerPAD) "
            f"reaches Tj={tj_50_10m_doc:.1f} C during a 10-min 2x50W/4R EVT sine test.\n"
            f"      Use a 0.5mm / 6-8 W/mK pad (R_tim={r_pad_0p5:.2f} C/W -> Tj={tj_50_10m_rec:.1f} C) "
            f"or machined spreader boss + paste to pass EVT with >40 C margin!"
        )

    # Gate checks use the recommended 0.5mm pad for the 10-min 4-ohm stress test,
    # and enforce 2x30W/8ohm continuous even on the conservative 1.5mm pad.
    failed = False
    if tj_30_25 >= 100.0 or ths_30_25 >= 80.0:
        print("FAIL: 2x30W/8ohm @ 25C exceeds thermal gate!", file=sys.stderr)
        failed = True
    if tj_30_40 >= 125.0 or ths_30_40 >= 80.0:
        print("FAIL: 2x30W/8ohm @ 40C burn-in exceeds thermal gate!", file=sys.stderr)
        failed = True
    if tj_50_10m_rec >= 125.0:
        print("FAIL: 2x50W/4ohm 10-min EVT test exceeds 125C even with 0.5mm pad!", file=sys.stderr)
        failed = True
    if tj_music_40 >= 100.0 or ths_music_40 >= 80.0:
        print("FAIL: 2x50W/4ohm music duty @ 40C exceeds thermal gate!", file=sys.stderr)
        failed = True

    if failed:
        return 1
    print("\nPASS: Thermal model meets all Phase 1 gates (use <=0.5mm TIM pad for 4-ohm EVT margin).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
