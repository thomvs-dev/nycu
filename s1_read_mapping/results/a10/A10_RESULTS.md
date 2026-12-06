# A10: end-to-end comparison with DART-PIM on the human genome (2026-12-06)
Code: `src/get_hg38_chr.py` (GRCh38 chr1, chr2 from the Broad hg38 FASTA, ACGT segments >= 1 kb),
`src/a8_subarray_model.py` (now with chunked minimizers in `src/realreads.py`), `src/a10_end_to_end.py`.
Output: `end_to_end.json`.

## Scaling with genome size [sim, 0.2% read error, k15/w10 minimizers, max 50 hits per seed]
| Reference | Size | Reads | Candidates/read | Accepted | Filter work | E/cand RRAM | E/cand SRAM |
|---|---|---|---|---|---|---|---|
| chr21 | 38 Mbp | 10,000 | 38.8 | 3.8% | 0.223 | 0.51 nJ | 0.25-0.36 nJ |
| chr1 | 230 Mbp | 3,000 | 68.5 | 2.6% | 0.182 | 0.45 nJ | 0.21-0.31 nJ |
| chr1 + chr2 | 471 Mbp | 3,000 | 93.3 | 1.6% | 0.157 | 0.41 nJ | 0.19-0.28 nJ |
Work falls by 0.018 per doubling of the reference; a log fit gives ~0.11 for the whole genome [derived]; we use the
chr1+chr2 value (conservative). DRAM activations depend on reads per Mbp per batch: 0.047 per candidate at 263 reads/Mbp
(chr21, 10k), 0.48 at 6.4 reads/Mbp (chr1+chr2, 3k).

## Per read at DART-PIM's workload (389 M reads, ~1,000 candidates per read) [derived from sim + lit]
| | Filter | Read transfer | Verification / alignment | Total per read | 389 M reads |
|---|---|---|---|---|---|
| This design, reference in RRAM (DART-PIM's memory) | 0.41 uJ | 0.20 uJ | 0.14 uJ (16 exact host verifications) | 0.75 uJ | 0.29 kJ |
| This design, reference in SRAM buffers | 0.28 uJ | 0.20 uJ | 0.14 uJ | 0.62 uJ | 0.24 kJ |
| DART-PIM (90 fJ, x1.25-1.86 control) | 57-85 uJ | 0.20 uJ | 3.0 uJ (in-memory affine) | 61-89 uJ | 24-35 kJ |
Check: our DART-PIM reconstruction (61-89 uJ) matches its own system model (53-90 uJ per read).
Ratio: 81-118x (RRAM), 97-142x (SRAM). Read transfer (0.20 uJ, DART-PIM's figure) is charged to both sides.

## Lost and wrong mappings
- This design: the decision is exact (0 mismatches, 0 wrong rejections on 5,500 RTL and 4,000 gate-level vectors), so
  mappings equal the fault-free filter + exact verification. At 0.72-0.84 V (k <= 1.65) no wrong decision was seen in
  4,000 gate-level candidates (1,288 accepted) [sim].
- In-memory filter (S1 netlists, chr21, exact host verification): 0 / 50 / 175 / 1,200 / 10,075 ppm lost reads at
  gate error 1e-6 / 3e-6 / 1e-5 / 3e-5 / 1e-4 [sim, A5]; with the aligner also in memory, 500-550 ppm silent wrong
  mappings already at 1e-6 [sim, S1].
