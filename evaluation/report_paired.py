"""Re-score saved native benchmark predictions using two documented normalization schemes."""
import json,sys,hashlib,unicodedata,re
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app/research'))
from report import ed,norm
def normalized(x):
    # Same tokens as app/ui/models.js. Numeric values are normalized to ASCII.
    x=unicodedata.normalize('NFKC',x).lower().translate(str.maketrans('يىك٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹','ییک01234567890123456789'))
    x=re.sub(r'[\u064b-\u065f]','',x)
    return ' '.join(''.join(c if c.isalnum() else ' ' for c in x).split())
directory=Path(sys.argv[1])
def measure(rows,fn):
    R=[]; H=[]
    for _,name,r,h,t in rows:
        R.append(fn(r));H.append(fn(h))
    W=np.array([len(t.split()) for t in R])
    E=np.array([ed(r.split(),h.split()) for r,h in zip(R,H)])
    R=[r.replace(' ','') for r in R];H=[h.replace(' ','') for h in H]
    C=sum(map(len,R));A=sum(ed(r,h) for r,h in zip(R,H))
    return {'word_errors':int(E.sum()),'words':int(W.sum()),'WER_pct':round(float(100*E.sum()/W.sum()),3),
            'char_errors':A,'chars':C,'CER_pct':round(100*A/C,3),
            'perfect':int((E==0).sum()),'empty':sum(not h for h in H)},W,E
def group(prefix,n):
    data={}
    for model in ('stock','800','850'):
        rows=[json.loads(v) for v in (directory/(prefix+model)).read_text().splitlines()]
        assert len(rows)==n and len({r[1] for r in rows})==n
        if data:
            assert all((x[:3],x[4])==(y[:3],y[4]) for x,y in zip(data['stock'],rows))
        data[model]=rows
    result={'samples':n,'seconds':round(sum(x[4] for x in rows),3),
            'unique_references':len({norm(r[2]) for r in rows}),
            'ordered_wav_names_sha256':hashlib.sha256('\n'.join(r[1] for r in rows).encode()).hexdigest()}
    for metric,fn in [('app_normalization',normalized),('legacy_normalization',norm)]:
        section=result[metric]={}
        for m,r in data.items():
            section[m],W,E=measure(r,fn)
            if m=='stock':ref=E;continue
            delta=E-ref
            rng=np.random.default_rng(850)
            idx=rng.integers(0,n,size=(10000,n))
            sims=100*delta[idx].sum(axis=1)/W[idx].sum(axis=1)
            section[m].update({'better':int((delta<0).sum()),'worse':int((delta>0).sum()),
              'same_errors':int((delta==0).sum()),'WER_delta_pp':round(float(100*delta.sum()/W.sum()),3),
              'paired_bootstrap_95pct_pp':[round(float(z),3) for z in np.percentile(sims,[2.5,97.5])]})
    return result
if __name__=='__main__':
    report={'FLEURS_fa_ir':group('eval',324),'Neyshekar':group('ney',256)}
    print(json.dumps(report,indent=2))
