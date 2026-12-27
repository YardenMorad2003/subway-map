"""State outlines in map metres."""
from lib import WORK
import json,shapely,numpy as np
from shapely.geometry import shape
G={}
for f in json.load(open(WORK + '/states.json'))['features']:
    G[f['properties']['STUSAB']]=shapely.transform(shape(f['geometry']),lambda c:np.c_[(c[:,0]+73.95)*84478,(c[:,1]-40.73)*111049])
