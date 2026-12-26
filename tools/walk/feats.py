# Builds features for every street piece and every counting place; saves feats.npz
import json,re,csv,gzip,numpy as np
W='/mnt/project-files/subway-map/data/walk/';S='/mnt/project-files/subway-map/data/stats/'
G=25.;X0,Y0=-28000.,-28000.;N=2400
def grid(x,y,w):
    i=((np.asarray(x)-X0)/G).astype(int);j=((np.asarray(y)-Y0)/G).astype(int);ok=(i>=0)&(j>=0)&(i<N)&(j<N);g=np.zeros((N,N));np.add.at(g,(i[ok],j[ok]),np.asarray(w)[ok]);return g
K={}
def kern(b):
    if b not in K:
        a=np.minimum(np.arange(N*2),N*2-np.arange(N*2))*G;K[b]=np.fft.rfft2(np.exp(-np.hypot(a[:,None],a[None])/b))
    return K[b]
def smooth(g,b):
    return np.maximum(np.fft.irfft2(np.fft.rfft2(g,(N*2,N*2))*kern(b),(N*2,N*2))[:N,:N],0)
def sample(g,p):
    u=(p[:,0]-X0)/G-.5;v=(p[:,1]-Y0)/G-.5;i=np.clip(u.astype(int),0,N-2);j=np.clip(v.astype(int),0,N-2);a=np.clip(u-i,0,1);b=np.clip(v-j,0,1)
    return g[i,j]*(1-a)*(1-b)+g[i+1,j]*a*(1-b)+g[i,j+1]*(1-a)*b+g[i+1,j+1]*a*b
if __name__=='__main__':
    D=json.load(open(W+'demand.json'))['segments']
    # merge duplicates, drop roads people do not walk along
    NO=re.compile(r'EXPW|EXPRESSWAY|THRUWAY|TUNNEL|\bRAMP|\bE[NX]\b|\bEXIT|\bENTR|FDR|FRANKLIN D ROOSEVELT|HUTCHINSON RIVER PARKWAY$|HENRY HUDSON PARKWAY$|CROSS ISLAND|BELT P|GRAND CENTRAL PARKWAY$|SHORE PARKWAY$|JACKIE ROBINSON|LAURELTON PARKWAY$|HARLEM RIVER DRIVE$|DRIVEWAY')
    segs=[];seen=set()
    for s in D:
        if NO.search(s[2]):continue
        k=tuple(s[4:]);
        if k in seen:continue
        seen.add(k);p=np.cumsum(np.array(s[4:],float).reshape(-1,2),0)/10;L=np.hypot(*np.diff(p,axis=0).T).sum()
        if L<4:continue
        segs.append((s[1],s[2],s[3],p,L))
    print('streets kept',len(segs),'km',sum(s[4] for s in segs)/1e3)
    mid=[]
    for s in segs:
        p=s[3];d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];h=d[-1]/2;mid.append([np.interp(h,d,p[:,0]),np.interp(h,d,p[:,1])])
    mid=np.array(mid)
    lots=list(csv.DictReader(gzip.open(W+'lots.csv.gz','rt')));f=lambda k:np.array([float(r[k] or 0) for r in lots]);lx,ly=f('x')/10,f('y')/10
    bl=list(csv.DictReader(open(W+'blocks.csv')));h=lambda k:np.array([float(r[k] or 0) for r in bl]);bx,by=h('x')/10,h('y')/10
    st=json.load(open(S+'stations.json'));st=st['stations'] if isinstance(st,dict) else st
    net=json.load(open('/home/claude/subway-map/site/data/network.json'));pass
    app=json.load(open('/home/claude/subway-map/site/data/stations.json'))['stations']
    pos={q[0]:(q[2]/10,q[3]/10) for q in net['stations']}
    ids=[s[0] for s in app];ent=np.array([(s[8] or [0]*168) for s in app],float);ent=np.nan_to_num(ent);arr=np.zeros((len(ids),168));at={k:i for i,k in enumerate(ids)}
    for r in csv.reader(open('arrivals.csv')):
        if r[0] in at:arr[at[r[0]],int(r[1])*24+int(r[2])]+=float(r[3])
    arr=.5*arr+.5*np.roll(arr,1,1)   # trips are timed at entry; people come out about half an hour later
    use=ent+arr;own=[(i,pos[q],1/len(s[1])) for i,s in enumerate(app) for q in s[1] if q in pos];sx=np.array([o[1] for o in own]);share=np.array([o[2] for o in own]);use=use[[o[0] for o in own]]*share[:,None];print('stations',len(ids),'entries/day',ent[:,24:48].sum(),'arrivals/day',arr[:,24:48].sum())
    base={'office':(lx,ly,f('office_m2')),'retail':(lx,ly,f('retail_m2')),'homes':(lx,ly,f('homes')),'jobs':(bx,by,h('jobs')),'residents':(bx,by,h('residents')),'food':(bx,by,h('jobs_food_hotel')),'shops':(bx,by,h('jobs_retail')),'edu':(bx,by,h('jobs_education'))}
    F={}
    for k,(x,y,w) in base.items():
        g=grid(x,y,w)
        for b in (60,200,600):F[f'{k}{b}']=smooth(g,b)
    HW={'am':[d*24+q for d in range(1,4) for q in (7,8)],'pm':[d*24+q for d in range(1,4) for q in (16,17,18)],'md':[5*24+12,5*24+13]}
    for k,q in HW.items():
        g=grid(sx[:,0],sx[:,1],use[:,q].mean(1))
        for b in (100,250):F[f'rail_{k}{b}']=smooth(g,b)
    np.savez_compressed('feats.npz',mid=mid,rank=np.array([s[0] for s in segs]),L=np.array([s[4] for s in segs]),sx=sx,use=use,**{'S_'+k:sample(v,mid).astype('f4') for k,v in F.items()})
    np.savez('grids.npz',**{k:v.astype('f4') for k,v in F.items()})
    import pickle;pickle.dump(segs,open('segs.pkl','wb'))
