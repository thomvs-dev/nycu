"""Read/reference instance generator and integer reference for the banded filter."""
import numpy as np

L, W, B = 150, 6, 4
SATV = 2 ** B - 1


def mutate(ref, n_sub, n_ins=0, n_del=0, rng=None, span=None):
    """Apply substitutions/insertions/deletions to ref (array of 0..3)."""
    s = list(ref)
    ops = ["S"] * n_sub + ["I"] * n_ins + ["D"] * n_del
    rng.shuffle(ops)
    used = set()
    for op in ops:
        while True:
            p = int(rng.integers(0, min(len(s), span or len(s))))
            if p not in used: break
        used.add(p)
        if op == "S":
            s[p] = (s[p] + int(rng.integers(1, 4))) % 4
        elif op == "I":
            s.insert(p, int(rng.integers(0, 4)))
        else:
            del s[p]
    return np.array(s, np.int8)


def make(kind, n, rng, indel_frac=0.0, semi=False):
    """kind: ('true', kmin, kmax) | ('decoy', kmin, kmax) | ('random',)
    Returns read[n,L], ref[n,L].  Reference window is the L bases at the
    candidate position.  With indels, the read is taken as the first L bases
    of the mutated sequence (padded from extra reference)."""
    LR = L + W if semi else L
    reads = np.zeros((n, L), np.int8); refs = np.zeros((n, LR), np.int8)
    for t in range(n):
        ext = rng.integers(0, 4, L + 20).astype(np.int8)
        ref = ext[:LR]
        if kind[0] == "random":
            rd = rng.integers(0, 4, L).astype(np.int8)
        else:
            if kind[0] == "truepois":            # edits ~ Poisson(lam), truncated to <= 6 (mappable reads)
                while True:
                    k = int(rng.poisson(kind[1]))
                    if k <= 6: break
            else:
                k = int(rng.integers(kind[1], kind[2] + 1))
            nid = int(rng.binomial(k, indel_frac)) if indel_frac > 0 else 0
            ni = int(rng.binomial(nid, 0.5)); nd = nid - ni
            m = mutate(ext, k - nid, ni, nd, rng, span=L - 1)
            rd = m[:L]
        reads[t] = rd; refs[t] = ref
    return reads, refs


def pack_inputs(reads, refs):
    n = reads.shape[0]; LR = refs.shape[1]
    x = np.zeros((n, 2 + 2 * L + 2 * LR), np.uint8)
    x[:, 1] = 1
    x[:, 2:2 + 2 * L:2] = reads & 1
    x[:, 3:2 + 2 * L:2] = (reads >> 1) & 1
    x[:, 2 + 2 * L::2] = refs & 1
    x[:, 3 + 2 * L::2] = (refs >> 1) & 1
    return x


def ref_distance(reads, refs, freestart=False):
    """Integer banded WF with the same saturation and band as the netlist.
    If refs is longer than reads (semi-global), return min over the last row's band."""
    n = reads.shape[0]; LR = refs.shape[1]
    INF = SATV
    prev = np.full((n, LR + 1), INF, np.int32)
    for j in range(0, W + 1): prev[:, j] = 0 if freestart else min(j, INF)
    for i in range(1, L + 1):
        cur = np.full((n, LR + 1), INF, np.int32)
        if i <= W: cur[:, 0] = min(i, INF)
        for j in range(max(1, i - W), min(LR, i + W) + 1):
            mm = (reads[:, i - 1] != refs[:, j - 1]).astype(np.int32)
            d = np.minimum(prev[:, j - 1] + mm, INF)
            u = prev[:, j] if abs(i - 1 - j) <= W else INF
            l = cur[:, j - 1] if (abs(i - j + 1) <= W) else INF
            m = np.minimum(np.minimum(u, l) + 1, INF)
            cur[:, j] = np.minimum(d, m)
        prev = cur
    if LR == L: return prev[:, L]
    return prev[:, L - W:LR + 1].min(axis=1)
