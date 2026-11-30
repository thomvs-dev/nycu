# Phase 11 A4: published digital read-mapping hardware vs our synthesised filter (2026-11-30)

Code: `src/a4_normalise.py` (all arithmetic), output `a4_normalised.json`.
Labels: [lit] from the paper; [meas] measured silicon or FPGA; [sim] synthesis / post-P&R estimate; [derived] our arithmetic.
Literature: IEEE Xplore REST (2 queries, 11 hits, 6 abstracts, 3 full texts via Thomas's access), arXiv / author PDFs for
GenASM, Scrooge, SMX, Shouji, SneakySnake.

## Summary
1. **Our filter is not a weak baseline.** Normalised to the same task (150 bp, band +-6, accept <= 6), the best published
   digital filter with enough data to normalise, GenASM-DC (28 nm), needs ~1.4 nJ per filter run and gives ~0.48 G runs/s
   per mm^2 [derived]. Our 45 nm systolic filter does it in 0.69 nJ (3-bit) / 0.97 nJ (4-bit) at 1.9-2.4 G runs/s/mm^2,
   at an older node. Per DP cell: 0.35-0.50 pJ (45 nm) and 0.11-0.18 pJ (7 nm) [sim]. The gap is algorithmic: a banded
   DP over 13 diagonals does 1,950 cell updates, while Bitap updates k+1 bit-vectors over the whole text.
2. **A3 does not depend on our baseline.** With GenASM-DC as the digital side (28 nm, data from on-chip SRAM), break-even
   rises from 1.4-2.3 fJ to ~3.2-4.1 fJ per switching event, still below every array-level or SPICE figure (>= 12.8 fJ
   assumed, 75-139 fJ simulated, ~1 pJ measured) and above only the 2.8 fJ single-device simulation. In-memory / digital:
   2.9-3.7x at 12.8 fJ, 20-25x at 90 fJ [derived].
3. **Measured silicon is two orders below DART-PIM per read.** The 28 nm pangenome read-mapping chip (Tsinghua, JSSC 2025)
   measures 239 bp/uJ, i.e. ~0.63 uJ per 150 bp read for chaining plus alignment; DART-PIM's own model gives 53-90 uJ per
   read, 85-140x more. The tasks differ (graph reference; seeding in software and off-chip memory not in the chip's
   number; DART-PIM includes everything), so this bounds, rather than measures, the gap [derived].
4. **A 16 nm Bitap aligner from NYCU (ISCAS 2026)** reports 4.02 Gbp/s at 162 mW on 0.48 mm^2 (24.8 Mbp/mJ), about
   6 nJ per 150 bp alignment with CIGAR and 56 M alignments/s/mm^2 if throughput counts read bases [derived]. It is a
   design (TSMC 16 nm, FPGA demonstration), not measured silicon. Same institute as this project (Institute of Electronics);
   possibly worth contacting for data or review.
5. **FPGA filters report throughput but not power.** Shouji: 120M pairs in 0.18 s with 16 units on a VC709 (6.7e8
   pairs/s, 100 bp, E = 5). Exact HLS Banded-Myers filter on Alveo U250: 95.1 M pairs/s including transfers, 178.8 M
   kernel only (IEEE Access 2022). Energy per filter cannot be derived from the texts read.
6. **New prior art for S1:** SieveMem (TU Delft, ASAP 2023) is a memristive computation-in-memory pre-alignment filter
   (shared kernels of the top-5 filters, BandedKrait). Its abstract reports execution time against a GPU, not faults or a
   digital ASIC; it joins the list of fault-free in-memory read-mapping papers in #42. Opto-Aligner (JETCAS 2026) is an
   optical HDC pre-alignment filter, not stateful logic.

## 1. Normalised comparison (filter task: 150 bp, band +-6, threshold 6)
| Design | Node | Type | Energy per filter run | Runs/s per mm^2 | Basis |
|---|---|---|---|---|---|
| This work, systolic 3-bit | 45 nm | post-route, SDF-timed | **0.69 nJ** | **2.4 G** | [sim] |
| This work, systolic 4-bit | 45 nm | post-route, SDF-timed | 0.97 nJ | 1.9 G | [sim] |
| This work, systolic 4-bit | 7 nm | post-route, approx. timed | 0.22-0.34 nJ | 31 G | [sim] |
| GenASM-DC + DC-SRAM, x32 | 28 nm | synthesis | ~1.4 nJ | ~0.48 G | [derived]: 0.54 nJ at 100 bp/E5, x2.58 work |
| SMX (DNA-edit engine, peak) | 22 nm | post-P&R | not derivable | 0.31-1.5 G | [derived]: 1,024 GCUPS on 0.34 mm^2; tile waste lower bound |
| NYCU Bitap aligner + traceback | 16 nm | design + FPGA demo | ~6 nJ per alignment | 56 M alignments | [derived], different task |
| DART-PIM linear WF (in memory) | 28 nm periphery | model | 45.9 nJ (37 nJ with our activity) | 0.27-1.1 M (system) | [lit]/[derived] (A3) |

Normalisation of GenASM: Bitap work ~ text length x pattern length x (k+1): (162 x 150 x 7) / (110 x 100 x 6) = 2.58.
GenASM's filtering speed is given only relative to Shouji (3.7x at 100 bp, power 1.7x lower); Shouji's absolute rate is
from the Shouji paper; we assume the whole 32-accelerator system (DC logic + DC-SRAM, 1.34 W, 1.98 mm^2) does the
filtering. GenASM reports 0% false rejects and 0.02% false accepts at 100 bp (Shouji 4%).

## 2. Per-cell and per-read figures
- Per DP cell: ours 0.35 pJ (45 nm, 3-bit), 0.50 pJ (45 nm, 4-bit), 0.11-0.18 pJ (7 nm) [sim]. Cell-update density:
  4,750 GCUPS/mm^2 (45 nm, 3-bit) vs SMX 3,012 peak (22 nm), GenASM 194 and Darwin/GACT 40 (SMX's Table 3) [lit/derived].
- Per read: Tsinghua JSSC 2025 ~0.63 uJ per 150 bp read (measured, chip power, chaining + alignment); DART-PIM 53-90 uJ
  per read (model, all stages: 20.8-34.9 kJ over 389M reads) [derived].

## 3. Sources read and what each gives
| Paper | What it gives | What it lacks |
|---|---|---|
| GenASM (MICRO 2020), arXiv 2009.07692 | Area/power per accelerator (Table 1), 28 nm, 1 GHz; filtering speed and power relative to Shouji | Absolute filtering rate and power |
| Scrooge (Bioinformatics 2023), arXiv 2208.09985 | ASIC core 0.093 mm^2, 49 mW vs GenASM 0.334 mm^2, 101 mW; same throughput as GenASM | Node, clock, absolute throughput; no filtering mode |
| SMX (MICRO 2025) | 22 nm, 1 GHz, 0.34 mm^2, 1,024 GCUPS DNA-edit peak; Table 3 of other DSAs | Usable power (text says 0.342 mW); short-read alignments/s |
| NYCU 16 nm Bitap (ISCAS 2026), Xplore 11562281 | 0.48 mm^2, 526 MHz, 162 mW, 4.02 Gbp/s, E <= 8, 99.7% vs BWA | Whether throughput counts read bases or candidates; measured silicon |
| Tsinghua 28 nm (JSSC 2025), Xplore 10955400 | Measured: 5.9 mm^2, 760 MHz, 0.9 V, 654-822 mW, 151.8 Mbp/s, 239 bp/uJ short reads | Filter-level breakdown; off-chip memory energy |
| Shouji (Bioinformatics 2019), arXiv 1809.07858 | VC709, 250 MHz, 16 units, 120M pairs in 0.18 s | Power |
| SneakySnake (Bioinformatics 2020), arXiv 1910.09020 | Same board; relative speedups only | Absolute throughput and power in the text read |
| HLS pre-alignment filters (IEEE Access 2022), Xplore 9718100 | Banded-Myers exact filter 95.1 / 178.8 M pairs/s on U250 | Energy table is an image (not extracted) |

## Caveats
- GenASM's filtering energy rests on two assumptions (all 32 units filter; Shouji's absolute rate from its own paper).
- SMX's power figure is unusable as printed; its energy is not compared.
- No node scaling is applied: ours is 45 nm vs 22-28 nm for the published ASICs, which favours them.
- The NYCU and Tsinghua chips do alignment or full mapping, not filtering; they bound per-read costs only.

## Effect on #42
- The A3 conclusion holds against published digital hardware, not only against our own filter: in-memory filtering needs
  <= ~3-4 fJ per switching event even against GenASM-DC.
- Paper: the comparison section can cite GenASM and the two 2025-2026 chips as the published digital reference points,
  and state that our synthesised filter is 2x below GenASM-DC per run at an older node.
- Add SieveMem (ASAP 2023) to the prior-art list of in-memory pre-alignment filters.

## Sources
- GenASM: https://arxiv.org/abs/2009.07692
- Scrooge: https://arxiv.org/abs/2208.09985
- SMX: https://www.csl.cornell.edu/~cbatten/pdfs/doblas-smx-micro2025.pdf
- Shouji: https://arxiv.org/abs/1809.07858
- SneakySnake: https://arxiv.org/abs/1910.09020
- NYCU 16 nm Bitap accelerator (ISCAS 2026): https://ieeexplore.ieee.org/document/11562281
- Tsinghua 28 nm pangenome accelerator (JSSC 2025): https://ieeexplore.ieee.org/document/10955400
- HLS pre-alignment filters (IEEE Access 2022): https://ieeexplore.ieee.org/document/9718100
- SieveMem (ASAP 2023): https://ieeexplore.ieee.org/document/10265723
- Opto-Aligner (JETCAS 2026): https://ieeexplore.ieee.org/document/11196950
