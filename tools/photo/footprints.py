"""The city's building footprints, in map metres, from the four downloaded parts."""
from lib import WORK
import pandas as pd,numpy as np,shapely
from concurrent.futures import ProcessPoolExecutor
def one(i):
    d=pd.read_csv(f'{WORK}/raw/foot.{i}.csv',dtype=str); g=shapely.from_wkt(d.the_geom.fillna('POLYGON EMPTY').values)
    g=shapely.transform(g,lambda c:np.c_[(c[:,0]+73.95)*84478,(c[:,1]-40.73)*111049]); d['g']=shapely.to_wkb(g); return d.drop(columns='the_geom')
if __name__=='__main__':
    with ProcessPoolExecutor(4) as p: d=pd.concat(p.map(one,range(4)),ignore_index=True)
    d.to_pickle(WORK + '/foot.pkl'); print(len(d)); print(d.drop(columns='g').describe().to_string()); print(d.feature_code.value_counts())
