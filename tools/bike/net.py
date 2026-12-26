# One network to ride on: every street, plus bike paths, bridges and greenways
import json,pickle,numpy as np
from scipy.spatial import cKDTree
B='/mnt/project-files/subway-map/data/bike/'
segs=pickle.load(open('../walk/segs.pkl','rb'));rt=json.load(open(B+'routes.json'))['routes']
def line(v):return np.cumsum(np.array(v,float).reshape(-1,2),0)/10
def ln(p):return np.hypot(*np.diff(p,axis=0).T).sum()
def mid(p):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];return np.array([np.interp(d[-1]/2,d,p[:,0]),np.interp(d[-1]/2,d,p[:,1])])
R=[(r[0],r[1],r[2],r[3],r[4],line(r[5:])) for r in rt];R=[r for r in R if ln(r[5])>2]
E=[dict(p=s[3],L=s[4],name=s[1],rank=s[0],cls=0,off=0,dir=3) for s in segs]
sm=np.array([mid(e['p']) for e in E]);T=cKDTree(sm);on=[r for r in R if not r[1]];hit=0;extra=[]
for r in R:
    m=mid(r[5]);L=ln(r[5]);best=None
    if not r[1]:
        for i in T.query_ball_point(m,25):
            e=E[i];a=r[5][-1]-r[5][0];b=e['p'][-1]-e['p'][0];c=a@b/max(np.hypot(*a)*np.hypot(*b),1e-6)
            if abs(c)>.9 and abs(L-e['L'])<.35*max(L,e['L']):
                d=np.hypot(*(sm[i]-m))
                if best is None or d<best[0]:best=(d,i,c)
    if best is None:extra.append(r);continue
    hit+=1;e=E[best[1]];d=r[2] if best[2]>0 or r[2]==3 else 3-r[2]
    if e['cls'] and e['dir']!=d:e['dir']=3
    elif not e['cls']:e['dir']=d
    e['cls']=min(e['cls'] or 9,r[0])
print('on-street matched',hit,'of',len(on),'; separate lines',len(extra))
for r in extra:E.append(dict(p=r[5],L=ln(r[5]),name=r[4],rank=9,cls=r[0],off=r[1],dir=r[2],extra=1))
# nodes: street ends that coincide, then path ends joined to anything close
ends=np.array([q for e in E for q in(e['p'][0],e['p'][-1])]);t=cKDTree(ends);par=np.arange(len(ends))
def f(a):
    while par[a]!=a:par[a]=par[par[a]];a=par[a]
    return a
for a,b in t.query_pairs(4.):par[f(a)]=f(b)
root=np.array([f(i) for i in range(len(ends))]);u,node=np.unique(root,return_inverse=True);xy=np.array([ends[node==0].mean(0)]) if 0 else np.stack([np.bincount(node,ends[:,k])/np.bincount(node) for k in(0,1)],1)
A=node[0::2];Bn=node[1::2];links=[]
isx=np.array([e.get('extra',0) for e in E],bool);xn=np.unique(np.r_[A[isx],Bn[isx]]);tn=cKDTree(xy)
deg=np.bincount(np.r_[A,Bn],minlength=len(xy));import re
br=set(np.r_[[(A[i],Bn[i]) for i,e in enumerate(E) if e.get('extra') and re.search(r'\bBR\b|BRIDGE( BIKE PATH)?$',e['name'].upper())]].ravel())
for n in xn:
    if n in br and deg[n]>1:continue      # a bridge deck only meets the street at its ends
    d,i=tn.query(xy[n],6,distance_upper_bound=45)
    for q,j in zip(d,i):
        if j<len(xy) and j!=n and not(j in br and deg[j]>1):links.append((n,j,q))
print('nodes',len(xy),'edges',len(E),'joins',len(links))
from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
a=np.r_[A,[l[0] for l in links]];b=np.r_[Bn,[l[1] for l in links]];k,c=connected_components(coo_matrix((np.ones(len(a)),(a,b)),(len(xy),)*2),False);z=np.bincount(c);print('largest pieces',np.sort(z)[::-1][:8])
pickle.dump(dict(E=E,A=A,B=Bn,xy=xy,links=links,comp=c),open('net.pkl','wb'))
from collections import Counter;o=np.argsort(-z)[1:7];cc=c[A]
for q in o:print(int(z[q]),Counter(E[i]['name'] for i in np.flatnonzero(cc==q)).most_common(5),xy[c==q].mean(0).round())
for nm in('BROOKLYN BR','MANHATTAN BR','WILLIAMSBURG BR','QUEENSBORO','HUDSON RIVER G','PULASKI'):
    print(nm,Counter((e['name'],e['cls'],e['dir'],int(cc[i]==z.argmax())) for i,e in enumerate(E) if nm in e['name'].upper()).most_common(6))
