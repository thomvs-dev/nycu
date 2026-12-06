# A9: faults, timing errors and sensitivity of the early-reject filter (2026-12-06)
Code: `rtl/orfs/timing_err.py` (+ `rtl/tb_systolic_early.v` decision counters), `src/a9_fault_early.py`,
`src/a9_sensitivity.py`. Outputs: `timing_err_bwf_sys3e_1.1.json`, `semi/`, `slow/`, `fault_early_*.json`,
`sensitivity_chr21_1000.json`. Labels: [sim] this project's simulation; [derived]; [lit].

## 1. Timing errors from the routed netlist [sim]
Model: every delay of the post-route SDF of `bwf_sys3e` (cells, wires, clock tree) multiplied by k, gate-level
simulation at a fixed clock, so late paths are sampled stale at the clock edge. k stands for a lower supply.
Not modelled: setup/hold metastability, per-path voltage sensitivity, PVT variation.

| Clock | Vectors | First wrong decision | Kinds of error at k up to 2.3 |
|---|---|---|---|
| 1.1 ns (909 MHz) | chr21 2,000 (75 accepted) | k = 1.68 (1 false reject); none at k <= 1.65 | false rejects of accepted candidates in the output min chain; false accepts from k = 2.3; kill flag never wrong |
| 1.1 ns | B. fragilis 2,000 (1,213 accepted) | none up to k = 1.9; distance errors without decision change at 2.0 | 3 false accepts at 2.3 |
| 5.06 ns (iso-throughput with the filter without early rejection) | chr21 2,000 | k = 8.0; none at k <= 7.5 | false rejects in the output path |
STA critical path is 0.88 ns (k = 1.25 by STA); real paths sensitised by the data leave ~1.3x more margin.
Voltage for k [derived, alpha-power law, Vth 0.35-0.45 V, alpha 1.3-1.5, nominal 1.1 V]: k = 1.65 -> 0.72-0.84 V
(dynamic energy x0.43-0.58, i.e. ~85-116 pJ per candidate SDF at the same 909 MHz); k = 7.5 -> 0.43-0.56 V (below
the characterised library; not claimed).

## 2. Register faults with and without early rejection [sim, integer model, 3-bit cells]
One random bit of a band-cell register flips with probability p per evaluation; same fault field for both filters.
chr21 1,000 reads (38,954 candidates, 1,464 accepted, 1,002 true hits accepted), two seeds summed:

| p per cell | Full filter: false rejects (true hits) / false accepts | Early reject: false rejects (true hits) / false accepts |
|---|---|---|
| 1e-5 | 0 (0) / 55 | 0 (0) / 0 |
| 1e-4 | 4 (0) / 508 | 4 (0) / 7 |
| 1e-3 | 18 (1) / 4,683 | 20 (1) / 43 |
| 1e-2 | 34 (9) / 35,399 | 104 (29) / 490 |
B. fragilis 3,000 reads (5,070 candidates, 3,111 accepted): 1e-4: 0/24 vs 0/0; 1e-3: 5 (2)/178 vs 5 (2)/2;
1e-2: 35 (29)/1,642 vs 92 (81)/12. Early rejection removes 98-100% of fault-caused false accepts (a killed candidate
cannot be revived by a later fault) and adds false rejects only at 1e-2, where one corrupted row can trigger a kill.

## 3. Sensitivity [sim, chr21 1,000 reads]
| Read error | TH | Cand/read | Accept | Work | Filter (SDF) | Filter + SRAM data | Full filter + SRAM |
|---|---|---|---|---|---|---|---|
| 0.2% | 4 | 39.0 | 3.4% | 0.170 | 172 pJ | 192-291 pJ | 668-965 pJ |
| 0.2% | 6 | 39.0 | 3.8% | 0.223 | 218 pJ | 241-353 pJ | 668-965 pJ |
| 1% | 4 | 36.3 | 3.3% | 0.165 | 168 pJ | 188-286 pJ | |
| 1% | 6 | 36.3 | 3.5% | 0.216 | 212 pJ | 234-345 pJ | |
| 2% | 4 | 34.1 | 2.8% | 0.166 | 169 pJ | 188-287 pJ | |
| 2% | 6 | 34.1 | 3.7% | 0.217 | 213 pJ | 236-346 pJ | |
Memory energy per bit x0.5 / x1 / x2 (filter + data per candidate): SRAM 240-296 / 252-363 / 274-498 pJ;
RRAM 370 / 511 / 792 pJ; DRAM (batch 10k reads) 300-502 / 372-774 / 514-1,320 pJ.
Genome size (A10): work fraction 0.223 (chr21, 38 Mbp) -> 0.182 (chr1, 230 Mbp) -> 0.157 (chr1+chr2, 471 Mbp).
