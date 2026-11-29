# A0 reproduction of S1 (2026-11-29)

Archive `S1_code_and_results.tar.gz` unpacked into this folder (archive kept). Simulator built with
`gcc -O3 -march=native -o sim src/sim.c -lm` (also built and checked on Thomas's PC). All 15 netlists
regenerated; gate counts identical to the docs. Campaigns rerun in Claude's cloud workspace (2 cores, 7 GB)
on a copy, same seeds as the original scripts. All numbers [simulated].

Scripts: `repro_synth.py` (sections 4-8), `repro_real.py` (sections 9-11); run from the code root.
Sections 1-3 used the original `src/exp_pilot.py` and `src/analyse_roles.py`.

| S1_results section | Quantity | Doc | Rerun | Match |
|---|---|---|---|---|
| Setup | Gates: minfirst / threeway / semi / free-start semi / affine / affine TMR / hamming16 | 426,008 / 487,508 / 431,526 / 431,521 / 1,337,798 / 4,219,143 / 812 | same | exact |
| Setup | Exactness vs integer reference (check.py, 900 instances) | 0 mismatches | 0 | exact |
| 1 Pilot | Single fault flips true 5-6 | 1.91% [1.83, 2.00] | 1,911/100,000 | exact (whole stored pilot_minfirst.txt identical line for line) |
| 2 Structure | threeway single fault: true 5-6 / near decoy | 1.74% / 2.79% | 1,738 / 2,788 of 100,000 | exact |
| 3 Roles | final-min mux: true 5-6 / near decoy flipped; random accepts from last 25 rows | 5.1% / 6.0%; 100% | 5.10% / 6.02%; 100% | exact |
| 4 Fault types | Init-write failure, single, true 5-6 | 0.80% | 798/100,000 | exact |
| 5 Protection | Last-10-row TMR, random accepted at 1e-5 | 0.06% | 12/20,000 = 0.060% | exact |
| 6 End-to-end model | 1e-5, none, lambda 0.5, T 6: lost / verifications | 264 ppm / 7.3 | 264 ppm / 7.33 | exact |
| 7 Endurance | Zero-output gates per instance, base / last-10 TMR | 251k-272k / 281k-305k | 250,991-271,874 / 280,970-305,036 (64 instances per class, independent numpy evaluator) | exact |
| 8 DATE 2024 | Periodic, P_NW = P_EW = 1e-4: averaged score error / best-match failure | 12.9% / 64% | 12.85% / 64% (stored 0.12847; doc rounds up) | exact |
| 9 Real genome | 1e-5, 0.2% reads, k15: lost / verifications; candidates per read | 200-240 ppm / 1.04; 1.65 | 240 and 200 ppm / 1.04; 1.66 (166,399) | exact |
| 10 Affine in memory | 1e-5, 0.2% reads: lost / worse / tie | 1,440 / 340 / 410 ppm | 1,440 / 340 / 410 | exact |
| 11 Fixes | CONS-exact at 1e-5: lost / worse; re-scores per read | 320 / 140; 0.12 | 320 / 140; 0.123 | exact |

Notes
- Runtime is longer than the README states: the full minfirst pilot (16 classes, 100k single + 7-rate sweep) took 5.9 min, not 1-3 min; the real-genome script for one rate took 3.7 min.
- The stored `out/pilot_minfirst.txt` has 4 classes; the current code runs 16 (classes were appended later). Shared lines are identical.
- `out/` holds the original outputs; rerun outputs are in this `repro_A0/` folder only.
