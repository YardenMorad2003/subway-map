#!/usr/bin/env python3
"""Reads from the federal laser scans how high New Jersey's highways lie, for tools/bridges/measured.py. Needed again only when the lanes of raised.json or highways.json change around the city.

usage: python3 tools/bridges/survey.py WORK site/data OUT/jersey.npz      (after beyond.mjs and highways.mjs; loads 5 GB in three minutes, keeps 1 GB in WORK, then two minutes of work on four cores; needs numpy, scipy, numba, laspy with lazrs, and shapely)

The scans: USGS 3DEP, public domain, USGS_Lidar_Point_Cloud_NJ_SdL5_2014_LAS_2015 and, in the west, NJ_NW6Co_2017, from the open bucket usgs-lidar-public. Only points within 30 m of a lane are kept.
1. scan      the points along the lanes and the river spans of `great`
2. profile   every 6 m along each lane: at which heights many points lie on it (its own road, a bridge above, a road below), and how much of each the survey calls ground
3. follow    lanes that run on into each other become one line; of the heights the smoothest way through that lies on many points. Small gaps are filled, places far from the line left out, a soft mean over 20 m
4. reach     on bridges: how far points of the deck's height go on to the left and right
5. ground    the middle height of the survey's ground points in cells of 8 m
Not measured: roads younger than the scan (they keep what the ground says there) and what lies in tunnels."""
import base64, glob, io, json, math, os, re, sys, time, urllib.request, zlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed

import laspy, numba, numpy as np, shapely
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from dips import read  # noqa: E402
W, SITE, OUT = sys.argv[1:4]; BOX = (-27000, -20000, -2500, 23000)   # the part of the map that is looked at: x and y, from and to, in metres


# ---- the lanes of the map
def raised():
    r=json.load(open(SITE+'/raised.json')); out=[]
    for k,v in r['tiles'].items():
        i,j=map(int,k.split('_'))
        for q,(h,p) in enumerate(read(zlib.decompress(base64.b64decode(v),-15))[1]): p=np.array(p,float)/10; p[:,:2]+=(i*1000,j*1000); out.append((('r',k,q),h[0],h[1]/10,p))
    return out
def ground():
    out=[]
    for k,v in json.load(open(SITE+'/highways.json')).items():
        if '_' not in k: continue
        i,j=map(int,k.split('_'))
        for q,l in enumerate(v): p=np.cumsum(np.array(l[2:],float).reshape(-1,2),0)/10+(i*2000,j*2000); out.append((('g',k,q),l[0],l[1]/10,np.c_[p,np.zeros(len(p))]))
    return out
def walk(p,step):
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,:2],axis=0).T))]; t=np.linspace(0,s[-1],max(2,int(round(s[-1]/step))+1)); q=np.c_[[np.interp(t,s,p[:,c]) for c in range(3)]].T; d=np.gradient(q[:,:2],axis=0); d/=np.maximum(np.hypot(*d.T),1e-9)[:,None]; return t,q,d


class Hills:
    def __init__(s,f=SITE+'/hills.bin'):
        b=open(f,'rb').read(); e=b.index(b'\n'); s.head=json.loads(b[:e]); raw=np.frombuffer(zlib.decompress(b[e+1:],-15),np.uint8); at=0; s.g=[]
        for x,y,step,w,h,per in s.head:
            two=[]
            for _ in range(2):
                n=w*h; t=np.empty(n*2,np.uint8); t[0::2]=raw[at:at+n]; t[1::2]=raw[at+n:at+2*n]; at+=2*n; d=t.view('<i2').astype(np.int32).reshape(h,w); d[:,0]=np.cumsum(d[:,0]); two.append(np.cumsum(d,1)/per)
            two.append(two[0]+two[1]); s.g.append(two)
        assert at==len(raw)
    def __call__(s,x,y,road=False):
        x,y=np.asarray(x,float),np.asarray(y,float); out=None
        for (X,Y,step,w,h,per),(a,b,c) in zip(s.head[::-1],s.g[::-1]):
            v=c if road else a; u,t=(x-X)/step,(y-Y)/step; z=map_coordinates(v,[t.ravel(),u.ravel()],order=1,mode='nearest').reshape(x.shape); out=z if out is None else np.where((u>1)&(t>1)&(u<w-2)&(t<h-2),z,out)
        return out


# ---- 1. scan
B='https://usgs-lidar-public.s3.us-west-2.amazonaws.com/'; NAME=['USGS_Lidar_Point_Cloud_NJ_SdL5_2014_LAS_2015','NJ_NW6Co_2017']; R_=6378137; SIDE=30
def get(p,n=6):
    for k in range(n):
        try: return urllib.request.urlopen(B+p,timeout=60).read()
        except Exception as e:
            if '404' in str(e) or '403' in str(e): return None
            time.sleep(1+k)
    raise RuntimeError(p)
def about(n):
    f=f'{W}/hier/{n}.ept.json'
    if not os.path.exists(f): open(f,'wb').write(get(n+'/ept.json'))
    return json.load(open(f))
merc=lambda x,y:(np.radians(x/84478-73.95)*R_,np.log(np.tan(np.pi/4+np.radians(y/111049+40.73)/2))*R_)
H={}
def tree(name,key):
    if (name,key) not in H:
        f=f'{W}/hier/{name}.{key}.json'
        if not os.path.exists(f): d=get(f'{name}/ept-hierarchy/{key}.json'); open(f+str(os.getpid()),'wb').write(d); os.replace(f+str(os.getpid()),f)
        H[name,key]=json.load(open(f))
    return H[name,key]
def nodes(name,cells):
    C=about(name)['bounds']; S=C[3]-C[0]; a=np.array(merc(cells[:,0]*100.-SIDE,cells[:,1]*100.-SIDE)).T; b=np.array(merc(cells[:,0]*100.+100+SIDE,cells[:,1]*100.+100+SIDE)).T; out=[]
    def go(d,x,y,z,part):
        k=f'{d}-{x}-{y}-{z}'; n=part.get(k)
        if n is None: return
        s=S/2**d; X,Y=C[0]+x*s,C[1]+y*s
        if not ((X<b[:,0])&(X+s>a[:,0])&(Y<b[:,1])&(Y+s>a[:,1])).any(): return
        if n==-1: part=tree(name,k); n=part.get(k,0)
        if n>0: out.append(k)
        for q in range(8): go(d+1,x*2+(q&1),y*2+(q>>1&1),z*2+(q>>2),part)
    go(0,0,0,0,tree(name,'0-0-0-0')); return out
def square(cell,cells,at):
    f=f'{W}/pts/{cell}.npz'
    if os.path.exists(f): return cell,0,0
    i,j=map(int,cell.split('_')); T=cKDTree(at); best=None; size=0
    for name in NAME:
        P=[]; ks=nodes(name,cells); size=0
        with ThreadPoolExecutor(16) as pool:
            for d in pool.map(lambda k:get(f'{name}/ept-data/{k}.laz'),ks):
                if not d: continue
                size+=len(d); l=laspy.read(io.BytesIO(d)); x=(np.degrees(np.asarray(l.x)/R_)+73.95)*84478; y=(np.degrees(2*np.arctan(np.exp(np.asarray(l.y)/R_))-np.pi/2)-40.73)*111049
                c=np.asarray(l.classification); m=np.isin(np.floor(x/100).astype(int)*100000+np.floor(y/100).astype(int),wide)&~np.isin(c,(7,)); q=np.c_[x[m],y[m]]
                if len(q): u=np.isfinite(T.query(q,distance_upper_bound=SIDE)[0]); P.append(np.c_[q[u]-(i*2000,j*2000),np.asarray(l.z)[m][u],c[m][u],np.asarray(l.return_number)[m][u]==np.asarray(l.number_of_returns)[m][u]].astype(np.float32))
        P=np.concatenate(P) if P else np.zeros((0,5),np.float32)
        if best is None or len(P)>1.5*len(best): best=P
        if len(P)>len(at)*20*15*1.2: break
    np.savez(f+'.t.npz',p=best); os.replace(f+'.t.npz',f); return cell,len(best),size
def go(a):
    global wide; cell,cells,at=a; w=np.array([[x+u,y+v] for x,y in cells for u in(-1,0,1) for v in(-1,0,1)]); wide=np.unique(w[:,0]*100000+w[:,1]); return square(cell,cells,at)


def scan():
    at=[]; os.makedirs(W+'/hier',exist_ok=True); os.makedirs(W+'/pts',exist_ok=True); box=BOX
    for L in (raised(),ground()):
        for id,l,w,p in L: q=walk(p,15)[1][:,:2]; at.append(q[(q[:,0]>box[0])&(q[:,1]>box[1])&(q[:,0]<box[2])&(q[:,1]<box[3])])
    at=np.concatenate(at); at=np.unique(np.round(at),axis=0); k=np.floor(at/2000).astype(int); J=[]
    for c in np.unique(k,axis=0): m=(k==c).all(1); J.append((f'{c[0]}_{c[1]}',np.unique(np.floor(at[m]/100).astype(int),axis=0),at[m]))
    J.sort(key=lambda a:math.hypot(int(a[0].split('_')[0])+5,int(a[0].split('_')[1])-1)); 
    t=time.time(); n=0; S=0
    with ProcessPoolExecutor(4) as pool:
        for f in as_completed([pool.submit(go,a) for a in J]):
            n+=1
            try: r=f.result(); S+=r[2]; n%20 or print(n,'of',len(J),round(time.time()-t),'s',round(S/1e6),'MB',flush=True)
            except Exception as e: print('failed',repr(e)[:200],flush=True)


# ---- 2. profile
def share(v):
    a=v[v>0].sum(); b=-v[v<0].sum(); return float(a/(a+b)) if a+b>.5 else .5

STEP=6.
def job(a):
    """For every place on a line: heights where many points lie, with how many, among the points on the lane."""
    cell,Q=a; f=f'{W}/pts/{cell}.npz'
    if not os.path.exists(f): return []
    P=np.load(f)['p']; 
    if not len(P): return []
    i,j=map(int,cell.split('_')); P=P.astype(np.float64); key=np.floor(P[:,0]/5).astype(int)*1000+np.floor(P[:,1]/5).astype(int); o=np.argsort(key,kind='stable'); P=P[o]; key=key[o]; out=[]
    for ln,k,x,y,u,v,w in Q:
        X,Y=x-i*2000,y-j*2000; r=max(4.,w/2+1); a0,a1,b0,b1=int((X-r)//5),int((X+r)//5),int((Y-r)//5),int((Y+r)//5); idx=np.concatenate([np.arange(np.searchsorted(key,a*1000+b0),np.searchsorted(key,a*1000+b1,'right')) for a in range(a0,a1+1)])
        q=P[idx]; dx,dy=q[:,0]-X,q[:,1]-Y; m=(np.abs(dx*u+dy*v)<3.2)&(np.abs(dy*u-dx*v)<w/2-.4); q=q[m]; q=q[np.argsort(q[:,2])]; z,cl=q[:,2],np.select([q[:,3]==2,q[:,3]==1,q[:,3]==17],[1.,-1.,-.1],0.); c=[]
        while len(z)>=8:   # the fullest 50 cm, then what is left
            n=np.searchsorted(z,z+.5,'right')-np.arange(len(z)); b=int(n.argmax()); 
            if n[b]<6: break
            c.append((float(np.median(z[b:b+n[b]])),int(n[b]),share(cl[b:b+n[b]]))); keep=(z<z[b]-1.2)|(z>z[b]+1.7); z,cl=z[keep],cl[keep]
            if len(c)>=5: break
        out.append((ln,k,len(q),c))
    return out
def profile():
    R=raised(); G=ground(); L=R+G; jobs={}; meta=[]
    for ln,(id,l,w,p) in enumerate(L):
        t,q,d=walk(p,STEP); meta.append((t,q,d))
        for k in range(len(t)):
            x,y=q[k][:2]
            if BOX[0]<x<BOX[2] and BOX[1]<y<BOX[3]: jobs.setdefault(f'{int(x//2000)}_{int(y//2000)}',[]).append((ln,k,x,y,d[k][0],d[k][1],w))
    C=[[None]*len(m[0]) for m in meta]
    with ProcessPoolExecutor(4) as pool:
        for r in pool.map(job,jobs.items()):
            for ln,k,n,c in r: C[ln][k]=(n,c)
    print(len(L),'lanes,',sum(c is not None for x in C for c in x),'places with points of',sum(len(m[0]) for m in meta)); return L,meta,C


# ---- 3. follow
@numba.njit
def path(s,z,n,start,g):
    """z: candidate heights, start[i]:start[i+1] those of place i. Cheapest way through: steady, on many points, leaving out what does not fit."""
    m=len(s); K=len(z); cost=np.full(K,1e18); back=np.full(K,-1); MISS=1.6
    for i in range(m):
        tot=0.
        for k in range(start[i],start[i+1]): tot=max(tot,n[k])
        for k in range(start[i],start[i+1]):
            own=1.2*(1-n[k]/tot)+ (0.8 if n[k]<14 else 0.)+(3. if z[k]<g[i]-9 else 0.); best=MISS*i
            b=-1; j=i-1; miss=0
            while j>=0 and s[i]-s[j]<260 and i-j<44:
                for q in range(start[j],start[j+1]):
                    ds=max(s[i]-s[j],3.); st=abs(z[k]-z[q])/ds; c=cost[q]+MISS*(i-j-1)+ (st*22)**2*min(ds/6,3) + (60 if st>.16 else 0)
                    if c<best: best=c; b=q
                j-=1
            cost[k]=best+own; back[k]=b
    e=-1; best=1e18
    for i in range(m):
        for k in range(start[i],start[i+1]):
            c=cost[k]+MISS*(m-1-i)
            if c<best: best=c; e=k
    out=np.full(m,-1)
    while e>=0:
        i=np.searchsorted(start,e,'right')-1; out[i]=e; e=back[e]
    return out
def smooth(s,z,v,sig=11.):
    """local straight line through the measured places, those far from it left out"""
    out=np.full(len(s),np.nan); ok=np.flatnonzero(~np.isnan(z)); 
    if len(ok)<2: return out
    sv,zv=s[ok],z[ok]; w0=np.ones(len(ok))
    for it in range(3):
        a=np.searchsorted(sv,s-3*sig); b=np.searchsorted(sv,s+3*sig)
        for i in range(len(s)):
            A,B=a[i],b[i]
            if B-A<3:
                k=np.searchsorted(sv,s[i]); A,B=max(0,k-2),min(len(sv),k+2); q=np.interp(s[i],sv[A:B],zv[A:B]); out[i]=q; continue
            d=sv[A:B]-s[i]; w=np.exp(-.5*(d/sig)**2)*w0[A:B]+1e-9; W=w.sum(); m=(w*d).sum()/W; zm=(w*zv[A:B]).sum()/W; q=(w*(d-m)**2).sum(); k=(w*(d-m)*(zv[A:B]-zm)).sum()/q if q>W*4 else 0; out[i]=zm-k*m
        r=np.abs(zv-np.interp(sv,s,out)); w0=1/(1+(r/.25)**2)
    near=np.minimum(np.abs(s-sv[np.clip(np.searchsorted(sv,s),0,len(sv)-1)]),np.abs(s-sv[np.clip(np.searchsorted(sv,s)-1,0,len(sv)-1)])); hole=near>150; out[hole]=np.nan; return out

def follow(L,meta,C):
    N=len(L)
    # chains: the end of one line and the start of the next, close and in the same direction
    S=np.array([m[1][0,:2] for m in meta]); E=np.array([m[1][-1,:2] for m in meta]); dS=np.array([m[2][0] for m in meta]); dE=np.array([m[2][-1] for m in meta]); nxt=np.full(N,-1); prv=np.full(N,-1); T=cKDTree(S); cand=[]
    for a in range(N):
        for b in T.query_ball_point(E[a],14.):
            if a==b: continue
            v=S[b]-E[a]; c=dE[a]@dS[b]; ahead=v@dE[a]; side=abs(v[1]*dE[a][0]-v[0]*dE[a][1])
            if c>.93 and side<1.2+.12*max(ahead,0) and ahead>-7: cand.append((np.hypot(*v)+20*(1-c)+(2 if L[a][1]!=L[b][1] else 0),a,b))
    for d,a,b in sorted(cand):
        if nxt[a]<0 and prv[b]<0:
            q=b
            while q>=0 and q!=a: q=nxt[q]
            if q!=a: nxt[a]=b; prv[b]=a
    chains=[]
    for a in range(N):
        if prv[a]<0:
            c=[a]
            while nxt[c[-1]]>=0: c.append(nxt[c[-1]])
            chains.append(c)
    h=Hills(); Z=[np.full(len(m[0]),np.nan) for m in meta]; CL=[np.full(len(m[0]),np.nan) for m in meta]; G=[]; Q=np.concatenate([m[1] for m in meta]); g_=h(Q[:,0],Q[:,1],True); at=0
    for m in meta: G.append(g_[at:at+len(m[0])]); at+=len(m[0])
    miss=0; tot=0
    for c in chains:
        s=[];o=0; z=[];n=[];cl=[];st=[0];g=[];who=[]
        for a in c:
            for k,x in enumerate(C[a]):
                s.append(o+meta[a][0][k]); g.append(G[a][k]); who.append((a,k))
                for q in (x[1] if x else ()): z.append(q[0]); n.append(q[1]); cl.append(q[2])
                st.append(len(z))
            o+=meta[a][0][-1]+3
        if not z: continue
        r=path(np.array(s),np.array(z),np.array(n,float),np.array(st),np.array(g))
        tot+=len(r); miss+=(r<0).sum()
        for (a,k),e in zip(who,r):
            if e>=0: Z[a][k]=z[e]; CL[a][k]=cl[e]
    city=shapely.Polygon(np.array([float(v) for v in re.search(r'const CITY = \[([^\]]+)\]',open(os.path.join(SITE,'..','js','suburb-trees.js')).read()).group(1).split(',')]).reshape(-1,2)); shapely.prepare(city)
    # joins over gaps
    first=[c[0] for c in chains]; last=[c[-1] for c in chains]; S=np.array([meta[a][1][0,:2] for a in first]); E=np.array([meta[a][1][-1,:2] for a in last]); dS=np.array([meta[a][2][:3].mean(0) for a in first]); dE=np.array([meta[a][2][-3:].mean(0) for a in last]); T=cKDTree(S); cand=[]
    for a in range(len(chains)):
        for b in T.query_ball_point(E[a],95.):
            if a==b: continue
            v=S[b]-E[a]; ah=v@dE[a]; side=abs(v[1]*dE[a][0]-v[0]*dE[a][1]); side2=abs(v[1]*dS[b][0]-v[0]*dS[b][1])
            if dE[a]@dS[b]>.965 and ah>-5 and max(side,side2)<1.6+.05*ah and abs(L[last[a]][1]-L[first[b]][1])<2: cand.append((np.hypot(*v)+3*side,a,b))
    nx={}; pv={}
    for d,a,b in sorted(cand):
        if a in nx or b in pv: continue
        q=b
        while q in nx and q!=a: q=nx[q]
        if q!=a: nx[a]=b; pv[b]=a
    out=[]; gaps=0
    for a in range(len(chains)):
        if a in pv: continue
        group=[a]
        while group[-1] in nx: group.append(nx[group[-1]])
        segs=[]; s0=0; prev=None
        for c in group:
            for ln in chains[c]:
                t,p,d=meta[ln]
                if prev is not None:
                    g=float(np.hypot(*(p[0,:2]-prev))); 
                    if g>8: segs.append(('gap',L[ln][1],L[ln][2],np.c_[np.linspace(prev[0],p[0,0],int(g/6)+2)[1:-1],np.linspace(prev[1],p[0,1],int(g/6)+2)[1:-1]],None,None,s0+np.linspace(0,g,int(g/6)+2)[1:-1])); gaps+=1
                    s0+=max(g,.5)
                segs.append((L[ln][0],L[ln][1],L[ln][2],p[:,:2],Z[ln],CL[ln],s0+t)); s0+=t[-1]; prev=p[-1,:2]
        s=np.concatenate([q[6] for q in segs]); z=np.concatenate([q[4] if q[4] is not None else np.full(len(q[3]),np.nan) for q in segs]); cl=np.concatenate([q[5] if q[5] is not None else np.full(len(q[3]),np.nan) for q in segs])
        n=(~np.isnan(z)).sum(); y=smooth(s,z,None)
        ok=~np.isnan(cl); 
        if ok.sum()>1:   # share of points that the survey calls ground, over 25 m
            cs=np.interp(s,s[ok],cl[ok]); k=np.ones(5)/5; cs=np.convolve(np.pad(cs,2,mode='edge'),k,'valid')
        else: cs=np.full(len(s),1.)
        at=0; pieces=[]
        for q in segs: m=len(q[3]); pieces.append(dict(id=q[0],lanes=q[1],w=q[2],xy=q[3],s=q[6],z=y[at:at+m],bank=cs[at:at+m],seen=float((~np.isnan(z[at:at+m])).mean()))); at+=m
        mid=shapely.contains_xy(city,*np.concatenate([p['xy'] for p in pieces]).T)
        if mid.mean()>.5: continue
        out.append(pieces)
    print(len(chains),'lines ->',len(out),'outside the city,',gaps,'gaps joined'); return out


# ---- 4. reach
@numba.njit
def fill(px,py,pz,order,start,x0,y0,nx,ny,P,N):
    out=np.zeros((len(P),2*N),np.uint8)
    for a in range(len(P)):
        x,y,u,v,z=P[a]; ci=int((x-x0)//25); cj=int((y-y0)//25)
        for i in range(max(0,ci-1),min(nx,ci+2)):
            for j in range(max(0,cj-1),min(ny,cj+2)):
                c=i*ny+j
                for k in range(start[c],start[c+1]):
                    p=order[k]; dx=px[p]-x; dy=py[p]-y; s=dx*u+dy*v
                    if abs(s)<3.1 and abs(pz[p]-z)<.75:
                        o=dy*u-dx*v+N   # left is positive
                        if 0<=o<2*N: out[a,int(o)]=1
    return out
def across(a):
    (i,j),place=a; f=f'{W}/pts/{i}_{j}.npz'; m=np.flatnonzero((place[:,3]//2000==i)&(place[:,4]//2000==j))
    if not os.path.exists(f) or not len(m): return m,None
    p=np.load(f)['p'].astype(float); 
    if not len(p): return m,None
    x0,y0=p[:,0].min(),p[:,1].min(); nx=int((p[:,0].max()-x0)//25)+1; ny=int((p[:,1].max()-y0)//25)+1; c=((p[:,0]-x0)//25).astype(int)*ny+((p[:,1]-y0)//25).astype(int); o=np.argsort(c,kind='stable'); st=np.searchsorted(c[o],np.arange(nx*ny+1))
    Q=place[m][:,3:8].copy(); Q[:,0]-=i*2000; Q[:,1]-=j*2000; return m,fill(p[:,0],p[:,1],p[:,2],o,st,x0,y0,nx,ny,Q,24)

def reach(out):
    h=Hills(); N=24
    place=[]; 
    for ci,c in enumerate(out):
        for qi,q in enumerate(c):
            xy=q['xy']; H=q['z']-h(xy[:,0],xy[:,1],True); d=np.gradient(xy,axis=0) if len(xy)>1 else np.array([[1.,0]]); d/=np.maximum(np.hypot(*d.T),1e-9)[:,None]
            for k in np.flatnonzero((H>1)&(q['bank']<.2)): place.append((ci,qi,k,*xy[k],*d[k],q['z'][k]))
    place=np.array(place)
    full=np.zeros((len(place),2*N),np.uint8); cells=[tuple(c) for c in np.unique((place[:,3:5]//2000).astype(int),axis=0)]
    with ProcessPoolExecutor(4) as P:
        for m,r in P.map(across,[(c,place) for c in cells]):
            if r is not None: full[m]=r
    for c in out:
        for q in c: q['left']=np.full(len(q['xy']),np.nan); q['right']=np.full(len(q['xy']),np.nan)
    key=place[:,0]*1000+place[:,1]; hist=[]
    for k in np.unique(key):
        m=np.flatnonzero(key==k); q=out[int(place[m[0],0])][int(place[m[0],1])]; at=place[m,2].astype(int); F=np.zeros((len(q['xy']),2*N)); n=np.zeros(len(q['xy'])); F[at]=full[m]; n[at]=1; ker=np.ones(5)
        S=np.array([np.convolve(F[:,b],ker,'same') for b in range(2*N)]).T/np.maximum(np.convolve(n,ker,'same'),1)[:,None]
        for a in at:
            if S[a,N-1:N+1].min()<.4: continue
            r=S[a]>=.5; 
            l=0
            while l<N and (r[N+l] or (l+1<N and r[N+l+1])): l+=1
            e=0
            while e<N and (r[N-1-e] or (e+1<N and r[N-2-e])): e+=1
            q['left'][a]=l; q['right'][a]=e
        w=q['w']; hist+=list((q['left'][at]+q['right'][at]-w)[~np.isnan(q['left'][at])])
    print('decks reach beyond their lanes by',np.percentile(hist,[10,50,90]),'m')


# ---- 5. ground
X0,Y0,S=-28000,-22000,8; X_,Y_=28000//S,48000//S
def cells(f):
    i,j=map(int,re.findall(r'-?\d+',os.path.basename(f))); p=np.load(f)['p']; q=p[p[:,3]==2]
    if not len(q): return None
    x=q[:,0]+i*2000; y=q[:,1]+j*2000; c=((x-X0)//S).astype(np.int64)*Y_+((y-Y0)//S).astype(np.int64); o=np.lexsort((q[:,2],c)); c=c[o]; z=q[o,2]; u,a,n=np.unique(c,return_index=True,return_counts=True); return u,z[a+n//2].astype(np.float32),n
def floor_():
    g=np.full(X_*Y_,np.nan,np.float32)
    with ProcessPoolExecutor(4) as P:
        for r in P.map(cells,glob.glob(W+'/pts/*.npz')):
            if r: u,z,n=r; k=n>1; g[u[k]]=z[k]
    return g

def spans():
    global W, SIDE
    keep=W,SIDE; found={}; g=json.load(open(SITE+'/raised.json'))['great']; os.makedirs(W+'/span/pts',exist_ok=True); os.path.lexists(W+'/span/hier') or os.symlink(os.path.abspath(W+'/hier'),W+'/span/hier'); W=W+'/span'; SIDE=9
    for n,b in enumerate(g):
        if b['name']=='Tappan Zee': continue
        s=np.arange(b['s'][0]-60,b['s'][1]+61,5.); l=np.hypot(*b['way']); u=np.array(b['way'])/l; at=np.array(b['at'])+s[:,None]*u; k=np.floor(at/2000).astype(int); P=[]
        for c in np.unique(k,axis=0): m=(k==c).all(1); f=f'{W}/pts/{c[0]}_{c[1]}.npz'; os.path.exists(f) and os.remove(f); go((f'{c[0]}_{c[1]}',np.unique(np.floor(at[m]/100).astype(int),axis=0),at[m])); p=np.load(f)['p'].astype(float); P.append(np.c_[p[:,0]+c[0]*2000,p[:,1]+c[1]*2000,p[:,2]])
        P=np.concatenate(P); d=P[:,:2]-b['at']; t=d@u; o=d[:,1]*u[0]-d[:,0]*u[1]; hi=[]
        for q in np.arange(b['s'][0],b['s'][1]+1,20):
            m=(abs(t-q)<5)&(abs(o)<7); z=np.sort(P[m,2]); z=z[z>8]
            if len(z)<10: hi.append(None); continue
            e=np.searchsorted(z,z+.8); w=e-np.arange(len(z)); i=int(w.argmax()); hi.append(round(float(np.median(z[i:e[i]])),2))
        found[f'span{n}']=np.array([np.nan if v is None else v for v in hi])
    W,SIDE=keep; return found

def pack(out,g,high):
    P=[];X=[];Z=[];B=[];E=[]
    for ci,c in enumerate(out):
        if not any(q['seen']>0 for q in c): continue
        for q in c:
            n=len(q['xy'])
            if n==0: continue
            P.append((ci,{'r':1,'g':0,'a':2}[q['id'][0]] if q['id']!='gap' else 2,q['lanes'],round(q['w']*10),n)); X.append(np.round(q['xy']*10).astype(np.int32)); Z.append(np.where(np.isnan(q['z']),-32768,np.round(q['z']*50)).astype(np.int16)); B.append(np.round(q['bank']*100).astype(np.uint8)); E.append(np.where(np.isnan(np.c_[q['left'],q['right']]),255,np.nan_to_num(np.c_[q['left'],q['right']])).astype(np.uint8) if 'left' in q else np.full((n,2),255,np.uint8))
    X=np.concatenate(X); D=np.diff(X,axis=0,prepend=0); w=np.flatnonzero(~np.isnan(g))
    np.savez_compressed(OUT,pieces=np.array(P,np.int32),steps=D,z=np.diff(np.concatenate(Z).astype(np.int32),prepend=0),bank=np.concatenate(B),edge=np.concatenate(E),cell=np.diff(w.astype(np.int32),prepend=0),ground=np.diff(np.round(g[w]*10).astype(np.int32),prepend=0),grid=np.array([-28000,-22000,8,X_,Y_]),**high)
    print(len(P),'pieces',len(X),'points',os.path.getsize(OUT)//1024,'KB')


if __name__=='__main__':
    scan(); out=follow(*profile()); reach(out); pack(out,floor_(),spans())
