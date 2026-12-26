import numpy as np,json,csv,pickle
from fit import X,solve,NM,z,r,di,ci,cv,R
from truth_mit import mit      # private check only
L=z['L'];mp=z['mid'];W='/mnt/project-files/subway-map/data/walk/'
P={'am':(R[:,2],cv[:,0]*.93),'pm':(R[:,3],cv[:,2]*.98),'md':(R[:,4],cv[:,4])}
st=lambda p,t:f'n {len(t)} corr {np.corrcoef(np.log(p),np.log(t))[0,1]:.2f} typical factor {np.exp(np.median(abs(np.log(p/t)))):.2f} bias {np.exp(np.median(np.log(p/t))):.2f}'
E={}
for per,(y1,y2) in P.items():
    x=X(per);ok=np.isfinite(y2)&(y2>5);i=np.r_[di,ci[ok]];y=np.log(np.r_[y1,y2[ok]]);src=np.r_[np.zeros(len(di)),np.ones(ok.sum())];lam=10
    loo=[]
    for k in range(len(i)):
        m=np.hypot(*(mp[i]-mp[i[k]]).T)>400;b,a=solve(x[i[m]],y[m],np.ones(m.sum()),lam);loo.append(np.exp(x[i[k]]@b+a))
    loo=np.array(loo);t=np.exp(y);print(per,'held out DOT',st(loo[src==0],t[src==0]),'| other',st(loo[src==1],t[src==1]))
    print('   other by rank',{q:round(float(np.exp(np.median(np.log(loo/t)[(src==1)&(r[i]==q)]))),2) for q in range(1,6) if ((src==1)&(r[i]==q)).any()},'within 2x: %.0f%%'%(100*np.mean(abs(np.log(loo/t))<np.log(2))))
    b,a=solve(x[i],y,np.ones(len(i)),lam);E[per]=np.exp(x@b+a);cap=1.3*t.max();E[per]=np.minimum(E[per],cap)
    print('   ',dict(zip(NM,b.round(2))),'median by rank',[int(np.median(E[per][r==q])) for q in range(1,6)],'max',int(E[per].max()),'walkers at once',int((E[per]*L).sum()/4700))
mi,mv=mit()
for per,c in (('am',0),('pm',2),('md',4)):
    ok=mv[:,c]>1;print('MIT model, all streets',per,st(E[per][mi][ok],mv[ok,c]),'by rank',{q:round(float(np.exp(np.median(np.log(E[per][mi]/mv[:,c])[ok&(r[mi]==q)]))),2) for q in range(1,6)})
np.savez('levels.npz',mi=mi,mv=mv,**E)
