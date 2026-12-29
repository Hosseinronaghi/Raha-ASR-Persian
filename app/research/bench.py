"""Native TinyASR batch evaluator. Run from project root. FLEURS fa_ir TSV and wave subdirectories required."""
import sys,os,gzip,ctypes as c,json,random,time,collections,multiprocessing as mp
from pathlib import Path
import soundfile as sf
import numpy as np
base=Path(os.environ.get("FLEURS","samples"))
lib=c.CDLL(os.environ.get("ASRLIB","libtinyasr.so"))
ptr=c.c_void_p
err=c.create_string_buffer(512)
def decl(name,res,*types):
 f=getattr(lib,"tinyasr_"+name);f.restype=res;f.argtypes=types;return f
load=decl("load",ptr,ptr,c.c_size_t,ptr,c.c_size_t,ptr,c.c_size_t)
new=decl('file_new',ptr,ptr,c.c_char_p,c.c_uint32,ptr,c.c_size_t)
push=decl('file_push',None,ptr,ptr,c.c_size_t)
finish=decl('file_finish',None,ptr)
next_=decl('file_next',c.c_char_p,ptr)
free=decl('file_free',None,ptr)
data=Path(__file__).resolve().parents[1]/'ui/data'
def init(path):
 global model
 a=gzip.open(path).read(); v=gzip.open(data/'silero_vad.onnx.gz').read()
 model=load(a,len(a),v,len(v),err,512);assert model,err.value
def run(sample):
 split,fn,ref,beam=sample
 x,sr=sf.read(base/split/fn,dtype='float32')
 assert sr==16000 and x.ndim==1
 f=new(model,b'fa',beam,err,512);assert f,err.value
 w=[]
 def drain():
  while (p:=next_(f)):w.extend(json.loads(p))
 for i in range(0,len(x),32000):
  piece=x[i:i+32000];push(f,piece.ctypes.data,len(piece));drain()
 finish(f);drain();free(f)
 txt=''.join(('' if i.get('join') else ' ')+i['text'] for i in w).strip()
 return [split,fn,ref,txt,round(len(x)/sr,3)]
def unique(split):
 lines=[l.split('\t') for l in (base/(split+'.tsv')).read_text().splitlines()]
 random.Random(9071).shuffle(lines)
 seen=set()
 for l in lines:
  key=''.join(c for c in l[3] if c.isalnum())
  if key in seen:continue
  seen.add(key);yield (split,l[1],l[3])
def rows(tag):
 if tag=='supplement':return list(unique('train'))[:176]
 if tag=='heldout':return list(unique('test'))+list(unique('train'))[:200]
 if tag=='fit':return list(unique('train'))[200:]
 return list(unique(tag))
if __name__=='__main__':
 tag,limit,beam,out=sys.argv[1:5]
 files=rows(tag)[:int(limit)]
 print('evaluation',tag,len(files),flush=True)
 t=time.time()
 with mp.Pool(int(os.environ.get('JOBS',4)),init,(sys.argv[5] if len(sys.argv)>5 else data/'fa.tzf.gz',)) as pool,open(out,'w') as dst:
  for k,r in enumerate(pool.imap(run,[(*s,int(beam)) for s in files])):
   if k%25==0:print(k,round(time.time()-t,2),flush=True)
   print(json.dumps(r,ensure_ascii=False),file=dst,flush=True)
