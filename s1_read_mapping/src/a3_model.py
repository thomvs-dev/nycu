"""A3: energy, throughput and endurance of the in-memory (stateful NOR) filter against the digital CMOS filter.

Every input below is either [simulated] in this project (gate counts, switching activity, digital energy and
area), [lit] from a cited paper, or [derived] from those. Run from s1_read_mapping/: python3 src/a3_model.py
Writes results/a3/model.json and prints the tables used in A3_RESULTS.md.
"""
import json

# ---------------- in-memory side ----------------
ACT = json.load(open('results/a3/activity.json'))
ALPHA = ACT['3']['real_bfragilis']['alpha_mean']               # [simulated] fraction of NOR outputs = 0
GATES = {'DART-PIM mapping (3-bit, 254,585 NOR) [lit]': 254585,  # DART-PIM Table IV, linear WF NOR cycles
         'this work, 3-bit (319,882 NOR) [sim]': ACT['3']['gates'],
         'this work, 4-bit (431,521 NOR) [sim]': ACT['4']['gates']}
# energy per switching event (init write or switching evaluation) per device scenario, J
DEV = {
    'SOT-MRAM+VCMA write, device sim, 28 nm (TED 2023) [lit, sim]': 2.804e-15,
    'RACER aggressive ReRAM projection (MICRO 2021 Tab.1) [lit, proj]': 6.4e-15,
    'RACER evaluation value (MICRO 2021 Sec.6) [lit, assumed]': 12.8e-15,
    'RACER conservative = DART-PIM (90 fJ) [lit, proj]': 90e-15,
    'MRAM NAND crossbar AM5, 28 nm (JETCAS 2026; eval 98 + write 40.7 fJ per gate) [lit, sim]': None,
    'VTEAM SPICE, 1.3 ns (ESL 2023; init 75.6 + eval 8.6/88.0 fJ) [lit, sim]': None,
    'HfO2 RRAM kb-array programming with switch detection, ~1 pJ (IRPS 2018) [lit, meas]': 1e-12,
}

def e_gate(name):
    """Energy per NOR gate = one initialisation + one evaluation (switching with probability ALPHA)."""
    if name.startswith('MRAM NAND'):
        return 98e-15 + 40.7e-15
    if name.startswith('VTEAM'):
        return 75.56e-15 + ALPHA * 87.96e-15 + (1 - ALPHA) * 8.6e-15
    e = DEV[name]
    return e * (1 + ALPHA)        # init always dissipates ~one switch energy; evaluation switches with prob. ALPHA

OVH = (20.8 / 16.6, 34.9 / 18.8)          # [derived] DART-PIM total / DP-memory compute energy (controllers, RISC-V, peripherals)
IM_DATA = 76.5 / 389e6 / 1000              # [derived] DART-PIM transfer energy per read / ~1000 PLs per read, J per candidate

# ---------------- digital side ----------------
DIG = {   # energy per filter run, logic only, J [simulated, A2b and A3]
    '45 nm systolic, 4-bit, SDF-timed': 968.16e-12,
    '7 nm systolic, 4-bit, zero-delay .. timed (approx.)': (222.73e-12, 342e-12),
}
try:
    s3 = json.load(open('results/a3/power_sys3/power_nangate45_bwf_sys3.json'))
    DIG['45 nm systolic, 3-bit, SDF-timed'] = s3['sdf']['energy_per_run_J']
    DIG['45 nm systolic, 3-bit, zero-delay'] = s3['zero']['energy_per_run_J']
except Exception as ex:
    print('no 3-bit digital result yet:', ex)
BITS = 300 + 312                                  # read + reference window per candidate
SRAM_PJB = (0.16e-12, 0.16e-12 + 0.6e-12)        # [lit] 8 KB SRAM 5 pJ/32 b (Horowitz 2014); + 0.6 pJ/b across a chip
HBM2_ACT, HBM2_PJB = 909e-12, 2.68e-12 + 0.80e-12  # [lit] O'Connor MICRO 2017 Table 3 (activate; on-die + I/O per bit)
DDR_PJB = 640e-12 / 32                            # [lit] 32-bit DRAM read 640 pJ (Horowitz 2014)
DATA = {
    'D0 logic only': (0.0, 0.0),
    'D2 location-bucketed, on-chip SRAM': (BITS * SRAM_PJB[0], BITS * SRAM_PJB[1]),
    'D1 random HBM2 access per candidate (64 B)': (HBM2_ACT + 512 * HBM2_PJB,) * 2,
    'D1 random DDR access per candidate (64 B)': (512 * DDR_PJB,) * 2,
}

def lohi(x):
    return x if isinstance(x, tuple) else (x, x)

out = {'alpha': ALPHA, 'gates': GATES, 'overhead': OVH, 'im_data_J': IM_DATA}
print(f'alpha (switching NOR fraction, real windows, 3-bit) = {ALPHA:.3f}\n')

# 1. in-memory energy per filter run
print('In-memory energy per filter run (nJ), core array only; x1.25-1.86 with DART-PIM control/peripherals')
im = {}
for d in DEV:
    row = {}
    for g, n in GATES.items():
        row[g] = n * e_gate(d)
    im[d] = row
    print(f'  {d[:70]:70s} ' + '  '.join(f'{v*1e9:7.2f}' for v in row.values()))
out['im_per_run_J'] = im

# 2. digital energy per run with data movement, and break-even energy per switching event
print('\nDigital energy per filter run (nJ) and break-even energy per switching event (fJ) for the 3-bit mappings')
be = {}
for dk, dv in DIG.items():
    for mk, mv in DATA.items():
        lo = lohi(dv)[0] + mv[0]; hi = lohi(dv)[1] + mv[1]
        row = {'digital_nJ': (lo * 1e9, hi * 1e9)}
        for g in list(GATES)[:2]:
            ev = GATES[g] * (1 + ALPHA)
            imd = 0.0 if mk.startswith('D0') else IM_DATA      # logic-only case: no data movement on either side
            row[g] = ((lo - imd) / ev * 1e15, (hi - imd) / ev * 1e15)
        be[f'{dk} + {mk}'] = row
        print(f'  {dk[:44]:44s} {mk[:40]:40s} dig {lo*1e9:6.2f}-{hi*1e9:6.2f} nJ | break-even '
              + ' / '.join(f'{a:5.2f}-{b:5.2f}' for a, b in [row[g] for g in list(GATES)[:2]]) + ' fJ')
out['break_even'] = be

# 3. ratio in-memory / digital for the headline cases (3-bit both sides where available)
dref = DIG.get('45 nm systolic, 3-bit, SDF-timed', DIG['45 nm systolic, 4-bit, SDF-timed'])
d7 = DIG['7 nm systolic, 4-bit, zero-delay .. timed (approx.)']
print('\nIn-memory / digital energy per run (>1: in-memory uses more), DART-PIM mapping, core only (with overhead)')
ratios = {}
for d in DEV:
    eim = GATES['DART-PIM mapping (3-bit, 254,585 NOR) [lit]'] * e_gate(d) + IM_DATA
    r = {}
    for lab, dig, data in [('45nm D2', dref, DATA['D2 location-bucketed, on-chip SRAM']),
                           ('45nm D1-HBM2', dref, DATA['D1 random HBM2 access per candidate (64 B)']),
                           ('45nm D1-DDR', dref, DATA['D1 random DDR access per candidate (64 B)']),
                           ('7nm D2', d7, DATA['D2 location-bucketed, on-chip SRAM']),
                           ('7nm D1-HBM2', d7, DATA['D1 random HBM2 access per candidate (64 B)'])]:
        dl, dh = lohi(dig)[0] + data[0], lohi(dig)[1] + data[1]
        r[lab] = (eim / dh, eim / dl, eim * OVH[0] / dh, eim * OVH[1] / dl)
    ratios[d] = r
    print(f'  {d[:60]:60s} ' + ' '.join(f'{k}:{v[0]:.2g}-{v[1]:.2g}({v[2]:.2g}-{v[3]:.2g})' for k, v in r.items()))
out['ratios'] = ratios

# 4. per read with protection and host work (A1 measurements), 45 nm D2 digital as host and baseline
PROT = {'none': 1.0, 'last-10 TMR': 1.12, 'check (4-bit)': 612990 / 319882, 'check+last-10 TMR (4-bit)': 664730 / 319882,
        'full TMR': 3.11}
# [simulated, A1] verifications per read (V) and host filter recomputes per read (R) at 1e-5, section 9 design
CASES = {'B. fragilis, 1e-5': dict(c=1.65, V0=1.0, rows={'none': (1.04, 0), 'last-10 TMR': (1.04, 0),
                                   'full TMR': (1.0, 0), 'check (4-bit)': (1.04, 0.02)}),
         'chr21, 1e-5': dict(c=40.0, V0=1.53, rows={'none': (1.99, 0), 'last-10 TMR': (1.73, 0), 'full TMR': (1.50, 0),
                             'check (4-bit)': (1.99, 1.5)})}
VER_EQ = 150 * 170 / (150 * 13)            # one exact verification ~ 13 banded filter runs of work [derived]
dig_run = dref + DATA['D2 location-bucketed, on-chip SRAM'][0]
print('\nPer read (uJ), DART-PIM mapping, 90 fJ and 12.8 fJ per switch; digital D2 45 nm; host work priced as digital')
per_read = {}
for cname, cs in CASES.items():
    for d in ['RACER evaluation value (MICRO 2021 Sec.6) [lit, assumed]', 'RACER conservative = DART-PIM (90 fJ) [lit, proj]']:
        for p, (V, R) in cs['rows'].items():
            eim = cs['c'] * (GATES['DART-PIM mapping (3-bit, 254,585 NOR) [lit]'] * e_gate(d) * PROT[p] + IM_DATA)
            host = (max(0.0, V - cs['V0']) * VER_EQ + R) * dig_run
            edig = cs['c'] * dig_run
            per_read[f'{cname} | {d[:30]} | {p}'] = dict(im_uJ=(eim + host) * 1e6, host_uJ=host * 1e6, dig_uJ=edig * 1e6,
                                                         ratio=(eim + host) / edig)
            print(f'  {cname:18s} {d[:22]:22s} {p:26s} IM {(eim+host)*1e6:8.3f} (host {host*1e6:6.3f})  dig {edig*1e6:7.4f}  x{(eim+host)/edig:6.1f}')
out['per_read'] = per_read

# 5. throughput and area
T_CYC = (2e-9, 3e-9)                       # [lit] DART-PIM 2 ns MAGIC/write cycle; RACER 3 ns clock
CYC = 258620                               # [lit] DART-PIM linear WF cycles (NOR + write)
XB_UM2, ROWS = 944.0, 32                   # [lit] DART-PIM crossbar area, linear WF buffer rows per crossbar
t_run = (CYC * T_CYC[0], CYC * T_CYC[1])
xb_rate = (ROWS / t_run[1], ROWS / t_run[0])
dens = (xb_rate[0] / XB_UM2 * 1e6, xb_rate[1] / XB_UM2 * 1e6)
N_INST = 389e6 * 1000                      # [lit] 389M reads x ~1000 PLs per read
sys_rate = (N_INST / 174.0, N_INST / 43.8) # [lit] 43.8-174 s execution
sys_dens = (sys_rate[0] / 8170, sys_rate[1] / 8170)
DIG_DENS = {'45 nm 4-bit': 1.9e9, '45 nm 3-bit': 1 / (156 * 1.1e-9) / 2391e-6, '7 nm 4-bit': 31e9}  # [simulated, A2b/A3] runs/s/mm^2
print(f'\nThroughput: {t_run[0]*1e3:.2f}-{t_run[1]*1e3:.2f} ms per run per row; crossbar {xb_rate[0]:.0f}-{xb_rate[1]:.0f} runs/s; '
      f'{dens[0]/1e6:.0f}-{dens[1]/1e6:.0f} M runs/s per mm^2 of crossbar; DART-PIM system {sys_rate[0]:.2e}-{sys_rate[1]:.2e} runs/s, '
      f'{sys_dens[0]/1e6:.2f}-{sys_dens[1]/1e6:.2f} M runs/s per mm^2 (8,170 mm^2)')
need = {k: (sys_rate[0] / v, sys_rate[1] / v) for k, v in DIG_DENS.items()}
print('Digital filter logic area for the same rate: ' + ', '.join(f'{k} {a:.2f}-{b:.2f} mm^2' for k, (a, b) in need.items()))
bw = sys_rate[1] * 64
print(f'D1 DRAM bandwidth at the top rate: {bw/1e9:.0f} GB/s (64 B per candidate)')
out['throughput'] = dict(t_run_s=t_run, crossbar_runs_s=xb_rate, crossbar_density=dens, sys_rate=sys_rate,
                         sys_density=sys_dens, digital_area_mm2=need, d1_bandwidth_Bps=bw)

# 6. endurance
EV = GATES['DART-PIM mapping (3-bit, 254,585 NOR) [lit]'] * 2 * ALPHA   # cell state changes: init switches a 0 back to 1 (p ~ ALPHA), evaluation 1 -> 0 (p = ALPHA)
SCR = (130, 1024)            # [derived] scratch cells per row: 1024 columns - 594 b reference segment - 300 b read; or whole row
w_run = (EV / SCR[1], EV / SCR[0])
runs_per_row = N_INST / (8 * 2**20 * ROWS)   # 8M crossbars x 32 rows
w_genome = (w_run[0] * runs_per_row, w_run[1] * runs_per_row)
busy_rate = (w_run[0] / t_run[1], w_run[1] / t_run[0])
print(f'\nEndurance: {EV:.0f} cell state changes per run; {w_run[0]:.0f}-{w_run[1]:.0f} writes per scratch cell per run; '
      f'{runs_per_row:.0f} runs per row per human genome -> {w_genome[0]:.2e}-{w_genome[1]:.2e} writes per cell per genome; '
      f'{busy_rate[0]:.2e}-{busy_rate[1]:.2e} writes/cell/s while busy')
life = {}
for E in (1e6, 1e9, 1e12, 1e15):
    life[E] = dict(genomes=(E / w_genome[1], E / w_genome[0]), busy_s=(E / busy_rate[1], E / busy_rate[0]))
    print(f'  endurance {E:.0e}: {E/w_genome[1]:.3g}-{E/w_genome[0]:.3g} human genomes; '
          f'{E/busy_rate[1]:.3g}-{E/busy_rate[0]:.3g} s of continuous computing')
out['endurance'] = dict(events_per_run=EV, writes_per_cell_run=w_run, runs_per_row_genome=runs_per_row,
                        writes_per_cell_genome=w_genome, life={str(k): v for k, v in life.items()})
json.dump(out, open('results/a3/model.json', 'w'), indent=1, default=str)
