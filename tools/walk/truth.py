# counting places -> street, plus a check set from the MIT paper's DOT counts (sum of both sidewalks)
import json,numpy as np,pickle
W='/mnt/project-files/subway-map/data/walk/'
segs=pickle.load(open('segs.pkl','rb'));z=np.load('feats.npz')
A=[];B=[];I=[]
for i,s in enumerate(segs):
    for a,b in zip(s[3][:-1],s[3][1:]):A.append(a);B.append(b);I.append(i)
A,B,I=map(np.array,(A,B,I));DV=B-A;LL=np.maximum((DV**2).sum(1),1e-6)
def nearest(p,dirv=None,maxd=30):
    t=np.clip(((p-A)*DV).sum(1)/LL,0,1);q=np.hypot(*(A+DV*t[:,None]-p).T)
    if dirv is not None:
        c=np.abs((DV*dirv).sum(1))/np.sqrt(LL)/max(np.hypot(*dirv),1e-6);q=np.where(c>.9,q,1e9)
    k=q.argmin();side=np.sign(DV[k,0]*(p-A[k])[1]-DV[k,1]*(p-A[k])[0]);return I[k],q[k],side,t[k]
C=json.load(open(W+'counts.json'));rows=[]
for l in C['locations']:
    if 'Bridge' in l['borough'] or 'Greenway' in l['street'] or 'Walkway' in l['street']:continue
    rec=[l['counts'][s] for s in C['seasons'][-8:] if s in l['counts']];v=[]
    for k,h in(('am',2),('pm',3),('md',2)):
        x=[r[k]/h for r in rec if r.get(k)];v.append(np.mean(x) if x else np.nan)
    i,q,_,_=nearest(np.array([l['x'],l['y']])/10)
    if q<20 and np.isfinite(v).all():rows.append((l['loc'],i,*v))
rows=np.array(rows);print('dot places',len(rows))
M=json.load(open(W+'mit_segments.json'))['segments'];mc=json.load(open(W+'mit_counts.json'))['counts']
from collections import defaultdict
def group(items):
    # items: mit seg index, values(6) -> per street, per side means
    by=defaultdict(lambda:defaultdict(list))
    for k,vals in items:
        p=np.cumsum(np.array(M[k][6:],float).reshape(-1,2),0)/10;d=p[-1]-p[0]
        if np.hypot(*d)<25:continue           # crosswalks
        i,q,s,t=nearest(p.mean(0) if len(p)==2 else p[len(p)//2],d)
        if 2<q<28:by[i][s].append(vals)
    out={}
    for i,sd in by.items():
        if len(sd)==2:out[i]=sum(np.mean(v,0) for v in sd.values())
    return out
chk=group([(r[0],[x if u else np.nan for x,u in zip(r[5:],(r[3],r[3],r[3],r[4],r[4],r[4]))]) for r in mc]);print('check streets',len(chk))
rng=np.random.default_rng(1);pick=rng.choice(len(M),14000,replace=False);mod=group([(k,M[k][:6]) for k in pick])
# need both sidewalks: add neighbours of the sampled ones by brute lookup is slow, so sample is what falls in pairs
print('model streets',len(mod))
np.savez('truth.npz',rows=rows,ci=np.array(list(chk)),cv=np.array(list(chk.values()),float),mi=np.array(list(mod)),mv=np.array(list(mod.values()),float))
r=z['rank'];print('dot by rank',np.bincount(r[rows[:,1].astype(int)]),'check by rank',np.bincount(r[np.array(list(chk))]));cv=np.array(list(chk.values()),float)
for k in range(1,6):
    m=r[np.array(list(chk))]==k;print(k,np.nanmedian(cv[m],0) if m.any() else '')
    m=r[np.array(list(mod))]==k;print('   mit',np.median(np.array(list(mod.values()))[m],0) if m.any() else '')
