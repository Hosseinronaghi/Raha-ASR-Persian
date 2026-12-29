"""Recompute paired metrics on benchmark JSONL. Never pool or tune on evaluation items."""
import re,unicodedata,json,sys
from pathlib import Path
base=Path(sys.argv[1] if len(sys.argv)>1 else 'samples')
def norm(s):
 s=unicodedata.normalize('NFKC',s.lower()).translate(str.maketrans('يكى','یکی'))
 s=''.join(str(unicodedata.digit(c)) if c.isdecimal() else c if c.isalnum() else '' if unicodedata.category(c) in ['Cf','Mn'] else ' ' for c in s)
 return ' '.join(s.split())
def ed(a,b):
 if a==b:return 0
 while a and b and a[0]==b[0]:a=a[1:];b=b[1:]
 while a and b and a[-1]==b[-1]:a=a[:-1];b=b[:-1]
 if not a or not b:return len(a)+len(b)
 row=list(range(len(b)+1))
 for i,x in enumerate(a):
  prev=row;row=[i+1]
  for j,y in enumerate(b):row.append(min(row[-1]+1,prev[j+1]+1,prev[j]+(x!=y)))
 return row[-1]
def load(name):
 return {tuple(v[:2]):v[2:] for v in map(json.loads,(base/name).read_text().splitlines())}
def measure(d,keys):
 nw=nc=ew=ec=secs=0; errors=[]
 for key in keys:
  r,h,dur=d[key];r,h=norm(r),norm(h);secs+=dur
  w=ed(r.split(),h.split());errors.append(w)
  ew+=w; nw+=len(r.split())
  r=r.replace(' ','');h=h.replace(' ','')
  ec+=ed(r,h);nc+=len(r)
 return dict(n=len(keys),duration=round(secs),wer=round(100*ew/nw,3),cer=round(100*ec/nc,3),wordErrors=ew,words=nw,charErrors=ec,chars=nc),errors
def compare(a,b,n,offset=0):
 x,y=load(a),load(b); keys=list(x)[offset:offset+n]
 assert len(keys)==n and all(k in y and x[k][0]==y[k][0] for k in keys)
 p,e=measure(x,keys);q,f=measure(y,keys)
 return {a:p,b:q,'improved':sum(i>j for i,j in zip(e,f)),'worse':sum(i<j for i,j in zip(e,f)),'distinct':len(set(norm(x[k][0]) for k in keys))}
if __name__=='__main__':
 if len(sys.argv)>2:
  print(compare(sys.argv[2],sys.argv[3],int(sys.argv[4])));quit()
 fit=load('fit');test=load('ref500')
 assert len(fit)==360 and len(test)==500 and not(set(fit)&set(test))
 assert not set(norm(v[0]) for v in fit.values())&set(norm(v[0]) for v in test.values())
 report={
 'dev':compare('dev1','adapt-dev',140),
 'paired':compare('ref500','adapt-test',500),
 'test_subset':compare('ref500','adapt-test',324),
 'supplement':compare('ref500','adapt-test',176,324),
 'engine_comparison':compare('base-test','vosk',50),
 'full_accurate':compare('ref500','precise',500),
 'edited_default':compare('ref500','editedFinal',500),
 'synthetic_hum':compare('hum','car',12),
 'beam_comparison':compare('base-test','beam4',50)}
 print(json.dumps(report,indent=2))
