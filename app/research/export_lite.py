"""Export the verified Raha Lite step 850 checkpoint without loading pickle code."""
import sys,struct,gzip,zipfile,pickletools,json,hashlib
from pathlib import Path
import numpy as np
ui=Path(__file__).resolve().parents[1]/'ui'
x=bytearray(gzip.decompress((ui/'data/fa.tzf.gz').read_bytes()))
sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(x)=='a80a02ad9ebf8d07b44ab748f7117a76406dab060b4db24d919095e4aab18d8e'
def offset(k,h):
    name=('joiner.output_linear.'+k).encode();i=x.index(name)+len(name)
    assert x.startswith(h,i)
    return (i+len(h)+3)&~3
w=offset('weight',struct.pack('<BBIIBIB',1,2,1056,512,8,512,1))
s=w+1056*512
b=offset('bias',struct.pack('<BBI',0,1,1056))
x[w:s+2112]=bytes(1056*514);x[b:b+4224]=bytes(4224)
meta=dict(w=w,s=s,b=b,masked=sha(x),models={})
z=zipfile.ZipFile(sys.argv[1])
read=lambda f:z.read('step-00000850.pt/'+f)
val=[p for a,p,t in pickletools.genops(read('data.pkl'))]
assert 'da1d5c1d61da2e505bcc67f3f6199ccfcbfe3e8c4648b3cede60061991df28da' in val and 850 in val and val[val.index('best_step')+2]==800
for step,i in [(800,8),(850,0)]:
    W=np.frombuffer(read('data/'+str(i)),'<f4').reshape(1056,512)
    bias=np.frombuffer(read('data/'+str(i+1)),'<f4').reshape(1056)
    scale=np.maximum(abs(W).max(axis=1)/127,1.e-7).astype('<f2')
    assert np.isfinite(scale).all() and np.isfinite(bias).all() and np.isfinite(W).all()
    q=np.clip(np.rint(W/scale[:,None]),-127,127).astype('i1')
    x[w:s]=q.tobytes();x[s:s+2112]=scale.tobytes();x[b:b+4224]=bias.tobytes()
    patch=gzip.compress(q.tobytes()+scale.tobytes()+bias.tobytes(),mtime=0)
    (ui/f'data/lite{step}.gz').write_bytes(patch)
    meta['models']['lite'+str(step)]=dict(hash=sha(x),bytes=len(patch))
    if len(sys.argv)>2: (Path(sys.argv[2])/f'Raha-Lite-{step}.tzf.gz').write_bytes(gzip.compress(x,compresslevel=1,mtime=0))
print(meta)
(ui/'lite.js').write_text('const Lite='+json.dumps(meta)+';\n')
