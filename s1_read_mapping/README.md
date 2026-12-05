# S1: fault sensitivity of in-memory (stateful-logic) genome read mapping

Gate-level fault injection into NOR-only (MAGIC-style) netlists of a banded edit-distance filter and an affine-gap
scoring stage, on synthetic workloads, a bacterial genome and human chromosome 21. Question: at which device logic
error rates does in-memory read mapping keep its accuracy, and what does protection cost?

All numbers are [simulated] on this project's own netlists. No silicon.

## Requirements
gcc, Python 3.10+, numpy. 2 cores / 7 GB is enough for everything except 100,000 reads on chr21 (use 20,000).
Runtimes: synthetic campaigns 1-6 min, one real-genome rate 2-4 min (bacterium), 20-30 min per 20,000 human reads.

## Build
```
gcc -O3 -march=native -o sim src/sim.c -lm
python3 src/netlist.py minfirst                          # filter, global alignment (426,008 gates)
python3 src/netlist.py threeway                          # structural variant
python3 src/netlist.py minfirst semi none 0 free         # free start/end filter for real reads (431,521)
python3 src/netlist.py minfirst semi none 10 free        # ... with last-10-row TMR
python3 src/netlist.py minfirst semi tmr_all 0 free      # ... full TMR
python3 src/netlist.py minfirst global tmr_all 0         # full TMR (synthetic)
python3 src/netlist.py minfirst global none 10           # last-10-row TMR
python3 src/netlist.py minfirst global none 0 x chk      # concurrent error-detection check (A1.3)
python3 src/netlist.py minfirst global none 10 x chk     # check + last-10-row TMR
python3 src/netlist.py minfirst semi none 0 free chk     # check, real-read filter
python3 src/affine.py && python3 src/affine.py tmr_all   # affine stage, WFA2-style penalties (1,337,798 gates)
python3 src/affine_param.py 1 0 1 5 31                   # DART-PIM unit-cost second stage, three matrices (A1.1)
python3 -c "import sys;sys.path.insert(0,'src');import netlist as n;n.save(n.build(B=5,W=31,semi=True,freestart=True),'data/netlist_lin_B5W31.bin')"
python3 -c "import sys;sys.path.insert(0,'src');import netlist as n;n.save(n.build(B=5,W=31,semi=True,freestart=True,protect='tmr_all'),'data/netlist_lin_B5W31_tmr_all.bin')"
python3 src/hamming16.py                                 # DATE 2024 kernel rebuilt in NOR
python3 src/check.py                                     # netlists vs integer reference
python3 src/get_chr21.py                                 # human chr21 from nf-core/test-datasets (A1.2)
```

## Experiments
| Script | What | Results |
|---|---|---|
| `src/exp_pilot.py minfirst 100000 20000` | Single faults and rate sweep, synthetic classes | `results/original_2026-11-24/pilot_*.txt` |
| `src/analyse_roles.py minfirst` | Flips by gate role and DP row | `roles_minfirst.json` |
| `src/exp_step1.py`, `src/exp_semi.py` | Fault types, indels | `step1.txt`, `semi.txt` |
| `src/exp_protect.py` | TMR schemes | `protect.txt` |
| `src/exp_e2e.py` + `src/analyse_e2e.py` | End-to-end loss / verification model | `e2e_model.json` |
| `src/exp_date24.py` + `src/analyse_date24.py` | DATE 2024 two-rate model, averaged vs decision metrics | `date24_metrics.json` |
| `src/exp_realreads.py N E K W` | Real genome (B. fragilis), filter + exact verification | `realreads_*.txt` |
| `src/exp_affine.py`, `src/diag_ties.py`, `src/diag_wrong.py`, `src/exp_rescore.py` | Filter + in-memory affine stage; ties; fixes | `affine_*.txt`, `rescore_*.txt` |
| `results/repro_A0/repro_*.py` | A0: one headline number per section, rerun 2026-11-29 (all exact) | `results/repro_A0/REPRO_A0.md` |
| `src/exp_dartpim.py N E` | A1.1: second stage in DART-PIM's setting (unit costs, eth 31, band +-31) | `results/a1/dartpim_*.txt` |
| `src/exp_human.py N E K W SEED` | A1.2: sections 9-11 on human chr21 | `results/a1/human_*.txt` |
| `src/exp_check.py`, `src/exp_check_policy.py`, `src/exp_real_check.py` | A1.3: concurrent error-detection check vs TMR | `results/a1/check*.txt`, `realcheck_*.txt` |

Seeds are fixed in the scripts. Run every script from this folder.

## Digital CMOS baseline (A2)
```
python3 rtl/make_vectors.py synth_global; python3 rtl/make_vectors.py synth_semi; python3 rtl/make_vectors.py real_semi 2000
iverilog -g2012 -DSEMI=1 -DFREESTART=1 -DU=1 -DVEC=\"rtl/vec_real_semi_2000.hex\" -DN=2000 rtl/tb_bwf.v rtl/bwf_filter.v && vvp a.out
rtl/orfs/make_designs.sh <ORFS>/flow rtl          # ORFS configs; then make DESIGN_CONFIG=./designs/<platform>/bwf_u1/config.mk
python3 rtl/orfs/gl_power.py <ORFS>/flow nangate45 bwf_u1 7.7 1 $PWD/rtl/vec_real_semi_300.hex 300 <outdir>
```
Results and toolchain notes: `results/a2/A2_RESULTS.md`.

## Energy model, published hardware, crossover (A3-A5)
```
python3 src/a3_activity.py 2000                   # gate counts, switching activity, 3-bit exactness -> results/a3/activity.json
python3 rtl/orfs/gl_power.py <ORFS>/flow nangate45 bwf_sys3 1.1 1 $PWD/rtl/vec_real_semi_300.hex 300 results/a3/power_sys3
python3 src/a3_model.py                           # in-memory vs digital energy, throughput, endurance -> results/a3/model.json
python3 src/a4_normalise.py                       # published digital hardware on this filter task -> results/a4/a4_normalised.json
PLIST=3e-6,3e-5,3e-4,1e-3 OUTSFX=_a5 python3 src/exp_real_check.py bfragilis 100000 0.002
PLIST=3e-6,3e-5,3e-4,1e-3 OUTSFX=_a5 python3 src/exp_real_check.py chr21 20000 0.002
cp out/realcheck_*_a5.json results/a5/
python3 src/a5_crossover.py                       # break-even per error rate, 50 ppm target (pass 10 for 10 ppm)
python3 src/a5_plot.py                            # results/a5/fig_crossover.{png,pdf}
```
`bwf_sys3` (3-bit systolic filter) needs its ORFS run first (`make_designs.sh` adds it). The `exp_real_check.py` runs
need the checked netlists from the Build section and, for chr21, `src/get_chr21.py`. Reports: `results/a3/A3_RESULTS.md`,
`results/a4/A4_RESULTS.md`, `results/a5/A5_RESULTS.md`.

## Paper figures and draft (A6)
```
python3 src/a6_figures.py                         # Figs. 2-8 -> results/a6/ (+ fig_data.json with every plotted number)
cp results/a6/fig*.pdf paper/figs/; cp results/a5/fig_crossover.pdf paper/figs/fig9_crossover.pdf
cd paper && pdflatex main && bibtex main && pdflatex main && pdflatex main   # IEEEtran (TCAD), needs texlive-science, -pictures, -publishers
```

## Files
- `src/netlist.py` filter netlist generator (cells, variants, TMR, check), `src/affine.py` / `src/affine_param.py` second stage
- `src/sim.c` bit-parallel simulator, 512 instances per pass, fault modes 0-7 (see header)
- `src/instances.py` synthetic instances and integer reference; `src/realreads.py` genome, read model (wgsim's model re-implemented), minimizer seeding, verification
- `data/genome/bfragilis.fna.gz` *Bacteroides fragilis* FDAARGOS_1225 chromosome (nf-core test data)
