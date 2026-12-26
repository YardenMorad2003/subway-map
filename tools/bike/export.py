# Hour-by-hour bikes on every street, and the docks; writes site/data/bike.json and docks.json
import json,re,base64,datetime as dt,os,numpy as np,pickle
from fit import E,ne,F,P,C,P1,P2,gw,lane,pred,rows
from shapely import LineString
B='/mnt/project-files/subway-map/data/bike/';OUT='/home/claude/subway-map/site/data/'
t=np.load('params.npy');tot=pred(t,C,P1,P2,gw,lane)*1.0;L=np.array([e['L'] for e in E]);mp=np.array([e['p'].mean(0) for e in E]);nm=np.array([e['name'] for e in E]);cls=np.array([e['cls'] for e in E])
tot[(C+P1+P2)<.01]=2
# lean towards what was counted, along the same street and fading with distance
num=np.zeros(ne);den=np.full(ne,.2);real={}
for r in rows:
    if not r[2]:continue
    v=r[3];i=r[2];k=i[0];s=v/max(tot[i].sum(),1);d=np.hypot(*(mp-mp[k]).T);w=np.where(nm==nm[k],np.exp(-(d/1500)**2),0)
    if r[1].startswith('central park dr'):continue
    w[i]=20;num+=w*np.log(np.clip(s,.1,10));den+=w
    if r[0]=='counter':real[int(k)]=[r[1],int(round(r[3],-1)),int(round(r[4],-1)),r[0]]
    elif int(k) not in real:real[int(k)]=[r[1],int(round(r[3]/(1/.697),-1)),None,'hand']
tot*=np.exp(num/den)
# Central Park loop: many people ride laps, which no trip record shows. Use the city's count at 86th St.
cp=[r for r in rows if r[1].startswith('central park dr')];cv=np.mean([r[3] for r in cp]);inp=(mp[:,0]>-2700)&(mp[:,0]<-100)&(mp[:,1]>4300)&(mp[:,1]<8000)
lap=inp&np.isin(nm,['WEST DR','EAST DR','CENTRAL PARK E DR']);tot[lap]=np.maximum(tot[lap],cv);print('Central Park loop',round(cv),lap.sum())
pp=lambda e:0
sysm=np.load('system.npy');S7=sysm.reshape(7,24);f48=F[:ne]+F[ne:]
f168=np.concatenate([f48[:,:24]*(S7[d]/S7[:5].mean(0))[None] if d<5 else f48[:,24:]*(S7[d]/S7[5:].mean(0))[None] for d in range(7)],1)
cs=[r[5] for r in rows if r[0]=='counter' and r[3]>1500];oth=np.mean([c/(c[:120].sum()/5) for c in cs],0)
sc=np.exp(t[0])*C;share=np.where(tot>0,np.minimum(sc/np.maximum(tot,1),.75),0)     # how much of the day's shape comes from Citi Bike trips here
cn=f168/np.maximum(f168[:,:120].sum(1,keepdims=True)/5,1e-9);cn[C<3]=oth;V=tot[:,None]*(share[:,None]*cn+(1-share[:,None])*oth)
for r in rows:
    if r[0]=='counter' and len(r[2])==1:
        i=r[2][0];d=np.hypot(*(mp-mp[i]).T);w=np.where(nm==nm[i],np.exp(-(d/1500)**2),0)[:,None];V=V*(1-w)+w*tot[:,None]*(r[5]/(r[5][:120].sum()/5))
day=V[:,:120].sum(1)/5;h=(V*L[:,None]).sum(0)/16000;print('riding at once Tue',h[24:48].astype(int).tolist(),'Sat',h[120:144].astype(int).tolist())
print('bike km a weekday',round((day*L).sum()/1e3))
q=[r for r in rows if r[0]=='counter' and len(r[2])==1];print([(r[1][:14],round(r[3]),round(day[r[2][0]])) for r in q][:10])
keep=np.flatnonzero(day>=30);print('streets kept',len(keep));V=V[keep];lvl=V.mean(1);Z=np.sqrt(V/lvl[:,None]).astype('f4');rng=np.random.default_rng(0);wt=lvl/lvl.sum();K=96;c=Z[rng.choice(len(Z),K,False,wt)]
for it in range(25):
    a=((Z**2).sum(1)[:,None]-2*Z@c.T+(c**2).sum(1)).argmin(1);w=np.sqrt(wt)
    for k in range(K):
        m=a==k
        if m.any():c[k]=(Z[m]*w[m,None]).sum(0)/w[m].sum()
sh=c**2;sh/=sh.mean(1,keepdims=True);SC=float(np.ceil(sh.max()*2)/2);s8=np.clip(np.round(np.sqrt(sh/SC)*255),0,255).astype('u1');q8=np.clip(np.round(np.log(np.maximum(lvl,1))/np.log(10000)*255),0,255).astype('u1')
er=np.abs(np.log(np.exp(q8/255*np.log(1e4))[:,None]*((s8/255.)**2*SC)[a]/np.maximum(V,1)));print('stored vs model where over 50 an hour: median %.1f%% 95th %.1f%%'%(100*np.median(er[V>50]),100*np.quantile(er[V>50],.95)))
fd=(F[:ne].sum(1)*np.exp(t[0])+P[:ne]@np.exp(t[1:3])/1e3);bd=(F[ne:].sum(1)*np.exp(t[0])+P[ne:]@np.exp(t[1:3])/1e3);one=np.array([e['dir'] if e['cls'] in(1,2) else 3 for e in E]);fs=np.where(fd+bd>0,fd/np.maximum(fd+bd,1e-9),.5)
fs=np.where(one==1,np.maximum(fs,.95),np.where(one==2,np.minimum(fs,.05),np.where(cls>0,.5+(fs-.5)*.4,.5+(fs-.5)*.7)))
def nice(s):
    o=[];X={'AV':'Avenue','AVE':'Avenue','ST':'Street','BR':'Bridge','DR':'Drive','PKWY':'Parkway','BLVD':'Boulevard','RD':'Road','PL':'Place','PLZ':'Plaza','LN':'Lane','W':'West','E':'East','N':'North','S':'South','APPR':'Approach','EXPWY':'Expressway'}
    for w in re.sub(r'^C P\b','CENTRAL PARK',s.upper()).split():
        w=w if not(w=='ST' and not o) else 'SAINT'
        if w.isdigit():
            k=int(w);o.append(f"{k}{'th' if 10<k%100<14 else {1:'st',2:'nd',3:'rd'}.get(k%10,'th')}")
        else:o.append(X.get(w,'Mc'+w[2:].title() if re.fullmatch('MC.+',w) else w.capitalize()))
    s=' '.join(o);return {'Avenue Of The Americas':'6th Avenue','Joe Dimaggio Highway':'12th Avenue'}.get(s,s).replace(' Of ',' of ').replace(' The ',' the ')
DECK={'BROOKLYN BR':(-4288,-2327,-3541,-3073,42),'MANHATTAN BR':(-3607,-2156,-3230,-2960,41),'WILLIAMSBURG BR':(-2272,-1682,-1468,-1966,43),'QUEENSBORO BR':(-902,3266,98,2726,42),'ED KOCH QUEENSBORO BR':(-902,3266,98,2726,42),'GEORGE WASHINGTON BR':(-925,13675,489,13345,66),'GW BR':(-925,13675,489,13345,66)}
def z(n,p):
    if n not in DECK:return 0
    x0,y0,x1,y1,H=DECK[n];a=np.array([x0,y0]);b=np.array([x1,y1]);l=np.hypot(*(b-a));u=(p-a)@(b-a)/l;d=max(-u,u-l,0);return max(0,H*(1-d/420))
names=[];ni={};Pc=[];cnt=[];nid=[];lifts=[]
for i in keep:
    e=E[i];n=e['name'].upper();g=e['p']
    if n in DECK:
        s=LineString(g);g=np.array([s.interpolate(x).coords[0] for x in np.linspace(0,s.length,max(2,int(s.length/60)+1))])
    else:g=np.array(LineString(g).simplify(2.5).coords)
    r=np.round(g).astype(int);k=min(len(r)-1,63)
    for j in range(k):
        Pc.append((*r[j],*r[j+1]))
        if n in DECK:
            z0,z1=z(n,g[j]),z(n,g[j+1])
            if z0+z1>0:lifts.append([len(Pc)-1,round(z0,1),round(z1,1)])
    cnt.append(k|(64 if e['cls'] in(1,2) else 0)|(128 if e['off'] else 0) if 'off' in e else k);s=nice(n)
    if s not in ni:ni[s]=len(names);names.append(s)
    nid.append(ni[s])
Pc=np.array(Pc);e64=lambda a:base64.b64encode(a.tobytes()).decode();pos={int(k):j for j,k in enumerate(keep)}
json.dump({'about':'Our estimate of bikes per hour, both directions. Built from Citi Bike trips in October 2026, NYC DOT bike counts and bike routes, and Census data.','shapeScale':SC,'shapes':e64(s8),'pieces':e64(Pc.astype('<i2')),'count':e64(np.array(cnt,'u1')),'level':e64(q8),'shape':e64(a.astype('u1')),'forward':e64(np.round(fs[keep]*255).astype('u1')),'name':e64(np.array(nid,'<u2')),'names':names,'counted':[[pos[k],*v[1:]] for k,v in real.items() if k in pos],'bridges':[],'lifts':lifts,'walking':[int(round(x,-2)) for x in h]},open(OUT+'bike.json','w'),separators=(',',':'))
# docks: straight counts from the trip file
z_=np.load('trips.npz');R=z_['R'];R=R[R[:,2]!=dt.date(2026,10,12).toordinal()];R=R[(R[:,2]>=dt.date(2026,10,1).toordinal())];wk=(R[:,2]-dt.date(2026,10,5).toordinal())%7;nd=np.array([len(set(R[wk==d][:,2])) for d in range(7)]);WD,WE=nd[:5].sum(),nd[5:].sum()
st={s[1]:s for s in json.load(open(B+'citibike_stations.json'))['stations']};N=len(z_['id']);H=np.zeros((N,48));end=(R[:,3]+R[:,4])//60%24
np.add.at(H,(R[:,0],R[:,3]//60+24*(wk>=5)),1);np.add.at(H,(R[:,1],end+24*(wk>=5)),1);H[:,:24]/=WD;H[:,24:]/=WE
out=[];ix={};ok=[i for i in range(N) if H[i].sum()>1 and abs(z_['x'][i])<30000 and str(z_['id'][i])[:2] not in('JC','HB')];ix={i:j for j,i in enumerate(ok)};el=np.bincount(R[:,0],R[:,5]&1,N);ou=np.bincount(R[:,0],minlength=N);od=R[:,0].astype('i8')*N+R[:,1];u,k=np.unique(od,return_counts=True);top={}
for v,c_ in sorted(zip(u,k),key=lambda q:-q[1]):
    a_,b_=divmod(int(v),N)
    if a_!=b_ and b_ in ix and len(top.setdefault(a_,[]))<3:top[a_].append([ix[b_],round(c_/30,1)])
rank=np.argsort(np.argsort(-(H[:,:24].sum(1))))
for i in ok:
    s=st.get(str(z_['id'][i]));out.append([str(z_['name'][i]),round(float(z_['x'][i])),round(float(z_['y'][i])),s[5] if s else 0,round(H[i,:24].sum()),round(H[i,24:].sum()),int(rank[i])+1,int(round(100*el[i]/max(ou[i],1))),top.get(i,[]),[round(x,1) if x<10 else round(x) for x in H[i]]])
json.dump({'month':'October 2026','docks':out},open(OUT+'docks.json','w'),separators=(',',':'),ensure_ascii=False)
print('docks',len(out),'matched to list',sum(1 for o in out if o[3]),out[ix[int(np.argmax(ou))]]);print({f:os.path.getsize(OUT+f)//1000 for f in('bike.json','docks.json')},'pieces',len(Pc),'lifts',len(lifts),'counted',len(real))
