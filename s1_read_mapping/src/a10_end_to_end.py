"""A10 (2026-12-06): per-read comparison with DART-PIM at DART-PIM's own workload (389 M reads, ~1,000 filter
candidates per read on the whole human genome; A3), using this project's measured per-candidate energies.
Inputs: results/a8/a8_<genome>_<n>_sys3e_sdf.json (chr21, chr1, chr1+chr2), A3/A5 constants. Output: results/a10/."""
import json, os, numpy as np
OUT = 'results/a10'; os.makedirs(OUT, exist_ok=True)
G = {'chr21': ('a8_chr21_10000_sys3e_sdf.json', 38.0e6), 'chr1': ('a8_chr1_3000_sys3e_sdf.json', 230.5e6),
     'chr1+chr2': ('a8_chr1_2_3000_sys3e_sdf.json', 471.0e6)}
C_READ = 1000.0                      # DART-PIM filter instances per read (3.9e11 / 389e6, A3)
DP_RUN = 45.9e-9                     # DART-PIM linear WF instance, J [lit]
DP_CTRL = (1.25, 1.86)               # DART-PIM control / peripheral overhead [lit]
IM_DATA = 76.5 / 389e6 / 1000        # read transfers per candidate, J (DART-PIM) - charged to both sides
AFF_NOR, ALPHA, E_SW = 1288281, 0.62, 90e-15   # in-memory affine aligner per verification (DART-PIM energy figure)
CMOS_VER = 13 * 0.69e-9              # exact host verification ~ 13 filter-run equivalents at 45 nm (A5)
rows = {}
for name, (f, bp) in G.items():
    r = json.load(open('results/a8/' + f))
    m = r['mem']
    B = str(max(int(k) for k in m['RRAM']['batches']))
    rram = m['RRAM']['batches'][B]['energy_early']['total']
    sram = m['SRAM']['batches'][B]['energy_early']['total']
    rows[name] = dict(bp=bp, cand_per_read=r['candidates'] / r['reads'], accept=r['accept'], work=r['mean_rows'] / 150,
                      E_rram=rram[0], E_sram=tuple(sram))
    print(f"{name}: {bp/1e6:.0f} Mbp, {rows[name]['cand_per_read']:.1f} cand/read, accept {r['accept']:.4f}, work {rows[name]['work']:.3f}, "
          f"E/cand RRAM {rram[0]*1e12:.0f} pJ, SRAM {sram[0]*1e12:.0f}-{sram[1]*1e12:.0f} pJ")
# work fraction vs log2(genome size): extrapolate to 3.1 Gbp (whole genome, ACGT ~2.9 Gbp)
x = np.log2([v['bp'] for v in rows.values()]); y = np.array([v['work'] for v in rows.values()])
a, b = np.polyfit(x, y, 1); w_wg = a * np.log2(2.9e9) + b
acc = np.array([v['accept'] for v in rows.values()]); a2, b2 = np.polyfit(x, np.log(acc), 1); acc_wg = float(np.exp(a2 * np.log2(2.9e9) + b2))
print(f"work fraction fit: {a:.4f} per doubling; whole genome (2.9 Gbp) {w_wg:.3f}; accept {acc_wg:.4f}")
# per-candidate energy scales with rows processed: filter part ~ (rows + 4) x E_row; data part ~ words
c12 = rows['chr1+chr2']
res = dict(genomes=rows, fit=dict(slope=a, work_wg=w_wg, accept_wg=acc_wg))
acc_n = C_READ * c12['accept']       # verifications per read (conservative: chr1+chr2 accept rate)
ours = {}
for mem, E in (('RRAM', c12['E_rram']), ('SRAM buffer', c12['E_sram'][1])):
    filt = C_READ * E; data = C_READ * IM_DATA; ver = acc_n * CMOS_VER
    ours[mem] = dict(filter=filt, read_transfer=data, verification=ver, total=filt + data + ver)
dp_filter = [C_READ * DP_RUN * k for k in DP_CTRL]
dp_ver = acc_n * AFF_NOR * (1 + ALPHA) * E_SW
dp = dict(filter=dp_filter, read_transfer=C_READ * IM_DATA, verification=dp_ver,
          total=[f + C_READ * IM_DATA + dp_ver for f in dp_filter])
res.update(ours=ours, dartpim=dp, cand_per_read=C_READ, verif_per_read=acc_n)
for k, v in ours.items():
    print(f"ours ({k}): filter {v['filter']*1e6:.2f} uJ + reads {v['read_transfer']*1e6:.2f} + verification {v['verification']*1e6:.2f} = {v['total']*1e6:.2f} uJ per read")
print(f"DART-PIM: filter {dp_filter[0]*1e6:.1f}-{dp_filter[1]*1e6:.1f} uJ + reads {dp['read_transfer']*1e6:.2f} + in-memory alignment {dp_ver*1e6:.2f} = "
      f"{dp['total'][0]*1e6:.1f}-{dp['total'][1]*1e6:.1f} uJ per read (DART-PIM's own system model: 53-90 uJ)")
for k, v in ours.items():
    print(f"  ratio vs {k}: {dp['total'][0]/v['total']:.0f}-{dp['total'][1]/v['total']:.0f}x; whole run 389 M reads: ours {v['total']*389e6/1e3:.2f} kJ vs DART-PIM {dp['total'][0]*389e6/1e3:.1f}-{dp['total'][1]*389e6/1e3:.1f} kJ")
json.dump(res, open(f'{OUT}/end_to_end.json', 'w'), indent=1, default=float)
