# Phase 11 A5: crossover map (energy per switching event x gate error rate) (2026-11-30)

Code: `src/exp_real_check.py` (now takes `PLIST` and `OUTSFX` from the environment), `src/a5_crossover.py` (model),
`src/a5_plot.py` (figure). Outputs: `realcheck_*_a5.json/.txt` (new fault runs), `crossover.json`, `crossover_out.txt`
(50 ppm target), `crossover_out_10ppm.txt`, `fig_crossover.png/.pdf`.
Labels: [sim] this project's simulation; [lit] cited paper; [derived] arithmetic on those.

## Summary
1. **In-memory filtering wins only below a line that no published device reaches.** With the cheapest protection that
   keeps lost reads <= 50 ppm and on-chip data on both sides, the break-even energy per switching event is
   1.4-2.3 fJ for p <= 3e-6 (45 nm digital filter), 0.5-1.1 fJ at 1e-5, 0.1-0.9 fJ at 3e-5, and nothing at p >= 1e-4
   [derived]. Against GenASM-DC (28 nm) it is 3.0-4.0 fJ at p <= 3e-6 and 1.2-1.9 fJ at 1e-5. Only a digital design
   that fetches every candidate's window from DRAM moves it up: 7.3-7.7 fJ (HBM2) or 24.6-25.8 fJ (DDR) at p <= 3e-6.
2. **There is an error-rate wall at ~1e-4.** At p >= 1e-4 no scheme short of recomputing every candidate on the host
   meets 50 ppm (full TMR 590-675 ppm, check with selective recompute 250-290 ppm) [sim]. The host then does all the
   filtering and in memory cannot win at any device energy. With a 10 ppm target the wall moves to ~3e-5.
3. **No published (energy, error rate) pair lies in the winning region.** The low energies (2.8-12.8 fJ) are
   projections or single-device simulations with no gate error data; the low error rates (1e-6-7.6e-6) are non-stateful
   logic or models; the measured stateful gate (CRAM NAND, ~6e-3) is beyond the wall. Even pairing the best of each
   (2.8 fJ, <= 3e-6), in memory beats only digital designs that do a random DRAM access per candidate.
4. **Protection choice along the line** [derived]: unprotected up to 3e-6 (40-50 ppm lost); the invariant check with
   host recompute of flagged candidates at d = 7-10 at 1e-5-3e-5 (it beats full TMR at both points); host recompute of
   every flagged candidate (= all candidates) from 1e-4. On chr21 the check's host work grows from 1.5 to 3.6
   recomputes per read between 1e-5 and 3e-5, which pulls the 3e-5 break-even down to 0.1-0.3 fJ.
5. **New fault data** (A5, [sim]): unprotected losses rise 220 -> 1,225 -> 10,565 -> 21,410 ppm from 1e-5 to 3e-4
   (bacterium) and then fall to 9,545 ppm at 1e-3, because faults turn most decoys into accepts (1.61 verifications per
   read on the bacterium, 37 on chr21) and exact verification then recovers the true hit. Above ~3e-4 the cost of faults
   is verification work, not lost reads.

## 1. Lost reads by scheme and gate error rate [sim]
Section 9 design (filter in memory, exact host verification), 0.2% read error, mean of two fault seeds.
B. fragilis 100,000 reads (1.66 candidates/read; 10 ppm = 1 read); chr21 20,000 reads (39.2 candidates/read; 50 ppm = 1
read). 1e-6 / 1e-5 / 1e-4 from A1; 3e-6 / 3e-5 / 3e-4 / 1e-3 new.

| Scheme (gates vs 4-bit unprotected) | Genome | 1e-6 | 3e-6 | 1e-5 | 3e-5 | 1e-4 | 3e-4 | 1e-3 |
|---|---|---|---|---|---|---|---|---|
| unprotected (1.00) | B. fragilis | 0 | 40 | 220 | 1,225 | 10,565 | 21,410 | 9,545 |
| | chr21 | 0 | 50 | 175 | 1,200 | 10,075 | 19,850 | 9,500 |
| last-10-row TMR (1.14) | B. fragilis | 30 | 55 | 165 | 1,280 | 9,830 | 24,150 | 14,205 |
| | chr21 | 25 | 25 | 75 | 1,225 | 9,400 | 22,200 | 11,275 |
| full TMR (3.10) | B. fragilis | 0 | 25 | 50 | 145 | 590 | 2,330 | 9,125 |
| | chr21 | 0 | 0 | 50 | 125 | 675 | 2,275 | 8,775 |
| check, recompute flagged d = 7-10 (1.44) | B. fragilis | 5 | 10 | 10 | 15 | 290 | 935 | 1,215 |
| | chr21 | 0 | 0 | 25 | 25 | 250 | 750 | 950 |
| check, recompute all flagged (1.44) | B. fragilis | 5 | 10 | 5 | 0 | 0 | 0 | 20 |
| | chr21 | 0 | 0 | 25 | 0 | 0 | 25 | 0 |

Host work of the check with selective recompute (recomputes / verifications per read): bacterium 0.02 / 1.04 at 1e-5,
0.05 / 1.06 at 3e-5; chr21 1.5 / 2.0 at 1e-5, 3.6 / 3.1 at 3e-5, 8.7 / 7.7 at 1e-4. "Recompute all flagged" flags
46% of candidates at 3e-6 and ~100% from 3e-5.

## 2. Model
- In-memory energy per read = c x (N_s x 1.62 x E_sw + 0.20 nJ) + H_s(p); digital = c x E_digital per filter run.
- N_s: DART-PIM's 254,585 NOR [lit] x (gates of scheme / gates of our unprotected netlist); the check needs 4-bit
  distances, so it is also x 431,521 / 319,882. 1.62 = initialisation + switching evaluation (alpha = 0.62, A3).
- H_s(p): verifications above the fault-free level x 13 filter-run equivalents + host filter recomputes, priced at the
  digital filter energy of the same baseline.
- Feasible scheme: mean lost reads <= 50 ppm. Break-even = largest E_sw at which in memory <= digital, over feasible
  schemes. In-memory array core only (DART-PIM's 1.25-1.86x control overhead would lower every line by that factor).
- Digital baselines (A3/A4): 45 nm 3-bit systolic 0.69 nJ, 7 nm 0.22-0.34 nJ, GenASM-DC 28 nm ~1.4 nJ, each + 0.10-0.47 nJ
  on-chip data; 45 nm + random 64 B HBM2 access 2.69 nJ or DDR 10.2 nJ.

## 3. Break-even energy per switching event, fJ (50 ppm target) [derived]
Range = digital data cost low-high; one value where the data cost is fixed.

| Digital baseline | Genome | 1e-6 | 3e-6 | 1e-5 | 3e-5 | >= 1e-4 |
|---|---|---|---|---|---|---|
| 45 nm, on-chip data | B. fragilis | 1.4-2.3 | 1.4-2.3 | 0.67-1.1 | 0.54-0.91 | none |
| | chr21 | 1.4-2.3 | 1.3-2.2 | 0.53-0.89 | 0.12-0.29 | none |
| 7 nm, on-chip data | B. fragilis | 0.30-1.5 | 0.29-1.5 | 0.13-0.70 | 0.08-0.57 | none |
| | chr21 | 0.29-1.5 | 0.26-1.4 | 0.10-0.55 | <= 0.13 | none |
| GenASM-DC 28 nm, on-chip data | B. fragilis | 3.2-4.0 | 3.1-4.0 | 1.5-1.9 | 1.3-1.6 | none |
| | chr21 | 3.1-4.0 | 3.0-3.8 | 1.2-1.6 | 0.45-0.62 | none |
| 45 nm, random HBM2 access | B. fragilis | 7.7 | 7.6 | 3.7 | 3.2 | none |
| | chr21 | 7.6 | 7.3 | 3.1 | 1.3 | none |
| 45 nm, random DDR access | B. fragilis | 26 | 26 | 13 | 11 | none |
| | chr21 | 26 | 25 | 11 | 4.8 | none |

Published energy per switching event (A3): 2.8 fJ (device simulation), 6.4 fJ (projection), 12.8 fJ (assumed),
90 fJ (DART-PIM), 75-139 fJ per gate (array-level simulations), ~1 pJ (measured array programming).
Published gate error rates: 1e-6 (RRAM Scouting logic, not stateful), 2e-6 (CRAM-ER model), 7.6e-6 and 2.1e-4 (CRAM
model at 300% / 200% TMR), ~6e-3 (measured CRAM NAND, Lv et al. 2024: 99.4% mean accuracy).

10 ppm target: the wall moves to 3e-5 on the bacterium (1e-5 is not resolvable on chr21 at 50 ppm per read); at 3e-6
the check scheme is needed and break-even halves to 0.7-1.2 fJ (45 nm, on-chip).

## Figure
`fig_crossover.png/.pdf`: break-even energy per switching event vs gate error rate, one line per digital baseline,
both genomes; dashed lines at the published device energies, dotted lines at published error-rate estimates; the
shaded region is the error-rate wall. Palette: categorical slots 1-5 of the reference palette (validated, light mode;
four slots below 3:1 contrast, so lines also carry distinct markers and a legend, and the table above gives the values).

## Caveats
- Fault statistics are from our 4-bit netlists (431k gates); the energy uses DART-PIM's smaller count (254,585). With
  fewer gates there are fewer faults per run, so the wall may sit somewhat higher for DART-PIM's mapping.
- Lost-read resolution: 10 ppm (bacterium), 50 ppm (chr21); two fault seeds per point.
- Host work is priced at the digital filter energy; a CPU host would cost more, which only lowers the lines.
- Control and peripheral overhead (1.25-1.86x in DART-PIM) is left out, which favours in memory.

## Effect on #42
- The paper's crossover section now has its figure and table: the winning region for stateful-logic filtering is
  E_sw <= ~1-2 fJ with p <= ~3e-6 against a matched CMOS filter, empty above ~1e-4, and no published device lies in it.
- Next: A6 (figures for the earlier sections, LaTeX, internal review).
