"""Per-cycle stimulus for bwf_systolic.v from a vector file of make_vectors.py (SEMI = 1 vectors only).
Output: one hex byte per cycle {rd_in[5:0], rf_in[1:0]} = (rd_in << 2) | rf_in, and the expected distances in
candidate order. Schedule: candidate n, slot s = n % 2, m = n // 2, base_n = s + 2*N*m + W;
read entry i = 0..N-1 at cycle base_n + 2i - W (i = 0: row 0; 1..L: base read[i-1]; > L: idle);
reference base ref[j-1], j = 1..N, at cycle base_n + 2j - W.
usage: python3 make_systolic_stim.py VECFILE NVEC OUT_PREFIX
"""
import sys
L, W = 150, 6
N = L + W
vec, nvec, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3]
cands = []
for line in open(vec):
    if len(cands) == nvec: break
    v = int(line.strip(), 16)
    rd = [(v >> (2 * p)) & 3 for p in range(L)]
    rf = [(v >> (2 * L + 2 * p)) & 3 for p in range(N)]
    d = (v >> (2 * L + 2 * N)) & 15
    cands.append((rd, rf, d))
ncyc = (len(cands) // 2 + 1) * 2 * N + 4 * N
rdin = [0] * ncyc; rfin = [0] * ncyc; used_r = [False] * ncyc; used_f = [False] * ncyc
for n, (rd, rf, d) in enumerate(cands):
    s, m = n % 2, n // 2
    base = s + 2 * N * m + W
    for i in range(N):
        c = base + 2 * i - W
        assert not used_r[c]; used_r[c] = True
        if i <= L:
            b = rd[i - 1] if i >= 1 else 0
            rdin[c] = ((1 if i == L else 0) << 5) | (min(i, 7) << 2) | b
        else:
            rdin[c] = (7 << 2)                  # idle rows: not row 0, not last
    for j in range(1, N + 1):
        c = base + 2 * j - W
        assert not used_f[c]; used_f[c] = True
        rfin[c] = rf[j - 1]
with open(outp + '.stim', 'w') as f:
    for c in range(ncyc): f.write(f'{(rdin[c] << 2) | rfin[c]:02x}\n')
with open(outp + '.exp', 'w') as f:
    for _, _, d in cands: f.write(f'{d:x}\n')
print(len(cands), 'candidates,', ncyc, 'cycles,', N, 'cycles per candidate')
