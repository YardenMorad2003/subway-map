# Read a month of Citi Bike trips into compact arrays (one process per file in the zip)
import csv,io,sys,zipfile,datetime as dt,numpy as np
from multiprocessing import Pool
Z='zip/oct.zip'
def one(name):
    S={};L=[];rows=[];bad=0;dc={}
    def sid(i,n,la,lo):
        k=S.get(i)
        if k is None:k=S[i]=len(L);L.append([i,n,0.,0.,0])
        r=L[k];r[2]+=float(la);r[3]+=float(lo);r[4]+=1;return k
    with zipfile.ZipFile(Z).open(name) as f:
        rd=csv.reader(io.TextIOWrapper(f,'utf8'));next(rd)
        for r in rd:
            if not r[5] or not r[7] or not r[10]:bad+=1;continue
            d=r[2][:10];k=dc.get(d)
            if k is None:k=dc[d]=dt.date.fromisoformat(d).toordinal()
            h,m=int(r[2][11:13]),int(r[2][14:16])
            e=dc.get(r[3][:10]) or dt.date.fromisoformat(r[3][:10]).toordinal();mins=(e-k)*1440+int(r[3][11:13])*60+int(r[3][14:16])-h*60-m
            rows.append((sid(r[5],r[4],r[8],r[9]),sid(r[7],r[6],r[10],r[11]),k,h*60+m,mins,(r[1][0]=='e')|((r[12]=='member')<<1)))
    return L,np.array(rows,'i4'),bad
if __name__=='__main__':
    names=[n for n in zipfile.ZipFile(Z).namelist() if n.endswith('.csv') and 'MACOSX' not in n]
    with Pool(4) as p:out=p.map(one,names)
    G={};A=[];R=[]
    for L,r,b in out:
        m=[]
        for i,n,la,lo,c in L:
            if i not in G:G[i]=len(A);A.append([i,n,0.,0.,0])
            q=A[G[i]];q[2]+=la;q[3]+=lo;q[4]+=c;m.append(G[i])
        m=np.array(m);r[:,0]=m[r[:,0]];r[:,1]=m[r[:,1]];R.append(r)
    R=np.vstack(R);print('trips',len(R),'dropped, no dock or position',sum(o[2] for o in out),'stations',len(A))
    lat=np.array([a[2]/a[4] for a in A]);lon=np.array([a[3]/a[4] for a in A])
    np.savez('trips.npz',R=R,x=(lon+73.95)*84478,y=(lat-40.73)*111049,id=np.array([a[0] for a in A]),name=np.array([a[1] for a in A]))
    day=R[:,2]-dt.date(2026,10,1).toordinal();print('per day',np.bincount(day[(day>=0)&(day<31)]).tolist())
    print('electric %.1f%% member %.1f%% median min %d'%(100*(R[:,5]&1).mean(),50*(R[:,5]&2).mean(),np.median(R[:,4])),'over 3h',(R[:,4]>180).sum())
    c=np.bincount(R[:,0],minlength=len(A))+np.bincount(R[:,1],minlength=len(A));o=np.argsort(-c)[:8];print([(A[i][1],int(c[i]/31)) for i in o])
