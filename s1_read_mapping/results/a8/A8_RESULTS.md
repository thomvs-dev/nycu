# A8: cycle-level subarray model of the early-reject near-memory filter (2026-12-05)
Code: `src/a8_subarray_model.py` (FILTER=sys3e|u1e, DELAY=zero|sdf). Outputs: `a8_chr21_10000_<filter>_<delay>.json`,
`cand_chr21_10000.npz` (candidate positions, rows processed, accept).
Labels: [sim] this project's simulation; [lit] cited; [assumed].

## Set-up
- Workload [sim]: chr21 (ACGT segments, 38.0 Mbp), 10,000 simulated 150 bp reads (0.2% error, seed 5), k15/w10
  minimizer candidates: 387,764 candidates (38.8/read), 3.79% accepted, mean rows processed 33.4 (work fraction 0.223,
  same as the 1,000-read run).
- Architecture: reference stored 2-bit packed in one subarray; N filters at the subarray edge share one port; candidates
  location-sorted per batch; each filter fetches reference words on demand with one word of prefetch and stops at its
  early-reject row; port is FR-FCFS (row hits first). Read bases stream from a local buffer.
- Filter energy: post-route gate level per processed row (A7b); `bwf_sys3e` holds a slot for s + 4 rows at 2 x 1.1 ns.
- Memories: SRAM 64 b words, 1 ns, 0.16 pJ/b (Horowitz ISSCC 2014) to 0.954 pJ/b (Li et al., DATE 2021, Table I) [lit];
  RRAM 64 b, 5 ns, 2 pJ/b (DATE 2021 Table I) [lit]; DRAM 1 KB row, 909 pJ per activate + precharge, 1.51 pJ/b pre-GSA
  movement (O'Connor et al., MICRO 2017, Table 3) [lit], low end 0.30 pJ/b local lines only, 256 b column 2 ns, tRC 45 ns
  [assumed].

## Energy per candidate, filter + data, systolic filter, chr21 [sim + lit]
| Memory | Early reject, SDF (zero-delay) | No early reject, SDF | Ratio |
|---|---|---|---|
| SRAM | 0.25-0.36 nJ (0.19-0.30) | 0.72-1.01 nJ | 2.8-2.9x |
| RRAM | 0.51 nJ (0.45) | 1.40 nJ | 2.8x |
| DRAM, batch 10,000 reads (0.047 activates / cand) | 0.37-0.77 nJ (0.31-0.71) | 0.87-1.55 nJ | 2.0-2.3x |
| DRAM, batch 1,000 reads (0.32 act / cand) | 0.62-1.02 nJ | 1.12-1.80 nJ | 1.8x |
| DRAM, batch 100 reads (0.80 act / cand) | 1.05-1.46 nJ | 1.55-2.24 nJ | 1.5x |
Reference words per candidate: 2.2 of 5.8 (64 b), 1.3 of 2.2 (256 b). DRAM "no early reject" reuses the early-reject
activation count (approximation). Batch 10,000 reads on chr21 is the candidate density of ~0.8 M reads on the whole genome.
For comparison: DART-PIM in-memory filter 37-46 nJ per run [lit, A3]; the same in-memory filter would now need about
2.8x less energy per switching event to break even (A5 lines scale with the digital energy).

## Throughput per subarray, systolic filter (candidates per us) [sim]
| Filters per port | 1 | 4 | 16 | 64 |
|---|---|---|---|---|
| SRAM | 24 | 96 | 372 | 455 (port-bound) |
| RRAM | 23 | 81 | 91 (port-bound) | 91 |
| DRAM, batch 10,000 | 23 | 80 | 201 | 269 |
One systolic filter without early reject does 5.8 candidates/us; with it 24 (4.1x).
So a subarray port feeds ~16-32 filters (SRAM), ~4 (RRAM) or ~8-16 (DRAM).

## Limits
- One subarray, one port, no bank-level contention or refresh; DRAM timings simplified (tRC per row miss).
- Memory energies are literature numbers, not our own SRAM/RRAM/DRAM circuits.
- Read delivery is a flat 0.16 pJ/b from a local buffer; read routing to buckets (DART-PIM's 0.20 nJ per candidate)
  is not included on either side.
