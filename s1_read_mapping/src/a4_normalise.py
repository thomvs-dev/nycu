"""A4: published digital read-mapping hardware normalised to this project's filter task (150 bp read, band +-6,
accept <= 6) where the paper gives enough to do it. Run from s1_read_mapping/: python3 src/a4_normalise.py
Labels: [lit] value from the paper; [derived] arithmetic here; assumptions are stated next to each line.
"""
import json

out = {}
L, E = 150, 6
CELLS = L * (2 * E + 1)                      # banded DP cells per filter run (our task)

# ---- this project [simulated] ----
ours = {
    '45 nm systolic 3-bit, SDF-timed': dict(E=687e-12, area=2391e-6, rate=1 / (156 * 1.1e-9)),
    '45 nm systolic 4-bit, SDF-timed': dict(E=968e-12, area=3116e-6, rate=1 / (156 * 1.1e-9)),
    '7 nm systolic 4-bit, zero-delay..timed': dict(E=(223e-12, 342e-12), area=278e-6, rate=1 / (156 * 0.75e-9)),
}
for k, v in ours.items():
    e = v['E'] if isinstance(v['E'], tuple) else (v['E'], v['E'])
    v.update(E_nJ=(e[0] * 1e9, e[1] * 1e9), pJ_per_cell=(e[0] / CELLS * 1e12, e[1] / CELLS * 1e12),
             runs_s_mm2=v['rate'] / v['area'], GCUPS_mm2=v['rate'] * CELLS / 1e9 / v['area'])   # area in mm^2
out['ours'] = ours

# ---- GenASM (MICRO 2020), 28 nm, synthesis [lit] ----
# per accelerator: GenASM-DC 0.049 mm^2 / 33 mW, DC-SRAM 0.013 mm^2 / 9 mW (pre-alignment filtering runs DC only)
# 100 bp, E = 5: 3.7x the speed of Shouji with 16 units; Shouji: 120M pairs in 0.18 s (VC709, 250 MHz)
shouji_rate = 120e6 / 0.18                      # [lit-derived] pairs/s
gen_rate = 3.7 * shouji_rate                    # [derived] assumes the whole 32-accelerator system
gen_P, gen_A = 32 * (0.033 + 0.009), 32 * (0.049 + 0.013)   # [derived] W, mm^2 (DC + DC-SRAM only)
work = lambda m, e: (m + 2 * e) * m * (e + 1)  # Bitap: text x pattern x (k+1) bit-vector updates
scale = work(L, E) / work(100, 5)
gen = dict(E100_nJ=gen_P / gen_rate * 1e9, scale_to_150_E6=scale, E150_nJ=gen_P / gen_rate * scale * 1e9,
           runs_s_mm2_150=gen_rate / scale / gen_A, note='28 nm; assumes 32 GenASM-DC units do the filtering')
out['GenASM'] = gen

# ---- SMX (MICRO 2025), 22 nm, post-P&R [lit] ----
smx_gcups, smx_area = 1024.0, 0.34            # peak DNA-edit GCUPS, total SMX area (mm^2)
tile = 32
cells_tiled = 2 * tile * tile * (L / tile)     # [derived] band of 13 diagonals covered by ~2 32x32 tiles per 32 rows
smx = dict(peak_GCUPS_mm2=smx_gcups / smx_area,
           runs_s_mm2_peak=smx_gcups * 1e9 / CELLS / smx_area,
           runs_s_mm2_tiled=smx_gcups * 1e9 / cells_tiled / smx_area,
           note='power given as 0.342 mW in the text (likely a unit error); energy not derivable')
out['SMX'] = smx

# ---- NYCU ISCAS 2026, 16 nm Bitap aligner with traceback [lit] ----
iscas = dict(area=0.48, P=0.162, bps=4.017e9)
iscas['E_per_150bp_nJ'] = iscas['P'] / iscas['bps'] * 150 * 1e9   # [derived] if throughput counts read bases
iscas['aln_s_mm2_150'] = iscas['bps'] / 150 / iscas['area']
out['ISCAS2026_16nm'] = iscas

# ---- Tsinghua JSSC 2025, 28 nm measured pangenome mapper [lit] ----
jssc = dict(bp_per_uJ=239, area=5.9, bps=151.8e6)
jssc['uJ_per_150bp_read'] = 150 / jssc['bp_per_uJ']
out['JSSC2025_28nm'] = jssc

# ---- DART-PIM (arXiv 2411.03832) [lit] ----
dp = dict(uJ_per_read=(20.8e3 / 389e6 * 1e6, 34.9e3 / 389e6 * 1e6))
dp['vs_JSSC_per_read'] = (dp['uJ_per_read'][0] / jssc['uJ_per_150bp_read'], dp['uJ_per_read'][1] / jssc['uJ_per_150bp_read'])
out['DART-PIM'] = dp

# ---- FPGA filters [lit] ----
out['FPGA'] = {'Shouji VC709 16 units 100bp E5 (pairs/s)': shouji_rate,
               'HLS Banded-Myers exact filter U250 incl. transfers (pairs/s)': 95.1e6,
               'HLS Banded-Myers kernel only (pairs/s)': 178.8e6}

for k, v in out.items():
    print(k, json.dumps(v, default=str, indent=None)[:600])
json.dump(out, open('results/a4/a4_normalised.json', 'w'), indent=1, default=str)
