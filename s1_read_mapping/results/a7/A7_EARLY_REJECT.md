# A7: per-candidate early rejection (2026-12-05) [simulated, exact integer filter]
Seeds: reads seed 5, k15/w10 minimizers, 0.2% read error, band +-6, threshold 6.

| Genome | Reads | Candidates/read | Accepted | Stop row of rejected (p50 / p90) | Work fraction, independent PEs | Lockstep groups of 8 / 32 / 64 |
|---|---|---|---|---|---|---|
| B. fragilis | 3,000 | 1.69 | 61.4% | 14 / 29 | 0.662 | not run |
| chr21 | 1,000 | 38.95 | 3.8% | 19 / 58 | 0.223 | 0.586 / 0.886 / 0.973 |

Lockstep = all candidates in a group run until the slowest one finishes (bulk-bitwise SIMD, e.g. a 32-row crossbar).
