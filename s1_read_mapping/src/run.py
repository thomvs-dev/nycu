"""Experiment runner: fault-injection campaigns on the banded filter netlist."""
import numpy as np, subprocess, sys, json, os, time
sys.path.insert(0, os.path.dirname(__file__))
from instances import make, pack_inputs, ref_distance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(ROOT, "sim")
TH = 6

CLASSES = {
    "true_0_2":  ("true", 0, 2),
    "true_5_6":  ("true", 5, 6),
    "decoy_7_10": ("decoy", 7, 10),
    "random":    ("random",),
    # added later; appended so earlier classes keep their seeds
    **{f"true_k{k}": ("true", k, k) for k in range(0, 7)},
    **{f"decoy_k{k}": ("decoy", k, k) for k in range(7, 11)},
    "true_pois05": ("truepois", 0.5),
}


def wilson(k, n, z=1.96):
    if n == 0: return (0, 0, 0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0, c - h), min(1, c + h)


_cache = {}
def instances(cls, n, seed, indel_frac=0.0, semi=False):
    key = (cls, n, seed, indel_frac, semi)
    if key not in _cache:
        rng = np.random.default_rng(seed)
        rd, rf = make(CLASSES[cls], n, rng, indel_frac, semi)
        x = pack_inputs(rd, rf)
        path = os.path.join(ROOT, "data", f"in_{cls}_{n}_{seed}_{indel_frac}_{int(semi)}.bin")
        x.tofile(path)
        _cache[key] = (path, ref_distance(rd, rf))
    return _cache[key]


def simulate(netlist, inpath, n, mode, p, seed, env=None):
    outp = os.path.join(ROOT, "out", f"tmp_{os.getpid()}.bin")
    e = dict(os.environ); e.update(env or {})
    subprocess.run([SIM, netlist, inpath, str(n), str(mode), repr(p), str(seed), outp],
                   check=True, env=e)
    return np.fromfile(outp, np.int32).reshape(-1, 3)


def campaign(netlist, cls, n, mode, p, seed=7, indel_frac=0.0, env=None, semi=False, keep=False):
    path, ref = instances(cls, n, 1000 + list(CLASSES).index(cls), indel_frac, semi)
    r = simulate(netlist, path, n, mode, p, seed, env)
    acc0 = ref <= TH; acc = r[:, 0] <= TH
    flips = int((acc != acc0).sum())
    fa = int((acc & ~acc0).sum()); fr = int((~acc & acc0).sum())
    same = int((r[:, 0] == ref).sum())
    return dict(cls=cls, n=n, mode=mode, p=p, mean_faults=float(r[:, 1].mean()),
                ff_accept=float(acc0.mean()), flips=flips, false_accept=fa,
                false_reject=fr, dist_unchanged=same,
                flip_rate=wilson(flips, n), unchanged_rate=wilson(same, n),
                dist_hist=np.bincount(r[:, 0], minlength=16).tolist(),
                gates_first=r[:, 2].tolist() if mode in (2, 6) else None,
                dist=r[:, 0].tolist() if (mode in (2, 6) or keep) else None,
                ref=ref.tolist() if (mode in (2, 6) or keep) else None)
