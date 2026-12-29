"""Reproducible synthetic interference stress test on held-out natural speech. No original samples exported."""
import subprocess,tempfile
import bench as b
from pathlib import Path
import numpy as np, soundfile as sf, json
base=b.base
b.init(b.data/'fa.tzf.gz')
with tempfile.TemporaryDirectory() as tmp,open(base/'car','w') as car,open(base/'hum','w') as hum:
 b.base=Path(tmp);(b.base/'test').mkdir()
 rows=[json.loads(s) for s in (base/'base-test').read_text().splitlines()][:12]
 for split,fn,ref,_,_ in rows:
  audio,rate=sf.read(base/split/fn,dtype='float32')
  assert rate==16000
  t=np.arange(len(audio))/rate
  noise=np.sin(2*np.pi*58*t)+.4*np.sin(2*np.pi*116*t)
  mixed=(audio+noise*np.sqrt((audio**2).mean()/(noise**2).mean())).astype('<f4')
  filtered=np.frombuffer(subprocess.run(['node',str(Path(__file__).with_name('dsp.cjs')),'car'],input=mixed.tobytes(),stdout=subprocess.PIPE,check=True).stdout,dtype='<f4')
  for data,log in [(mixed,hum),(filtered,car)]:
   sf.write(b.base/split/fn,data,rate,subtype='FLOAT')
   print(json.dumps(b.run((split,fn,ref,1)),ensure_ascii=False),file=log,flush=True)
