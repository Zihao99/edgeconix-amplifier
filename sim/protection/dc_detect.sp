* Purpose:  Verify BTL differential DC protection detector on single-supply
*           24V rail (PVDD/2 = +12V common-mode on both SPK+ and SPK-).
*           Tests three mandatory scenarios:
*             1) Normal 20Hz full-power sine (30W/8ohm = 21.9Vpk diff) on
*                +12V common-mode -> MUST NOT false-trip.
*             2) +2.5V differential DC fault step -> MUST trip in 0.5-1.0 s.
*             3) -2.5V differential DC fault step -> MUST trip in 0.5-1.0 s.
* Inputs:   BTL speaker terminals SPK+ and SPK- biased at +12V DC
* Outputs:  Filtered differential sense voltage V(s_p, s_n) compared against
*           +/-0.20V window (corresponding to +/-2.0V at speaker via 1/10 div)
* Gate:     - Idle +12V common-mode leakage < 5 mV
*           - 20Hz full-power peak sense |V(s_p, s_n)| < 0.12V (margin < 0.20V)
*           - +2.5V DC fault crosses +0.20V between 0.5s and 1.0s after fault
*           - -2.5V DC fault crosses -0.20V between 0.5s and 1.0s after fault
* Model:    Passive balanced differential 1/10 divider + 1st-order RC LPF
*           R_top=100k, R_bot=11.11k, C_diff=22uF (non-polarized) ->
*           tau = 2*(R_top||R_bot)*C_diff = 0.44 s (fc = 0.36 Hz).
* Source:   ECA-1 docs/02-system-architecture.md Section 2.5, 5.4, 6.2

.title ECA-1 BTL Differential DC Protection Testbench

*---------------------------------------------------------------------
* Subcircuit: Balanced 1/10 Differential RC Low-Pass Filter
*   - Rejects +12V BTL common-mode completely (V(s_p) - V(s_n) = 0 at idle)
*   - Scales differential DC by 1/10 (11.11k / (100k + 11.11k) = 0.100)
*   - Differential time constant tau = 2 * 10k * 22uF = 0.44 s (fc = 0.36 Hz)
*---------------------------------------------------------------------
.subckt btl_dc_sense spk_p spk_n s_p s_n
Rtp  spk_p s_p   100k
Rbp  s_p   0     11.11k
Rtn  spk_n s_n   100k
Rbn  s_n   0     11.11k
Cd   s_p   s_n   22u
.ends btl_dc_sense

*---------------------------------------------------------------------
* Case 1: Normal 20Hz full-power (30W/8ohm -> 15.5Vrms = 21.9Vpk diff,
*         i.e. +/-10.95Vpk per half-bridge around +12V common-mode)
*---------------------------------------------------------------------
V1p  c1_p 0 SIN(12.0  10.95 20)
V1n  c1_n 0 SIN(12.0 -10.95 20)
Xdc1 c1_p c1_n s1_p s1_n btl_dc_sense

*---------------------------------------------------------------------
* Case 2: +2.5V differential DC fault step at t = 0.2s
*         (SPK+ jumps 12.0 -> 13.25V, SPK- jumps 12.0 -> 10.75V)
*---------------------------------------------------------------------
V2p  c2_p 0 PULSE(12.0 13.25 0.2 1m 1m 5 10)
V2n  c2_n 0 PULSE(12.0 10.75 0.2 1m 1m 5 10)
Xdc2 c2_p c2_n s2_p s2_n btl_dc_sense

*---------------------------------------------------------------------
* Case 3: -2.5V differential DC fault step at t = 0.2s
*         (SPK+ jumps 12.0 -> 10.75V, SPK- jumps 12.0 -> 13.25V)
*---------------------------------------------------------------------
V3p  c3_p 0 PULSE(12.0 10.75 0.2 1m 1m 5 10)
V3n  c3_n 0 PULSE(12.0 13.25 0.2 1m 1m 5 10)
Xdc3 c3_p c3_n s3_p s3_n btl_dc_sense

.control
set noaskquit

tran 1m 2.0

let v1_diff = v(s1_p) - v(s1_n)
let v1_abs  = abs(v1_diff)
let v2_diff = v(s2_p) - v(s2_n)
let v2_abs  = abs(v2_diff)
let v3_diff = v(s3_p) - v(s3_n)

* Case 1: max excursion during 20Hz full power (after initial cycle)
meas tran c1_pk MAX v1_abs FROM=0.2 TO=2.0

* Case 2 & 3: time from fault injection (t=0.2s) until |V_sense| hits 0.20V (=2.0V SPK)
meas tran t_trip_pos TRIG time VAL=0.2 RISE=1 TARG v2_diff VAL=0.20 RISE=1
meas tran t_trip_neg TRIG time VAL=0.2 RISE=1 TARG v3_diff VAL=-0.20 FALL=1

* Verify idle common-mode rejection at t=0.1s (before fault)
meas tran cm_leak FIND v2_abs AT=0.1

echo "=== ECA-1 BTL Differential DC Protection Summary ==="
echo "Idle +12V CM leak : $&cm_leak V (threshold = 0.20 V)"
echo "20Hz 30W/8ohm pk  : $&c1_pk V (must be < 0.12 V; threshold = 0.20 V)"
echo "+2.5V fault trip  : $&t_trip_pos s (target 0.50 - 1.00 s)"
echo "-2.5V fault trip  : $&t_trip_neg s (target 0.50 - 1.00 s)"

let fail = 0
if (cm_leak > 0.005)
  echo "FAIL: +12V BTL common-mode leaked into differential sense ($&cm_leak V)"
  let fail = 1
end
if (c1_pk > 0.12)
  echo "FAIL: 20Hz full-power signal too close to trip threshold ($&c1_pk V)"
  let fail = 1
end
if (t_trip_pos < 0.50)
  echo "FAIL: +2.5V DC fault trip too fast ($&t_trip_pos s < 0.50 s)"
  let fail = 1
end
if (t_trip_pos > 1.00)
  echo "FAIL: +2.5V DC fault trip too slow ($&t_trip_pos s > 1.00 s)"
  let fail = 1
end
if (t_trip_neg < 0.50)
  echo "FAIL: -2.5V DC fault trip too fast ($&t_trip_neg s < 0.50 s)"
  let fail = 1
end
if (t_trip_neg > 1.00)
  echo "FAIL: -2.5V DC fault trip too slow ($&t_trip_neg s > 1.00 s)"
  let fail = 1
end

if (fail > 0)
  quit 1
end
echo "PASS: BTL differential DC protection meets all Phase 1 gates."
quit 0
.endc
.end
