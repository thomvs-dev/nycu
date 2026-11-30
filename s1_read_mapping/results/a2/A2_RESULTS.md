# Phase 11 A2 / A2b: digital CMOS baseline for the S1 filter (2026-11-30)

All numbers [simulated] unless labelled. Code: `rtl/bwf_filter.v`, `rtl/bwf_tops.v`, `rtl/tb_bwf.v`,
`rtl/make_vectors.py`, `rtl/orfs/make_designs.sh`, `rtl/orfs/gl_power.py`, `rtl/orfs/add_specify.py`.

## Summary
1. **The same banded edit-distance filter in standard cells is exact and small.** Row-serial RTL (one 13-cell band row
   per clock, 151 cycles per candidate) matches the integer reference on 6,400 vectors (global and free-end, U = 1, 3, 5,
   10); the routed Nangate45 and ASAP7 netlists match it on 300 real B. fragilis candidate windows (0 mismatches,
   zero-delay and SDF-timed).
2. **Energy per filter run, real candidate windows, logic only (no data fetch):** Nangate45 449 pJ (no glitches) to
   1,124 pJ (SDF-timed with routed delays); ASAP7 102 pJ (no glitches). Unrolling 10 rows per clock does not lower energy
   (Nangate45 620 pJ, ASAP7 87 pJ) and multiplies glitching.
3. **Break-even for in-memory logic:** the S1 in-memory filter evaluates 431,521 NOR gates per candidate. To match
   the digital filter's logic energy, one MAGIC NOR evaluation (including its initialisation) must cost at most
   **~1.0-2.6 fJ against a 45 nm filter and ~0.24 fJ against a 7 nm filter** [derived], before any protection
   (x1.12-3.11 gates) and before the digital side pays for fetching the read and reference window. A3 has to show
   whether any stateful-logic technology is near that range; if not, the in-memory case rests entirely on data
   movement, which A3/A5 must then quantify on both sides.
4. **The ripple design glitches heavily**, so its energy is only bracketed: zero-delay is a lower bound; SDF-timed
   gate-level simulation gives 2.5x more on Nangate45 U = 1 and 20-24x more on ASAP7 U = 1 and Nangate45 U = 10, where
   single nets toggle ~60 times per cycle. Event-driven simulation overstates such glitch storms, and the ASAP7 timed
   figure (2.2 nJ, above the 45 nm design) is not credible.
5. **A2b, glitch-free systolic filter (section 6):** same function, exact, 6-7x the throughput per area of the row
   design, but not lower energy: the systolic array needs 253 flops instead of 89, and register + clock energy offsets
   the glitches it removes. Nangate45 SDF-timed **968 pJ per run** (row design 1,124 pJ), zero-delay 696 pJ; ASAP7
   zero-delay 226 pJ, timed ~340 pJ (approximate, see 6). **Credible strongest-baseline energy: about 0.97-1.1 nJ per
   filter run at 45 nm and about 0.23-0.34 nJ at 7 nm**; the row design's zero-delay figures (449 / 102 pJ) are a
   glitch-free idealisation that no design built here reaches. Break-even energy per in-memory NOR, using the timed
   45 nm figure: **~2.2-2.6 fJ (45 nm), ~0.5-0.8 fJ (7 nm)**; the 0.24-1.0 fJ values are the idealised floor.

## 1. Design
`bwf_filter` computes exactly the S1 netlist function (src/netlist.py, "minfirst" cell):
D(i,j) = min(sat(D(i-1,j-1) + mm), sat_inc(min(D(i-1,j), D(i,j-1)))), band +-6, 4-bit saturating, accept <= 6;
global (SEMI = 0) or free start + free end over a 156 bp window (SEMI = 1, the real-read filter, 431,521 NOR gates in
S1). Architecture: one band row of 13 cells per clock (U rows with parameter U), previous row and a 13-base reference
window in registers, read and reference bases streamed in (U each per clock), final 13-input min operand-isolated so
it toggles only once per candidate. Cycles per candidate: 1 + 150/U (151 at U = 1, 16 at U = 10).

Verification: `make_vectors.py` writes vectors from the S1 instance generators (true hits 0-2, 5-6, 6 edits, near decoys
7-10 and 7 edits, random; 15% indels) and from real B. fragilis candidate windows (k15/w10 seeding, 0.2% reads), each
with the integer-reference distance. RTL: 0 mismatches on synth_global (1,200), synth_semi (1,200) and real_semi
(2,000) at U = 1, 3, 5, 10. Routed netlists: 0 mismatches on 300 real windows (U = 1) and 60 (U = 10), zero-delay and
SDF-timed (ASAP7 SDF after the unit fix below).

## 2. Flow
Toolchain installed for this run (the Phase 6 build was in an earlier workspace): OpenROAD f12e2f47 (March 2022) and
Yosys 0.38 from the litex-hub conda channel, ORFS 905c1bc (28 March 2022, the ORFS commit closest to that OpenROAD;
current ORFS needs a newer OpenROAD and the March 2024 conda build needs Boost 1.73, no longer on conda-forge),
OpenSTA built from source (parallaxsw, 2026-11-23) for VCD power and SDF, Icarus Verilog 13.0-dev.
Platforms: Nangate45 (typical) and ASAP7 (RVT TT, 2022 ORFS libraries; flops are DFFLQN on an inverted clock, as in
that ORFS version). CORE_UTILIZATION 40%, ABC area mapping, input/output delay 5% of the period (inputs come from
registers in the same clock domain). Timing from current OpenSTA with routed SPEF; the 2022 flow's own report agreed on
Nangate45 but understated ASAP7 paths by ~10% (5.02 vs 5.57 ns).

Power: gate-level simulation of the routed netlist (6_final.v) with cell models generated from the Liberty files,
VCD of all top-level nets, OpenSTA `read_vcd` + routed SPEF + `report_power`. Two delay modes: zero-delay (no
glitches) and SDF back-annotation of routed cell delays (OpenSTA `write_sdf`; specify paths added to the cell models;
the SDF's (min::max) triplets get a typical value, and ps SDF files are rewritten in ns because Icarus mis-scales
them; flop clock-to-Q delays included; interconnect delays, all below 1 ps, not annotated). Energy per run =
P x T_clk x cycles per run, at a clock period slightly above the critical path (needed for the timed simulation).

## 3. Results
| Platform | Design | Area (post-CTS) | Critical path | Cycles/run | Runs/s per unit | Runs/s per mm² | E/run zero-delay | E/run SDF-timed |
|---|---|---|---|---|---|---|---|---|
| Nangate45 | U = 1 | 2,974 µm² | 7.53 ns (133 MHz) | 151 | 0.88 M | 0.30 G | **449 pJ** | 1,124 pJ |
| Nangate45 | U = 10 | 20,440 µm² | 19.64 ns (51 MHz) | 16 | 3.18 M | 0.16 G | **620 pJ** | 14,671 pJ (20 vectors) |
| ASAP7 | U = 1 | 262 µm² | 5.57 ns (180 MHz) | 151 | 1.19 M | 4.5 G | **102 pJ** | 2,155 pJ (60 vectors; not credible, see Summary 4) |
| ASAP7 | U = 10 | 1,603 µm² | 13.5 ns (74 MHz) | 16 | 4.63 M | 2.9 G | **87 pJ** | not completed (timed simulation stopped after 590 MB of glitch events) |

Power breakdown, U = 1 zero-delay: Nangate45 sequential 0.094 mW, combinational 0.241 mW, clock 0.051 mW,
leakage 0.078 mW of 0.386 mW total (leakage ~20% of energy at 45 nm); ASAP7 sequential 0.034 mW, combinational
0.050 mW, clock 0.035 mW, leakage < 0.001 mW of 0.119 mW. Per DP cell (1,908 cells per candidate): 0.24 pJ
(Nangate45) and 0.053 pJ (ASAP7), zero-delay.

ASAP7 fmax is conservative: the 2022 ASAP7 libraries and flow give only ~1.4x the Nangate45 speed on this logic.
Area is post-CTS standard-cell area before filler insertion.

## 4. Comparison hooks for A3/A5 [derived]
- Break-even energy per in-memory NOR evaluation (filter only, unprotected, 431,521 gates): Nangate45 1.04 fJ
  (zero-delay) to 2.61 fJ (SDF-timed); ASAP7 0.24 fJ (zero-delay). With protection the bar drops by the gate factor:
  last-10 TMR 1.12x, check 1.44x, check + last-10 TMR 1.56x, full TMR 3.11x (e.g. 0.67-1.67 fJ at 45 nm with the check).
- Not included on the digital side: fetching the read (300 bits) and the reference window (312 bits) per candidate,
  seeding, and verification. The in-memory side's case in DART-PIM is that references never leave the array; A3/A5
  must put the digital fetch cost (on-chip SRAM vs DRAM) next to the in-memory init/write/read costs.
- Throughput density: 0.16-0.30 G runs/s/mm² (45 nm) and 2.9-4.5 G runs/s/mm² (7 nm) per filter unit [simulated].
  In-memory throughput = parallel crossbar rows / (NOR cycles per instance x cycle time) is A3's job.

## 5. Caveats and open items
1. Glitch energy of the row design is bracketed, not pinned (see Summary 4); the systolic design (section 6) gives
   the credible timed number at 45 nm.
2. Toolchain is from 2022 (OpenROAD/ORFS), with current OpenSTA for timing and power. Phase 6 used ORFS 26Q3; numbers
   are not cross-checked against that flow.
3. ASAP7 libraries are the 2022 ORFS versions; ASAP7 is a predictive PDK (no silicon).
4. Only the filter was synthesised; the affine stage (optional in the plan) was not.
5. Activity from 300 (U = 1) and 60 (U = 10) real candidate windows; timed runs on 20-60 windows.

## 6. A2b: glitch-free systolic filter (2026-11-30)
`rtl/bwf_systolic.v`: K = 13 PEs, one per band diagonal; cell (i, j) computed by PE j - i + W at cycle base + i + j
from registered values only (own value two cycles back = diagonal, neighbours' values one cycle back = up / left).
Two candidates interleaved on alternate cycles, so every PE does useful work each cycle. Read entries (base, min(i,7),
last-row flag) shift up the PEs, reference bases shift down; row-0 and column-0 boundaries come from the min(i,7)
tag; the last-row minimum travels along a min chain. One candidate per N = L + W = 156 cycles. Free start and free
end only (the real-read filter). Stimulus from `rtl/make_systolic_stim.py`; testbench `rtl/tb_systolic.v`.
RTL: 0 mismatches on 3,200 vectors (1,200 synthetic, 2,000 real windows). Routed Nangate45 netlist: 0 mismatches on
300 real windows, zero-delay and SDF-timed.

| Platform | Area (post-CTS) | Clock (met) | Cycles/run | Runs/s per unit | Runs/s per mm² | E/run zero-delay | E/run SDF-timed |
|---|---|---|---|---|---|---|---|
| Nangate45 | 3,116 µm² | 1.1 ns (909 MHz; path 1.06 ns) | 156 (159 with fill/drain) | 5.8 M | 1.9 G | 696 pJ | **968 pJ** |
| ASAP7 | 278 µm² | 750 ps (1.33 GHz) | 156 (159) | 8.5 M | 31 G | 226 pJ | ~342 pJ (74 of 300 mismatches) |

Energy breakdown per run, Nangate45 [simulated]: systolic zero-delay = sequential 316 + combinational 271 + clock 110
(+ leakage 12) pJ; timed: combinational 538 pJ (glitch ratio 1.39 on the whole design). Row design zero-delay =
110 + 280 + 59 (+ 91) pJ, timed combinational 944 pJ. Flops: 253 (systolic) vs 89 (row).

ASAP7 timed simulation: 25% of candidates mismatch although OpenSTA (with routed SPEF) reports setup and hold met
(hold re-closed with HOLD_SLACK_MARGIN = 30 ps: +12.6 ps). The likely cause is the simulation, not the netlist:
Icarus applies cell delays but not the ASAP7 interconnect delays (up to 145 ps; 264 nets above 5 ps), so short
register-to-register paths race; `-ginterconnect` made it worse (48 of 60). The ASAP7 timed energy is therefore
approximate (zero-delay x ~1.5, close to the clean Nangate45 ratio of 1.39). Nangate45 interconnect delays are below
1 ps and its timed runs are clean.

Which design is "strongest" depends on the metric: for energy per run the row design is as good or better at both
nodes once glitches are counted (968 vs 1,124 pJ at 45 nm timed; ASAP7 row zero-delay 102 pJ is the lowest number but
unreachable with that ripple); for throughput per area the systolic design is 6-7x better. The in-memory comparison
(A3/A5) should use the systolic timed energy as the credible digital figure and the row zero-delay energy as an
optimistic digital floor.

Note on `power/log_u1.txt`: its ASAP7 U = 1 SDF line (430 mismatches) is from the run before the ps-to-ns SDF fix and
is superseded by the 60-vector run in `log_u10.txt` / `power_asap7_bwf_u1.json` (0 mismatches).

`power_sys/log.txt` holds the ASAP7 systolic run before the hold re-closure (35 mismatches); the final ASAP7 numbers
(after HOLD_SLACK_MARGIN = 30) are in `power_sys/power_asap7_bwf_sys.json` (zero-delay 226 pJ, timed 342 pJ, 74 mismatches).
