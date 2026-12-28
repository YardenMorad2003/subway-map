"""bake.py 0 : 2 km squares of the city, 2048 px.   bake.py 1 : the 8 km, 32 km and 320 km sheets."""
import sys,os,glob,numpy as np,pandas as pd,shapely,cv2,time; from lib import *; from grade import grade
from concurrent.futures import ProcessPoolExecutor
OUT=WORK + '/out'; M=128; Q0,Q1,Q2=52,62,62
def save(f,rgb,q): os.makedirs(os.path.dirname(f),exist_ok=True); cv2.imwrite(f,rgb[...,::-1],[cv2.IMWRITE_WEBP_QUALITY,q]); return os.path.getsize(f)
def summer(rgb):
    """The federal photos are taken in summer and need only a little more life."""
    f=(rgb.astype(np.float32)/255)**.92; L=(f@np.array([.3,.59,.11],np.float32))[...,None]; f=(L+(f-L)*1.22)*np.array([1.02,1.,.95],np.float32); return np.clip(f*255,0,255).astype(np.uint8)
GAIN={'CT':(.74,.72,.78),'RI':(.78,.74,.78),'MA':(.79,.94,.87),'PA':(.69,.85,.86),'NJ':(1.09,1.05,1.03)}   # each state was photographed in another light
def even(o,x0,y1,r):
    from states import G; o=o.astype(np.float32); box=shapely.box(x0,y1-o.shape[0]*r,x0+o.shape[1]*r,y1)
    for k,g in GAIN.items():
        c=G[k].intersection(box) if G[k].intersects(box) else None
        if c is not None and not c.is_empty: o[fill(o.shape[:2],[c],x0,y1,r)>0]*=np.array(g,np.float32)
    return np.clip(o,0,255).astype(np.uint8)
S={}
def init():
    F=pd.read_pickle(WORK + '/foot.pkl'); S['G']=shapely.from_wkb(F.g.values); S['T']=shapely.STRtree(S['G']); cv2.setNumThreads(1); S['nyc']=shapely.from_wkb(open(WORK + '/nyc.wkb','rb').read())
def fill(shape,G,x0,y1,r,v=1):
    a=np.zeros(shape,np.uint8)
    for g in G:
        for p in getattr(g,'geoms',[g]):
            if not p.is_empty and p.geom_type=='Polygon': cv2.fillPoly(a,[((np.array(p.exterior.coords)-(x0,y1))*(8/r,-8/r)).round().astype(np.int32)],v,shift=3)
    return a
def cell(c):
    i,j=c; r=2000/2048; N=2048+2*M; x0=i*2000-M*r; y1=(j+1)*2000+M*r; im,ok=mosaic(WORK + '/t/nyc17',17,x0,y1,N,N,r); k=np.load(f'{WORK}/cls/{i}_{j}.npy')
    q=S['T'].query(shapely.box(x0,y1-N*r,x0+N*r,y1)); roof=fill((N,N),S['G'][q],x0,y1,r); o=grade(im,k,roof.astype(np.float32))[M:-M,M:-M]; ok=ok[M:-M,M:-M]&(fill((2048,2048),[S['nyc']],i*2000,(j+1)*2000,r)>0)
    np.savez_compressed(f'{WORK}/l1c/{i}_{j}.npz',rgb=cv2.resize(o,(512,512),interpolation=cv2.INTER_AREA),ok=cv2.resize(ok.astype(np.float32),(512,512),interpolation=cv2.INTER_AREA))
    if not ok.all():   # past the city's edge: the coarser sheet, made by an earlier run
        a=cv2.imread(f'{OUT}/1/{i//4}_{j//4}.webp'); u,v=(i%4)*512,(3-j%4)*512
        o[~ok]=(96,112,112) if a is None else cv2.resize(a[v:v+512,u:u+512,::-1],(2048,2048),interpolation=cv2.INTER_CUBIC)[~ok]
    return save(f'{OUT}/0/{i}_{j}.webp',o,Q0)
def l1(c):
    I,J=c; r=8000/2048; x0,y1=I*8000,(J+1)*8000; a,h=mosaic(WORK + '/t/us13',13,x0,y1,2048,2048,r); b,h2=mosaic(WORK + '/t/us15',15,x0,y1,2048,2048,r); a[h2]=b[h2]; o=even(summer(a),x0,y1,r).astype(np.float32)
    for i in range(4):
        for j in range(4):
            f=f'{WORK}/l1c/{I*4+i}_{J*4+j}.npz'
            if os.path.exists(f): z=np.load(f); k=z['ok'][...,None]; s=np.s_[(3-j)*512:(4-j)*512,i*512:(i+1)*512]; o[s]=o[s]*(1-k)+z['rgb']*k
    o=o.astype(np.uint8); np.save(f'{WORK}/l1s/{I}_{J}.npy',cv2.resize(o,(512,512),interpolation=cv2.INTER_AREA)); return save(f'{OUT}/1/{I}_{J}.webp',o,Q1)
def l2(c):
    I,J=c; r=32000/2048; x0,y1=I*32000,(J+1)*32000; a,h=mosaic(WORK + '/t/us10',10,x0,y1,2048,2048,r); b,h2=mosaic(WORK + '/t/us13',13,x0,y1,2048,2048,r); a[h2]=b[h2]; o=even(summer(a),x0,y1,r)
    for i in range(4):
        for j in range(4):
            f=f'{WORK}/l1s/{I*4+i}_{J*4+j}.npy'
            if os.path.exists(f): o[(3-j)*512:(4-j)*512,i*512:(i+1)*512]=np.load(f)
    if not h2.any(): return 0
    np.save(f'{WORK}/l2s/{I}_{J}.npy',o); return save(f'{OUT}/2/{I}_{J}.webp',o,Q2)
if __name__=='__main__':
    for d in ('l1c','l1s','l2s'): os.makedirs(WORK + '/'+d,exist_ok=True)
    C=[tuple(map(int,l.split(','))) for l in open(WORK + '/cells.txt')]; C=[c for c in C if os.path.exists(f'{WORK}/cls/{c[0]}_{c[1]}.npy')]
    if len(sys.argv)>4: g=shapely.from_wkb(open(WORK + '/nyc.wkb','rb').read()); C=[c for c in C if not g.contains(shapely.box(c[0]*2000,c[1]*2000,c[0]*2000+2000,c[1]*2000+2000))]   # only those on the edge
    t=time.time()
    with ProcessPoolExecutor(4,initializer=init if sys.argv[1]=='0' else None) as p:
        if sys.argv[1]=='0': a,b=int(sys.argv[2]),int(sys.argv[3]); n=list(p.map(cell,C[a:b])); print(len(n),sum(n)/1e6,'MB',time.time()-t)
        else:
            n=list(p.map(l1,[(i,j) for i in range(-3,3) for j in range(-4,3)])); print('L1',len(n),sum(n)/1e6,time.time()-t)
            n=list(p.map(l2,[(i,j) for i in range(-4,6) for j in range(-5,6)])); print('L2',sum(v>0 for v in n),sum(n)/1e6,time.time()-t)
            r=78.125; a,h=mosaic(WORK + '/t/us10',10,-125000,162000,4096,4096,r); a[~h]=(110,125,125); o=even(summer(a),-125000,162000,r)
            for f in glob.glob(WORK + '/l2s/*.npy'):
                I,J=map(int,os.path.basename(f)[:-4].split('_')); s=cv2.resize(np.load(f),(410,410),interpolation=cv2.INTER_AREA); u=round((I*32000+125000)/r); v=round((162000-(J+1)*32000)/r)
                a0,b0=max(v,0),max(u,0); w=s[a0-v:4096-v,b0-u:4096-u]; o[a0:a0+w.shape[0],b0:b0+w.shape[1]]=w
            print('L3',save(f'{OUT}/3.webp',o,72)/1e6,save(f'{OUT}/3s.webp',cv2.resize(o,(2048,2048),interpolation=cv2.INTER_AREA),80)/1e6)   # the second is for phones
