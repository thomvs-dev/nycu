"""Add specify path blocks to Yosys-generated Liberty cell models so Icarus can back-annotate SDF IOPATH delays.
Combinational cells: (in => out) = (0.001, 0.001) for every input/output pair (a zero placeholder makes Icarus drop
the path, and then SDF has nothing to annotate). Sequential cells: clock-to-output paths, so SDF clock-to-Q
delays apply.
Also writes empty modules for cells that the netlist uses but the Liberty files do not define
(tap, filler, decap cells: physical only).
usage: python3 add_specify.py cells_in.v netlist.v cells_out.v [nospec]
"""
import re, sys
src, netlist, dst = sys.argv[1:4]
nospec = len(sys.argv) > 4 and sys.argv[4] == 'nospec'
txt = open(src).read()
mods = re.split(r'(?=^module )', txt, flags=re.M)
out, defined = [], set()
for m in mods:
    hm = re.match(r'module (\w+)\(', m)
    if not hm:
        out.append(m); continue
    defined.add(hm.group(1))
    ins = re.findall(r'^\s*input\s+(?:\[[^\]]*\]\s*)?(\w+)\s*;', m, flags=re.M)
    outs = re.findall(r'^\s*output\s+(?:\[[^\]]*\]\s*)?(\w+)\s*;', m, flags=re.M)
    if not nospec and ins and outs:
        if 'reg ' not in m:
            paths = [(i, o) for i in ins for o in outs]
        else:                                   # sequential: clock-to-output paths only
            clks = set(re.findall(r'always @\((?:pos|neg)edge (\w+)', m))
            paths = [(c, o) for c in clks for o in outs]
        if paths:
            spec = '  specify\n' + ''.join(f'    ({i} => {o}) = (0.001, 0.001);\n' for i, o in paths) + '  endspecify\n'
            m = re.sub(r'endmodule\s*$', spec + 'endmodule\n', m.rstrip() + '\n')
    out.append(m)
used = set(re.findall(r'^\s*(\w+)\s+\w+\s*\(', open(netlist).read(), flags=re.M)) - {'module', 'input', 'output', 'wire', 'assign', 'reg'}
stubs = sorted(u for u in used if u not in defined and re.search(r'(TAP|FILL|DECAP|TIE|ENDCAP|WELL)', u, re.I))
missing = sorted(u for u in used if u not in defined and u not in stubs and not u.startswith('bwf'))
open(dst, 'w').write('`timescale 1ns/1ps\n' + ''.join(out) + ''.join(f'module {s}(); endmodule\n' for s in stubs))
print('cells', len(defined), 'stubs', stubs, 'missing', missing)
