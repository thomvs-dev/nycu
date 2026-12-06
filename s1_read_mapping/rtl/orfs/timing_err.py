"""Timing-error model for the early-reject systolic filter (A9, 2026-12-06).
Every delay of the post-route SDF (cells, interconnect, clock tree) is multiplied by k, which stands for a lower supply
voltage at the same clock (k = d(V) / d(1.1 V)); the SDF-annotated gate-level simulation then samples whatever value a
late path holds at the clock edge, so timing errors come out of the real routed paths and the real data.
usage (from s1_read_mapping/): python3 rtl/orfs/timing_err.py FLOW DESIGN PERIOD_NS VECFILE NVEC OUT K1,K2,...
"""
import os, re, sys, json, subprocess
FLOW, DES, PER, VEC, NVEC, OUT, KS = sys.argv[1:8]
KS = [float(k) for k in KS.split(',')]
EDA = '/opt/eda/bin'; RTL = os.path.abspath('rtl'); PW = os.path.abspath('results/a7/power')
os.makedirs(OUT, exist_ok=True)
net = f'{FLOW}/results/nangate45/{DES}/base/6_final.v'
sdf0 = open(f'{PW}/nangate45_{DES}.sdf').read()
cells = os.environ.get('CELLS', f'{PW}/cells_nangate45_sdf.v')
assert os.path.exists(cells), cells
tb = 'tb_systolic_early.v' if DES == 'bwf_sys3e' else None
res = {}
jp = f'{OUT}/timing_err_{DES}_{PER}.json'
if os.path.exists(jp): res = json.load(open(jp))
for k in KS:
    key = f'{k:.3f}'
    if key in res: continue
    body = sdf0.split('(TIMESCALE', 1)
    scaled = re.sub(r'\(([-0-9.]+):([-0-9.]+):([-0-9.]+)\)',
                    lambda m: '(' + ':'.join(f'{float(x) * k:.5f}' for x in m.groups()) + ')', body[1])
    sdf = f'/tmp/te_{DES}_{key}.sdf'
    open(sdf, 'w').write(body[0] + '(TIMESCALE' + scaled)
    exe = f'/tmp/te_{DES}_{key}.vvp'
    subprocess.run([f'{EDA}/iverilog', '-g2012', '-gspecify', f'-DSDF="{sdf}"', '-DGATE', f'-DTOP={DES}',
                    f'-DVEC="{VEC}"', f'-DN={NVEC}', f'-DPERIOD={PER}', '-o', exe,
                    f'{RTL}/{tb}', net, cells], check=True)
    sim = subprocess.run([f'{EDA}/vvp', '-n', exe], capture_output=True, text=True, timeout=7200).stdout
    m = re.search(r'RESULT vectors (\d+) mismatches (\d+) kills (\d+) bad_kills (\d+) survivors (\d+) accepts dut (\d+) ref (\d+) cycles (\d+)', sim)
    d = re.search(r'DECISIONS false_reject_out (\d+) false_accept (\d+) bad_kills (\d+) edist_errors (\d+)', sim)
    if not m:
        res[key] = dict(error=sim[-500:]); print(k, 'no result', sim[-300:]); continue
    v = dict(zip(['vectors', 'mismatches', 'kills', 'bad_kills', 'survivors', 'acc_dut', 'acc_ref', 'cycles'], map(int, m.groups())))
    v.update(dict(zip(['false_reject_out', 'false_accept', 'bad_kills2', 'edist_errors'], map(int, d.groups()))))
    v['timeout'] = 'TIMEOUT' in sim
    res[key] = v
    print(f'k={k:.3f}: ' + ', '.join(f'{a}={b}' for a, b in v.items()), flush=True)
    json.dump(res, open(jp, 'w'), indent=1)
    os.remove(sdf); os.remove(exe)
json.dump(res, open(jp, 'w'), indent=1)
