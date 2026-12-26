import numpy as np
z=np.load('feats.npz');T=np.load('truth.npz');r=z['rank'];n=len(r)
S=lambda k:z['S_'+k].astype(float)
def X(per,idx=slice(None)):
    f=[]
    lg=lambda v,c:np.log(v/c+1)
    q={'am':'am','pm':'pm','md':'md'}[per]
    f+=[lg(S(f'rail_{q}100'),30),lg(S(f'rail_{q}250'),100)]
    f+=[lg(S('retail60'),300),lg(S('retail200'),5000),lg(S('office200'),20000),lg(S('residents200'),1000),lg(S('residents600'),10000),lg(S('food200'),200),lg(S('jobs600'),10000),lg(S('edu200'),200)]
    f+=[(r<=k).astype(float)*1.0 for k in (1,2,3,4)]
    return np.array(f).T[idx]
NM=['rail100','rail250','retail60','retail200','office200','res200','res600','food200','jobs600','edu200','r1','r2','r3','r4']
def solve(A,y,w,lam,pos=True):
    # ridge with non-negative effects
    m=(A*w[:,None]).sum(0)/w.sum();sd=A.std(0)+1e-9;Z=(A-m)/sd;b0=(y*w).sum()/w.sum();b=np.zeros(A.shape[1]);H=(Z*w[:,None]).T@Z+lam*np.eye(A.shape[1]);g=(Z*w[:,None]).T@(y-b0)
    for _ in range(3000):
        for j in range(len(b)):b[j]=max(0,(g[j]-H[j]@b+H[j,j]*b[j])/H[j,j]) if pos else (g[j]-H[j]@b+H[j,j]*b[j])/H[j,j]
        if _>60:break
    return b/sd,b0-(m*b/sd).sum()
R=T['rows'];di=R[:,1].astype(int);ci,cv=T['ci'],T['cv'];mi,mv=T['mi'],T['mv']
P={'am':(R[:,2],cv[:,0]*.93),'pm':(R[:,3],cv[:,2]*.98),'md':(R[:,4],cv[:,4])}  # 8-9 vs 7-9 etc. adjusted lightly
if __name__=='__main__':
  st=lambda p,t:f'n {len(t)} corr {np.corrcoef(np.log(p),np.log(t))[0,1]:.2f} typical factor {np.exp(np.median(abs(np.log(p/t)))):.2f} bias {np.exp(np.median(np.log(p/t))):.2f}'
  mp=z['mid']
  for per in P:
    x=X(per);y1,y2=P[per];ok=np.isfinite(y2)&(y2>5);I2=ci[ok];Y2=y2[ok]
    for lam in (3,10,30):
      b,a=solve(x[di],np.log(y1),np.ones(len(di)),lam);p=np.exp(x@b+a)
      loo=np.array([ (lambda q:np.exp(x[di[k]]@q[0]+q[1]))(solve(x[di[m]],np.log(y1[m]),np.ones(m.sum()),lam)) for k in range(len(di)) for m in [np.hypot(*(mp[di]-mp[di[k]]).T)>400]])
      print(per,lam,'DOT held out:',st(loo,y1));print('     other counts:',st(p[I2],Y2),'| by rank',[f'{k}:{np.exp(np.median(np.log(p[I2]/Y2)[r[I2]==k])):.2f}' for k in range(1,6) if (r[I2]==k).any()]);
      mcol={'am':0,'pm':2,'md':4}[per];print('     MIT model:',st(p[mi],mv[:,mcol]),[f'{k}:{np.exp(np.median(np.log(p[mi]/mv[:,mcol])[r[mi]==k])):.2f}' for k in range(1,6)])
    print(dict(zip(NM,b.round(2))),a,'median by rank',[int(np.median(p[r==k])) for k in range(1,6)],'walkers at once',int((p*z['L']).sum()/4700))
