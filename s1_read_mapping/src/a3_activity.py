"""A3: gate count and switching activity of the NOR netlist on real and synthetic filter windows.

For every gate, the fraction of instances whose NOR output is 0. In MAGIC the output cell is initialised to 1 (LRS)
and switches to 0 (HRS) only when an input is 1, so this fraction (alpha) is the probability that an evaluation
switches the output cell. If output cells are reused, an initialisation switches the cell only when the previous
occupant held 0, which is also ~alpha on average. DART-PIM counts one evaluation switch and one write per gate.
usage (from s1_read_mapping/): python3 src/a3_activity.py [N_REAL]
"""
import sys, json
sys.path.insert(0, 'src')
import numpy as np
from netlist import build
from instances import make, ref_distance, pack_inputs, L, W
from run import CLASSES


def evaluate(nl, x):
    """x: (n, nin) uint8 inputs. Returns per-gate zero fraction and the output bits (n, nout)."""
    n = x.shape[0]
    pk = np.packbits(x.astype(bool), axis=0, bitorder='little')          # (ceil(n/8), nin)
    nb = pk.shape[0]
    vals = np.zeros((nl['nin'] + len(nl['a']), nb), np.uint8)
    vals[:nl['nin']] = pk.T
    a, b = nl['a'], nl['b']
    zeros = np.zeros(len(a), np.int64)
    valid = np.unpackbits(np.ones((nb,), np.uint8) * 255, bitorder='little')[:n].sum()
    pad_mask = np.packbits(np.r_[np.ones(n, bool), np.zeros(nb * 8 - n, bool)], bitorder='little')
    base = nl['nin']
    for g in range(len(a)):
        v = ~(vals[a[g]] | vals[b[g]])
        vals[base + g] = v
        zeros[g] = n - int(np.unpackbits(v & pad_mask, bitorder='little').sum())
    outbits = np.unpackbits(vals[nl['out']], axis=1, bitorder='little')[:, :n].T
    return zeros / n, outbits


def windows_real(nreal):
    from realreads import load_genome, Index, simulate_reads, build_candidates
    g, _ = load_genome('data/genome/bfragilis.fna.gz'); idx = Index(g, 15, 10)
    reads, truth = simulate_reads(g, 4000, 0.002, seed=11)
    rows, ro, win, _ = build_candidates(g, reads, truth, idx)
    sel = np.random.default_rng(5).permutation(len(rows))[:nreal]
    return ro[sel], win[sel]


def main():
    nreal = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    sets = {'real_bfragilis': windows_real(nreal)}
    rng = np.random.default_rng(31)
    for c in ['random', 'decoy_7_10', 'true_0_2']:
        sets['synth_' + c] = make(CLASSES[c], 1024, rng, 0.0 if c == 'random' else 0.15, True)
    res = {}
    for B in (4, 3):
        nl = build(B=B, semi=True, freestart=True)
        ng = len(nl['a'])
        res[B] = {'gates': ng, 'cells': nl['ncell']}
        for name, (rd, rf) in sets.items():
            x = pack_inputs(rd, rf)
            alpha, ob = evaluate(nl, x)
            d = (ob[:, :B] * (1 << np.arange(B))).sum(1)
            ref = ref_distance(rd, rf, freestart=True)
            ok_dec = float(np.mean((d <= 6) == (ref <= 6)))
            ok_val = float(np.mean(d == np.minimum(ref, 2 ** B - 1)))
            res[B][name] = dict(n=len(rd), alpha_mean=float(alpha.mean()), decisions_match=ok_dec,
                                values_match=ok_val, accept_rate=float(np.mean(ref <= 6)))
            print(B, name, res[B][name], flush=True)
    json.dump(res, open('results/a3/activity.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
