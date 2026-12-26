# Send every Citi Bike trip, and an estimate of everyone else's, along likely routes
import numpy as np,pickle,csv,datetime as dt,time,sys
from numba import njit
from multiprocessing import Pool
from scipy.spatial import cKDTree
G=pickle.load(open('net.pkl','rb'));E=G['E'];A,B,xy,comp=G['A'],G['B'],G['xy'],G['comp'];ne=len(E);W='/mnt/project-files/subway-map/data/walk/'
L=np.array([e['L'] for e in E]);cls=np.array([e['cls'] for e in E]);dr=np.array([e['dir'] for e in E]);rank=np.array([e['rank'] for e in E]);br=np.array(['BR' in e['name'].upper().split() or 'BRIDGE' in e['name'].upper() for e in E])&(rank==9)
base=np.array([1.05,.72,.86,.97,1.0])[cls]*np.where(br,1.15,1)
fw=L*base*np.where((dr==2),1.9,1);bw=L*base*np.where((dr==1),1.9,1)
la=np.array([l[0] for l in G['links']]);lb=np.array([l[1] for l in G['links']]);ld=np.array([l[2] for l in G['links']])*1.2+15
src=np.r_[A,B,la,lb];dst=np.r_[B,A,lb,la];eid=np.r_[np.arange(ne),np.arange(ne)+ne,np.full(2*len(la),-1)];N=len(xy);o=np.argsort(src,kind='stable');src,dst,eid=src[o],dst[o],eid[o];ptr=np.r_[0,np.cumsum(np.bincount(src,minlength=N))]
NM,ni=np.unique([e['name'] for e in E],return_inverse=True)      # riders differ in which streets they like
def costs(seed):
    r=np.random.default_rng(seed);n=np.exp(r.normal(0,.22,len(NM))[ni]+r.normal(0,.12,ne));return np.r_[fw*n,bw*n,ld,ld][o]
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
def citi(a):
    part,parts,seed=a;c=costs(seed);dist=np.empty(N);pred=np.empty(N,np.int64);order=np.empty(N,np.int64);load=np.zeros((N,48),'f4');flow=np.zeros((2*ne,48),'f4');lost=0
    for s in range(part,len(snode),parts):
        q=slice(st[s],st[s+1])
        if snode[s]<0 or q.start==q.stop:continue
        k=dij(snode[s],N,ptr,dst,c,dist,pred,order,30000.);dn=snode[T[q,1]];ok=(dn>=0)&(dn!=snode[s]);ok&=np.isfinite(dist[np.where(ok,dn,0)]);lost+=(~ok).sum();np.add.at(load,(dn[ok],T[q,2][ok]),1);push(k,order,pred,src,eid,load,flow)
    return flow,lost
def priv(a):
    part,parts,seed=a;c=costs(seed);dist=np.empty(N);pred=np.empty(N,np.int64);order=np.empty(N,np.int64);load=np.zeros((N,2),'f4');flow=np.zeros((2*ne,2),'f4')
    for s in range(part,len(zn),parts):
        k=dij(zn[s],N,ptr,dst,c,dist,pred,order,16000.);d=np.where(np.isfinite(dist[zn]),dist[zn],1e9);km=d/1000;w=km*np.exp(-km/1.9)*(km>.4)
        for j,(p,at) in enumerate(((zr,zj),(zf,zr))):
            q=w*at;load[zn,j]+=(p[s]*q/max(q.sum(),1e-9)).astype('f4')
        push(k,order,pred,src,eid,load,flow)
    return flow
main=comp==np.bincount(comp).argmax();sif=comp==np.argsort(np.bincount(comp))[-2]
z=np.load('trips.npz');mi=np.flatnonzero(main);t=cKDTree(xy[mi]);d,i=t.query(np.c_[z['x'],z['y']]);snode=np.where(d<250,mi[i],-1)
R=z['R'];hol={dt.date(2026,10,12).toordinal()};R=R[~np.isin(R[:,2],list(hol))];wk=(R[:,2]-dt.date(2026,10,5).toordinal())%7
mid=(R[:,3]+np.clip(R[:,4],0,60)//2)//60%24;ch=mid+24*(wk>=5);T=np.c_[R[:,0],R[:,1],ch];T=T[np.argsort(T[:,0],kind='stable')];st=np.r_[0,np.cumsum(np.bincount(T[:,0],minlength=len(snode)))]
ND=[len(set(R[(wk>=5)==w][:,2])) for w in(False,True)]
# zones of about 500 m for everyone else
bl=list(csv.DictReader(open(W+'blocks.csv')));v=lambda k:np.array([float(r[k] or 0) for r in bl]);cell=600;key=np.floor(v('x')/10/cell)*10000+np.floor(v('y')/10/cell);uq,iv=np.unique(key,return_inverse=True);S=lambda w:np.bincount(iv,w)
res,job,food=S(v('residents')),S(v('jobs')),S(v('jobs_food_hotel'));wt=v('residents')+v('jobs')+1;cx=np.bincount(iv,v('x')/10*wt)/S(wt);cy=np.bincount(iv,v('y')/10*wt)/S(wt)
both=np.flatnonzero(main|sif);d,i=cKDTree(xy[both]).query(np.c_[cx,cy]);ok=(d<400)&(res+job>50);zn=both[i][ok];zr=res[ok];zj=(job*.7+res*.5)[ok];zf=(food+.0)[ok]
if __name__=='__main__':
    t0=time.time();print('stations on the network',(snode>=0).sum(),'zones',len(zn),'days',ND)
    with Pool(4) as p:
        seeds=list(range(1,9));o1=p.map(citi,[(k,8,s) for s in seeds for k in range(8)],chunksize=1);F=sum(x[0] for x in o1)/len(seeds);print('trips with no route or same dock',sum(x[1] for x in o1)//len(seeds),round(time.time()-t0));o2=p.map(priv,[(k,8,s) for s in seeds[:6] for k in range(8)],chunksize=1);P=sum(o2)/6
    F[:,:24]/=ND[0];F[:,24:]/=ND[1];np.savez('flows.npz',F=F,P=P);f=F[:ne]+F[ne:]
    print('Citi Bike km a weekday',round((f[:,:24].sum(1)*L).sum()/1000),'secs',round(time.time()-t0))
    s2=[sum(1 for _ in [0])];lv=[E[i]['name'] for i in np.argsort(-f[:,:24].sum(1))[:400]];print(list(dict.fromkeys(lv))[:25])
    sysm=np.zeros(168);np.add.at(sysm,wk*24+mid,1);nd=np.array([len(set(R[wk==d][:,2])) for d in range(7)]);np.save('system.npy',sysm/np.repeat(nd,24))
