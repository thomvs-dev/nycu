import numpy as np, subprocess, sys
sys.path.insert(0,'src')
from instances import *
rng=np.random.default_rng(1)
sets=[make(('true',0,6),300,rng,0.3),make(('decoy',7,10),300,rng,0.3),make(('random',),300,rng)]
rd=np.concatenate([s[0] for s in sets]);rf=np.concatenate([s[1] for s in sets])
x=pack_inputs(rd,rf);x.tofile('data/chk.bin')
ref=ref_distance(rd,rf)
for v in ['minfirst','threeway']:
    subprocess.run(['./sim',f'data/netlist_{v}.bin','data/chk.bin',str(len(x)),'0','0','1','out/chk.bin'],check=True)
    r=np.fromfile('out/chk.bin',np.int32).reshape(-1,3)
    print(v,'mismatches vs integer ref:',(r[:,0]!=ref).sum(),'of',len(ref),'dist hist',np.bincount(ref,minlength=16))
