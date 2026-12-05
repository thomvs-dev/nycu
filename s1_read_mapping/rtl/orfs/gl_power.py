"""Gate-level energy of the routed bwf filter (Phase 11 A2). Power from OpenSTA (VCD + routed SPEF).

For one ORFS run (platform, design): build cell models from the Liberty files with Yosys; simulate the routed
netlist zero-delay (no glitches) and with SDF back-annotation of the routed cell delays (OpenSTA write_sdf with
SPEF; glitches as timed); simulate the routed
netlist (6_final.v) with the self-checking testbench on real-read vectors, then read the VCD into OpenSTA
(via OpenROAD) with the routed SPEF and report power. Energy per filter run = P_total x T_clk x cycles per run.
The testbench also checks every distance against the integer reference on the gate-level netlist.

usage: python3 gl_power.py FLOW_DIR PLATFORM DESIGN PERIOD_NS U VECFILE NVEC OUTDIR [MODES=zero,sdf]
"""
import sys, os, re, glob, json, subprocess
FLOW, PLAT, DES, PER, U, VEC, NVEC, OUT = sys.argv[1:9]
PER, U, NVEC = float(PER), int(U), int(NVEC)
MODES = sys.argv[9].split(',') if len(sys.argv) > 9 else ['zero', 'sdf']
EDA = '/opt/eda/bin'
STA = '/opt/src/OpenSTA/build/sta'   # OpenSTA built from source (2026-11-23); the 2022 binaries have no read_vcd
RTL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(OUT, exist_ok=True)
res_dir = f'{FLOW}/results/{PLAT}/{DES}/base'
if PLAT == 'nangate45':
    libs = [f'{FLOW}/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib']
else:
    libs = sorted(glob.glob(f'{FLOW}/objects/{PLAT}/{DES}/base/lib/*.lib'))
    libs = [l for l in libs if 'merged' not in os.path.basename(l)]


def cell_models(delay):
    path = f'{OUT}/cells_{PLAT}_{delay}.v'
    if os.path.exists(path): return path
    tmp = f'{OUT}/cells_{PLAT}_raw.v'
    cmd = '; '.join(f'read_liberty -ignore_miss_func {l}' for l in libs) + f'; write_verilog -noattr {tmp}'
    subprocess.run([f'{EDA}/yosys', '-q', '-p', cmd], check=True)
    txt = open(tmp).read()
    if delay == 'unit':                     # not used any more: equal 1 ps delays overstate glitches ~30x
        out = []
        for mod in re.split(r'(?=^module )', txt, flags=re.M):
            outs = set(re.findall(r'^\s*output\s+(?:\[[^\]]*\]\s*)?(\w+)\s*;', mod, flags=re.M))
            mod = re.sub(r'^(\s*)assign (\w+) =', lambda m: f'{m.group(1)}assign #1 {m.group(2)} =' if m.group(2) in outs else m.group(0), mod, flags=re.M)
            out.append(mod)
        txt = ''.join(out)
    open(path, 'w').write('`timescale 1ps/1ps\n' + txt)
    return path


def sdf_file():
    """SDF from the routed netlist + SPEF (OpenSTA write_sdf), typical field filled with the max value
    (OpenSTA writes (min::max); Icarus reads the typical field)."""
    raw, path = f'{OUT}/{PLAT}_{DES}_raw.sdf', f'{OUT}/{PLAT}_{DES}.sdf'
    tcl = f'{OUT}/sdf_{PLAT}_{DES}.tcl'
    with open(tcl, 'w') as f:
        for l in libs: f.write(f'read_liberty {l}\n')
        f.write(f'read_verilog {res_dir}/6_final.v\nlink_design {DES}\nread_sdc {res_dir}/6_final.sdc\n')
        f.write(f'read_spef {res_dir}/6_final.spef\nset_propagated_clock [all_clocks]\nwrite_sdf -divider . -digits 4 {raw}\n')
        f.write('report_checks -path_delay max -format end -group_path_count 1\n')
    rep = subprocess.run([STA, '-no_init', '-exit', tcl], capture_output=True, text=True).stdout
    txt = open(raw).read()
    if '(TIMESCALE 1ps)' in txt:            # Icarus mis-scales ps SDF files; rewrite in ns
        txt = txt.replace('(TIMESCALE 1ps)', '(TIMESCALE 1ns)')
        txt = re.sub(r'\(([-0-9.]+)::([-0-9.]+)\)', lambda m: f'({float(m.group(1))/1000:.6f}::{float(m.group(2))/1000:.6f})', txt)
    txt = re.sub(r'\(([-0-9.]+)::([-0-9.]+)\)', r'(\1:\2:\2)', txt)
    open(path, 'w').write(txt)
    return path, rep


summary = {}
sdf, sta_rep = sdf_file()
open(f'{OUT}/sta_{PLAT}_{DES}.rpt', 'w').write(sta_rep)
for delay in MODES:
    if delay == 'zero':
        cell_models('zero')
        cells = f'{OUT}/cells_{PLAT}_zerostub.v'
        subprocess.run(['python3', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'add_specify.py'),
                        f'{OUT}/cells_{PLAT}_raw.v', f'{res_dir}/6_final.v', cells, 'nospec'], check=True)
    else:
        if not os.path.exists(f'{OUT}/cells_{PLAT}_raw.v'): cell_models('zero')
        cells = f'{OUT}/cells_{PLAT}_sdf.v'
        subprocess.run(['python3', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'add_specify.py'),
                        f'{OUT}/cells_{PLAT}_raw.v', f'{res_dir}/6_final.v', cells], check=True)
    vcd = f'{OUT}/{PLAT}_{DES}_{delay}.vcd'
    exe = f'{OUT}/tb_{PLAT}_{DES}_{delay}.vvp'
    extra = ['-gspecify', f'-DSDF="{sdf}"'] if delay == 'sdf' else []
    if DES == 'bwf_sys3e':                  # early-reject systolic: closed-loop controller testbench (A7b)
        subprocess.run([f'{EDA}/iverilog', '-g2012', *extra, '-DGATE', f'-DTOP={DES}', f'-DVEC="{VEC}"', f'-DN={NVEC}',
                        *(['-DNOKILL'] if os.environ.get('NOKILL') else []), f'-DPERIOD={PER}', f'-DVCD="{vcd}"', '-o', exe,
                        f'{RTL}/tb_systolic_early.v', f'{res_dir}/6_final.v', cells], check=True)
    elif DES.startswith('bwf_sys'):           # systolic filter: per-cycle stimulus (cycles per run include fill/drain)
        pre = f'{OUT}/stim_{NVEC}'
        subprocess.run(['python3', f'{RTL}/make_systolic_stim.py', VEC, str(NVEC), pre], check=True, capture_output=True)
        nc = sum(1 for _ in open(pre + '.stim'))
        subprocess.run([f'{EDA}/iverilog', '-g2012', *extra, '-DGATE', f'-DTOP={DES}', f'-DSTIM="{pre}.stim"',
                        f'-DEXP="{pre}.exp"', *(['-DEXPMAX=7'] if DES == 'bwf_sys3' else []), f'-DNC={nc}', f'-DNV={NVEC}', f'-DPERIOD={PER}', f'-DVCD="{vcd}"', '-o', exe,
                        f'{RTL}/tb_systolic.v', f'{res_dir}/6_final.v', cells], check=True)
    else:
        subprocess.run([f'{EDA}/iverilog', '-g2012', *extra, '-DGATE', f'-DTOP={DES}', '-DSEMI=1', '-DFREESTART=1', f'-DU={U}', *(['-DEARLY=1'] if DES.endswith('e') else []),
                        f'-DVEC="{VEC}"', f'-DN={NVEC}', f'-DPERIOD={PER}', f'-DVCD="{vcd}"', '-o', exe,
                        f'{RTL}/tb_bwf.v', f'{res_dir}/6_final.v', cells], check=True)
    sim = subprocess.run([f'{EDA}/vvp', '-n', exe], capture_output=True, text=True).stdout
    m = re.search(r'RESULT vectors (\d+) mismatches (\d+) .* cycles (\d+)', sim)
    nvec, mism, cycles = int(m.group(1)), int(m.group(2)), int(m.group(3))
    tcl = f'{OUT}/pwr_{PLAT}_{DES}_{delay}.tcl'
    with open(tcl, 'w') as f:
        for l in libs: f.write(f'read_liberty {l}\n')
        f.write(f'read_verilog {res_dir}/6_final.v\nlink_design {DES}\nread_sdc {res_dir}/6_final.sdc\n')
        f.write(f'read_spef {res_dir}/6_final.spef\nset_propagated_clock [all_clocks]\n')
        f.write(f'read_vcd -scope tb/dut {vcd}\nreport_power -digits 6\n')
    rp = subprocess.run([STA, '-no_init', '-exit', tcl], capture_output=True, text=True)
    rp = rp.stdout + rp.stderr
    open(f'{OUT}/pwr_{PLAT}_{DES}_{delay}.rpt', 'w').write(rp)
    groups = {}
    for g in ['Sequential', 'Combinational', 'Clock', 'Macro', 'Pad', 'Total']:
        mm = re.search(rf'^{g}\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)', rp, flags=re.M)
        if mm: groups[g] = [float(x) for x in mm.groups()]
    ptot = groups['Total'][3]
    cyc_per_run = cycles / nvec
    t_clk = PER * 1e-9                       # tb PERIOD is given in ns on both platforms
    e_run = ptot * t_clk * cyc_per_run
    summary[delay + ('_nokill' if os.environ.get('NOKILL') else '')] = dict(vectors=nvec, mismatches=mism, cycles_per_run=cyc_per_run, power_W=ptot,
                          groups_W=groups, energy_per_run_J=e_run, leakage_W=groups['Total'][2])
    os.remove(vcd)
    print(f'{PLAT} {DES} {delay}-delay: {nvec} vectors, {mism} mismatches, P = {ptot*1e3:.4f} mW, '
          f'E/run = {e_run*1e12:.2f} pJ ({cyc_per_run:.0f} cycles at {PER} ns)', flush=True)
jp = f'{OUT}/power_{PLAT}_{DES}.json'
old = json.load(open(jp)) if os.path.exists(jp) else {}
old.update(summary)
json.dump(old, open(jp, 'w'), indent=1)
