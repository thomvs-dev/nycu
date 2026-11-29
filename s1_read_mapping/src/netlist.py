"""NOR-only netlist generator for a banded Wagner-Fischer edit-distance filter.

Read length L, band half-width W, B-bit saturating distance.
Inputs: const0, const1, read bases (2 bits each), ref bases (2 bits each).
Output: B bits of D[L][L].  Every gate is a 2-input NOR, so each gate is one
MAGIC NOR operation in a memristive crossbar.

Two cell variants (step 2 of the plan):
  'minfirst' : D = min(diag + mm, sat_inc(min(up, left)))     (default)
  'threeway' : D = min(min(sat_inc(up), sat_inc(left)), diag + mm)
"""
import numpy as np


class Net:
    def __init__(self, n_inputs):
        self.nin = n_inputs
        self.a, self.b = [], []
        self.tag = []          # cell index for each gate (-1 = shared)
        self.cur_tag = -1
        self.role = []
        self.cur_role = 'other'
        self._not = {}
        self.copy = 0

    def nor(self, x, y):
        self.a.append(x); self.b.append(y); self.tag.append(self.cur_tag); self.role.append(self.cur_role)
        return self.nin + len(self.a) - 1

    def NOT(self, x):
        # no caching across cells so each cell's logic is self-contained
        k = (x, self.cur_tag, self.copy)
        if k not in self._not:
            self._not[k] = self.nor(x, x)
        return self._not[k]

    def OR(self, x, y):  return self.NOT(self.nor(x, y))
    def AND(self, x, y): return self.nor(self.NOT(x), self.NOT(y))

    def XNOR(self, x, y):
        t = self.nor(x, y)
        u = self.nor(x, t)
        v = self.nor(y, t)
        return self.nor(u, v)

    def XOR(self, x, y): return self.NOT(self.XNOR(x, y))

    def MAJ(self, x, y, z):
        """majority of three, 6 NOR gates"""
        n1 = self.nor(x, y); n2 = self.nor(y, z); n3 = self.nor(x, z)
        t = self.nor(n1, n2)
        return self.nor(self.nor(t, t), n3)

    def replicate3(self, fn):
        """run fn three times with separate NOT caches and vote bitwise"""
        base = self.copy; outs = []
        for c in range(3):
            self.copy = base * 4 + c + 1
            outs.append(fn())
        self.copy = base
        r = self.cur_role; self.cur_role = 'voter'
        if isinstance(outs[0], list):
            v = [self.MAJ(outs[0][k], outs[1][k], outs[2][k]) for k in range(len(outs[0]))]
        else:
            v = self.MAJ(*outs)
        self.cur_role = r
        return v

    def MUX(self, s, a, b):
        """s ? b : a"""
        ns = self.NOT(s)
        # (s & b) | (!s & a)  = NOR(NOR(ns, nb), NOR(s, na)) inverted twice
        t1 = self.nor(ns, self.NOT(b))   # s & b
        t2 = self.nor(s, self.NOT(a))    # !s & a
        return self.OR(t1, t2)


def build(L=150, W=6, B=4, variant="minfirst", semi=False, protect="none", K=0, freestart=False, check=False):
    """protect: none | tmr_all | sat_final | sat_chain ; K>0 additionally TMRs the last K rows
    check=True adds a concurrent error-detection (ABFT) check per DP cell: with Dg = D(i-1,j-1) and an
    independently recomputed mismatch bit mm', every fault-free cell satisfies D == Dg or (mm' and D == Dg+1)
    (diagonal property of edit distance; verified on the banded saturating reference). Failing cells set a
    flag (OR over all cells), output as one extra bit above the distance."""
    LR = L + W if semi else L
    n_in = 2 + 2 * L + 2 * LR
    net = Net(n_in)
    C0, C1 = 0, 1
    rd = lambda i, k: 2 + 2 * (i - 1) + k            # read base i (1-based), bit k
    rf = lambda j, k: 2 + 2 * L + 2 * (j - 1) + k    # ref base j
    SAT = [C1] * B

    def const(v):
        v = min(v, 2 ** B - 1)
        return [C1 if (v >> k) & 1 else C0 for k in range(B)]

    def sat_inc(x, c):
        """x + c (c is a 1-bit signal or None for +1), saturating."""
        out, carry = [], c
        for k in range(B):
            if carry is None:                      # +1 on bit 0
                out.append(net.NOT(x[0])); carry = x[0]
            else:
                out.append(net.XOR(x[k], carry))
                xk, ck = x[k], carry
                if protect == "sat_chain" or (protect == "sat_final" and k == B - 1):
                    carry = net.replicate3(lambda: net.AND(xk, ck))
                else:
                    carry = net.AND(xk, ck)
        r = net.cur_role
        net.cur_role = r + ':sat'
        o2 = [net.OR(o, carry) for o in out]
        net.cur_role = r
        return o2

    def lt(x, y):
        """x < y, unsigned, MSB first."""
        res, eq = None, None
        for k in reversed(range(B)):
            term = net.AND(net.NOT(x[k]), y[k])     # x_k=0, y_k=1
            if eq is not None:
                term = net.AND(eq, term)
            res = term if res is None else net.OR(res, term)
            e = net.XNOR(x[k], y[k])
            eq = e if eq is None else net.AND(eq, e)
        return res

    def vmin(x, y):
        r = net.cur_role
        net.cur_role = r + ':cmp'
        s = lt(y, x)                                # y < x -> take y
        net.cur_role = r + ':mux'
        o = [net.MUX(s, x[k], y[k]) for k in range(B)]
        net.cur_role = r
        return o

    def mismatch(i, j):
        net.cur_role = 'mismatch'
        x1 = net.XOR(rd(i, 1), rf(j, 1))
        x0 = net.XOR(rd(i, 0), rf(j, 0))
        return net.OR(x1, x0)

    D = {}
    def get(i, j):
        if abs(i - j) > W or i < 0 or j < 0:
            return SAT
        if i == 0: return const(0 if freestart else j)
        if j == 0: return const(i)
        return D[(i, j)]

    def eqv(x, y):
        e = [net.XNOR(x[k], y[k]) for k in range(B)]
        r = e[0]
        for k in range(1, B): r = net.AND(r, e[k])
        return r

    def cell_check(i, j):
        r = net.cur_role; net.cur_role = 'check'
        dg, d = get(i - 1, j - 1), D[(i, j)]
        mm2 = net.OR(net.XOR(rd(i, 1), rf(j, 1)), net.XOR(rd(i, 0), rf(j, 0)))
        out = []; carry = None                      # saturating Dg + 1
        for k in range(B):
            if carry is None: out.append(net.NOT(dg[0])); carry = dg[0]
            else: out.append(net.XOR(dg[k], carry)); carry = net.AND(dg[k], carry)
        inc = [net.OR(o, carry) for o in out]
        ok = net.OR(eqv(d, dg), net.AND(mm2, eqv(d, inc)))
        net.cur_role = r
        return ok

    flags = []
    cell = 0
    cell_of = {}
    for i in range(1, L + 1):
        for j in range(max(1, i - W), min(LR, i + W) + 1):
            net.cur_tag = cell
            cell_of[cell] = (i, j)
            def logic(i=i, j=j):
                mm = mismatch(i, j)
                net.cur_role = 'diag_add'
                d = sat_inc(get(i - 1, j - 1), mm)
                up, left = get(i - 1, j), get(i, j - 1)
                if variant == "minfirst":
                    net.cur_role = 'min_up_left'; m = vmin(up, left)
                    net.cur_role = 'inc'; m1 = sat_inc(m, None)
                    net.cur_role = 'min_final'; return vmin(d, m1)
                elif variant == "threeway":
                    return vmin(vmin(sat_inc(up, None), sat_inc(left, None)), d)
                raise ValueError(variant)
            if protect == "tmr_all" or i > L - K:
                D[(i, j)] = net.replicate3(logic)
            else:
                D[(i, j)] = logic()
            if check:
                flags.append(cell_check(i, j))
            cell += 1
    if semi:
        net.cur_role = 'end_min'
        cands = [D[(L, j)] for j in range(L - W, LR + 1)]
        while len(cands) > 1:
            nxt = [vmin(cands[k], cands[k + 1]) for k in range(0, len(cands) - 1, 2)]
            if len(cands) % 2: nxt.append(cands[-1])
            cands = nxt
        out = cands[0]
    else:
        out = D[(L, L)]
    if check:
        r = net.cur_role; net.cur_role = 'check'
        oks = flags
        while len(oks) > 1:                         # flag = NOT(AND of all ok bits)
            nxt = [net.AND(oks[k], oks[k + 1]) for k in range(0, len(oks) - 1, 2)]
            if len(oks) % 2: nxt.append(oks[-1])
            oks = nxt
        out = list(out) + [net.NOT(oks[0])]
        net.cur_role = r
    return dict(nin=n_in, a=np.array(net.a, np.int32), b=np.array(net.b, np.int32),
                tag=np.array(net.tag, np.int32), role=np.array(net.role), out=np.array(out, np.int32),
                L=L, W=W, B=B, ncell=cell, cell_of=cell_of, variant=variant, semi=semi, protect=protect, K=K, freestart=freestart)


def save(nl, path):
    with open(path, "wb") as f:
        hdr = np.array([nl["nin"], len(nl["a"]), len(nl["out"])], np.int32)
        hdr.tofile(f); nl["a"].tofile(f); nl["b"].tofile(f); nl["out"].tofile(f)


if __name__ == "__main__":
    import sys
    v = sys.argv[1] if len(sys.argv) > 1 else "minfirst"
    semi = len(sys.argv) > 2 and sys.argv[2] == "semi"
    prot = sys.argv[3] if len(sys.argv) > 3 else "none"
    K = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    fs = len(sys.argv) > 5 and sys.argv[5] == "free"
    chk = len(sys.argv) > 6 and sys.argv[6] == "chk"
    nl = build(variant=v, semi=semi, protect=prot, K=K, freestart=fs, check=chk)
    import os
    name = f"netlist_{v}{'_semi' if semi else ''}" + (f"_{prot}" if prot != "none" else "") + (f"_K{K}" if K else "") + ("_free" if fs else "") + ("_chk" if chk else "")
    save(nl, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", name + ".bin"))
    print(v, "inputs", nl["nin"], "gates", len(nl["a"]), "cells", nl["ncell"],
          "gates/cell", len(nl["a"]) / nl["ncell"])
