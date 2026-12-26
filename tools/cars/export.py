# Hour-by-hour cars on every road, plus real counts at bridges, tunnels and congestion zone entries
import re,base64,os
from fit import *
from shapely import LineString
OUT='/home/claude/subway-map/site/data/';v=np.load('day.npz')['v'].copy()
# counting crews go where traffic is a concern, so streets nobody lists are quieter than the ones that were counted
nof=(cls==5)&~has;v[nof]*=.55+.35*np.clip(np.log1p(thru[nof])/8,0,1)
num=np.zeros(n);den=np.full(n,.6);names_,inv=np.unique(nm,return_inverse=True);grp=defaultdict(list)
for i in range(n):grp[inv[i]].append(i)
seen={}
for i,y in zip(I,Y):
    k=np.array(grp[inv[i]]);d=np.hypot(*(mid[k]-mid[i]).T);w=np.exp(-(d/800)**2);num[k]+=w*np.log(np.clip(y/v[i],.4,2.5));den[k]+=w
v*=np.exp(num/den)
# shape of the week, taken from the counted streets around each road
X=json.load(open(D+'crossings.json'));Zc=json.load(open(D+'crz.json'));mt=defaultdict(lambda:[None,0.,0.,None])
for m in X['mta']:
    h=sum(np.array(a,float) for a in m['hours'].values());g=mt[m['facility']];g[0]=m['xy'];g[1]=g[1]+h;g[2]+=sum(m['hours']['truck'])
cz=sum(np.array(b,float) for e in Zc['entries'] for b in e['byClass']);fast=np.mean([g[1]/g[1].mean() for g in mt.values()],0);dayf=(cz.reshape(7,24)/cz.reshape(7,24)[:5].mean(0)+(fast.reshape(7,24)/fast.reshape(7,24)[:5].mean(0)))/2
pw,ps,xy_=[],[],[]
for i,p in zip(I,PR):
    if p[1] is None or p[2] is None or p[0].sum()<300:continue
    r=[q_/p[0].sum() for q_ in p]
    if .4<r[1].sum()<1.8 and .4<r[2].sum()<1.8:pw.append(np.r_[r[0],r[1],r[2]]);xy_.append(mid[i])
pw=np.array(pw);xy_=np.array(xy_);d,j=cKDTree(xy_).query(mid,10);w=np.exp(-d/1200)[:,:,None]+.02;B=(pw[j]*w).sum(1)/w.sum(1);B=.75*B+.25*pw.mean(0)
print('places with a full week shape',len(pw),'Saturday share',pw[:,24:48].sum(1).mean().round(2),'Sunday',pw[:,48:].sum(1).mean().round(2))
V=np.concatenate([B[:,:24]*dayf[k] for k in range(5)]+[B[:,24:48],B[:,48:]],1)*v[:,None];hw=np.isin(cls,(0,1,2,3))
base=np.where(np.isfinite(q),q,v);V[hw]=base[hw,None]/24*fast[None]
NAME={'Bronx - Whitestone Bridge':'WHITESTONE BRG','Cross Bay Bridge':'CROSS BAY','Henry Hudson Bridge':'HENRY HUDSON BRG','Hugh L. Carey Tunnel':'HUGH L CAREY TUNL','Marine Parkway Bridge':'MARINE PY-GIL','Queens Midtown Tunnel':'QUEENS MIDTOWN TUNL','Throgs Neck Bridge':'THROGS NECK BRG','Verrazzano - Narrows Bridge':'VERRAZZANO BRG'}
def section(k):          # lanes side by side with road k
    a=np.array([P[i][0] for i in k]);b=np.array([P[i][-1] for i in k]);u=b-a;l=np.maximum(np.hypot(*u.T),1e-6);u/=l[:,None];o=[]
    for i in range(len(k)):
        r=mid[k[i]]-a;t=(r*u).sum(1);s=np.abs(r[:,0]*u[:,1]-r[:,1]*u[:,0]);o.append(lanes[k[(t>-3)&(t<l+3)&(s<90)]].sum())
    return np.maximum(np.array(o),lanes[k])
for fac,key_ in NAME.items():
    k=np.flatnonzero(np.char.startswith(nm.astype(str),key_)&hw);k=k[np.hypot(*(mid[k]-np.array(mt[fac][0])/10).T)<2600] if len(k) else k
    print(fac,'pieces',len(k),'real',int(mt[fac][1].mean()*24),'state',int(np.nansum(q[k]*0)) if 0 else int(np.nanmedian(q[k]/lanes[k]*section(k))) if len(k) else None)
    if len(k):V[k]=(lanes[k]/section(k))[:,None]*mt[fac][1][None]
# no lane carries more than a lane can
cap=np.where(hw,26000,13000)*lanes;wd=V[:,:120].sum(1)/5;V*=np.minimum(1,cap/np.maximum(wd,1))[:,None];print('capped',(wd>cap).sum())
# speeds
SP=json.load(open(D+'speeds.json'))['links'];sh168=np.array([[x if x else np.nan for x in l[3]] for l in SP],float);sp_pts=[];sp_id=[];sp_d=[]
for a_,l in enumerate(SP):
    p=np.cumsum(np.array(l[4:],float).reshape(-1,2),0)/10;ls=LineString(p)
    for t_ in np.arange(0,ls.length,60):
        c0=np.array(ls.interpolate(t_).coords[0]);c1=np.array(ls.interpolate(min(t_+30,ls.length)).coords[0])
        if np.hypot(*(c1-c0))>1:sp_pts.append(c0);sp_id.append(a_);sp_d.append((c1-c0)/np.hypot(*(c1-c0)))
sp_pts,sp_id,sp_d=map(np.array,(sp_pts,sp_id,sp_d));u=np.array([p[-1]-p[0] for p in P]);u/=np.maximum(np.hypot(*u.T),1e-6)[:,None];u[dr==2]*=-1;link=np.full(n,255);dd,jj=cKDTree(sp_pts).query(mid,12,distance_upper_bound=60)
for i in np.flatnonzero(np.isin(cls,(0,2,3))&(dr!=3)):
    for a_,b_ in zip(dd[i],jj[i]):
        if np.isfinite(a_) and sp_d[b_]@u[i]>.8:link[i]=sp_id[b_];break
cbd=(boro==1)&(mid[:,0]*np.sin(.506)*-1+mid[:,1]*np.cos(.506)<3350+0);speed=np.array([40,20,30,28,15,12.])[cls];speed=np.where((boro==1)&(cls>3),np.where(mid[:,1]<4000,7,10),speed);lk=link<255;mean=np.nanmean(sh168,1);speed[lk]=mean[link[lk]];speed=np.clip(speed,4,60)
fill=np.where(np.isnan(sh168),mean[:,None],sh168);road=np.array([(V[:,h]*L/1609.34/np.where(lk,fill[np.minimum(link,len(SP)-1),h],speed)).sum() for h in range(168)])
print('with real speeds',lk.sum(),'cars moving, Tue',road[24:48].astype(int).tolist());print('vehicle miles a weekday, millions',round((V[:,:120].sum(1)/5*L).sum()/1609.34/1e6,1))
# file
lvl=np.maximum(V.mean(1),.5);Zs=np.sqrt(V/lvl[:,None]).astype('f4');rng=np.random.default_rng(0);wt=lvl/lvl.sum();K=96;c_=Zs[rng.choice(n,K,False,wt)];wq=np.sqrt(wt)
for it in range(15):
    a=((Zs**2).sum(1)[:,None]-2*Zs@c_.T+(c_**2).sum(1)).argmin(1)
    for k in range(K):
        m=a==k
        if m.any():c_[k]=(Zs[m]*wq[m,None]).sum(0)/wq[m].sum()
sh=c_**2;sh/=sh.mean(1,keepdims=True);SC=float(np.ceil(sh.max()*2)/2);s8=np.clip(np.round(np.sqrt(sh/SC)*255),0,255).astype('u1');q8=np.clip(np.round(np.log(np.maximum(lvl,1))/np.log(10000)*255),0,255).astype('u1');er=np.abs(np.log(np.exp(q8/255*np.log(1e4))[:,None]*((s8/255.)**2*SC)[a]/np.maximum(V,1)));bz=V>300;print('stored vs model over 300 an hour: median %.1f%% 95th %.1f%%'%(100*np.median(er[bz]),100*np.quantile(er[bz],.95)))
AB={'AVE':'Avenue','ST':'Street','BRG':'Bridge','DR':'Drive','PKWY':'Parkway','BLVD':'Boulevard','RD':'Road','PL':'Place','PLZ':'Plaza','LN':'Lane','W':'West','E':'East','N':'North','S':'South','EXPY':'Expressway','TUNL':'Tunnel','CT':'Court','TER':'Terrace','CONC':'Concourse','HWY':'Highway','EN':'Entrance','ET':'Exit','SR':'Service Road','PY':'Parkway','SQ':'Square','TPKE':'Turnpike','CRES':'Crescent','LOOP':'Loop','XING':'Crossing','NB':'Northbound','SB':'Southbound','EB':'Eastbound','WB':'Westbound'}
FIX={'Avenue of the Americas':'6th Avenue','Franklin D Roosevelt Drive':'FDR Drive','Ed Koch Queensboro Bridge':'Queensboro Bridge','Robert F Kennedy Bridge':'RFK Bridge','Hugh L Carey Tunnel':'Hugh L. Carey Tunnel'}
def nice(s):
    o=[]
    for w_ in s.upper().split():
        if w_=='ST' and not o:o.append('St.')
        elif w_.isdigit():k=int(w_);o.append(f"{k}{'th' if 10<k%100<14 else {1:'st',2:'nd',3:'rd'}.get(k%10,'th')}")
        else:o.append(AB.get(w_) or ('Mc'+w_[2:].title() if re.fullmatch('MC.+',w_) else w_.capitalize()))
    s=' '.join(o).replace(' Of ',' of ').replace(' The ',' the ');return FIX.get(s,s) or 'Unnamed road'
DK=[]
bj=json.load(open(OUT+'bridges.json'))
for b in bj[1::2]:
    g=np.array(b['v'],float).reshape(-1,3)/10+[b['x']/10,b['y']/10,0];c0=g[:,:2].mean(0);_,_,vt=np.linalg.svd(g[:,:2]-c0,full_matrices=False);t_=(g[:,:2]-c0)@vt[0];DK.append((c0+vt[0]*t_.min(),c0+vt[0]*t_.max(),g[:,2].max()+1,b['name']))
def deck(p):
    best=0
    for a_,b_,H,nm_ in DK:
        if 'Hell' in nm_:continue
        l=np.hypot(*(b_-a_));w_=(b_-a_)/l;t_=(p-a_)@w_;s=abs((p-a_)[0]*w_[1]-(p-a_)[1]*w_[0])
        if s<45:best=max(best,H*(1-max(-t_,t_-l,0)/500))
    return best
zl=lambda f:np.where((f>13)&(f<27),(f-13)*1.6,0);z0,z1=zl(f0),zl(f1);names=[];ni={};Pc=[];cnt=[];nid=[];lifts=[];half=[]
for i in range(n):
    g=P[i];up=(cls[i]==2) or (cls[i] in(0,1) and max(f0[i],f1[i])<27 and max(f0[i],f1[i])>=17)
    if cls[i]==2 and L[i]>90:s_=LineString(g);g=np.array([s_.interpolate(x_).coords[0] for x_ in np.linspace(0,s_.length,int(s_.length/60)+2)])
    else:g=np.array(LineString(g).simplify(2.5).coords)
    r=np.round(g).astype(int);k=min(len(r)-1,63);al=np.r_[0,np.cumsum(np.hypot(*np.diff(g,axis=0).T))];al/=max(al[-1],1e-6);hz=z0[i]+(z1[i]-z0[i])*al
    if up:hz=np.maximum(hz,[deck(x_) for x_ in g])
    for j_ in range(k):
        Pc.append((*r[j_],*r[j_+1]))
        if hz[j_]+hz[j_+1]>.2:lifts.append([len(Pc)-1,round(float(hz[j_]),1),round(float(hz[j_+1]),1)])
    cnt.append(k);w_=nice(nm[i]);
    if w_ not in ni:ni[w_]=len(names);names.append(w_)
    nid.append(ni[w_]);half.append(int(np.clip(lanes[i]*3.3/2*10,16,250)))
e64=lambda a:base64.b64encode(np.asarray(a).tobytes()).decode();cnted=[[int(i),int(round(y,-2)),int(yr),int(dr[i]==3)] for i,y,yr in zip(I,Y,YR)]
json.dump({'about':'Our estimate of vehicles per hour. Built from NYC DOT traffic counts, New York State daily volumes, MTA crossings and the NYC street map.','shapeScale':SC,'shapes':e64(s8),'pieces':e64(np.array(Pc,'<i2')),'count':e64(np.array(cnt,'u1')),'level':e64(q8),'shape':e64(a.astype('u1')),'forward':e64(np.where(dr==1,255,np.where(dr==2,0,128)).astype('u1')),'half':e64(np.array(half,'u1')),'mph':e64(np.round(speed).astype('u1')),'link':e64(link.astype('u1')),'speeds':e64(np.round(fill).astype('u1')),'name':e64(np.array(nid,'<u2')),'names':names,'counted':cnted,'bridges':[],'lifts':lifts,'walking':[int(round(x_,-2)) for x_ in road]},open(OUT+'cars.json','w'),separators=(',',':'))
gates=[]
for f_,g in mt.items():
    one='Manhattan' in f_ and 'Kennedy' in f_;gates.append([f_.replace(' - ','-').replace('Verrazzano-Narrows','Verrazzano-Narrows').replace('Robert F. Kennedy Bridge Bronx','RFK Bridge, Bronx span').replace('Robert F. Kennedy Bridge Manhattan','RFK Bridge, Manhattan span'),'crossing',round(g[0][0]/10),round(g[0][1]/10),[round(x_) for x_ in g[1]],round(100*g[2]/g[1].sum()),None,int(one)])
for e_ in Zc['entries']:
    b=np.array(e_['byClass'],float);gates.append([e_['name'],'zone',round(e_['xy'][0]/10),round(e_['xy'][1]/10),[round(x_) for x_ in b.sum(0)],round(100*b[1:3].sum()/b.sum()),round(100*b[5].sum()/b.sum()),0])
for e_ in X['portAuthority']['crossings']:gates.append([e_['name'],'port',round(e_['xy'][0]/10),round(e_['xy'][1]/10),None,round(100*e_['trucks']/e_['total']),e_['perDay'],0])
json.dump(gates,open(OUT+'gates.json','w'),separators=(',',':'));print({f_:os.path.getsize(OUT+f_)//1000 for f_ in('cars.json','gates.json')},'pieces',len(Pc),'lifts',len(lifts),'names',len(names),len(gates),'gates')
for w_ in('VERRAZZANO BRG','GEORGE WASHINGTON BRG','BROOKLYN BRG'):k=np.flatnonzero(nm==w_)[::12];print(w_,[(int(V[i,:120].sum()/5),int(lanes[i])) for i in k])
