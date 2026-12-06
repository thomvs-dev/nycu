"""Write ACGT-only references for GRCh38 chr1 and chr1+chr2 from the Broad hg38 FASTA (byte range 0-496,061,787 of
gs://gcp-public-data--broad-references/hg38/v0/Homo_sapiens_assembly38.fasta, fetched with curl -r), same rule as
get_chr21.py: N runs removed, ACGT segments >= 1 kb concatenated, upper case.
usage: python3 src/get_hg38_chr.py <chr1_2.fa>"""
import gzip, re, sys, os
seqs, name, cur = {}, None, []
for line in open(sys.argv[1]):
    if line.startswith('>'):
        if name: seqs[name] = ''.join(cur)
        name = line[1:].split()[0]; cur = []
    else: cur.append(line.strip())
if name and cur: seqs[name] = ''.join(cur)
def acgt(s):
    keep = [m.group() for m in re.finditer(r'[ACGT]+', s.upper()) if len(m.group()) >= 1000]
    return ''.join(keep), len(keep)
out = {}
for c in ['chr1', 'chr2']:
    out[c] = acgt(seqs[c]); print(c, len(seqs[c]), 'segments', out[c][1], 'bases', len(out[c][0]))
for tag, parts in [('chr1', ['chr1']), ('chr1_2', ['chr1', 'chr2'])]:
    t = ''.join(out[c][0] for c in parts)
    with gzip.open(f'data/genome/{tag}_acgt.fna.gz', 'wt', compresslevel=3) as f:
        f.write(f'>{tag}_acgt_segments_concatenated\n')
        for i in range(0, len(t), 80): f.write(t[i:i + 80] + '\n')
