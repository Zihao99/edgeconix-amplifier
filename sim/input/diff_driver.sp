* Purpose:  Verify analog input stage: RCA RF filter, film AC coupling,
*           OPA1656 unity buffer + single-ended-to-differential driver
*           (-3 dB default gain for 24V TPA3255), and AC coupling into
*           TPA3255's 20k input biased at 3.8V DC.
* Inputs:   AC 1Vrms sweep (20Hz-100kHz); Transient 2.5Vrms (3.536Vpk) @ 1kHz
* Outputs:  Differential voltage at TPA3255 INPUT_A / INPUT_B
* Gate:     - Differential gain @ 1kHz = -3.0 dB (+/- 0.25 dB)
*           - 20Hz-20kHz flatness within +/- 0.15 dB relative to 1kHz
*           - Single-ended op-amp swing at 2.5Vrms input stays within +/-4.5V
*             (headroom >= 0.5V on +/-5V analog rails, no clipping)
*           - TPA3255 differential input peak-to-peak <= 7.0 Vpp at 2.5Vrms in
*           - TPA3255 3.8V DC bias blocked from op-amp outputs (|V_dc| < 10mV)
* Model:    Behavioral rail-to-rail op-amp matched to OPA1656 (Aol=120dB,
*           GBW=53MHz, +/-5V supply clamp); no third-party licensed SPICE code.
* Source:   ECA-1 docs/02-system-architecture.md Section 2.1, 2.3, 2.6, 5.2

.title ECA-1 Input Buffer & Single-Ended to Differential Driver

*---------------------------------------------------------------------
* Behavioral OPA1656 macromodel (Aol=1e6, fp1=53Hz -> GBW=53MHz, RRO)
* Ports: inp inn out vcc vee
*---------------------------------------------------------------------
.subckt opa1656_beh inp inn out vcc vee
Rin   inp inn 100Meg
G1    0   n1  inp inn 1m
R1    n1  0   1G
C1    n1  0   3.0p
* Rail-to-rail output clamp (within ~50mV of rails)
B_cl  n2  0   V = min(v(vcc)-0.05, max(v(vee)+0.05, v(n1)))
Rout  n2  out 10
.ends opa1656_beh

*---------------------------------------------------------------------
* Analog rails (+/-5V on amp-core)
*---------------------------------------------------------------------
Vcc   vcc 0 DC 5.0
Vee   vee 0 DC -5.0

*---------------------------------------------------------------------
* Source: 1V AC for AC sweep, 2.5Vrms (3.5355Vpk) 1kHz sine for transient
*---------------------------------------------------------------------
Vin   rca_in 0 DC 0 AC 1 SIN(0 3.5355 1k)

*---------------------------------------------------------------------
* Stage 1: RCA RF filter (1k + 100pF -> fc = 1.59MHz) + 4.7uF film + 47k
*---------------------------------------------------------------------
R_rf   rca_in  rf_node  1k
C_rf   rf_node 0        100p
C_in   rf_node buf_in   4.7u
R_in   buf_in  0        47k

*---------------------------------------------------------------------
* Stage 2: Unity-gain input buffer (OPA1656_A)
*---------------------------------------------------------------------
Xbuf   buf_in buf_out buf_out vcc vee opa1656_beh

*---------------------------------------------------------------------
* Stage 3: Single-ended to differential driver (-3 dB = 0.7071 V/V diff)
*   - U_neg (inverting, -0.357 V/V): R1 = 10k, R2 = 3.57k (E96 0.1%)
*   - U_pos (inverting from U_neg, -1.000 V/V): R3 = R4 = 10k
*   Net differential gain = (V+ - V-) / Vin = 2 * 3.57k / 10k = 0.714 (-2.93 dB)
*   Including 1k/47k input divider (-0.18 dB) -> net -3.11 dB.
*---------------------------------------------------------------------
R_p1   buf_out  inv_n   10k
R_p2   inv_n    drv_n   3.57k
Xdrv_n 0        inv_n   drv_n vcc vee opa1656_beh

R_n1   drv_n    inv_p   10k
R_n2   inv_p    drv_p   10k
Xdrv_p 0        inv_p   drv_p vcc vee opa1656_beh

*---------------------------------------------------------------------
* Stage 4: Film AC coupling (4.7uF) into TPA3255 20k inputs @ 3.8V bias
*---------------------------------------------------------------------
C_cp   drv_p   tpa_in_p 4.7u
C_cn   drv_n   tpa_in_n 4.7u
Vbias  tpa_vbg 0        DC 3.8
R_tpap tpa_in_p tpa_vbg 20k
R_tpan tpa_in_n tpa_vbg 20k
C_tpap tpa_in_p 0       100p
C_tpan tpa_in_n 0       100p

.control
set noaskquit

* 1) DC Operating Point check (verify 3.8V TPA bias is blocked)
op
let dc_drvp = abs(v(drv_p))
let dc_drvn = abs(v(drv_n))
let dc_tpap = v(tpa_in_p)

* 2) AC sweep (20 Hz to 100 kHz)
ac dec 200 20 100k
let g_diff = vdb(tpa_in_p, tpa_in_n)
meas ac g_1k    FIND g_diff AT=1k
meas ac g_20    FIND g_diff AT=20
meas ac g_20k   FIND g_diff AT=20k
meas ac g_max20 MAX  g_diff FROM=20 TO=20k
meas ac g_min20 MIN  g_diff FROM=20 TO=20k

let flat_hi = g_max20 - g_1k
let flat_lo = g_min20 - g_1k

* 3) Transient headroom check at 2.5Vrms (max specified input)
tran 10u 5m 1m
let vdiff_tpa = v(tpa_in_p) - v(tpa_in_n)
let buf_abs   = abs(v(buf_out))
let drvp_abs  = abs(v(drv_p))
let drvn_abs  = abs(v(drv_n))
meas tran buf_pk  MAX buf_abs
meas tran drvp_pk MAX drvp_abs
meas tran drvn_pk MAX drvn_abs
meas tran tpa_vpp PP  vdiff_tpa

* Pull measurements from op1 / ac1 / tran1 into current plot for summary & gates
let r_dc_drvp = op1.dc_drvp
let r_dc_drvn = op1.dc_drvn
let r_dc_tpap = op1.dc_tpap
let r_g_1k    = ac1.g_1k
let r_g_20    = ac1.g_20
let r_g_20k   = ac1.g_20k
let r_flat_hi = ac1.flat_hi
let r_flat_lo = ac1.flat_lo

echo "=== ECA-1 Input Stage Summary ==="
echo "DC block : |V(drv_p)|=$&r_dc_drvp V, |V(drv_n)|=$&r_dc_drvn V, V(tpa_in_p)=$&r_dc_tpap V"
echo "AC gain  : 1kHz=$&r_g_1k dB | 20Hz=$&r_g_20 dB | 20kHz=$&r_g_20k dB"
echo "Flatness : +$&r_flat_hi / $&r_flat_lo dB (20Hz-20kHz)"
echo "Headroom : buf_pk=$&buf_pk V | drv_pk=$&drvp_pk V | TPA_in=$&tpa_vpp Vpp"

let fail = 0
if (r_dc_drvp > 0.01)
  echo "FAIL: DC bias leaked to drv_p ($&r_dc_drvp V)"
  let fail = 1
end
if (r_dc_drvn > 0.01)
  echo "FAIL: DC bias leaked to drv_n ($&r_dc_drvn V)"
  let fail = 1
end
if (r_g_1k < -3.25)
  echo "FAIL: 1kHz differential gain < -3.25 dB ($&r_g_1k dB)"
  let fail = 1
end
if (r_g_1k > -2.75)
  echo "FAIL: 1kHz differential gain > -2.75 dB ($&r_g_1k dB)"
  let fail = 1
end
if (r_flat_hi > 0.15)
  echo "FAIL: 20Hz-20kHz peaking > +0.15 dB ($&r_flat_hi dB)"
  let fail = 1
end
if (r_flat_lo < -0.15)
  echo "FAIL: 20Hz-20kHz droop < -0.15 dB ($&r_flat_lo dB)"
  let fail = 1
end
if (buf_pk > 4.5)
  echo "FAIL: Buffer output exceeds 4.5V on +/-5V rail ($&buf_pk V)"
  let fail = 1
end
if (drvp_pk > 4.5)
  echo "FAIL: Driver+ output exceeds 4.5V on +/-5V rail ($&drvp_pk V)"
  let fail = 1
end
if (drvn_pk > 4.5)
  echo "FAIL: Driver- output exceeds 4.5V on +/-5V rail ($&drvn_pk V)"
  let fail = 1
end
if (tpa_vpp > 7.0)
  echo "FAIL: TPA3255 input exceeds 7.0 Vpp limit ($&tpa_vpp Vpp)"
  let fail = 1
end

if (fail > 0)
  quit 1
end
echo "PASS: Input buffer & differential driver meet all Phase 1 gates."
quit 0
.endc
.end
