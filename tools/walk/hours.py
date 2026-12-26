import numpy as np,json,pickle,base64
from fit import z,r,di,R
Q=np.load('levels.npz');L=z['L'];mp=z['mid'];n=len(r);segs=pickle.load(open('segs.pkl','rb'));W='/mnt/project-files/subway-map/data/walk/'
E={k:Q[k].copy() for k in('am','pm','md')}
# near a counted place, lean towards what was counted there
for c,k in ((2,'am'),(3,'pm'),(4,'md')):
    num=np.zeros(n);den=np.full(n,.15)
    for i,v in zip(di,R[:,c]):
        d=np.hypot(*(mp-mp[i]).T);w=np.exp(-(d/160)**2)*np.exp(-abs(r-r[i])*1.0);w[i]=50;num+=w*np.log(v/Q[k][i]);den+=w
    E[k]*=np.exp(num/den)
# shape of the week: nearby stations blended with the city's automatic counters
A=json.load(open(W+'auto_profile.json'))['counters'];g=[np.array(a['hours'],float) for a in A];lei=np.mean([a/a.mean() for a in g],0)
use=z['use'];sx=z['sx'];city=use.sum(0);city/=city.mean()
S=np.zeros((n,168),'f4')
for i in range(0,n,4000):
    d=np.hypot(mp[i:i+4000,None,0]-sx[None,:,0],mp[i:i+4000,None,1]-sx[None,:,1]);w=np.exp(-d/250);v=w@use;tot=v.sum(1,keepdims=True);near=tot/(tot+168*60);v=v/np.maximum(tot/168,1e-6);S[i:i+4000]=near*v+(1-near)*city
B=.5*S+.5*lei
of=z['S_office200'].astype(float);of=of/(of+3*1500*z['S_residents200']/50+40000);of=np.clip(of,0,1)
h=np.arange(168)%24;day=np.arange(168)//24
lunch=np.exp(-((h-12.6)/1.3)**2)*(day<5);B*=1+(.2+.5*of[:,None])*lunch
mean=lambda a,q:a[:,q].mean(1)
q={'am':[d*24+x for d in range(5) for x in(7,8)],'pm':[d*24+x for d in range(5) for x in(16,17,18)],'md':[132,133]}
f={k:np.log(E[k]/mean(B,v)) for k,v in q.items()}
F=np.zeros((n,168))
for t in range(168):
    if day[t]<5:
        a=np.clip((h[t]+.5-8)/9.5,0,1);w=a*a*(3-2*a);F[:,t]=f['am']*(1-w)+f['pm']*w
        if h[t]<5:F[:,t]=f['pm'] if day[t]>0 else f['md']     # small hours carry on from the evening before
        elif h[t]<7:F[:,t]=f['am']
    else:F[:,t]=f['md'] if not(day[t]==5 and h[t]<5) else f['pm']
V=B*np.exp(F)
for k,v in q.items():print(k,'max drift',np.abs(np.log(mean(V,v)/E[k])).max().round(3))
tot=(V*L[:,None]).sum(0)/4700;print('walking at once, Tue',tot[24:48].astype(int).tolist());print('Sat',tot[120:144].astype(int).tolist());print('Sun',tot[144:].astype(int).tolist())
mi,mv=Q['mi'],Q['mv'];print('midday/pm ratio: mine vs MIT',[(k,round(float(np.median((V[:,36]/V[:,41])[mi][(r[mi]==k)])),2),round(float(np.nanmedian(np.where(mv[:,2]>0,mv[:,1]/np.maximum(mv[:,2],1),np.nan)[r[mi]==k])),2)) for k in range(1,6)])

# the East River bridge walkways are not in the street file, so they use the city's counts directly
C=json.load(open(W+'counts.json'));bb=[np.array(a['hours'],float) for a in A if 'rooklyn' in a['name']];bb=bb[0] if bb else lei
BR=[('Brooklyn Bridge',[101],-4288,-2327,-3541,-3073,43),('Manhattan Bridge',[102,103],-3607,-2156,-3230,-2960,43),('Williamsburg Bridge',[104],-2272,-1682,-1468,-1966,43),('Queensboro Bridge',[105],-902,3266,98,2726,42)]
rows=[]
for nm,ids,*g in BR:
    v=[]
    for k,hh in(('am',2),('pm',3),('md',2)):
        v.append(sum(np.mean([l['counts'][s][k]/hh for s in C['seasons'][-8:] if l['counts'].get(s,{}).get(k)]) for l in C['locations'] if l['loc'] in ids))
    b=bb/bb.mean();lf=[np.log(x/b[q[k]].mean()) for x,k in zip(v,('am','pm','md'))];o=np.zeros(168)
    for t in range(168):
        a=np.clip((h[t]+.5-8)/9.5,0,1);w=a*a*(3-2*a);o[t]=b[t]*np.exp(lf[0]*(1-w)+lf[1]*w if day[t]<5 and h[t]>=5 else lf[1] if day[t]<5 else lf[2])
    rows.append(o);print(nm,[round(x) for x in v])
V=np.vstack([V,rows])
lvl=V.mean(1);Z=np.sqrt(V/lvl[:,None]).astype('f4')
# share 96 week shapes among all streets
rng=np.random.default_rng(0);wt=lvl/lvl.sum();c=Z[rng.choice(len(Z),96,replace=False,p=wt)]
for it in range(25):
    d=(Z**2).sum(1)[:,None]-2*Z@c.T+(c**2).sum(1);a=d.argmin(1)
    for k in range(96):
        m=a==k
        if m.any():c[k]=(Z[m]*np.sqrt(wt[m])[:,None]).sum(0)/np.sqrt(wt[m]).sum()
sh=c**2;sh/=sh.mean(1,keepdims=True)
q8=np.clip(np.round(np.log(np.maximum(lvl,1))/np.log(10000)*255),0,255).astype('u1');back=np.exp(q8/255*np.log(10000));SC=5.;s8=np.clip(np.round(np.sqrt(sh/SC)*255),0,255).astype('u1');shb=(s8/255.)**2*SC
err=np.abs(np.log(np.maximum(back[:,None]*shb[a],1)/np.maximum(V,1)));bz=V>200;print('stored vs model, busy hours: median error %.1f%%, 95th %.1f%%'%(100*np.median(err[bz]),100*np.quantile(err[bz],.95)),'max shape',sh.max())
import re
def nice(s):
    o=[]
    for w in s.split():
        if w.isdigit():
            k=int(w);suf='th' if 10<k%100<14 else {1:'st',2:'nd',3:'rd'}.get(k%10,'th');o.append(f'{k}{suf}')
        elif re.fullmatch('MC.+',w):o.append('Mc'+w[2:].title())
        else:o.append(w.capitalize())
    s=' '.join(o)
    return {'Avenue Of The Americas':'6th Avenue','Bqe':'BQE'}.get(s,s).replace(' Of ',' of ').replace(' The ',' the ')
names=[];ni={}
def nid(s):
    if s not in ni:ni[s]=len(names);names.append(s)
    return ni[s]
BO={'MN':'Manhattan','BK':'Brooklyn','BX':'Bronx','QN':'Queens','SI':'Staten Island'}
from shapely import LineString
P=[];cnt=[];nm=[]
print('boroughs',set(s[2] for s in segs))
for s in segs:
    p=np.array(LineString(s[3]).simplify(3).coords);wide=bool(re.search('AVENUE|BOULEVARD|BROADWAY|PARKWAY|CONCOURSE|AMERICAS|(14|23|34|42|57|72|79|86|96|125) STREET',s[1]) and s[0]<4)
    p=np.round(p).astype(int);k=min(len(p)-1,63);P+=[(*p[i],*p[i+1]) for i in range(k)];cnt.append(k|(64 if wide else 0));nm.append(nid(nice(s[1])))
z3=[0]*len(P)
for b in BR:P.append(tuple(b[2:6]));cnt.append(1);nm.append(nid(b[0]))
P=np.array(P);print('pieces',len(P),'range',P.min(),P.max(),'names',len(names))
e=lambda a:base64.b64encode(a.tobytes()).decode()
KN={'am':0,'pm':1,'md':2}
meas=[[int(i),*(int(round(x/10)*10) for x in v)] for i,*v in R[:,1:]]+[[n+j,*(int(round(x/10)*10) for x in [np.mean(V[n+j][q[k]]) for k in('am','pm','md')])] for j in range(4)]
out={'about':'Our estimate of people walking per hour, both sidewalks. Built from NYC DOT counts and street categories, MTA station use, PLUTO and Census data.','shapeScale':SC,'shapes':e(s8),'pieces':e(P.astype('<i2')),'count':e(np.array(cnt,'u1')),'level':e(q8),'shape':e(a.astype('u1')),'name':e(np.array(nm,'<u2')),'names':names,'counted':meas,'bridges':[[n+j,b[6]] for j,b in enumerate(BR)],'walking':[int(round(x,-3)) for x in tot]}
json.dump(out,open('/home/claude/subway-map/site/data/walk.json','w'),separators=(',',':'))
import os;print('MB',os.path.getsize('/home/claude/subway-map/site/data/walk.json')/1e6)
o=np.argsort(-V[:n,41]);seen=set()
for i in o:
    if segs[i][1] not in seen:seen.add(segs[i][1]);print(nice(segs[i][1]),segs[i][2],int(V[i,41]),end='; ')
    if len(seen)>24:break
