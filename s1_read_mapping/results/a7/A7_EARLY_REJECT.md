# A7: per-candidate early rejection (2026-12-05) [simulated, exact integer filter]
Seeds: reads seed 5, k15/w10 minimizers, 0.2% read error, band +-6, threshold 6.

| Genome | Reads | Candidates/read | Accepted | Stop row of rejected (p50 / p90) | Work fraction, independent PEs | Lockstep groups of 8 / 32 / 64 |
|---|---|---|---|---|---|---|
| B. fragilis | 3,000 | 1.69 | 61.4% | 14 / 29 | 0.662 | not run |
| chr21 | 1,000 | 38.95 | 3.8% | 19 / 58 | 0.223 | 0.586 / 0.886 / 0.973 |

Lockstep = all candidates in a group run until the slowest one finishes (bulk-bitwise SIMD, e.g. a 32-row crossbar).

## A7b: hardware (2026-12-05) [sim: RTL + post-route gate level, ORFS 905c1bc, OpenROAD 2.0_3175, OpenSTA]
RTL: `rtl/bwf_filter.v` (`EARLY`), `rtl/bwf_systolic.v` (`EARLY`, outputs `kill_e`/`kill_o`), tops `bwf_u1e`, `bwf_u10e`,
`bwf_sys3e` in `rtl/bwf_tops.v`; closed-loop controller testbench `rtl/tb_systolic_early.v`; power `rtl/orfs/gl_power.py`.

Systolic kill test: each slot's cells sit on one diagonal parity per cycle; the cells of two consecutive cycles cover
i + j in {T-1, T}, which every monotone band path crosses (a step adds 1 or 2 to i + j), so "all > TH" there proves the
final distance > TH. The controller uses the flag only for W+1 <= T <= 2L-W-4 and starts the next candidate in the
slot's next stream cycle (no flush needed: a new candidate's cells only read its own earlier cells).

Exactness: 0 mismatches and 0 wrong rejections on chr21 2,000, real_semi 20/300/2,000 and synth_semi 1,200 vectors
(RTL), and on 500 chr21 vectors at gate level (zero-delay and SDF).

Energy per candidate, chr21 vectors (accept 3.75%), post-route, 45 nm Nangate45 unless noted:

| Design | Clock | Area | Cycles / cand | Zero-delay | SDF-timed |
|---|---|---|---|---|---|
| 3-bit systolic, no early reject (`bwf_sys3`) | 1.1 ns (slack +0.19) | 2,436 um^2 | 158 | 444 pJ | 564 pJ |
| same hardware with kill logic, flags ignored (`bwf_sys3e`, NOKILL) | 1.1 ns | 2,593 um^2 | 156 | 469 pJ | 608 pJ |
| **3-bit systolic, early reject (`bwf_sys3e`)** | 1.1 ns (slack +0.22) | 2,593 um^2 (+6.4%) | **34** | **145 pJ** | **200 pJ** |
| U=1 row-serial (`bwf_u1`) | 7.7 ns | 3,198 um^2 | 151 | 470 pJ | 2,790 pJ |
| U=1 early reject (`bwf_u1e`) | 7.7 ns | 3,165 um^2 | 30 | 114 pJ | 261 pJ |
| ASAP7 U=1 (`bwf_u1`) | 5.0 ns | 608 um^2 | 151 | 94 pJ | not run |
| ASAP7 U=1 early reject (`bwf_u1e`) | 5.0 ns | 593 um^2 | 30 | 22.6 pJ | not run |

Gate-level vector counts: systolic 500, U=1 zero 500 / SDF 200, ASAP7 300. Systolic: 2.8x (SDF) / 3.1x (zero) less
energy and 4.6x more candidates per second for +6.4% area. The U=1 SDF number without early reject is glitch-dominated
(2.4 mW vs 0.40 mW zero-delay) and should not be used as a baseline; the systolic pair is the fair comparison.
