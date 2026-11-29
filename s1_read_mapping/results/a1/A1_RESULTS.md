# Phase 11 A1: remaining S1 items (2026-11-29)

All numbers [simulated] on this project's netlists unless labelled. Code: `src/affine_param.py`, `src/exp_dartpim.py`,
`src/get_chr21.py`, `src/exp_human.py`, `netlist.py` (check option), `src/exp_check.py`, `src/exp_check_policy.py`,
`src/exp_real_check.py`. Raw outputs in this folder.

## Summary
1. **DART-PIM's own second-stage setting does not change the conclusion.** DART-PIM's "affine" stage uses unit costs
   (gap of length n costs n), so it computes banded edit distance (band +-31, 5 bits, eth 31). On the bacterium at
   1e-5 it gives 220-290 ppm genuinely worse mappings (WFA2-style penalties: 340 ppm). Lost reads fall from 1,440 to
   230 ppm because eth 31 almost never rejects. Full TMR of both stages still needed for <= 20-60 ppm.
2. **Human chr21 makes silent wrong mappings about 15-20x worse.** 39-40 candidates per read (bacterium 1.65).
   With the alignment stage in memory: 500-550 ppm genuinely worse mappings at 1e-6 and 5,350-6,500 ppm at 1e-5
   (bacterium 30 and 340); with 1% read error 750 and 7,800 ppm. With exact host verification (the section 9 design), lost reads stay at 0-250 ppm at 1e-5,
   the same as on the bacterium, and verification rises to 2.0 per read.
3. **A concurrent error-detection check (the logic-level counterpart of ECC) beats full TMR at half its gate cost**
   when exact verification follows the filter. Each DP cell is checked against its diagonal predecessor
   (Dg <= D <= Dg + mismatch, an invariant of edit distance that holds in our banded, saturating netlist); flagged
   candidates whose distance lands at 7-10 are recomputed on the host. Bacterium at 1e-5: 10 ppm lost (unprotected
   200-240, full TMR 50) for 1.44x gates and 0.02 host filter recomputes per read. Data-word ECC alone cannot
   catch these faults: check bits are computed from the already-faulty result.

## 1. DART-PIM second-stage setting (A1.1)
DART-PIM (arXiv 2411.03832v2) [lit]: w_sub = w_ins = w_del = w_op = w_ex = 1; gap cost w_op + w_ex (L - 1), so a gap
of length L costs L; "3-bits per value for linear WF (5-bit for affine WF), setting eth to 6 (31 for affine WF)";
2 eth + 1 cells per row in each of three matrices; 258,620 / 1,308,699 cycles per linear / affine WF; best location =
minimum WF distance per read. With unit costs the three-matrix recurrence equals plain edit distance (checked:
both netlists below give identical outputs on every window).

Netlists (band +-31, 5-bit, free start and end, window 181 bp): one-matrix linear cell 2,528,358 gates;
three-matrix cell (X 1, O 0, E 1) 5,249,324 gates; linear full TMR 7,842,688. For scale: our linear second stage is
1.93x DART-PIM's affine cycle count, close to our filter vs their linear stage (1.67x).

Pipeline as section 10: filter (+-6, accept <= 6), second stage on filter survivors, map to the minimum score <= 31,
tie-aware; 100,000 reads, B. fragilis, faults in both stages (seeds 7/8). CONS1 = host re-score of candidates whose
second-stage score exceeds the filter distance (s <= d holds for every fault-free candidate with d < 15).

| Gate error | Setting | 0.2% reads: lost / **worse** / tie (ppm) | 1% reads: lost / **worse** / tie (ppm) |
|---|---|---|---|
| 1e-6 | WFA2 penalties (section 10) | 30 / **30** / 40 | 600 / **20** / 80 |
| 1e-6 | DART-PIM, linear cell | 10 / **40** / 10 | 340 / **10** / 80 |
| 1e-6 | DART-PIM, three-matrix | 10 / **40** / 60 | 340 / **60** / 70 |
| 1e-5 | WFA2 penalties (section 10) | 1,440 / **340** / 410 | 6,970 / **380** / 510 |
| 1e-5 | DART-PIM, linear cell | 230 / **220** / 300 | 2,780 / **310** / 340 |
| 1e-5 | DART-PIM, three-matrix | 230 / **290** / 360 | 2,780 / **480** / 440 |
| 1e-5 | DART-PIM linear + CONS1 (0.14 host re-scores/read) | 230 / **80** / 70 | 2,780 / **160** / 180 |
| 1e-5 | DART-PIM linear, full TMR both stages | 50 / **20** / 20 | 300 / **60** / 60 |
| 1e-4 | DART-PIM, linear cell | 10,000 / **11,860** / 1,050 | 26,430 / **14,590** / 1,110 |
| 1e-4 | DART-PIM linear, full TMR both stages | 610 / **370** / 420 | 2,520 / **580** / 480 |

Findings: (a) genuinely worse mappings are of the same size in both settings (220-480 ppm at 1e-5), so the section 10
result does not depend on our penalty choice; (b) the three-matrix netlist (2.1x gates) gives about 1.3-1.5x more
worse mappings, roughly in proportion to gates; (c) lost reads in the DART-PIM setting equal the filter-only losses
of section 9 (200-240 ppm) because the second-stage threshold of 31 almost never rejects; (d) the CONS1 bound
(s <= d) is tighter than section 11's affine bound and removes half to two thirds of worse mappings (220 -> 80, 310 -> 160 ppm) for 0.14 host
re-scores per read. Files: `dartpim_e0.002.txt`, `dartpim_e0.01.txt`.

## 2. Human chromosome 21 (A1.2)
Reference: GRCh38 chr21 from nf-core/test-datasets on GitHub (46,709,983 bp, matches GRCh38); N runs removed, 35 ACGT
segments >= 1 kb concatenated (38,037,437 bp; 34 artificial junctions). UCSC, Ensembl and NCBI are not reachable
from the workspace or from Thomas's PC. Same read model, seeding (k15/w10), filter, verification and second stage as
sections 9-11; 20,000 reads per run (100,000 do not fit in 7 GB at 40 candidates per read), two read seeds at 0.2%
read error, one at 1%; fault seeds as before.

Candidates per read: 39.2 / 40.2 (seed 11 / 12; median 9, 99th percentile ~300) vs 1.65 on the bacterium.
Fault-free: 95.1-95.2% correct with exact verification of every candidate, the same with the filter;
4.8-4.9% of reads have an equal-score repeat (bacterium ~0.6-0.8%).

**Section 9 design (filter in memory, exact verification on the host), 0.2% reads, lost reads ppm (two fault seeds; read seed 11 | 12), verifications per read:**
| Gate error | Unprotected | Last-10 TMR | Full TMR |
|---|---|---|---|
| 1e-6 | 0, 0 \| 50, 0; 1.53-1.57 | | |
| 7.6e-6 | 50, 0 \| 50, 200; 1.86 | | |
| 1e-5 | 100, 250 \| 200, 100; 1.99 | 100, 50 \| 100, 100; 1.73 | 100, 0 \| 50, 50; 1.50 |
| 1e-4 | 10,150, 10,000 \| 9,800, 9,500; 7.6 | 9,350, 9,450 \| 8,750, 8,700; 4.7 | 700, 650 \| 600, 600; 2.0 |
(At 20,000 reads one lost read is 50 ppm.) Bacterium for comparison: 200-240 ppm at 1e-5, 10,510-10,620 at 1e-4;
verification 1.04 per read at 1e-5.

**Section 10 design (both stages in memory), 0.2% reads, ppm, read seed 11 | 12:**
| Gate error | Scheme | Lost | **Worse** | Tie | Host re-scores per read |
|---|---|---|---|---|---|
| 1e-6 | none | 0 \| 100 | **500 \| 550** | 600 \| 800 | 0 |
| 1e-6 | CONS-exact | 0 \| 100 | **250 \| 150** | 300 \| 450 | 0.06 |
| 7.6e-6 | none | 900 \| 900 | **3,950 \| 4,200** | 3,800 \| 4,600 | 0 |
| 1e-5 | none | 1,450 \| 800 | **5,350 \| 6,500** | 5,850 \| 5,450 | 0 |
| 1e-5 | CONS-exact | 350 \| 150 | **1,400 \| 2,400** | 3,550 \| 3,800 | 0.57 |
| 1e-5 | ALL-exact (= section 9) | 350 \| 200 | **0 \| 0** | 50 \| 0 | 2.0 |
| 1e-4 | none | 13,100 \| 12,400 | **192,550 \| 194,550** | 11,150 \| 12,600 | 0 |
| 1e-4 | ALL-exact | 9,750 \| 8,450 | **500 \| 250** | 200 \| 300 | 7.7 |

**1% read error, chr21, read seed 11** (fault-free: 38.2 candidates per read, 95.3% correct, 4.5% equal-score repeats):
- Section 9 design, lost reads ppm (two fault seeds): 1e-6 350, 100; 7.6e-6 1,900, 2,450; 1e-5 2,350, 2,600
  (last-10 TMR 1,950, 2,600; full TMR 200, 100); 1e-4 27,400, 27,400 (full TMR 2,300, 1,850). Bacterium at 1% reads:
  240 ppm at 1e-6, 2,530 at 1e-5. Read quality, not genome, sets the loss.
- Section 10 design, lost / **worse** / tie ppm: 1e-6 500 / **750** / 450; 7.6e-6 5,050 / **6,000** / 5,350;
  1e-5 6,050 / **7,800** / 6,100 (CONS-exact 3,450 / **3,900** / 4,450 at 0.49 host re-scores per read; ALL-exact
  1,700 / **0** / 0 at 1.9); 1e-4 26,350 / **216,550** / 11,550. Bacterium at 1% reads: 20 worse at 1e-6, 380 at 1e-5.

Findings: (a) with exact host verification, read loss does not depend on the genome (0-250 ppm at 1e-5 on both);
the cost of more candidates is verification work (2.0 vs 1.04 per read at 1e-5, 7.6 vs 1.10 at 1e-4); (b) with the
alignment decision in memory, genuinely worse mappings grow about 15-20x from bacterium to chr21 (340 -> 5,350-6,500
ppm at 1e-5; 30 -> 500-550 ppm at 1e-6). At 1e-6 they already equal about 17-28% of DART-PIM's whole fault-free
disagreement with BWA-MEM (2,000-3,000 ppm [lit]); at 1e-5 they are about 2-3x that disagreement; (c) the human genome with
~1,000 candidates per read (DART-PIM [lit]) is expected to be worse again [projected; not run]. This replaces the
bracketing argument: the measured trend from 1.65 to 40 candidates per read is now in hand.

## 3. ECC-style protection: concurrent error detection (A1.3)
Why plain ECC does not help: data-word ECC (e.g. diagonal ECC for MAGIC PIM) encodes a value after it is computed;
a faulty NOR output is encoded as a valid codeword. In our fault model every fault is a gate-evaluation fault, so
data ECC catches none of them (it covers storage faults, which are not modelled). The logic-level counterpart is a
code or invariant checked on the computation.

Check: for every DP cell, with Dg = D(i-1, j-1) and an independently recomputed mismatch bit mm', the fault-free
value satisfies D == Dg or (mm' and D == Dg + 1). Verified on the integer reference for 16,000 instances (global and
free start, up to 30% indels, saturation included) and on every real window (166,399 bacterium, 784,481 chr21);
no false flags fault-free. The cell flags are AND-reduced to one flag bit. Checker gates are faulted too.
Gates: 612,990 (1.44x; checker = 30.5% of gates); with last-10-row TMR 664,730 (1.56x).

Single faults (100,000 per class): 27-38% of single faults raise the flag; most of these (26-36%) would have been
masked anyway (the cell value was wrong but the final distance was not). Silent decision flips drop from 1.91% /
2.47% (true 5-6 / near decoy, unprotected) to 0% / 0.002%.

Policies: "all" = recompute every flagged candidate on the host (banded 150 x 13 DP, about 1/13 of a 150 x 170
verification); "band10" = recompute only flagged candidates with 7 <= d <= 10 (flagged candidates at d <= 6 are
verified exactly anyway; random decoys sit at 15).

**Synthetic end-to-end model (section 6: lambda = 0.5, 1,000 random + 10 near candidates, T = 6):**
| Gate error | Netlist | Gates | Lost (ppm) lambda 0.5 / 2 | Verifications/read | Host filter recomputes/read |
|---|---|---|---|---|---|
| 1e-6 | unprotected | 1.00 | 3 / 456 | 1.71 | 0 |
| 1e-6 | full TMR | 3.11 | 0 / 28 | 1.03 | 0 |
| 1e-6 | check, band10 | 1.44 | 0 / 0 | 1.35 | 2.97 |
| 1e-6 | check + last-10 TMR, band10 | 1.56 | 0 / 0 | 1.13 | 2.66 |
| 1e-5 | unprotected | 1.00 | 264 / 4,536 | 7.33 | 0 |
| 1e-5 | last-10 TMR | 1.12 | 106 / 4,246 | 2.31 | 0 |
| 1e-5 | full TMR | 3.11 | 53 / 345 | 1.29 | 0 |
| 1e-5 | check, band10 | 1.44 | 0 / 8 | 7.17 | 17.5 |
| 1e-5 | check, all | 1.44 | 0 / 0 | 1.00 | 823 |
| 1e-5 | check + last-10 TMR, band10 | 1.56 | 0 / 7 | 2.61 | 13.2 |
| 1e-4 | full TMR | 3.11 | 254 / 3,192 | 4.80 | 0 |
| 1e-4 | check + last-10 TMR, band10 | 1.56 | 105 / 813 | 14.4 | 67 |

**Real genomes (section 9 design), lost ppm (two fault seeds), host filter recomputes per read:**
| Gate error | Netlist | Gates | B. fragilis, 100k reads | chr21, 20k reads |
|---|---|---|---|---|
| 1e-6 | unprotected | 1.00 | 0, 0 | 0, 0 |
| 1e-6 | check, band10 | 1.44 | 10, 0; 0.00 | 0, 0; 0.20 |
| 1e-5 | unprotected | 1.00 | 240, 200 | 100, 250 |
| 1e-5 | last-10 TMR | 1.12 | 160, 170 | 100, 50 |
| 1e-5 | full TMR | 3.10 | 50, 50 | 100, 0 |
| 1e-5 | check, band10 | 1.44 | 10, 10; 0.02 | 50, 0; 1.5 |
| 1e-4 | unprotected | 1.00 | 10,510, 10,620 | 10,150, 10,000 |
| 1e-4 | full TMR | 3.10 | 590, 590 | 700, 650 |
| 1e-4 | check, band10 | 1.44 | 250, 330; 0.13 | 150, 350; 8.7 |
| 1e-4 | check, all | 1.44 | 0, 0; 1.66 | 0, 0; 39.2 |

Findings: (a) the check catches nearly every fault that matters, but it also flags faults the dataflow would have
masked, so "recompute everything flagged" means the host redoes 80-100% of filter runs at >= 1e-5, which removes the
point of filtering in memory; (b) recomputing only flagged candidates that land just above the threshold keeps host
work small (0.02 per read on the bacterium, 1.5 on chr21 at 1e-5) and loses fewer reads than full TMR at less than
half the gates, at 1e-5 and at 1e-4; (c) the check does not reduce false accepts (verification work stays at the
unprotected level); combined with last-10-row TMR (1.56x) it does; (d) the check protects only decisions that an
exact host step will look at again. It does not protect a final in-memory alignment decision (section 10): there the
flag would have to trigger a host re-score of every flagged candidate. Applying the same invariant to the second
stage is possible for unit costs (DART-PIM setting) and not tested.

## Effect on the S1 paper
- Section 10 / design rule: now measured on human DNA. Keeping the final alignment decision in unprotected in-memory
  logic produces 500-550 ppm genuinely worse mappings even at 1e-6 on chr21; the rule "exact host alignment of
  filter survivors, or full TMR" holds more strongly.
- Reviewer objection "bacteria, not human": answered with chr21 (no bracketing argument needed).
- Reviewer objection "why not ECC": answered with a measured logic-level check; data ECC is out of scope by
  construction. New contribution: a cheap, exact-decision-preserving check for edit-distance filters.
- Reviewer objection "your penalties are not DART-PIM's": answered; worse mappings within 1.5x either way.
