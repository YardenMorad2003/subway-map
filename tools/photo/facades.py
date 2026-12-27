"""Buildings in and around the city with a wall colour or material in OpenStreetMap, through Overture Maps."""
import os, sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'metro'))
from lib import WORK
import fetch_buildings as f, pyarrow as pa, pyarrow.compute as pc, pandas as pd, numpy as np, time
from concurrent.futures import ThreadPoolExecutor
_f=f.fetch
def F2(k,a,b):
    for i in range(8):
        try: return _f(k,a,b)
        except Exception as e: time.sleep(.5+i)
    raise e
f.fetch=F2
B=(-74.35,40.45,-73.6,41.0); t=time.time(); G=f.groups('building',B); print(len(G),time.time()-t)
def one(g):
    a=f.read(g,['bbox','facade_color','facade_material','roof_shape','roof_color','height']); a=a.filter(pc.or_(pc.is_valid(a['facade_color']),pc.is_valid(a['facade_material']))); return a.to_pandas()
with ThreadPoolExecutor(8) as p: d=pd.concat(list(p.map(one,G)),ignore_index=True)
d['x']=d.bbox.map(lambda b:(b['xmin']+b['xmax'])/2); d['y']=d.bbox.map(lambda b:(b['ymin']+b['ymax'])/2); d=d.drop(columns='bbox'); d=d[(d.x>B[0])&(d.x<B[2])&(d.y>B[1])&(d.y<B[3])]
d.to_pickle(WORK + '/ov.pkl'); print(len(d),time.time()-t); print(d.facade_material.value_counts().head(20)); print(d.facade_color.value_counts().head(25))
