"""NOR-only rebuild of the DATE 2024 'DNA string matching' kernel: similarity = number of matching
characters between a 16-character query and a 16-character reference (2-bit encoding), 5-bit count.
Their version uses MAJ3/MAJ5 full adders on STT-MRAM CRAM; this one is MAGIC-NOR, so gate counts and
masking differ. Used only as a sanity check of their metric and error-rate scale."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from netlist import Net, save

NCH, B = 16, 5

def build():
    n_in = 2 + 4 * NCH
    net = Net(n_in)
    C0 = 0
    q = lambda i, k: 2 + 2 * i + k
    r = lambda i, k: 2 + 2 * NCH + 2 * i + k
    cnt = [C0] * B
    for i in range(NCH):
        net.cur_tag = i
        eq = net.AND(net.XNOR(q(i, 1), r(i, 1)), net.XNOR(q(i, 0), r(i, 0)))
        carry, new = eq, []
        for k in range(B):                       # ripple increment by eq
            new.append(net.XOR(cnt[k], carry))
            carry = net.AND(cnt[k], carry)
        cnt = new
    return dict(nin=n_in, a=np.array(net.a, np.int32), b=np.array(net.b, np.int32),
                out=np.array(cnt, np.int32), B=B)

def instances(n, rng):
    qs = rng.integers(0, 4, (n, NCH)); rs = rng.integers(0, 4, (n, NCH))
    x = np.zeros((n, 2 + 4 * NCH), np.uint8); x[:, 1] = 1
    x[:, 2:2 + 2 * NCH:2] = qs & 1; x[:, 3:2 + 2 * NCH:2] = qs >> 1
    x[:, 2 + 2 * NCH::2] = rs & 1; x[:, 3 + 2 * NCH::2] = rs >> 1
    return x, (qs == rs).sum(1)

if __name__ == "__main__":
    nl = build()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    save(nl, os.path.join(root, "data", "netlist_hamming16.bin"))
    print("hamming16 gates", len(nl["a"]))
