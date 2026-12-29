"""Materialize full Lite model packs in an external directory without training files."""
import gzip,hashlib,json,sys
from pathlib import Path
ui=Path(__file__).resolve().parents[1]/'app'/'ui'
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
meta=json.loads((ui/'lite.js').read_text().split('=',1)[1].strip().rstrip(';'))
for id,record in meta['models'].items():
    x=bytearray(gzip.decompress((ui/'data/fa.tzf.gz').read_bytes()))
    patch=gzip.decompress((ui/'data'/f'{id}.gz').read_bytes())
    w,s,b=(meta[k] for k in ('w','s','b'))
    n=s+2112-w
    x[w:w+n]=patch[:n]
    x[b:b+4224]=patch[n:]
    if hashlib.sha256(x).hexdigest()!=record['hash']:raise ValueError('model checksum')
    (dest/f'{id}.tzf.gz').write_bytes(gzip.compress(x,compresslevel=1,mtime=0))
    print(id,record['hash'])
