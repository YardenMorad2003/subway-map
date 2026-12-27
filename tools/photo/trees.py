"""Tree positions: the city's own list of street trees, and for all other canopy the 2017 land cover.  trees.py OUT_DIR"""
import sys,os,json,base64,numpy as np,pandas as pd,cv2,shapely
from concurrent.futures import ProcessPoolExecutor
from numba import njit
from lib import WORK
M=128; r=2000/2048
@njit(cache=True)
def place(can,dist,order,xs,ys,rad,taken):
    """Largest crowns first; each takes its circle out of the canopy left over."""
    H,W=can.shape; out=[]
    def stamp(x,y,q):
        k=int(q)+1
        for v in range(max(0,y-k),min(H,y+k+1)):
            for u in range(max(0,x-k),min(W,x+k+1)):
                if (u-x)**2+(v-y)**2<=q*q: taken[v,u]=1
    for n in range(len(xs)): stamp(xs[n],ys[n],rad[n]*.95)
    for o in order:
        y,x=o//W,o%W
        if taken[y,x]: continue
        q=min(max(dist[y,x],1.8),5.6); 
        # skip slivers beside a crown already placed
        c=0;t=0
        for v in range(max(0,y-2),min(H,y+3)):
            for u in range(max(0,x-2),min(W,x+3)):
                t+=1; c+=(can[v,u] and not taken[v,u])
        if c<t*.6: continue
        out.append((x,y,q)); stamp(x,y,q*1.02)
    return out
TR=None
def init():
    global TR
    t=pd.read_csv(WORK + '/raw/trees.csv',usecols=['dbh','geometry','genusspecies']); g=t.geometry.str.extract(r'\(([-\d.]+) ([-\d.]+)\)').astype(float).values; x=(g[:,0]+73.95)*84478; y=(g[:,1]-40.73)*111049; d=pd.to_numeric(t.dbh,errors='coerce').fillna(6).clip(2,45).values
    TR=(x,y,np.clip(1.3+d*.19,1.6,6.5),t.genusspecies.fillna('').str.startswith(('Pinus','Picea','Tsuga','Juniperus','Thuja','Cedrus','Abies','Taxus','Ilex')).values)
def one(c):
    i,j=c; k=np.load(f'{WORK}/cls/{i}_{j}.npy')[M:-M,M:-M]; can=(k==1).astype(np.uint8); x,y,q,ev=TR; s=(x>=i*2000)&(x<i*2000+2000)&(y>=j*2000)&(y<j*2000+2000)
    px=((x[s]-i*2000)/r).astype(np.int64); py=(((j+1)*2000-y[s])/r).astype(np.int64); q0,e0=q[s],ev[s]
    dist=cv2.distanceTransform(can,cv2.DIST_L2,5)*r; rng=np.random.default_rng([i+50,j+50]); score=np.minimum(dist,5.6)+rng.random(dist.shape)*1.2; idx=np.flatnonzero(can.ravel()); idx=idx[np.argsort(-score.ravel()[idx])]
    f=place(can,dist/r*1.0,idx,px,py,q0/r,np.zeros_like(can)) if len(idx) else []
    X=np.r_[x[s]-i*2000,[a*r+r/2 for a,b,_ in f]]; Y=np.r_[y[s]-j*2000,[2000-b*r-r/2 for a,b,_ in f]]; Q=np.r_[q0,[z*r for _,_,z in f]]; E=np.r_[e0,rng.random(len(f))<.05]
    o=rng.permutation(len(X)); X,Y,Q,E=X[o],Y[o],Q[o],E[o]   # any first part of the list is an even sample
    b=np.zeros((len(X),4),np.uint8); a=np.clip(X/2000*4096,0,4095).astype(int); v=np.clip(Y/2000*4096,0,4095).astype(int); b[:,0]=a&255; b[:,1]=(a>>8)|((v&15)<<4); b[:,2]=v>>4; b[:,3]=np.clip((Q-1.2)/5.6*63,0,63).astype(int)|(E.astype(int)<<6)
    return f'{i}_{j}',b.tobytes(),len(px),len(f)
if __name__=='__main__':
    C=[tuple(map(int,l.split(','))) for l in open(WORK + '/cells.txt')]; C=[c for c in C if os.path.exists(f'{WORK}/cls/{c[0]}_{c[1]}.npy')]; packs={}; n=m=0
    if len(sys.argv)>2: C=C[:int(sys.argv[2])]
    with ProcessPoolExecutor(3,initializer=init) as p:
        for k,b,a,f in p.map(one,C,chunksize=4):
            n+=a; m+=f; i,j=map(int,k.split('_'))
            if b: packs.setdefault(f'{i//6}_{j//6}',{})[k]=base64.b64encode(b).decode()
    os.makedirs(sys.argv[1],exist_ok=True); s=0
    for k,v in packs.items(): f=f'{sys.argv[1]}/{k}.json'; json.dump(v,open(f,'w'),separators=(',',':')); s+=os.path.getsize(f)
    print(len(C),'cells',n,'listed trees',m,'other crowns',len(packs),'files',s/1e6,'MB')
