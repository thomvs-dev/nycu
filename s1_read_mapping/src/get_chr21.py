"""Download human chromosome 21 (GRCh38, 46,709,983 bp) from nf-core/test-datasets on GitHub and write the
ACGT-only reference used by exp_human.py: N runs removed, the ACGT segments of at least 1 kb concatenated
(35 segments, 38,037,437 bp, 34 artificial junctions). Output: data/genome/chr21_acgt.fna.gz
"""
import gzip, os, re, urllib.request
URL = "https://raw.githubusercontent.com/nf-core/test-datasets/modules/data/genomics/homo_sapiens/genome/chr21/sequence/genome.fasta"
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
raw = os.path.join(root, "data", "human", "chr21_nfcore.fasta")
os.makedirs(os.path.dirname(raw), exist_ok=True)
if not os.path.exists(raw):
    urllib.request.urlretrieve(URL, raw)
s = "".join(l.strip() for l in open(raw) if not l.startswith(">")).upper()
keep = [m.group() for m in re.finditer(r"[ACGT]+", s) if len(m.group()) >= 1000]
t = "".join(keep)
assert len(s) == 46709983, len(s)
with gzip.open(os.path.join(root, "data", "genome", "chr21_acgt.fna.gz"), "wt") as f:
    f.write(">chr21_acgt_segments_concatenated\n")
    for i in range(0, len(t), 80): f.write(t[i:i + 80] + "\n")
print("segments", len(keep), "bases", len(t))
