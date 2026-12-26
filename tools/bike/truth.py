import json,re,numpy as np,pickle
from scipy.spatial import cKDTree
B='/mnt/project-files/subway-map/data/bike/'
G=pickle.load(open('net.pkl','rb'));E=G['E'];ne=len(E)
AL={'SIXTH AVE':'AVENUE OF THE AMERICAS|6 AV','FIFTH AVE':'^5 AV','SEVENTH AVE':'^7 AV','EIGHTH AVE':'^8 AV','NINTH AVE':'^9 AV','TENTH AVE':'^10 AV','ELEVENTH AVE':'^11 AV','TWELFTH AVE':'^12 AV|JOE DIM','FIRST AVE':'^1 AV','SECOND AVE':'^2 AV','THIRD AVE':'^3 AV','YORK AVE':'^YORK AV','EAST END AVE':'^EAST END','MADISON AVE':'^MADISON AV','PARK AVE':'^PARK AV','LEXINGTON AVE':'^LEXINGTON','AMSTERDAM AVE':'^AMSTERDAM','COLUMBUS AVE':'^COLUMBUS AV','BROADWAY':'^BROADWAY$','HUDSON RIVER GREENWAY':'^HUDSON RIVER G','EAST RIVER GREENWAY':'^EAST RIVER|^E RIVER|BOBBY WAG|WAGNER|FINLEY','CENTRAL PARK WEST':'CENTRAL PARK W','RIVERSIDE DRIVE':'^RIVERSIDE D','WEST END AVE':'^WEST END'}
for a,b in(('3RD','3'),('2ND','2'),('1ST','1'),('5TH','5')):AL[a+' AVE']=f'^{b} AV'
AL['CENTRAL PARK DR WEST']='^WEST DR|^W DR';AL['CENTRAL PARK DR EAST']='^EAST DR|^E DR'
def seg(p,q,rx,tol):
    best=[]
    for i in rx:
        a=E[i]['p'];u=a[:-1];v=a[1:]-u;t=np.clip(((p-u)*v).sum(1)/np.maximum((v**2).sum(1),1e-6),0,1);d=np.hypot(*(u+v*t[:,None]-p).T).min()
        if d<tol:best.append((d,i))
    return best
M=np.array([e['p'].mean(0) for e in E]);T=cKDTree(M)
def find(x,y,name,tol=70):
    p=np.array([x,y])/10;pat=AL.get(name.upper()) or '^'+re.escape(name.upper()).replace(r'\ AV','( AV| AVENUE)').replace(r'\ BR','( BR)')
    c=[i for i in T.query_ball_point(p,500) if re.search(pat,E[i]['name'].upper())];b=sorted(seg(p,None,c,tol))
    if not b:return []
    d0=b[0][0];out=[];a=E[b[0][1]]['p'];dr=a[-1]-a[0];dr=dr/max(np.hypot(*dr),1e-6)
    # parallel lines at the same cross-section (a path beside a street counts once each)
    seen=[]
    for d,i in b:
        a=E[i]['p'];v=a[-1]-a[0];v=v/max(np.hypot(*v),1e-6)
        if abs(v@dr)<.9:continue
        s=(np.vstack([a[0],a[-1]])-p)@dr
        if s.min()>2 or s.max()<-2:continue
        off=float(np.interp(0,sorted(s),((np.vstack([a[0],a[-1]])-p)@np.array([-dr[1],dr[0]]))[np.argsort(s)]))
        if any(abs(off-o)<1.5 for o in seen):continue
        seen.append(off);out.append(i)
    return out
z=np.load('flows.npz');FL=(z['F'][:ne]+z['F'][ne:]).sum(1)+1e-3*z['P'][:,0][:ne]
BRN={'WILLIAMSBURG BR':'WILLIAMSBURG BR','QUEENSBORO BR':'QUEENSBORO BR','MANHATTAN BR':'MANHATTAN BR','BROOKLYN BRIDGE':'BROOKLYN BR','PULASKI BRIDGE BIKE PATH':'PULASKI BRIDGE BIKE PATH'}
c=json.load(open(B+'counters.json'))['counters'];rows=[]
for r in c:
    if 'Ped Path' in r['name'] or r['name']=='Brooklyn Bridge Bike Path' or 'Ferry' in r['name']:continue
    h=np.array(r['hours'],float);i=find(r['x'],r['y'],r['on']) or find(r['x'],r['y'],'',45)[:1]
    if r['on'].upper() in BRN:nm=BRN[r['on'].upper()];i=[max((k for k,e in enumerate(E) if e['name'].upper()==nm),key=lambda k:FL[k])]
    rows.append(('counter',r['name'],i,h[:120].sum()/5,h[120:].sum()/2,h))
half=np.mean([r[5][:120].reshape(5,24)[:,7:19].sum()/r[5][:120].sum() for r in rows if r[3]>1500]);print('share of a day in 7-19',round(half,3))
o=json.load(open(B+'other_counts.json'))
for k,v in o.items():
    if not isinstance(v,dict) or 'places' not in v:print(k,str(v)[:300]);continue
    for q in v['places']:
        if 'xy' not in q:continue
        y=sorted(q['counts']);y=[a for a in y if a[:4]==y[-1][:4]];t=np.mean([q['counts'][a] for a in y])
        if 'idge' in q['place']:continue
        rows.append((k,q['place'],find(*q['xy'],q['place'],260 if 'river' in q['place'].lower() or 'dr west' in q['place'] else 90),t/half,np.nan,None))
pickle.dump(rows,open('truth.pkl','wb'))
if __name__=='__main__':
    z=np.load('flows.npz');F=z['F'];F=F[:ne]+F[ne:];P=z['P'];P=P[:ne]+P[ne:]
    for r in rows:
        i=r[2];print(r[0],r[1],[(E[k]['name'],E[k]['cls']) for k in i],'real',round(r[3]),'| citi',round(F[i,:24].sum()),'priv',round(P[i,0].sum()),round(P[i,1].sum()),'| weekend',np.nan_to_num(r[4]).round(),round(F[i,24:].sum()))
