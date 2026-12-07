* Purpose:  Verify ECA-1 auxiliary power tree switching ripple, LDO/charge-pump
*           post-filtering, and 12V relay-energize load transient:
*             1) 24V -> 12V buck (LM5164 @ 300kHz, 22uH + 2x22uF + 100uF bulk)
*             2) 12V -> 5V digital buck (MP2315 @ 500kHz, 10uH + 3x22uF)
*             3) 5V -> 3.3V LDO (TPS7A2033, conservative 50dB PSRR @ 500kHz)
*             4) 12V -> +5V analog LDO (ADP7118-5.0, 55dB PSRR @ 300kHz + RC)
*             5) +5V -> -5V charge pump+LDO (LM27761 @ 2MHz + ferrite/RC)
* Inputs:   24V DC input; +60mA step load on 12V at t=300us (both relays ON)
* Outputs:  Steady-state peak-to-peak ripple on 12V, 5V_dig, 3V3, +5V_ana,
*           -5V_ana, and 12V transient droop during relay energization.
* Gate:     - 12V steady-state ripple < 20 mVpp
*           - 5V digital steady-state ripple < 5 mVpp
*           - 3.3V steady-state ripple < 3 mVpp
*           - +5V analog steady-state ripple < 1 mVpp
*           - -5V analog steady-state ripple < 1 mVpp
*           - 12V relay turn-on transient droop < 240 mV (2% of 12V)
* Model:    Open-loop PWM steady-state buck LC filters + conservative datasheet
*           HF PSRR LDO behavioral models + 2MHz charge-pump ripple source.
* Source:   ECA-1 docs/02-system-architecture.md Section 3.2 & 6.2

.title ECA-1 Auxiliary Power Tree Ripple & Transient Testbench

*---------------------------------------------------------------------
* 1) 24V -> 12V Buck Output Stage (LM5164, fsw = 300kHz, D = 0.5006)
*    L = 22uH (DCR = 50mOhm), C_cer = 2x22uF (44uF, ESR = 5mOhm),
*    C_bulk = 100uF electrolytic (ESR = 150mOhm, damps LC resonance)
*    Base load = 200mA + 80mA (+5V_ana) = 280mA; +60mA relay step at 400us
*    Exact valley IC = 0.28 - 0.4545 = -0.1745A avoids t=0 startup ring.
*---------------------------------------------------------------------
Vsw12   sw12   0      PULSE(0 24.0 0 10n 10n 1.6586u 3.3333u)
Rl12    sw12   l12_i  50m
L12     l12_i  v12    22u   IC=-0.1745
C12_cer v12    c12_e  44u   IC=12.0
R12_esr c12_e  0      5m
C12_blk v12    c12_b  100u  IC=12.0
R12_blk c12_b  0      150m
Ild12   v12    0      DC 0.20
Irel    v12    0      PULSE(0 0.060 500u 5u 5u 2m 5m)

*---------------------------------------------------------------------
* 2) 12V -> 5V Digital Buck Output Stage (MP2315, fsw = 500kHz, D = 0.4170)
*    L = 10uH (DCR = 40mOhm), C_cer = 3x22uF (66uF, ESR = 4mOhm),
*    C_bulk = 47uF (ESR = 150mOhm, damps LC resonance & OLED load steps)
*    Load = 100mA (MCU + OLED + logic)
*---------------------------------------------------------------------
Vsw5    sw5    0      PULSE(0 12.0 0 5n 5n 0.829u 2.000u)
Rl5     sw5    l5_i   40m
L5      l5_i   v5d    10u   IC=-0.1919
C5_cer  v5d    c5_e   66u   IC=5.0
R5_esr  c5_e   0      4m
C5_blk  v5d    c5_b   47u   IC=5.0
R5_blk  c5_b   0      150m
Ild5d   v5d    0      DC 0.10

*---------------------------------------------------------------------
* 3) 5V_dig -> 3.3V Low-Noise LDO (TPS7A2033)
*    Conservative HF PSRR = 50 dB (attenuation = 3.16e-3) + 4.7uF out cap
*---------------------------------------------------------------------
B_ldo33 ldo33_i 0     V = 3.3 + (v(v5d) - 5.0) * 3.16e-3
R_ldo33 ldo33_i v3v3  0.2
C_ldo33 v3v3    0     4.7u  IC=3.3
Ild33   v3v3    0     DC 0.08

*---------------------------------------------------------------------
* 4) 12V -> +5V Analog LDO (ADP7118-5.0) + pre-RC filter (2.2R + 10uF)
*    ADP7118 datasheet PSRR @ 300kHz >= 55 dB (attenuation = 1.78e-3)
*    Load = 80mA (OPA1656 + PGA2311 + LM27761 input)
*---------------------------------------------------------------------
R_pre5a v12     v12_f 2.2
C_pre5a v12_f   0     10u   IC=11.82
B_ldo5a ldo5a_i 0     V = 5.0 + (v(v12_f) - 11.82) * 1.78e-3
R_ldo5a ldo5a_i v5a   0.15
C_ldo5a v5a     0     10u   IC=5.0
Ild5a   v5a     0     DC 0.08

*---------------------------------------------------------------------
* 5) +5V_ana -> -5V Analog (LM27761 @ 2MHz charge pump + internal LDO)
*    Conservative charge-pump ripple after internal LDO: ~2mVpp @ 2MHz
*    plus ferrite bead (approx 1uH + 0.3R) + 10uF ceramic post-filter
*    Load = 35mA (OPA1656 + PGA2311 negative rail)
*---------------------------------------------------------------------
V_cp_n  vm5_raw 0     DC -5.0 SIN(0 1m 2Meg)
B_cp_ps vm5_in  0     V = v(vm5_raw) - (v(v5a) - 5.0) * 5.6e-3
R_fb_n  vm5_in  fb_n  1.0
L_fb_n  fb_n    vm5a  1.0u  IC=-0.035
C_m5a   vm5a    0     10u   IC=-5.0
Ildm5a  vm5a    0     DC -0.035

.control
set noaskquit

* Run 800us with 50ns step (resolves 2MHz charge pump & 300/500kHz bucks)
* Steady-state ripple window: 400us..480us (before 500us relay load step)
* Transient droop window:     500us..750us (after 500us relay load step)
tran 50n 800u 0 50n uic

meas tran v12_avg  AVG v(v12)  FROM=400u TO=480u
meas tran v12_rip  PP  v(v12)  FROM=400u TO=480u
meas tran v12_min  MIN v(v12)  FROM=500u TO=750u
let v12_droop = v12_avg - v12_min

meas tran v5d_rip  PP  v(v5d)  FROM=400u TO=480u
meas tran v33_rip  PP  v(v3v3) FROM=400u TO=480u
meas tran v5a_rip  PP  v(v5a)  FROM=400u TO=480u
meas tran vm5_rip  PP  v(vm5a) FROM=400u TO=480u

let v12_rip_mv = v12_rip * 1e3
let v12_drp_mv = v12_droop * 1e3
let v5d_rip_mv = v5d_rip * 1e3
let v33_rip_mv = v33_rip * 1e3
let v5a_rip_mv = v5a_rip * 1e3
let vm5_rip_mv = vm5_rip * 1e3

echo "=== ECA-1 Auxiliary Power Ripple & Transient Summary ==="
echo "12V buck ripple    : $&v12_rip_mv mVpp (gate < 20.0 mVpp)"
echo "12V relay droop    : $&v12_drp_mv mV   (gate < 240.0 mV)"
echo "5V digital ripple  : $&v5d_rip_mv mVpp (gate < 5.0 mVpp)"
echo "3.3V LDO ripple    : $&v33_rip_mv mVpp (gate < 3.0 mVpp)"
echo "+5V analog ripple  : $&v5a_rip_mv mVpp (gate < 1.0 mVpp)"
echo "-5V analog ripple  : $&vm5_rip_mv mVpp (gate < 1.0 mVpp)"

let fail = 0
if (v12_rip_mv >= 20.0)
  echo "FAIL: 12V ripple >= 20 mVpp ($&v12_rip_mv mVpp)"
  let fail = 1
end
if (v12_drp_mv >= 240.0)
  echo "FAIL: 12V relay turn-on droop >= 240 mV ($&v12_drp_mv mV)"
  let fail = 1
end
if (v5d_rip_mv >= 5.0)
  echo "FAIL: 5V digital ripple >= 5 mVpp ($&v5d_rip_mv mVpp)"
  let fail = 1
end
if (v33_rip_mv >= 3.0)
  echo "FAIL: 3.3V ripple >= 3 mVpp ($&v33_rip_mv mVpp)"
  let fail = 1
end
if (v5a_rip_mv >= 1.0)
  echo "FAIL: +5V analog ripple >= 1 mVpp ($&v5a_rip_mv mVpp)"
  let fail = 1
end
if (vm5_rip_mv >= 1.0)
  echo "FAIL: -5V analog ripple >= 1 mVpp ($&vm5_rip_mv mVpp)"
  let fail = 1
end

if (fail > 0)
  quit 1
end
echo "PASS: Auxiliary power tree meets all Phase 1 ripple & transient gates."
quit 0
.endc
.end
