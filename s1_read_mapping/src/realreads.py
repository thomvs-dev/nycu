"""Step 2: end-to-end read mapping on a real bacterial genome.

Pipeline per read:
  1. simulate a 150 bp read from the genome (wgsim-style model, re-implemented here)
  2. minimizer seeding (k, w) against the forward genome for the read and its reverse complement
  3. each diagonal cluster becomes a candidate; window = ref[cand-3 : cand+153] (156 bp)
  4. in-memory filter (NOR netlist, free start/end, band +-6) with injected faults; accept if <= 6
  5. exact verification of accepted candidates: unbanded infix edit distance of the read in
     ref[cand-10 : cand+160]; mapped position = best verified candidate with distance <= VMAX
  6. correct if within 10 bp of the true origin on the right strand

Read model (wgsim's model, re-implemented; wgsim itself could not be run here):
  sample a haplotype region with mutation rate r (fraction R indels, indel length geometric
  with extension X), take 150 bases from a random start, random strand, then add uniform
  sequencing substitution errors at rate e. wgsim defaults are e = 0.020, r = 0.0010,
  R = 0.15, X = 0.30 [assumed from the wgsim usage text, not re-checked here].
"""
import gzip, os, sys, json, subprocess, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from instances import pack_inputs, ref_distance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(ROOT, "sim")
L, W, TH = 150, 6, 6
ENC = np.full(256, 255, np.uint8)
for i, c in enumerate(b"ACGT"): ENC[c] = i
for i, c in enumerate(b"acgt"): ENC[c] = i


def load_genome(path):
    seqs, cur = [], []
    with gzip.open(path, "rb") as f:
        for line in f:
            if line.startswith(b">"):
                if cur: seqs.append(b"".join(cur)); cur = []
            else:
                cur.append(line.strip())
    if cur: seqs.append(b"".join(cur))
    g = ENC[np.frombuffer(seqs[0], np.uint8)]          # chromosome only
    bad = g == 255
    g[bad] = np.random.default_rng(0).integers(0, 4, bad.sum())   # replace rare non-ACGT
    return g.astype(np.int8), int(bad.sum())


def revcomp(s): return (3 - s[::-1]).astype(np.int8)


def simulate_reads(g, n, e, r=0.001, R=0.15, X=0.3, seed=1):
    rng = np.random.default_rng(seed)
    reads, truth = np.zeros((n, L), np.int8), []
    G = len(g)
    for t in range(n):
        start = int(rng.integers(50, G - 400))
        hap, p = [], start
        while len(hap) < L:                             # haplotype with mutations
            u = rng.random()
            if u < r * (1 - R):                          # SNP
                hap.append((int(g[p]) + int(rng.integers(1, 4))) % 4); p += 1
            elif u < r:                                  # indel
                ln = 1
                while rng.random() < X: ln += 1
                if rng.random() < 0.5:                   # insertion
                    hap.extend(int(v) for v in rng.integers(0, 4, ln)); hap.append(int(g[p])); p += 1
                else:                                    # deletion
                    p += ln
            else:
                hap.append(int(g[p])); p += 1
        rd = np.array(hap[:L], np.int8)
        strand = int(rng.integers(0, 2))
        if strand: rd = revcomp(rd)
        err = rng.random(L) < e
        rd[err] = (rd[err] + rng.integers(1, 4, err.sum())) % 4
        reads[t] = rd; truth.append((start, strand))
    return reads, truth


def kmer_hashes(s, k):
    """invertible-ish hash of every k-mer (2-bit packed) of s"""
    n = len(s) - k + 1
    v = np.zeros(n, np.uint64)
    for i in range(k):
        v = (v << np.uint64(2)) | s[i:i + n].astype(np.uint64)
    h = v * np.uint64(0x9E3779B97F4A7C15)               # mix
    h ^= h >> np.uint64(29)
    return h


def minimizers(s, k, w):
    """(window) minimizers of s; computed in chunks of 5 M windows (identical to a single pass, bounded memory)"""
    nwin = len(s) - k + 1 - w + 1
    if nwin < 1: return np.array([], np.int64), np.array([], np.uint64)
    ps, hs = [], []
    for a in range(0, nwin, 5_000_000):
        b = min(nwin, a + 5_000_000)
        h = kmer_hashes(s[a:b + w - 1 + k - 1], k)              # k-mers a .. b+w-2
        win = np.lib.stride_tricks.sliding_window_view(h, w)
        i = np.unique(win.argmin(axis=1) + np.arange(len(win)))
        ps.append(i + a); hs.append(h[i])
    p = np.concatenate(ps); h = np.concatenate(hs)
    p, u = np.unique(p, return_index=True)
    return p, h[u]


class Index:
    def __init__(self, g, k, w):
        pos, hs = minimizers(g, k, w)
        o = np.argsort(hs, kind="stable")
        self.h, self.p = hs[o], pos[o]
        self.k, self.w = k, w

    def candidates(self, read, maxocc=50):
        out = []
        for strand, s in ((0, read), (1, revcomp(read))):
            q, hs = minimizers(s, self.k, self.w)
            lo = np.searchsorted(self.h, hs, "left"); hi = np.searchsorted(self.h, hs, "right")
            diags = []
            for qi, a, b in zip(q, lo, hi):
                if 0 < b - a <= maxocc:
                    diags.extend((self.p[a:b] - qi).tolist())
            if not diags: continue
            diags = np.sort(np.array(diags))
            cl = [[diags[0]]]
            for d in diags[1:]:
                if d - cl[-1][-1] <= W: cl[-1].append(d)
                else: cl.append([d])
            for c in cl:
                out.append((int(np.median(c)), strand, len(c)))
        return out


def infix_distance(reads, texts):
    """exact unbanded edit distance of each read anywhere inside its text (free text ends)."""
    n, m = reads.shape[0], texts.shape[1]
    prev = np.zeros((n, m + 1), np.int16)
    for i in range(1, L + 1):
        cur = np.empty_like(prev); cur[:, 0] = i
        sub = prev[:, :-1] + (reads[:, i - 1:i] != texts).astype(np.int16)
        dele = prev[:, 1:] + 1
        best = np.minimum(sub, dele)
        for j in range(1, m + 1):                         # insertion term is sequential in j
            cur[:, j] = np.minimum(best[:, j - 1], cur[:, j - 1] + 1)
        prev = cur
    return prev[:, 1:].min(axis=1)


def build_candidates(g, reads, truth, idx):
    G = len(g)
    rows = []                                             # (read id, cand pos, strand, hits)
    for t in range(len(reads)):
        for c, s, nh in idx.candidates(reads[t]):
            if 20 <= c < G - 200: rows.append((t, c, s, nh))
    rows = np.array(rows, np.int64)
    ro = np.where(rows[:, 2][:, None] == 1, np.array([revcomp(reads[t]) for t in rows[:, 0]]), reads[rows[:, 0]])
    win = np.stack([g[c - 3:c - 3 + L + W] for c in rows[:, 1]])
    vwin = np.stack([g[c - 10:c + 160] for c in rows[:, 1]])
    return rows, ro.astype(np.int8), win, vwin


def run_filter(netlist, x_path, n, mode, p, seed, env=None):
    outp = os.path.join(ROOT, "out", f"rr_{os.getpid()}.bin")
    e = dict(os.environ); e.update(env or {})
    subprocess.run([SIM, netlist, x_path, str(n), str(mode), repr(p), str(seed), outp], check=True, env=e)
    return np.fromfile(outp, np.int32).reshape(-1, 3)[:, 0]


def map_reads(rows, fdist, vdist, truth, nreads, vmax=TH):
    acc = fdist <= TH
    best = np.full(nreads, 99); pos = np.full(nreads, -1); strand = np.full(nreads, -1)
    for k in np.nonzero(acc)[0]:
        t = rows[k, 0]
        if vdist[k] <= vmax and vdist[k] < best[t]:
            best[t], pos[t], strand[t] = vdist[k], rows[k, 1], rows[k, 2]
    correct = np.array([pos[t] >= 0 and abs(pos[t] - truth[t][0]) <= 10 and strand[t] == truth[t][1]
                        for t in range(nreads)])
    mapped = pos >= 0
    return dict(correct=correct, mapped=mapped, nverif=int(acc.sum()))
