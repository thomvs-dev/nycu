"""A1.1: parametrised banded scoring stage (Gotoh, three matrices) as a NOR-only netlist, plus integer reference.

Same recurrences as affine.py, with mismatch X, gap open O (charged with the first gap base) and extend E as
parameters, B-bit saturating scores and band +-W. Free start (row 0 is 0 for j <= W) and free end (min over the
last row's band). Reference window length L + W.

DART-PIM setting (arXiv 2411.03832v2, Table III and Sec. on WF): w_sub = w_ins = w_del = w_op = w_ex = 1,
gap of length n costs w_op + w_ex (n - 1) = n, eth = 31, 5-bit values, 2 eth + 1 = 63 cells per row.
In this file's convention (gap costs O + E n) that is X = 1, O = 0, E = 1, B = 5, W = 31. With these values
the three-matrix recurrence computes plain banded edit distance (Ins(i,j) >= M(i,j-1) + 1, so M = min(diag + mm,
left + 1, up + 1)); the one-matrix linear cell in netlist.py (B = 5, W = 31) computes the same function.

usage: python3 src/affine_param.py X O E B W [tmr_all]   -> data/netlist_aff_X{X}O{O}E{E}B{B}W{W}[_tmr_all].bin
"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from netlist import Net, save

L = 150


def build(X=1, O=0, E=1, B=5, W=31, protect="none"):
    SAT = 2 ** B - 1
    LR = L + W
    n_in = 2 + 2 * L + 2 * LR
    net = Net(n_in)
    C0, C1 = 0, 1
    rd = lambda i, k: 2 + 2 * (i - 1) + k
    rf = lambda j, k: 2 + 2 * L + 2 * (j - 1) + k
    S = [C1] * B

    def const(v):
        v = min(v, SAT); return [C1 if (v >> k) & 1 else C0 for k in range(B)]

    def sat_add(x, y):
        out, carry = [], None
        for k in range(B):
            if y[k] == C0 and carry is None:
                out.append(x[k]); continue
            if carry is None:
                s = net.XOR(x[k], y[k]); carry = net.AND(x[k], y[k])
            elif y[k] == C0:
                s = net.XOR(x[k], carry); carry = net.AND(x[k], carry)
            else:
                t = net.XOR(x[k], y[k]); s = net.XOR(t, carry)
                carry = net.OR(net.AND(x[k], y[k]), net.AND(t, carry))
            out.append(s)
        if carry is None: return out
        return [net.OR(o, carry) for o in out]

    def add_const(x, c):
        if c == 0: return list(x)
        cb = [(c >> k) & 1 for k in range(B)]
        out, carry = [], None
        for k in range(B):
            if cb[k] and carry is None:
                out.append(net.NOT(x[k])); carry = x[k]
            elif cb[k]:
                out.append(net.XNOR(x[k], carry)); carry = net.OR(x[k], carry)
            elif carry is None:
                out.append(x[k])
            else:
                out.append(net.XOR(x[k], carry)); carry = net.AND(x[k], carry)
        if carry is None: return out
        return [net.OR(o, carry) for o in out]

    def lt(x, y):
        res, eq = None, None
        for k in reversed(range(B)):
            term = net.AND(net.NOT(x[k]), y[k])
            if eq is not None: term = net.AND(eq, term)
            res = term if res is None else net.OR(res, term)
            e = net.XNOR(x[k], y[k]); eq = e if eq is None else net.AND(eq, e)
        return res

    def vmin(x, y):
        s = lt(y, x)
        return [net.MUX(s, x[k], y[k]) for k in range(B)]

    M, I, D = {}, {}, {}
    inband = lambda i, j: abs(i - j) <= W and i >= 0 and j >= 0
    def getM(i, j):
        if not inband(i, j): return S
        if i == 0: return const(0)
        if j == 0: return const(O + E * i)
        return M[(i, j)]
    def getI(i, j):
        if not inband(i, j) or i == 0 or j == 0: return S
        return I[(i, j)]
    def getD(i, j):
        if not inband(i, j) or i == 0 or j == 0: return S
        return D[(i, j)]

    cell = 0
    for i in range(1, L + 1):
        for j in range(max(1, i - W), min(LR, i + W) + 1):
            net.cur_tag = cell
            def logic(i=i, j=j):
                mm = net.OR(net.XOR(rd(i, 1), rf(j, 1)), net.XOR(rd(i, 0), rf(j, 0)))
                ins = vmin(add_const(getM(i, j - 1), O + E), add_const(getI(i, j - 1), E))
                dl = vmin(add_const(getM(i - 1, j), O + E), add_const(getD(i - 1, j), E))
                xm = [mm if (X >> k) & 1 else C0 for k in range(B)]
                d = sat_add(getM(i - 1, j - 1), xm)
                m = vmin(d, vmin(ins, dl))
                return m + ins + dl
            v = net.replicate3(logic) if protect == "tmr_all" else logic()
            M[(i, j)], I[(i, j)], D[(i, j)] = v[:B], v[B:2 * B], v[2 * B:]
            cell += 1
    cands = [M[(L, j)] for j in range(L - W, LR + 1)]
    while len(cands) > 1:
        nxt = [vmin(cands[k], cands[k + 1]) for k in range(0, len(cands) - 1, 2)]
        if len(cands) % 2: nxt.append(cands[-1])
        cands = nxt
    return dict(nin=n_in, a=np.array(net.a, np.int32), b=np.array(net.b, np.int32),
                out=np.array(cands[0], np.int32), B=B, ncell=cell)


def ref_score(reads, refs, X=1, O=0, E=1, B=5, W=31):
    SAT = 2 ** B - 1
    n, LR = reads.shape[0], refs.shape[1]
    assert LR == L + W
    Mp = np.full((n, LR + 1), SAT, np.int32); Dp = np.full((n, LR + 1), SAT, np.int32)
    for j in range(0, W + 1): Mp[:, j] = 0
    sat = lambda v: np.minimum(v, SAT)
    for i in range(1, L + 1):
        Mc = np.full((n, LR + 1), SAT, np.int32); Ic = Mc.copy(); Dc = Mc.copy()
        if i <= W: Mc[:, 0] = min(O + E * i, SAT)
        for j in range(max(1, i - W), min(LR, i + W) + 1):
            mm = (reads[:, i - 1] != refs[:, j - 1]).astype(np.int32)
            mi = Mc[:, j - 1] if abs(i - (j - 1)) <= W and j - 1 >= 0 else SAT
            ii = Ic[:, j - 1] if abs(i - (j - 1)) <= W and j - 1 >= 1 else SAT
            ins = np.minimum(sat(mi + O + E), sat(ii + E))
            mu = Mp[:, j] if abs(i - 1 - j) <= W else SAT
            du = Dp[:, j] if abs(i - 1 - j) <= W and i - 1 >= 1 else SAT
            dl = np.minimum(sat(mu + O + E), sat(du + E))
            dg = Mp[:, j - 1] if abs(i - 1 - (j - 1)) <= W else SAT
            Mc[:, j] = np.minimum(sat(dg + X * mm), np.minimum(ins, dl)); Ic[:, j] = ins; Dc[:, j] = dl
        Mp, Dp = Mc, Dc
    return Mp[:, L - W:LR + 1].min(axis=1)


def name(X, O, E, B, W, protect="none"):
    return f"netlist_aff_X{X}O{O}E{E}B{B}W{W}" + ("_" + protect if protect != "none" else "")


if __name__ == "__main__":
    X, O, E, B, W = (int(a) for a in sys.argv[1:6])
    prot = sys.argv[6] if len(sys.argv) > 6 else "none"
    nl = build(X, O, E, B, W, prot)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    save(nl, os.path.join(root, "data", name(X, O, E, B, W, prot) + ".bin"))
    print(name(X, O, E, B, W, prot), "gates", len(nl["a"]), "cells", nl["ncell"], "gates/cell", round(len(nl["a"]) / nl["ncell"], 1))
