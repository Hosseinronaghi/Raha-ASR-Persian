"""Prepare a reproducible sample of up to 256 unique Neyshekar test utterances.
The first four smoke-test rows are excluded. No training audio is accessed.
"""
from pathlib import Path
import math,sys,random,unicodedata,hashlib
import soundfile as sf
import numpy as np
from scipy.signal import resample_poly
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'training'))
from raha.data import source, normalized
root=Path(sys.argv[1])
dest=root/'ney'
dest.mkdir(exist_ok=True,parents=True)
pool=[]; used=set(); hashes=set()
for i,(src,text,who) in enumerate(source(root,'test',None)):
    if i<4:continue
    text=' '.join(unicodedata.normalize('NFC',text).translate(str.maketrans('يك','یک')).split())
    k=normalized(text)
    if not k or k in used or len(text)>340:continue
    x,sr=sf.read(src,dtype='float32',always_2d=True)
    if not 0.6<=len(x)/sr<=25:continue
    x=x.mean(axis=1)
    if sr!=16000:
        g=math.gcd(sr,16000)
        x=resample_poly(x,16000//g,sr//g)
    if not np.isfinite(x).all() or np.abs(x).max()<1e-4:continue
    x=np.clip(x*32768,-32768,32767).astype('<i2')
    h=hashlib.sha256(x.tobytes()).hexdigest()
    if h in hashes:continue
    used.add(k);hashes.add(h)
    pool.append((i,text,x,str(who)))
random.Random(850).shuffle(pool)
subset=pool[:256]
assert len(subset)==256
with (root/'ney.tsv').open('w',encoding='utf8') as out:
    for n,t,x,s in subset:
        name=f'{n:05d}.wav'
        sf.write(dest/name,x,16000,subtype='PCM_16')
        print(n,name,t,t,sep='\t',file=out)
print('Selected',len(subset),'recordings from',len(set(r[3] for r in subset)),'speaker IDs')
