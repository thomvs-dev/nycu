# Phase 11 A3: in-memory energy, throughput and endurance vs the digital filter (2026-11-30)

Code: `src/a3_activity.py` (gate counts and switching activity), `src/a3_model.py` (model), `rtl/bwf_tops.v`
(`bwf_sys3`, 3-bit systolic top), `rtl/tb_systolic.v` (`EXPMAX`), `rtl/orfs/make_designs.sh`, `rtl/orfs/gl_power.py`.
Outputs: `activity.json`, `model.json`, `model_out.txt`, `power_sys3/`, `orfs_reports/`.
Labels: [sim] this project's simulation or synthesis; [lit] value from a cited paper; [derived] arithmetic on those.

## Summary
1. **Every published energy figure for a stateful-logic gate is above break-even against a same-function CMOS filter
   with the same data placement.** The in-memory filter (DART-PIM's mapping, 254,585 NOR) needs at most
   **1.4-2.3 fJ per switching event** (45 nm digital, 3-bit, SDF-timed, data from on-chip SRAM) or **0.3-1.5 fJ**
   (7 nm). Published values: 2.8 fJ (SOT-MRAM device simulation), 6.4 fJ (RACER's aggressive ReRAM projection),
   12.8 fJ (RACER's evaluation value), 90 fJ (RACER conservative, used by DART-PIM), 75-139 fJ per gate (SPICE and
   28 nm MRAM-crossbar simulations), ~1 pJ (measured programming in kb RRAM arrays). In-memory / digital energy per
   filter run: 1.2-1.7x (best device figure) to 32-48x (DART-PIM's own figure) at 45 nm, before control overhead
   (x1.25-1.86) and before protection (x1.12-3.11) [derived].
2. **In-memory wins only against a digital design that fetches every candidate's reference window from DRAM**, and
   only at <= 6-8 fJ (HBM2) or <= 21-27 fJ (DDR) per switching event. Only the device-level and projected figures
   (2.8-12.8 fJ) are below that; no SPICE, array-level or measured figure is. DART-PIM itself groups reads by
   reference location, so the matched digital baseline is the location-bucketed one (D2), not random fetches (D1).
3. **Protection makes it worse, host work does not matter.** At 1e-5 (chr21, 40 candidates per read) per-read
   in-memory energy is 7x (12.8 fJ) to 48x (90 fJ) the digital filter unprotected, 13-91x with the check scheme
   and 21-147x with full TMR; extra host verification and recompute add < 3% [derived].
4. **Throughput per area favours digital: 37-55x per mm^2 of crossbar, 2,200-9,000x per mm^2 of DART-PIM system
   (45 nm, 3-bit).** DART-PIM: 2.2-8.9e9 filter runs/s on
   8,170 mm^2 (0.27-1.1 M runs/s per mm^2, storage included). The 3-bit systolic filter does 2.4 G runs/s per mm^2
   at 45 nm; 0.9-3.6 mm^2 of it (0.07-0.29 mm^2 at 7 nm) matches DART-PIM's filter rate. The in-memory case
   therefore rests on the RRAM capacity being needed anyway (256 GB in DART-PIM), not on compute density.
5. **Endurance needs >= 1e9-1e12 cycles.** ~315k cell state changes per filter run fall on 130-1,024 scratch cells
   per row: 0.45-3.5 M writes per cell per human genome (DART-PIM workload). At 1e6 cycles a row wears out after
   0.3-2.2 genomes; at 1e9 after 284-2,240; at 1e12 after 2.8e5-2.2e6 [derived].

## 1. Gate counts and switching activity [sim]
NOR netlist (free start and end, band +-6), evaluated gate by gate on 2,000 real B. fragilis candidate windows and
1,024 synthetic windows per class; decisions and values match the integer reference on every window.

| Netlist | Gates | alpha (fraction of NOR outputs = 0), real | random | decoy 7-10 | true 0-2 |
|---|---|---|---|---|---|
| 4-bit (S1) | 431,521 | 0.606 | 0.637 | 0.597 | 0.589 |
| 3-bit (same accept decisions for TH = 6) | 319,882 | 0.619 | 0.640 | 0.626 | 0.602 |
| DART-PIM linear WF, 3-bit, eth 6 [lit] | 254,585 NOR + 4,035 write cycles | | | | |

Our 3-bit netlist is 1.26x DART-PIM's NOR count; the model uses DART-PIM's count (more favourable to in-memory).
In MAGIC the output cell is initialised to 1 and an evaluation switches it with probability alpha. Energy per gate =
one initialisation (an init pulse dissipates about one switch energy whether or not the cell changes) + alpha
switching evaluations: (1 + alpha) = 1.62 switching events per gate. Cell state changes (endurance): 2 alpha = 1.24
per gate. DART-PIM counts 2.0 per gate (509,883 switches) [lit].

## 2. Energy per switching event: sources
| Source | Value | Type |
|---|---|---|
| RACER (MICRO 2021) Table 1, ReRAM switch energy: current / conservative / aggressive | 0.8 pJ (2 V, 10 ns) / 90 fJ (1.5 V, 2 ns, 50 kOhm) / 6.4 fJ | projected |
| RACER Sec. 6, value used in its evaluation | 12.8 fJ per switch transition, 1 ns NOR, 3 ns cycle | assumed |
| DART-PIM (arXiv 2411.03832) Table V, from RACER, "conservatively scaled" | 90 fJ/bit MAGIC and write, 2 ns cycle; 45.9 nJ per linear WF instance | projected |
| Singh et al., IEEE ESL 2023 (VTEAM SPICE, 1.3 ns) | NOR eval 8.6 fJ (no switch) / 88 fJ (switch); SET write 75.6 fJ at 1 ns | simulated |
| MemSPICE, ASP-DAC 2024 (VTEAM SPICE, ISCAS'85 in a 512-cell row) | exec ~27 fJ per gate; init dominates (c3540: 2,676 pJ init vs 38 pJ exec) | simulated |
| AM5, IEEE JETCAS 2026 (MRAM NAND crossbar, 28 nm, Verilog-A) | 98 fJ per evaluation + 40.7 fJ per write per DMTJ; 4.2-4.4 / 1.9 ns | simulated |
| SOT-MRAM with VCMA IMC unit, IEEE TED 2023 (28 nm, compact model) | 2.804 fJ/bit write, 0.8 ns | simulated (device) |
| HfO2 RRAM kb arrays with on-the-fly switch detection, IRPS 2018 | programming "down to single pJ" | measured |
| Bende et al., VLSID 2024 (1T1R TaOx, 180 nm, 8x4, ms ramps) | OR gate: init ~0.7-3.9 uJ, exec 8-3,531 nJ; split 85% init / 14.8% exec / 0.2% read | measured (lab) |
| Lv et al., npj Unconv. Comput. 2024 (MTJ CRAM) | no energy reported; 1 ms logic pulses; NAND accuracy 99.4% mean, 99.0% worst (error ~6e-3) measured; modelled per-gate error 7.6e-3 (TMR ~109%), 2.1e-4 (200%), 7.6e-6 (300%) | measured / modelled |
| Neuner et al., Adv. Electron. Mater. 2026 (review) | MAGIC on VCM: >500 us-4 ms pulses, max 50 demonstrated cycles; RRAM endurance 1e6-1e12, MRAM ~1e15 | review |

Both measurement papers say initialisation dominates; every simulated gate figure that includes it lands at
75-140 fJ per gate. The figures below 15 fJ are projections or device-only write energies without array lines,
drivers or sensing.

## 3. Digital side [sim] and data movement [lit]
| Digital filter (systolic, post-route, 300 real windows, 0 mismatches) | E per run, zero-delay | SDF-timed | Area | Clock |
|---|---|---|---|---|
| 45 nm, 4-bit (A2b) | 696 pJ | 968 pJ | 3,116 um^2 | 909 MHz |
| **45 nm, 3-bit (new)** | **523 pJ** | **687 pJ** | **2,391 um^2** | 909 MHz (slack 0.24 ns) |
| 7 nm, 4-bit (A2b) | 223 pJ | ~342 pJ (approximate) | 278 um^2 | 1.33 GHz |

Data per candidate (read 300 b + window 312 b):
- D2, location-bucketed (reads routed to reference buckets, as DART-PIM does): on-chip SRAM 0.16 pJ/b (8 KB SRAM,
  5 pJ per 32 b, Horowitz ISSCC 2014) up to +0.6 pJ/b for crossing a chip -> 0.10-0.47 nJ.
- D1, random 64 B DRAM access per candidate: HBM2 909 pJ per activate + 3.48 pJ/b (O'Connor et al., MICRO 2017,
  Table 3) -> 2.69 nJ; DDR-class 20 pJ/b (640 pJ per 32-bit read, Horowitz) -> 10.2 nJ.
- In-memory side: read transfers 0.20 nJ per candidate (DART-PIM: 76.5 J over 389M reads, ~1,000 PLs per read).

Check on DART-PIM's numbers: 3.9e11 linear WF instances x 45.9 nJ = 17.9 kJ, inside its reported 16.6-18.8 kJ
DP-memory compute energy, so ~1,000 filter runs per read is the right workload [derived].

## 4. Break-even energy per switching event (fJ), DART-PIM mapping (254,585 NOR, 1.62 events per gate) [derived]
| Digital baseline | Digital E per run | Break-even |
|---|---|---|
| 45 nm 3-bit, logic only (both sides without data) | 0.52-0.69 nJ | 1.3-1.7 |
| 45 nm 3-bit, D2 | 0.62-1.15 nJ | 1.0-2.3 |
| 45 nm 3-bit, D1 HBM2 | 3.2-3.4 nJ | 7.3-7.7 |
| 45 nm 3-bit, D1 DDR | 10.8-10.9 nJ | 26 |
| 7 nm 4-bit, logic only | 0.22-0.34 nJ | 0.54-0.83 |
| 7 nm 4-bit, D2 | 0.32-0.81 nJ | 0.30-1.5 |
| 7 nm 4-bit, D1 HBM2 | 2.9-3.0 nJ | 6.6-6.9 |
With our 3-bit netlist (319,882 NOR) the break-even is 20% lower.

## 5. In-memory / digital energy per filter run [derived]
DART-PIM mapping, core array only; in brackets with DART-PIM's control/peripheral overhead (x1.25-1.86).

| Device figure | In-memory E per run | vs 45 nm D2 | vs 45 nm D1 HBM2 | vs 45 nm D1 DDR | vs 7 nm D2 |
|---|---|---|---|---|---|
| 2.8 fJ (SOT-MRAM device sim) | 1.16 nJ | 1.2-1.7 (1.5-3.2) | 0.40 (0.5-0.7) | 0.12 | 1.7-4.2 |
| 6.4 fJ (RACER aggressive) | 2.64 nJ | 2.5-3.6 (3.1-6.7) | 0.84 (1.1-1.6) | 0.26 | 3.5-8.8 |
| 12.8 fJ (RACER evaluation) | 5.28 nJ | 4.8-7.0 (6-13) | 1.6 (2-3) | 0.50 | 6.8-17 |
| 75-139 fJ per gate (SPICE, MRAM crossbar) | 34-35 nJ | 30-45 | 10-11 | 3.1-3.2 | 42-110 |
| 90 fJ (DART-PIM) | 37.1 nJ (45.9 with 2 events per gate) | 32-48 (41-88) | 11 (14-21) | 3.4 | 46-120 |
| ~1 pJ (measured kb RRAM array programming) | 412 nJ | 360-530 | 120 | 38 | 510-1,300 |

## 6. Per read, with protection and host work [derived from A1 measurements]
Digital: 45 nm 3-bit D2 (0.78 nJ per run), also used to price host work (one exact verification ~ 13 filter runs).

| Case (gate error 1e-5) | Scheme | 12.8 fJ: IM / digital | 90 fJ: IM / digital |
|---|---|---|---|
| B. fragilis (1.65 candidates/read) | none | 7.3x | 48x |
| | last-10-row TMR | 8.1x | 54x |
| | check (4-bit netlist, band10) | 13.5x | 91x |
| | full TMR | 21x | 147x |
| chr21 (40 candidates/read) | none | 7.1x | 48x |
| | check | 13x | 91x |
| | full TMR | 21x | 147x |
Host work (extra verifications and recomputes) is <= 0.006 uJ per read against 0.22-4.6 uJ in memory.

## 7. Throughput [derived]
- Per row: 258,620 cycles x 2-3 ns = 0.52-0.78 ms per filter run; 32 linear-WF rows per 944 um^2 crossbar ->
  41-62k runs/s per crossbar, 44-66 M runs/s per mm^2 of crossbar.
- DART-PIM system: 3.9e11 runs in 43.8-174 s = 2.2-8.9e9 runs/s on 8,170 mm^2 -> 0.27-1.1 M runs/s per mm^2.
- Digital filter logic for the same rate: 0.92-3.6 mm^2 (45 nm, 3-bit, 2.4 G runs/s/mm^2), 0.07-0.29 mm^2 (7 nm).
  A D1 design would need ~570 GB/s of random 64 B accesses at the top rate (HBM-class); a D2 design streams the
  reference sequentially and moves reads instead.

## 8. Endurance [derived]
- 254,585 x 2 alpha = 315k cell state changes per filter run.
- Scratch cells per row: 130 (DART-PIM row: 1,024 columns minus a 594 b reference segment and the 300 b read;
  our reading of its layout) to 1,024 (whole row) -> 308-2,426 writes per scratch cell per run.
- 1,449 runs per row per human genome (3.9e11 runs over 8.4M crossbars x 32 rows) -> 0.45-3.5 M writes per cell per
  genome; 0.4-4.7 M writes per cell per second while a row computes.
- Lifetime: 1e6 cycles -> 0.3-2.2 genomes; 1e9 -> 284-2,240; 1e12 -> 2.8e5-2.2e6; 1e15 (MRAM) -> not a limit.
  DART-PIM gives no endurance numbers; RACER notes 1e12 [lit] falls short of its own 10-year buffer write count.

## Caveats
- In-memory energies are per-switch device figures times our activity; array lines, drivers and sense amplifiers are
  only covered by DART-PIM's 1.25-1.86x overhead factor. Measured array-level figures are far higher (~1 pJ).
- The lowest figure (2.8 fJ) is a single-device write simulation; no array or gate demonstration at that energy was
  found. SOT/VCMA cells are three-terminal and do not form a MAGIC crossbar directly.
- Digital: logic only from post-route gate-level simulation; data movement from literature, no SRAM or DRAM was
  synthesised. 7 nm timed energy is approximate (A2b). 2022 OpenROAD/ORFS; current OpenSTA for power.
- D2 assumes reads can be routed to reference buckets at the same cost as DART-PIM's read transfers.
- Endurance assumes the scratch region of a row takes all intermediate values evenly (no wear levelling across rows).

## Effect on the S1 paper and on #42
- The paper's comparison section can state a sharp rule: a stateful-logic filter matches a same-function CMOS filter
  with the same data placement only at <= ~1-2 fJ per switching event at 45 nm (<= ~0.3-1.5 fJ at 7 nm), before
  protection; published gate energies are 2.8 fJ (device simulation) to ~1 pJ (measured array).
- The energy advantage in DART-PIM-style papers comes from the baseline (CPU/GPU), not from the in-memory logic.
- Next (A4): read GenASM, Scrooge, SMX and the FPGA filters to check our digital filter against published digital
  accelerators.

## Sources
- DART-PIM: https://arxiv.org/abs/2411.03832
- RACER (MICRO 2021): https://www.pdl.cmu.edu/PDL-FTP/NVM/21micro_racer.pdf
- OSCAR / adapted RACER (JETCAS 2022): https://ieeexplore.ieee.org/document/9774035
- Singh et al., "Should We Even Optimize for Execution Energy?" (IEEE ESL 2023): https://arxiv.org/abs/2307.03669
- MemSPICE (ASP-DAC 2024): https://arxiv.org/abs/2309.04868
- Bende et al. (VLSID 2024): https://arxiv.org/abs/2310.10460 ; https://ieeexplore.ieee.org/document/10483456
- AM5 (IEEE JETCAS 2026): https://ieeexplore.ieee.org/document/11503235
- SOT-MRAM VCMA IMC unit (IEEE TED 2023): https://ieeexplore.ieee.org/document/10171450
- Sub-pJ RRAM array programming (IRPS 2018): https://ieeexplore.ieee.org/document/8353675
- Lv et al., MTJ CRAM (npj Unconventional Computing 2024): https://pmc.ncbi.nlm.nih.gov/articles/PMC11287819/
- Neuner et al. review (Adv. Electron. Mater. 2026): https://arxiv.org/abs/2602.04035
- O'Connor et al., Fine-Grained DRAM (MICRO 2017): https://www.cs.utexas.edu/users/skeckler/pubs/MICRO_2017_Fine_Grained_DRAM.pdf
- Horowitz, ISSCC 2014 energy table (as reproduced by Sze): https://www.nationalacademies.org/event/docs/DAA3F7877249927230F40427ECFEDFD7C040ED493A34?noSaveAs=1
- On-chip bit transport 600 fJ: https://arxiv.org/abs/2312.08595
