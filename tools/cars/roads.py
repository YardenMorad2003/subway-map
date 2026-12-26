# The driving network, the state's daily volumes shared out over it, and a through-traffic score for every street
import json,csv,time,pickle,numpy as np
from collections import defaultdict
from multiprocessing import Pool
from scipy.spatial import cKDTree
from numba import njit
import sys;sys.path.insert(0,'../walk')
D='/mnt/project-files/subway-map/data/cars/';W='/mnt/project-files/subway-map/data/walk/'
S=json.load(open(D+'roads.json'))['segments'];A=json.load(open(D+'aadt.json'))['sections'];n=len(S)
P=[np.cumsum(np.array(s[11:],float).reshape(-1,2),0)/10 for s in S];L=np.array([np.hypot(*np.diff(p,axis=0).T).sum() for p in P]);col=lambda k:np.array([np.nan if s[k] in(None,'') else float(s[k]) for s in S])
cls=col(2).astype(int);dr=col(3).astype(int);lanes=col(4);lanes=np.where(np.isnan(lanes),np.where(cls==0,3,np.where(cls==1,1,2)),lanes);mph=col(5);f0,f1=col(6),col(7);row=col(10);mid=np.array([p[len(p)//2] if len(p)>2 else p.mean(0) for p in P]);boro=col(8);nm=np.array([s[1] or '' for s in S])
def share():
    out=np.full(n,np.nan);by=defaultdict(list)
    for i in np.flatnonzero(~np.isnan(row)):by[int(row[i])].append(i)
    a=np.array([p[0] for p in P]);b=np.array([p[-1] for p in P]);v=b-a;l=np.maximum(np.hypot(*v.T),1e-6);u=v/l[:,None]
    for r,ids in by.items():
        s=A[r];vol=s[7]
        if not vol:continue
        ids=np.array(ids)
        if s[4]!=2:
            out[ids]=vol
            if s[4]==1:pass
            continue
        for i in ids:
            q=(mid[i]-a[ids]);t=(q*u[ids]).sum(1);d=np.abs(q[:,0]*u[ids,1]-q[:,1]*u[ids,0]);k=(t>-3)&(t<l[ids]+3)&(d<110)&(np.abs(u[ids]@u[i])>.85)&((cls[ids]==1)==(cls[i]==1));k|=ids==i
            both=(dr[ids]==3).any() and dr[i]==3 and not (dr[ids[k]]!=3).any()
            tot=lanes[ids[k]].sum();x=vol*lanes[i]/tot
            if k.sum()==1 and dr[i]!=3 and cls[i] in(0,2,3):x=vol/2
            out[i]=x
    return out
ends=np.array([(*p[j]*1.0,f*3) for p,a_,b_ in zip(P,f0,f1) for j,f in((0,a_),(-1,b_))]);t=cKDTree(ends);par=np.arange(len(ends))
def fnd(a):
    while par[a]!=a:par[a]=par[par[a]];a=par[a]
    return a
for a,b in t.query_pairs(1.5):par[fnd(a)]=fnd(b)
_,node=np.unique([fnd(i) for i in range(len(ends))],return_inverse=True);NA,NB=node[::2],node[1::2];N=node.max()+1;xy=np.stack([np.bincount(node,ends[:,k])/np.bincount(node) for k in(0,1)],1)
sp=np.array([45,22,28,28,17,11.])[cls]*np.where((boro==1)&(cls>3),.65,1);sec=L/(sp*.447)+np.where(cls>3,7,0)
src=np.r_[NA[dr!=2],NB[dr!=1]];dst=np.r_[NB[dr!=2],NA[dr!=1]];eid=np.r_[np.flatnonzero(dr!=2),np.flatnonzero(dr!=1)+n];o=np.argsort(src,kind='stable');src,dst,eid=src[o],dst[o],eid[o];ptr=np.r_[0,np.cumsum(np.bincount(src,minlength=N))]
@njit(cache=True)
def dij(s,N,ptr,dst,c,dist,pred,order,limit):
    hd=np.empty(len(dst)+10);hn=np.empty(len(dst)+10,np.int64);dist[:]=np.inf;pred[:]=-1;m=1;hd[0]=0;hn[0]=s;dist[s]=0;k=0
    while m:
        d=hd[0];u=hn[0];m-=1;x=hd[m];y=hn[m];i=0
        while True:
            q=2*i+1
            if q>=m:break
            if q+1<m and hd[q+1]<hd[q]:q+=1
            if hd[q]>=x:break
            hd[i]=hd[q];hn[i]=hn[q];i=q
        hd[i]=x;hn[i]=y
        if d>dist[u]:continue
        if d>limit:break
        order[k]=u;k+=1
        for e in range(ptr[u],ptr[u+1]):
            v=dst[e];w=d+c[e]
            if w<dist[v]:
                dist[v]=w;pred[v]=e;i=m;m+=1
                while i:
                    q=(i-1)//2
                    if hd[q]<=w:break
                    hd[i]=hd[q];hn[i]=hn[q];i=q
                hd[i]=w;hn[i]=v
    return k
@njit(cache=True)
def push(k,order,pred,src,eid,load,flow):
    C=load.shape[1]
    for i in range(k-1,0,-1):
        v=order[i];e=pred[v];u=src[e];z=False
        for c in range(C):
            if load[v,c]:z=True;break
        if not z:continue
        g=eid[e]
        for c in range(C):
            x=load[v,c];load[u,c]+=x
            if g>=0:flow[g,c]+=x
        for c in range(C):load[v,c]=0
    for c in range(C):load[order[0],c]=0
bl=list(csv.DictReader(open(W+'blocks.csv')));v_=lambda k:np.array([float(r[k] or 0) for r in bl]);key=np.floor(v_('x')/6000)*10000+np.floor(v_('y')/6000);_,iv=np.unique(key,return_inverse=True);Z=lambda w:np.bincount(iv,w);res,job,shop=Z(v_('residents')),Z(v_('jobs')),Z(v_('jobs_retail')+v_('jobs_food_hotel'));wt=v_('residents')+v_('jobs')+1;c=np.c_[Z(v_('x')/10*wt)/Z(wt),Z(v_('y')/10*wt)/Z(wt)]
from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
_,comp=connected_components(coo_matrix((np.ones(len(src)),(src,dst)),(N,N)),True,'strong');big=np.flatnonzero(np.isin(comp,np.flatnonzero(np.bincount(comp)>3000)));near=np.unique(node[np.r_[np.flatnonzero(cls>3)*2,np.flatnonzero(cls>3)*2+1]]);big=np.intersect1d(big,near);d,i=cKDTree(xy[big]).query(c);ok=(d<500)&(res+job>50);zn=big[i][ok]
# fewer car trips where hardly anyone keeps a car
dens=(res+job)[ok];car=1/(1+dens/6000);zp=(res[ok]+.3*job[ok])*car;za=(job[ok]*.6+res[ok]*.5+shop[ok]*1.5)*car
def flow(a):
    part,parts,seed=a;r=np.random.default_rng(seed);nn,ni=np.unique(nm,return_inverse=True);x=np.exp(r.normal(0,.15,len(nn))[ni]+r.normal(0,.15,n));cc=(sec*x)[eid%n];dist=np.empty(N);pred=np.empty(N,np.int64);order=np.empty(N,np.int64);load=np.zeros((N,1),'f4');fl=np.zeros((2*n,1),'f4')
    for s in range(part,len(zn),parts):
        k=dij(zn[s],N,ptr,dst,cc,dist,pred,order,4500.);m=np.where(np.isfinite(dist[zn]),dist[zn],1e9)/60;w=np.minimum(m,60)*np.exp(-m/9)*(m>2)*za;np.add.at(load,(zn,0),(zp[s]*w/max(w.sum(),1e-9)).astype('f4'));push(k,order,pred,src,eid,load,fl)
    return fl
if __name__=='__main__':
    t0=time.time();q=share();print('segments',n,'km',round(L.sum()/1e3),'nodes',N,'zones',len(zn),'with state figure',np.isfinite(q).sum());print('vehicle km a day on roads with a state figure',round(np.nansum(q*L)/1e6,1),'million')
    with Pool(4) as p:f=sum(p.map(flow,[(k,4,s) for s in range(3) for k in range(4)],chunksize=1))/3
    f=f[:n,0]+f[n:,0];np.savez('roads.npz',aadt=q,thru=f);print(round(time.time()-t0),'s; modelled km',round((f*L).sum()/1e6,1));m=np.isfinite(q)&(f>0);print('log corr with state',np.corrcoef(np.log(q[m]+1),np.log(f[m]+1))[0,1])
    for w in('VERRAZZANO BRG','GEORGE WASHINGTON BRG','BROOKLYN BRG','ED KOCH QUEENSBORO BRG','WHITESTONE BRG','HOLLAND TUNL'):
        k=np.flatnonzero(nm==w);print(w,[(int(q[i]) if q[i]==q[i] else None,int(lanes[i]),int(dr[i]),A[int(row[i])][7] if row[i]==row[i] else None) for i in k[::max(1,len(k)//6)]])
