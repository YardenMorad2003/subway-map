import pickle,re,numpy as np
from scipy.optimize import least_squares
G=pickle.load(open('net.pkl','rb'));E=G['E'];ne=len(E);z=np.load('flows.npz');F,P=z['F'],z['P'];rows=pickle.load(open('truth.pkl','rb'))
C=(F[:ne]+F[ne:])[:,:24].sum(1);P1=(P[:ne]+P[ne:])[:,0]/1e3;P2=(P[:ne]+P[ne:])[:,1]/1e3;gw=np.array([bool(re.search('GREENWAY|ESPLANADE|PARKWAY|PKWY',e['name'].upper())) and e['cls']==1 for e in E]);lane=np.array([e['cls'] in(1,2) for e in E])
def pred(t,c,a,b,g,l):t=np.exp(t);return (t[0]*c+t[1]*a+t[2]*b+20)*np.where(g,1,1)*np.where(l,1,t[4])
use=[r for r in rows if r[2] and not(r[1].startswith('central park dr')) and 'Twelfth' not in r[1]]
# one place can hold two readings; keep both, they are checked together
X=np.array([[C[r[2]].sum(),P1[r[2]].sum(),P2[r[2]].sum(),gw[r[2]].max(),lane[r[2]].max()] for r in use]);y=np.array([r[3] for r in use]);xy=np.array([E[r[2][0]]['p'].mean(0) for r in use])
p0=np.log([1.8,8.,20.,1.5,1.2]);pri=np.array([.5,1.,1.,.5,.5])
def fit(m):return least_squares(lambda t:np.r_[(np.log(pred(t,*X[m].T[:3],X[m,3]>0,X[m,4]>0))-np.log(y[m])),.7*(t-p0)/pri],p0,loss='soft_l1').x
if __name__=='__main__':
    t=fit(np.ones(len(y),bool));print('params',np.exp(t).round(2));loo=np.array([pred(fit(np.hypot(*(xy-xy[i]).T)>300),*X[i:i+1].T[:3],X[i:i+1,3]>0,X[i:i+1,4]>0)[0] for i in range(len(y))]);e=np.log(loo/y)
    print('held out: n',len(y),'corr',np.corrcoef(np.log(loo),np.log(y))[0,1].round(2),'half within a factor of',np.exp(np.median(abs(e))).round(2),'within double/half %.0f%%'%(100*np.mean(abs(e)<np.log(2))),'bias',np.exp(np.median(e)).round(2))
    for i in np.argsort(-abs(e))[:12]:print('  ',use[i][0],use[i][1],round(y[i]),round(loo[i]))
    tot=pred(t,C,P1,P2,gw,lane);L=np.array([e['L'] for e in E]);print('bike km a weekday',round((tot*L).sum()/1e3),'Citi share',round((C*L).sum()/(tot*L).sum(),2),'trips if 4 km each',round((tot*L).sum()/4e3))
    np.save('params.npy',t)
