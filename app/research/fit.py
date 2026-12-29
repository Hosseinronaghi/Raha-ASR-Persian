"""One supervised structured-perceptron step on the Persian TDT joiner output biases.
The encoder, duration head, blank, punctuation, numerals and non-Persian units stay frozen.
No use of evaluation utterances. Uses paired transcripts and predictions from bench.py fit.
"""
import sys, json, gzip, re, math, struct, hashlib
from collections import Counter
from pathlib import Path
from functools import lru_cache
root=Path(__file__).resolve().parents[1]
data=Path(sys.argv[1] if len(sys.argv)>1 else 'samples')
weights=bytearray(gzip.open(root/'ui/data/fa.tzf.gz').read())
sha=hashlib.sha256(weights).hexdigest()
pos=weights.index(b'joiner.output_linear.bias')+len('joiner.output_linear.bias')
assert struct.unpack_from('<BBI',weights,pos)==(0,1,1056)
start=(pos+9)//4*4
idx=weights.rfind(struct.pack('<I',1056)+b'\x05\0<blk>')+4
pieces={}
for i in range(1056):
 n=struct.unpack_from('<H',weights,idx)[0];idx+=2
 s=weights[idx:idx+n].decode();idx+=n
 if i>=44 and re.fullmatch(r'[▁\u200cآ-ی]+',s):pieces[s]=i
assert idx==len(weights) and len(pieces)>700
@lru_cache(None)
def encode(w):
 s='▁'+w; ids=[]
 while s:
  for n in range(min(20,len(s)),0,-1):
   if s[:n] in pieces:
    ids.append(pieces[s[:n]]);s=s[n:];break
  else:s=s[1:]
 return ids
def counts(text):
 text=text.translate(str.maketrans('يكى','یکی'))
 return Counter(i for w in re.findall(r'[آ-ی\u200c]+',text) for i in encode(w))
ref=Counter(); hyp=Counter();freq=Counter()
lines=(data/'fit').read_text().splitlines()
assert len(lines)>=200
for line in lines:
 split,name,r,h,_=json.loads(line);assert split=='train'
 a=counts(r);b=counts(h)
 ref.update(a);hyp.update(b);freq.update((a-b).keys());freq.update((b-a).keys())
delta={}
for i in ref.keys()|hyp.keys():
 # clip rare/noisy contrasts and regularize tokens with little evidence
 if freq[i]<3:continue
 z=(ref[i]-hyp[i])/math.sqrt(ref[i]+hyp[i]+16)
 d=round(max(-0.15,min(.15,.14*z)),6)
 if abs(d)<0.01:continue
 off=start+4*i
 prev,=struct.unpack_from('<f',weights,off)
 struct.pack_into('<f',weights,off,prev+d)
 delta[str(i)]=d
meta=dict(version='0.3.0',offset=start,bytes=len(weights),base=sha,n=len(lines),delta=delta)
(Path(sys.argv[2]) if len(sys.argv)>2 else data/'fa-adapt.js').write_text('const FaAdapt='+json.dumps(meta,separators=(',',':'))+';\n')
(data/'adapt.gz').write_bytes(gzip.compress(weights,compresslevel=1))
print('adapted',len(delta),'parameters on',len(lines),'recordings')
