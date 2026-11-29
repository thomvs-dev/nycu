"""A0 reproduction: one headline cell per S1_results section (synthetic workloads), original seeds.
Run from the S1 code root:  python3 /path/repro_synth.py
"""
import sys, json, math, time
sys.path.insert(0, 'src')
from run import *            # campaign, CLASSES, wilson, instances, simulate
import numpy as np

out = {}
t0 = time.time()
net = 'data/netlist_minfirst.bin'

# Section 4: init-write failure (forced 0), single fault, true 5-6 edits -> doc 0.80%
r = campaign(net, 'true_5_6', 100000, 6, 0, seed=31, env={'SINGLE_KIND': '4'})
out['s4_initfail_single_true56'] = r['flip_rate'][0]
print(f"S4 init-fail single, true 5-6 flipped: {r['flips']}/100000 = {r['flip_rate'][0]:.2%} (doc 0.80%)  {time.time()-t0:.0f}s", flush=True)

# Section 5: last-10-row TMR, random decoy accepted at 1e-5 -> doc 0.06%; plus exactness on 2000/class
nk = 'data/netlist_minfirst_K10.bin'
for c in ['true_5_6', 'random']:
    assert campaign(nk, c, 2000, 0, 0)['dist_unchanged'] == 2000
r = campaign(nk, 'random', 20000, 1, 1e-5, seed=52)
out['s5_K10_random_1e-5'] = r['flip_rate'][0]
print(f"S5 last-10 TMR, random accepted at 1e-5: {r['false_accept']}/20000 = {r['flip_rate'][0]:.3%} (doc 0.06%)  {time.time()-t0:.0f}s", flush=True)

# Section 6: end-to-end model, none, p = 1e-5, lambda 0.5, T = 6 -> doc 264 ppm lost, 7.3 verifications/read
cls = [f"true_k{k}" for k in range(7)] + [f"decoy_k{k}" for k in range(7, 11)] + ["random"]
H = {}
for c in cls:
    n = 40000 if c == 'random' else 20000
    r = campaign(net, c, n, 1, 1e-5, seed=61, keep=True)
    H[c] = (np.bincount(np.array(r['dist']), minlength=16), np.bincount(np.array(r['ref']), minlength=16))
lam, T, N_RAND, N_NEAR = 0.5, 6, 1000, 10
pk = np.array([math.exp(-lam) * lam**k / math.factorial(k) for k in range(7)]); pk /= pk.sum()
P = lambda h, T: h[:T + 1].sum() / h.sum()
loss = sum(pk[k] * (1 - P(H[f'true_k{k}'][0], T)) for k in range(7))
ver = sum(pk[k] * P(H[f'true_k{k}'][0], T) for k in range(7)) + N_NEAR / 4 * sum(P(H[f'decoy_k{k}'][0], T) for k in range(7, 11)) + N_RAND * P(H['random'][0], T)
out['s6_lost_ppm'] = loss * 1e6; out['s6_verif'] = ver
print(f"S6 e2e model 1e-5, lam 0.5, T 6: lost {loss*1e6:.0f} ppm, verif/read {ver:.2f} (doc 264 ppm, 7.3)  {time.time()-t0:.0f}s", flush=True)

# Section 8: DATE 2024 two-rate model, periodic, P_NW = P_EW = 1e-4 -> doc averaged |d-d0|/15 12.9%, best-match failure 64%
N = 10000; pn = pe = 1e-4; per = '1'
A = {}
for c in ['true_pois05', 'true_5_6', 'decoy_7_10', 'random']:
    path, ref = instances(c, N, 1000 + list(CLASSES).index(c))
    rr = simulate(net, path, N, 7, 0, int(pn * 1e9 + pe * 1e7) % 99991 + int(per), {'PN': repr(pn), 'PE': repr(pe), 'PERIODIC': per})
    A[c] = (rr[:, 0], ref, rr[:, 1].mean())
w = {'true_pois05': 1, 'decoy_7_10': 10, 'random': 100}
nmae = sum(k * np.mean(np.abs(A[c][0] - A[c][1])) / 15 for c, k in w.items()) / sum(w.values())
rng = np.random.default_rng(3); G = 4000
dt, dt0 = A['true_pois05'][:2]; dn = A['decoy_7_10'][0]; dr = A['random'][0]
ti = rng.integers(0, N, G); ni = rng.integers(0, N, (G, 10)); ri = rng.integers(0, N, (G, 100))
bm = np.mean((dt[ti] > 6) | (np.minimum(dn[ni].min(1), dr[ri].min(1)) <= dt[ti]))
out['s8_nmae'] = nmae; out['s8_bestmatch_fail'] = bm; out['s8_events'] = A['random'][2]
print(f"S8 DATE24 periodic 1e-4: averaged score error {nmae:.1%}, best-match failure {bm:.0%}, events/cand {A['random'][2]:.1f} (doc 12.9%, 64%)  {time.time()-t0:.0f}s", flush=True)

# Section 7: endurance, gates with output 0 per instance (doc 251k-272k base, 281k-305k last-10 TMR)
def zeros_per_instance(netpath, inpath, n):
    hdr = np.fromfile(netpath, np.int32, 3); nin, Gn = int(hdr[0]), int(hdr[1])
    raw = np.fromfile(netpath, np.int32); a = raw[3:3 + Gn]; b = raw[3 + Gn:3 + 2 * Gn]
    x = np.fromfile(inpath, np.uint8).reshape(-1, nin)[:n].astype(bool)
    v = np.zeros((nin + Gn, n), bool); v[:nin] = x.T
    for g in range(Gn):
        v[nin + g] = ~(v[a[g]] | v[b[g]])
    return (~v[nin:]).sum(0)
for nmx in ['minfirst', 'minfirst_K10']:
    zs = []
    for c in ['true_0_2', 'true_5_6', 'decoy_7_10', 'random']:
        path, _ = instances(c, 20000, 1000 + list(CLASSES).index(c))
        zs.append(zeros_per_instance(f'data/netlist_{nmx}.bin', path, 64).mean())
    out[f's7_zeros_{nmx}'] = [float(z) for z in zs]
    print(f"S7 {nmx}: zero-output gates per instance by class (true0-2, true5-6, decoy7-10, random): {[int(z) for z in zs]}  {time.time()-t0:.0f}s", flush=True)

json.dump(out, open('out/repro_A0_synth.json', 'w'), indent=1)
print('total', time.time() - t0)
