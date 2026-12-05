"""Test and power vectors for bwf_filter.v from the S1 instance generators and the integer reference.
Each line: hex of {expected dist (4 bits), ref bases (LR x 2 bits), read bases (L x 2 bits)}, base 0 in the
least significant bits. Writes rtl/vec_<name>.hex and prints the count.
usage (from s1_read_mapping/): python3 rtl/make_vectors.py synth_global | synth_semi | real_semi N | real_chr21 N
"""
import sys, os
sys.path.insert(0, 'src')
import numpy as np
from instances import make, ref_distance, L, W
from run import CLASSES

def write(name, reads, refs, dist):
    LR = refs.shape[1]
    with open(f'rtl/vec_{name}.hex', 'w') as f:
        for r, q, d in zip(reads, refs, dist):
            v = int(d)
            for b in q[::-1]: v = (v << 2) | int(b)
            for b in r[::-1]: v = (v << 2) | int(b)
            f.write(f'{v:0{(4 + 2 * LR + 2 * L + 3) // 4}x}\n')
    print(name, len(dist), 'vectors, LR', LR, 'accept rate', float(np.mean(dist <= 6)))

kind = sys.argv[1]
if kind.startswith('synth'):
    semi = kind == 'synth_semi'
    rng = np.random.default_rng(77)
    R, Q = [], []
    for c in ['true_0_2', 'true_5_6', 'decoy_7_10', 'random', 'true_k6', 'decoy_k7']:
        r, q = make(CLASSES[c], 200, rng, 0.15 if c != 'random' else 0.0, semi)
        R.append(r); Q.append(q)
    R, Q = np.concatenate(R), np.concatenate(Q)
    write(kind, R, Q, ref_distance(R, Q, freestart=semi))
elif kind == 'real_chr21':
    from realreads import load_genome, Index, simulate_reads, build_candidates
    n = int(sys.argv[2])
    g, _ = load_genome('data/genome/chr21_acgt.fna.gz'); idx = Index(g, 15, 10)
    reads, truth = simulate_reads(g, 400, 0.002, seed=21)
    rows, ro, win, _ = build_candidates(g, reads, truth, idx)
    sel = np.random.default_rng(5).permutation(len(rows))[:n]
    ro, win = ro[sel], win[sel]
    write(f'real_chr21_{n}', ro, win, ref_distance(ro, win, freestart=True))
else:
    from realreads import load_genome, Index, simulate_reads, build_candidates
    n = int(sys.argv[2])
    g, _ = load_genome('data/genome/bfragilis.fna.gz'); idx = Index(g, 15, 10)
    reads, truth = simulate_reads(g, 4000, 0.002, seed=11)
    rows, ro, win, _ = build_candidates(g, reads, truth, idx)
    sel = np.random.default_rng(5).permutation(len(rows))[:n]
    ro, win = ro[sel], win[sel]
    write(f'real_semi_{n}', ro, win, ref_distance(ro, win, freestart=True))
