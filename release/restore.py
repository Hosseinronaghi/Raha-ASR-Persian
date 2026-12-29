"""Recover the original release bytes using only Python 3 and a checkout of this repository."""
import gzip, hashlib, json, os
from pathlib import Path
here = Path(__file__).resolve().parent
out = here / 'dist'
out.mkdir(exist_ok=True)
checks = []
for name, record in json.loads((here/'manifest.json').read_text()).items():
    assert Path(name).name == name
    binary = bytearray(gzip.decompress((here/(name+'.delta.gz')).read_bytes()))
    for asset, offset, size in record['files']:
        if Path(asset).name != asset or offset < 0 or offset + size > len(binary):
            raise ValueError('Unexpected asset')
        data = (here.parent/'app'/'ui'/'data'/asset).read_bytes()
        if len(data)!=size or binary[offset:offset+size]!=bytes(size):
            raise ValueError(asset)
        binary[offset:offset+size]=data
    sha=hashlib.sha256(binary).hexdigest()
    if sha!=record['sha256']:
        raise ValueError('Bad release checksum for '+name)
    checks.append(sha+'  '+name)
    (out/(name+'.tmp')).write_bytes(binary)
    os.replace(out/(name+'.tmp'),out/name)
    print(sha,name)
(out/'SHA256SUMS.txt').write_text('\n'.join(sorted(checks))+'\n')
