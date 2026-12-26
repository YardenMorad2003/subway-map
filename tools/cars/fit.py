# Fit daily vehicles on ordinary streets to the city's counts, and test on places held back
import json,numpy as np
from scipy.spatial import cKDTree
from sklearn.ensemble import HistGradientBoostingRegressor as GB
from sklearn.linear_model import RidgeCV
from roads import *
import importlib.util as iu
_f=iu.spec_from_file_location('walkfeats','../walk/feats.py');_m=iu.module_from_spec(_f);_f.loader.exec_module(_m);sample=_m.sample
z=np.load('roads.npz');q,thru=z['aadt'].copy(),z['thru'];G=np.load('../walk/grids.npz');C=json.load(open(D+'counts.json'))['counts']
# roads without a figure borrow one, lane for lane, from the nearest stretch of the same road
own=np.isfinite(q);trk=cls<4
for w in np.unique(nm[trk&~own]):
    k=np.flatnonzero((nm==w)&trk&own);m=np.flatnonzero((nm==w)&trk&~own)
    if len(k):d,i=cKDTree(mid[k]).query(mid[m]);g=d<2500;q[m[g]]=(q[k]/lanes[k])[i[g]]*lanes[m[g]]
pid={int(s[0]):i for i,s in enumerate(S)};by=defaultdict(dict)
for c in C:
    if c[8] in(None,'') or int(c[8]) not in pid or (c[9] or 0)<.5 or not c[11][0]:continue
    by[pid[int(c[8])]][c[1]]=c
I=[];Y=[];PR=[];YR=[]
for i,d in by.items():
    v=[np.array(c[11][0],float) for c in d.values()];two=dr[i]==3 and len(v)==1;t=sum(x.sum() for x in v)*(2 if two else 1)
    if t<20:continue
    I.append(i);Y.append(t);pr=[sum(np.array(c[11][k],float) for c in d.values())*(2 if two else 1) if all(c[11][k] for c in d.values()) else None for k in range(3)];PR.append(pr);YR.append(max(c[10][0][0] for c in d.values()))
I=np.array(I);Y=np.array(Y)
gx=lambda k:np.log1p(sample(G[k],mid));qq=np.nan_to_num(q);has=np.isfinite(q)
# busiest state-listed road close by, and how far away it is
mj=np.flatnonzero(has&(cls==4));d,j=cKDTree(mid[mj]).query(mid,4);nearv=np.log(q[mj][j]+1).mean(1);neard=np.log1p(d[:,0])
F=np.c_[np.where(has,np.log(qq+1),0),has,np.log1p(thru),cls==4,cls==0,cls==1,np.isin(cls,(2,3)),np.log(lanes),dr==3,np.nan_to_num(mph,nan=25),*[boro==b for b in(1,2,3,4,5)],gx('jobs200'),gx('residents200'),gx('retail60'),gx('retail200'),gx('jobs600'),gx('residents600'),nearv,neard,np.nan_to_num(np.array([np.nan if s[9] in(None,'') else s[9] for s in S],float),nan=8)]
def model(m):
    mu,sd=F[I[m]].mean(0),F[I[m]].std(0)+1e-6;lin=RidgeCV(np.logspace(0,3,10)).fit((F[I[m]]-mu)/sd,np.log(Y[m]));g=GB(max_iter=160,learning_rate=.05,max_leaf_nodes=8,min_samples_leaf=15,l2_regularization=5,loss='absolute_error').fit(F[I[m]],np.log(Y[m]));return lambda k:.4*lin.predict((F[k]-mu)/sd)+.6*g.predict(F[k])
def test():
    cell=(np.floor(mid[I,0]/1500)*1000+np.floor(mid[I,1]/1500)).astype(int);u=np.unique(cell);r=np.random.default_rng(0).permutation(len(u))%10;fold=r[np.searchsorted(u,cell)];p=np.zeros(len(I))
    for k in range(10):p[fold==k]=model(fold!=k)(I[fold==k])
    e=p-np.log(Y)
    for t,m in(('all',e<99),('main roads',has[I]),('streets with no state figure',~has[I])):print(t,m.sum(),'corr',np.corrcoef(p[m],np.log(Y[m]))[0,1].round(2),'half within a factor of',np.exp(np.median(abs(e[m]))).round(2),'within half/double %.0f%%'%(100*np.mean(abs(e[m])<np.log(2))),'bias',np.exp(np.median(e[m])).round(2))
    return p
if __name__=='__main__':
    print('counted places used',len(I),'years',np.percentile(YR,[10,50,90]));test();v=np.exp(model(np.ones(len(I),bool))(np.arange(n)));np.savez('day.npz',v=v,q=q)
    for k,t in enumerate(('highway','ramp','bridge','tunnel','major','local')):print(t,int(np.median(v[cls==k])),'state',int(np.nanmedian(q[cls==k])))
    print('vehicle km a day, millions: streets',round((v*L)[cls>3].sum()/1e6,1),'local',round((v*L)[cls==5].sum()/1e6,1),'fast roads (state)',round(np.nansum((q*L)[cls<4])/1e6,1))
