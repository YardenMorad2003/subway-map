import json,os,numpy as np,pickle
from collections import defaultdict
def mit():
    if os.path.exists('mit.npz'):q=np.load('mit.npz');return q['mi'],q['mv']
    from shapely import STRtree,LineString,points
    segs=pickle.load(open('segs.pkl','rb'));T=STRtree([LineString(s[3]) for s in segs]);M=json.load(open('/mnt/project-files/subway-map/data/walk/mit_segments.json'))['segments']
    ps=[];vs=[];ds=[]
    for m in M:
        p=np.cumsum(np.array(m[6:],float).reshape(-1,2),0)/10;d=p[-1]-p[0]
        if np.hypot(*d)<25:continue
        ps.append(p[len(p)//2] if len(p)>2 else p.mean(0));vs.append(m[:6]);ds.append(d)
    ps=np.array(ps);vs=np.array(vs,float);ds=np.array(ds);a,b=T.query_nearest(points(ps),max_distance=28,all_matches=False);by=defaultdict(lambda:defaultdict(list))
    for k,i in zip(a,b):
        q=segs[i][3];d=q[-1]-q[0];n=np.hypot(*d)
        if n<20 or abs(d@ds[k])/n/np.hypot(*ds[k])<.9:continue
        by[i][np.sign(d[0]*(ps[k]-q[0])[1]-d[1]*(ps[k]-q[0])[0])].append(vs[k])
    o={i:sum(np.mean(v,0) for v in s.values()) for i,s in by.items() if len(s)==2};mi=np.array(list(o));mv=np.array(list(o.values()));np.savez('mit.npz',mi=mi,mv=mv);return mi,mv
