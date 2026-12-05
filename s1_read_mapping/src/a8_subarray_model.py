"""A8 (2026-12-05): cycle-level model of the early-reject near-memory filter (architecture C2+ER).
Reference stored 2-bit packed in a memory subarray; N_u banded filter units (bwf_u1e, U=1, one DP row per cycle) at the
subarray edge share one access port. A unit takes the next candidate (location-sorted) as soon as it finishes the last
one, fetches reference words on demand (one word ahead), and stops at its early-reject row. Event-driven: port FIFO,
DRAM open-row policy. Energy = filter (post-route SDF gate-level energy per cycle, A7) + reference words + read bits
(local buffer) + DRAM activations.
usage (from s1_read_mapping/): python3 src/a8_subarray_model.py data/genome/<genome>.fna.gz <reads> <tag>"""
import sys, os, json, heapq, numpy as np
sys.path.insert(0, 'src')
import realreads as rr
from instances import SATV

L, W, TH = 150, 6, 6
WIN = L + W                                        # reference window bases (g[c-3 : c-3+156])
OUT = 'results/a8'; os.makedirs(OUT, exist_ok=True)

# ---- filter (A7, Nangate45 post-route, chr21 vectors, SDF-timed) -------------------------------------------------
P7 = json.load(open('results/a7/power/power_nangate45_bwf_u1e.json'))['sdf']
E_CYC = P7['energy_per_run_J'] / P7['cycles_per_run']          # J per filter cycle while running
T_CLK = 7.7e-9                                                  # s, U=1 period used in the gate-level runs
P8 = json.load(open('results/a7/power/power_nangate45_bwf_u1.json'))
E_CYC_FULL = P8['sdf']['energy_per_run_J'] / P8['sdf']['cycles_per_run'] if 'sdf' in P8 else None

# ---- memories: word bits, port occupancy per word (s), energy per bit (lo, hi), activation -----------------------
# [lit] SRAM 8 KB 0.16 pJ/b (Horowitz ISSCC 2014) .. 0.954 pJ/b macro (Li et al. DATE 2021 Table I)
# [lit] RRAM 2 pJ/b macro read (Li et al. DATE 2021 Table I, from Guo ISVLSI 2018); 5 ns sensing (22 nm ReRAM, ISSCC 2019 13.2)
# [lit] DRAM: 909 pJ per 1 KB row activate+precharge, pre-GSA movement 1.51 pJ/b (O'Connor MICRO 2017 Table 3);
#       low end assumes local data lines only = 20% of pre-GSA [assumed]. tRC ~45 ns, column 2 ns per 256 b [assumed, HBM2-class]
MEM = {
    'SRAM': dict(G=64, t_word=1.0e-9, pjb=(0.16e-12, 0.954e-12), act=0.0, t_act=0.0, row_bases=None),
    'RRAM': dict(G=64, t_word=5.0e-9, pjb=(2.0e-12, 2.0e-12), act=0.0, t_act=0.0, row_bases=None),
    'DRAM': dict(G=256, t_word=2.0e-9, pjb=(0.30e-12, 1.51e-12), act=909e-12, t_act=45e-9, row_bases=4096),
}
READ_PJB = 0.16e-12                                 # read bits streamed from the unit's local read buffer [lit, SRAM]


def stop_rows(g, nr, seed=5, chunk=40000):
    reads, truth = rr.simulate_reads(g, nr, 0.002, seed=seed)
    idx = rr.Index(g, 15, 10)
    rows, ro, win, _ = rr.build_candidates(g, reads, truth, idx)
    n = len(ro); first = np.full(n, L + 1); fin = np.zeros(n, np.int32)
    for a in range(0, n, chunk):
        b = min(n, a + chunk); m = b - a; INF = SATV
        prev = np.full((m, L + W + 1), INF, np.int32); prev[:, 0:W + 1] = 0; f = np.full(m, L + 1)
        R, Wn = ro[a:b], win[a:b]
        for i in range(1, L + 1):
            cur = np.full((m, L + W + 1), INF, np.int32)
            if i <= W: cur[:, 0] = min(i, INF)
            for j in range(max(1, i - W), min(L + W, i + W) + 1):
                mm = (R[:, i - 1] != Wn[:, j - 1]).astype(np.int32)
                d = np.minimum(prev[:, j - 1] + mm, INF)
                u = prev[:, j] if abs(i - 1 - j) <= W else INF
                l = cur[:, j - 1] if abs(i - j + 1) <= W else INF
                cur[:, j] = np.minimum(d, np.minimum(np.minimum(u, l) + 1, INF))
            lo, hi = max(1, i - W), min(L + W, i + W)
            bm = cur[:, lo:hi + 1].min(1) if i > W else cur[:, 0:hi + 1].min(1)
            hit = (bm > TH) & (f > L); f[hit] = i
            prev = cur
        first[a:b] = f; fin[a:b] = prev[:, L - W:L + W + 1].min(1)
    acc = fin <= TH
    s = np.where(acc | (first > L), L, first)          # rows processed
    return rows, s, acc, nr


def words_needed(pos, s, G):
    """reference words a unit reads: bases 0 .. min(s+W, WIN)-1 of the window starting at base pos-3, packed 2 b/base"""
    off = (2 * (pos - 3)) % G
    bits = 2 * np.minimum(s + W, WIN)
    return (off + bits + G - 1) // G, off


def simulate(pos, s, mem, nu):
    """discrete-event: candidates sorted by position go to the first free of nu units; one port serves word requests
    in request-time order (FIFO), DRAM keeps one open row. A unit asks for word 0 when it starts a candidate and for
    word w+1 when it starts using word w (one word of prefetch); it stalls if a word is late."""
    G, tw, ta, rb = mem['G'], mem['t_word'], mem['t_act'], mem['row_bases']
    rpw = G // 2
    order = list(np.argsort(pos, kind='stable')[::-1])
    nw, off = words_needed(pos, s, G)
    port_free = 0.0; open_row = -1; acts = 0; busy = 0.0; stall = 0.0; end = 0.0
    st = {}                                           # unit -> [cand, word, cur_t, cur_row]
    ev = []                                           # (request time, seq, unit)
    seq = 0

    def start(k, t):
        nonlocal seq
        if not order: return
        c = order.pop(); st[k] = [c, 0, t, 1]
        heapq.heappush(ev, (t, seq, k)); seq += 1

    for k in range(nu): start(k, 0.0)
    while ev:
        t, _, k = heapq.heappop(ev)
        c, w, cur_t, cur_row = st[k]
        row_need = max(1, w * rpw - off[c] // 2 - W + 1)
        reach = cur_t + (row_need - cur_row) * T_CLK
        t0 = max(t, port_free)
        if rb:
            r = (2 * (pos[c] - 3) - off[c] + w * G) // (2 * rb)
            if r != open_row: t0 += ta; open_row = r; acts += 1
        ready = t0 + tw; port_free = ready
        if ready > reach: stall += ready - reach; reach = ready
        cur_t, cur_row = reach, row_need
        nxt = w + 1
        if nxt < nw[c] and max(1, nxt * rpw - off[c] // 2 - W + 1) <= s[c]:
            st[k] = [c, nxt, cur_t, cur_row]
            heapq.heappush(ev, (cur_t, seq, k)); seq += 1
        else:
            done = cur_t + (s[c] - cur_row + 1) * T_CLK
            busy += s[c] * T_CLK; end = max(end, done)
            start(k, done)
    return dict(cand=len(pos), makespan_s=end, busy=busy, stall=stall, acts=acts)


def energy(s, nw, mem, acts_per_cand, early=True):
    e_f = np.asarray(s * E_CYC if early else np.full(len(s), L * (E_CYC_FULL or E_CYC)))
    e_ref = nw * mem['G'] * np.array(mem['pjb'])[:, None]
    e_read = np.asarray(2 * s * READ_PJB if early else np.full(len(s), 2 * L * READ_PJB))
    e_act = acts_per_cand * mem['act']
    lo = e_f.mean() + e_ref[0].mean() + e_read.mean() + e_act
    hi = e_f.mean() + e_ref[1].mean() + e_read.mean() + e_act
    return dict(filter=e_f.mean(), ref=(e_ref[0].mean(), e_ref[1].mean()), read=e_read.mean(), act=e_act, total=(lo, hi))


if __name__ == '__main__':
    gpath = sys.argv[1]; nr = int(sys.argv[2]); tag = sys.argv[3]
    g, _ = rr.load_genome(gpath)
    cache = f'{OUT}/cand_{tag}_{nr}.npz'
    if os.path.exists(cache):
        z = np.load(cache); rows, s, acc = z['rows'], z['s'], z['acc']
    else:
        rows, s, acc, _ = stop_rows(g, nr); np.savez(cache, rows=rows, s=s, acc=acc)
    pos = rows[:, 1]; rid = rows[:, 0]; n = len(pos)
    print(f'{tag}: genome {len(g):,} bp, reads {nr}, candidates {n} ({n/nr:.2f}/read), accepted {acc.mean():.4f}, '
          f'mean rows {s.mean():.1f} (work fraction {s.mean()/L:.3f})')
    res = dict(tag=tag, genome_bp=len(g), reads=nr, candidates=n, accept=float(acc.mean()), mean_rows=float(s.mean()),
               e_cycle_J=E_CYC, e_cycle_full_J=E_CYC_FULL, mem={})
    for name, mem in MEM.items():
        nw, _ = words_needed(pos, s, mem['G']); nwf, _ = words_needed(pos, np.full(n, L), mem['G'])
        r = res['mem'][name] = dict(words_early=float(nw.mean()), words_full=float(nwf.mean()), batches={})
        for B in sorted({100, 1000, nr}):
            if B > nr: continue
            sims = []
            for nu in [1, 4, 16, 64]:
                if name != 'DRAM' and B != nr: continue
                st = []
                for b0 in range(0, nr, B):
                    m = (rid >= b0) & (rid < b0 + B)
                    st.append(simulate(pos[m], s[m], mem, nu))
                cand = sum(x['cand'] for x in st); mk = sum(x['makespan_s'] for x in st); acts = sum(x['acts'] for x in st)
                util = sum(x['busy'] for x in st) / (nu * mk)
                sims.append(dict(units=nu, cand_per_us=cand / mk / 1e6, unit_util=util, acts_per_cand=acts / cand))
            if not sims: continue
            apc = sims[0]['acts_per_cand']
            e_er = energy(s, nw, mem, apc, True); e_full = energy(s, nwf, mem, apc, False)
            r['batches'][B] = dict(sims=sims, energy_early=e_er, energy_full=e_full)
            print(f'  {name} batch {B} reads: acts/cand {apc:.3f}; E/cand early {e_er["total"][0]*1e12:.0f}-{e_er["total"][1]*1e12:.0f} pJ '
                  f'(filter {e_er["filter"]*1e12:.0f}, ref {e_er["ref"][0]*1e12:.0f}-{e_er["ref"][1]*1e12:.0f}, read {e_er["read"]*1e12:.0f}, act {e_er["act"]*1e12:.0f}); '
                  f'full {e_full["total"][0]*1e12:.0f}-{e_full["total"][1]*1e12:.0f} pJ')
            for x in sims: print(f'     {x["units"]:3d} units: {x["cand_per_us"]:.2f} cand/us, unit utilisation {x["unit_util"]:.2f}')
    json.dump(res, open(f'{OUT}/a8_{tag}_{nr}.json', 'w'), indent=1, default=float)
