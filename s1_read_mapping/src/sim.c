/* Bit-parallel gate-level simulator for a NOR-only netlist with fault injection.
 *
 * usage: sim netlist.bin inputs.bin ninst mode p seed out.bin
 *   inputs.bin : ninst x nin bytes (0/1)
 *   mode 0 none
 *        1 transient flip, each gate output flipped with prob p
 *        2 exactly one flip at a uniformly random gate
 *        3 stuck-at: each gate output forced to a random 0/1 with prob p
 *        4 init-write failure: each gate output forced to 0 with prob p
 *        5 evaluation failure: each gate output forced to 1 with prob p
 *        6 exactly one fault of type given by env SINGLE_KIND (3,4,5)
 *        7 two-rate write errors: env PN (no-write -> 1), PE (err-write -> 0), PERIODIC=1 for periodic injection
 *   out.bin : per instance int32 distance, int32 #faults, int32 first fault gate
 * 64 instances per uint64 word, NW words per batch.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>

#define NW 8
#define BATCH (64 * NW)

static uint64_t s[4];
static inline uint64_t rotl(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
static uint64_t rng(void) {
    uint64_t r = rotl(s[1] * 5, 7) * 9, t = s[1] << 17;
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = rotl(s[3], 45);
    return r;
}
static double urand(void) { return (rng() >> 11) * (1.0 / 9007199254740992.0); }
static void seed_rng(uint64_t x) {
    for (int i = 0; i < 4; i++) { x += 0x9e3779b97f4a7c15ULL; uint64_t z = x;
        z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL; z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
        s[i] = z ^ (z >> 31); }
}
static long poisson(double lam) {
    if (lam <= 0) return 0;
    if (lam > 60) { double u1 = urand(), u2 = urand();
        double z = sqrt(-2 * log(u1 + 1e-300)) * cos(2 * M_PI * u2);
        long n = (long)floor(lam + sqrt(lam) * z + 0.5); return n < 0 ? 0 : n; }
    double L = exp(-lam), p = 1; long k = 0;
    do { k++; p *= urand(); } while (p > L);
    return k - 1;
}

typedef struct { int32_t gate; int16_t word; int8_t bit; int8_t kind; } Fault;
static int cmpf(const void *x, const void *y) {
    return ((const Fault *)x)->gate - ((const Fault *)y)->gate;
}

int main(int argc, char **argv) {
    if (argc < 8) { fprintf(stderr, "usage\n"); return 1; }
    FILE *f = fopen(argv[1], "rb"); int32_t hdr[3];
    fread(hdr, 4, 3, f); int nin = hdr[0], G = hdr[1], B = hdr[2];
    int32_t *A = malloc(4 * G), *Bv = malloc(4 * G), out[16];
    fread(A, 4, G, f); fread(Bv, 4, G, f); fread(out, 4, B, f); fclose(f);
    long ninst = atol(argv[3]); int mode = atoi(argv[4]); double p = atof(argv[5]);
    seed_rng(strtoull(argv[6], 0, 10));
    int skind = getenv("SINGLE_KIND") ? atoi(getenv("SINGLE_KIND")) : 3;
    double pn = getenv("PN") ? atof(getenv("PN")) : 0, pe = getenv("PE") ? atof(getenv("PE")) : 0;
    int periodic = getenv("PERIODIC") ? atoi(getenv("PERIODIC")) : 0;

    unsigned char *in = malloc((size_t)ninst * nin);
    f = fopen(argv[2], "rb"); fread(in, 1, (size_t)ninst * nin, f); fclose(f);
    int32_t *res = calloc(3 * ninst, 4);
    long S = nin + G;
    uint64_t *v = malloc(8 * S * NW);
    size_t fcap = 1 << 20; Fault *fl = malloc(sizeof(Fault) * fcap);

    for (long b0 = 0; b0 < ninst; b0 += BATCH) {
        long nb = ninst - b0 < BATCH ? ninst - b0 : BATCH;
        memset(v, 0, 8 * nin * NW);
        for (long t = 0; t < nb; t++) {
            unsigned char *x = in + (b0 + t) * nin;
            for (int k = 0; k < nin; k++)
                if (x[k]) v[(long)k * NW + t / 64] |= 1ULL << (t % 64);
        }
        /* build fault list */
        size_t nf = 0;
        for (long t = 0; t < nb; t++) {
            long n; int kind = mode;
            if (mode == 7) {
                /* two-rate write-error model (DATE 2024 gate-flip abstraction mapped to MAGIC NOR):
                   no-write  (PN): a switch fails, output stays at preset 1  -> force 1 (kind 5)
                   err-write (PE): an unintended switch, output becomes 0    -> force 0 (kind 4)
                   PERIODIC=1: one event every ceil(1/P) gates from a random phase (their injection);
                   otherwise independent per gate (Poisson count). */
                double rates[2] = {pn, pe}; int kinds[2] = {5, 4}; long tot = 0;
                for (int r = 0; r < 2; r++) {
                    if (rates[r] <= 0) continue;
                    if (periodic) {
                        long N = (long)ceil(1.0 / rates[r]);
                        long ph = (long)(rng() % (uint64_t)N);
                        for (long g = ph; g < G; g += N) {
                            if (nf == fcap) { fcap *= 2; fl = realloc(fl, sizeof(Fault) * fcap); }
                            fl[nf++] = (Fault){(int32_t)g, (int16_t)(t / 64), (int8_t)(t % 64), (int8_t)kinds[r]}; tot++;
                        }
                    } else {
                        long m = poisson(rates[r] * G);
                        for (long q = 0; q < m; q++) {
                            if (nf == fcap) { fcap *= 2; fl = realloc(fl, sizeof(Fault) * fcap); }
                            int32_t g = (int32_t)(rng() % (uint64_t)G);
                            fl[nf++] = (Fault){g, (int16_t)(t / 64), (int8_t)(t % 64), (int8_t)kinds[r]}; tot++;
                        }
                    }
                }
                res[3 * (b0 + t) + 1] = (int32_t)tot; res[3 * (b0 + t) + 2] = -1;
                continue;
            }
            if (mode == 0) n = 0;
            else if (mode == 2 || mode == 6) { n = 1; kind = mode == 2 ? 1 : skind; }
            else n = poisson(p * G);
            res[3 * (b0 + t) + 1] = (int32_t)n; res[3 * (b0 + t) + 2] = -1;
            for (long q = 0; q < n; q++) {
                if (nf == fcap) { fcap *= 2; fl = realloc(fl, sizeof(Fault) * fcap); }
                int32_t g = (int32_t)(rng() % (uint64_t)G);
                int8_t kd = kind;
                if (kind == 3) kd = (rng() & 1) ? 5 : 4;   /* stuck at 1 / 0 */
                fl[nf++] = (Fault){g, (int16_t)(t / 64), (int8_t)(t % 64), kd};
                if (q == 0) res[3 * (b0 + t) + 2] = g;
            }
        }
        qsort(fl, nf, sizeof(Fault), cmpf);
        size_t fp = 0;
        for (long g = 0; g < G; g++) {
            uint64_t *o = v + (nin + g) * NW, *a = v + (long)A[g] * NW, *c = v + (long)Bv[g] * NW;
            for (int w = 0; w < NW; w++) o[w] = ~(a[w] | c[w]);
            while (fp < nf && fl[fp].gate == g) {
                uint64_t m = 1ULL << fl[fp].bit; int w = fl[fp].word;
                if (fl[fp].kind == 1) o[w] ^= m;
                else if (fl[fp].kind == 4) o[w] &= ~m;
                else o[w] |= m;
                fp++;
            }
        }
        if (getenv("COUNT0")) {      /* count gate outputs equal to 0 per instance (MAGIC switching events) */
            for (long g = 0; g < G; g++) { uint64_t *o = v + (nin + g) * NW;
                for (long t = 0; t < nb; t++) if (!(o[t / 64] >> (t % 64) & 1)) res[3 * (b0 + t) + 1]++; }
        }
        for (long t = 0; t < nb; t++) {
            int d = 0;
            for (int k = 0; k < B; k++)
                if (v[(long)out[k] * NW + t / 64] >> (t % 64) & 1) d |= 1 << k;
            res[3 * (b0 + t)] = d;
        }
    }
    f = fopen(argv[7], "wb"); fwrite(res, 4, 3 * ninst, f); fclose(f);
    return 0;
}
