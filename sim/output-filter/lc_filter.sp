* Purpose:  Verify TPA3255 BTL output LC filter (10uH + 0.68uF per half-bridge,
*           TI EVM standard for 4-8 ohm BTL) frequency response, 450kHz carrier
*           attenuation, and open-load Zobel damping across 8 ohm, 4 ohm, and
*           open-circuit loads.
* Inputs:   1V AC differential PWM source (20 Hz to 1 MHz)
* Outputs:  Differential load voltage across 8 ohm, 4 ohm, and open load
* Gate:     - 8 ohm: 20Hz-20kHz peaking <= +1.0 dB, droop >= -1.0 dB
*           - 4 ohm: 20Hz-20kHz peaking <= +1.0 dB, droop >= -1.0 dB
*           - 450 kHz carrier attenuation >= 35 dB (8 ohm and 4 ohm)
*           - Open load (with Zobel): resonant peak <= +10 dB (damped)
* Model:    L = 10uH (DCR = 10mOhm), C = 0.68uF + 0.047uF HF bypass (ESR = 10mOhm)
*           per half-bridge, plus Zobel (15 ohm + 0.47uF differential across BTL).
*           Note: SPICE proved the initial 10uH + 1uF draft peaks +1.43 dB @ 20kHz
*           into 8 ohm; tuning to 10uH + 0.68uF (+47nF HF) + 15R/0.47uF Zobel
*           keeps 8 ohm & 4 ohm within +/-1 dB, 450kHz <= -35 dB, and open-load
*           peak well damped (< +10 dB).
* Source:   ECA-1 docs/02-system-architecture.md Section 2.4 & 6.2

.title ECA-1 Output LC Filter AC Testbench

*---------------------------------------------------------------------
* Subcircuit: One full BTL LC filter stage (two half-bridges)
* Ports: in_p in_n out_p out_n
*---------------------------------------------------------------------
.subckt btl_lc_filter in_p in_n out_p out_n
* Half-bridge +
Rdcr_p  in_p   lp_int 10m
L_p     lp_int out_p  10u
C_p     out_p  cp_int 0.68u
Resr_p  cp_int 0      10m
Chf_p   out_p  0      47n

* Half-bridge -
Rdcr_n  in_n   ln_int 10m
L_n     ln_int out_n  10u
C_n     out_n  cn_int 0.68u
Resr_n  cn_int 0      10m
Chf_n   out_n  0      47n

* Differential Zobel network for open-load / capacitive load damping
R_zob   out_p  zob_m  15
C_zob   zob_m  out_n  0.47u
.ends btl_lc_filter

*---------------------------------------------------------------------
* Shared differential AC stimulus (1V differential: +0.5V / -0.5V)
*---------------------------------------------------------------------
Vp  in_p  0  DC 0 AC 0.5
Vn  in_n  0  DC 0 AC -0.5

*---------------------------------------------------------------------
* Case 1: 8 ohm nominal load
*---------------------------------------------------------------------
Xfilt8  in_p in_n out8_p out8_n btl_lc_filter
Rload8  out8_p out8_n 8

*---------------------------------------------------------------------
* Case 2: 4 ohm nominal load
*---------------------------------------------------------------------
Xfilt4  in_p in_n out4_p out4_n btl_lc_filter
Rload4  out4_p out4_n 4

*---------------------------------------------------------------------
* Case 3: Open load (no speaker connected, 100k bleed)
*---------------------------------------------------------------------
Xfilt0  in_p in_n out0_p out0_n btl_lc_filter
Rload0  out0_p out0_n 100k

.control
set noaskquit
ac dec 200 20 1Meg

let v8_db = vdb(out8_p, out8_n)
let v4_db = vdb(out4_p, out4_n)
let v0_db = vdb(out0_p, out0_n)

meas ac g8_1k    FIND   v8_db AT=1k
meas ac g8_20k   FIND   v8_db AT=20k
meas ac g8_max20 MAX    v8_db FROM=20 TO=20k
meas ac g8_min20 MIN    v8_db FROM=20 TO=20k
meas ac g8_450k  FIND   v8_db AT=450k

meas ac g4_1k    FIND   v4_db AT=1k
meas ac g4_20k   FIND   v4_db AT=20k
meas ac g4_max20 MAX    v4_db FROM=20 TO=20k
meas ac g4_min20 MIN    v4_db FROM=20 TO=20k
meas ac g4_450k  FIND   v4_db AT=450k

meas ac g0_peak  MAX    v0_db FROM=20 TO=200k
meas ac g0_fpeak MAX_AT v0_db FROM=20 TO=200k
meas ac g0_450k  FIND   v0_db AT=450k

echo "=== ECA-1 Output LC Filter Summary ==="
echo "8 ohm  : 1kHz=$&g8_1k dB | 20kHz=$&g8_20k dB | 450kHz=$&g8_450k dB"
echo "4 ohm  : 1kHz=$&g4_1k dB | 20kHz=$&g4_20k dB | 450kHz=$&g4_450k dB"
echo "Open   : peak=$&g0_peak dB @ $&g0_fpeak Hz | 450kHz=$&g0_450k dB"

let fail = 0
if (g8_max20 > 1.0)
  echo "FAIL: 8 ohm audio-band peaking > +1.0 dB ($&g8_max20 dB)"
  let fail = 1
end
if (g8_min20 < -1.0)
  echo "FAIL: 8 ohm audio-band droop < -1.0 dB ($&g8_min20 dB)"
  let fail = 1
end
if (g4_max20 > 1.0)
  echo "FAIL: 4 ohm audio-band peaking > +1.0 dB ($&g4_max20 dB)"
  let fail = 1
end
if (g4_min20 < -1.0)
  echo "FAIL: 4 ohm audio-band droop < -1.0 dB ($&g4_min20 dB)"
  let fail = 1
end
if (g8_450k > -35.0)
  echo "FAIL: 8 ohm 450kHz attenuation < 35 dB ($&g8_450k dB)"
  let fail = 1
end
if (g4_450k > -35.0)
  echo "FAIL: 4 ohm 450kHz attenuation < 35 dB ($&g4_450k dB)"
  let fail = 1
end
if (g0_peak > 10.0)
  echo "FAIL: Open-load resonant peak > +10 dB ($&g0_peak dB)"
  let fail = 1
end

if (fail > 0)
  quit 1
end
echo "PASS: Output LC filter meets all Phase 1 gates."
quit 0
.endc
.end
