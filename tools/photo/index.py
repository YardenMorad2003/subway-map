"""Copies the finished photos into site/data/p and writes its index.   index.py site/data"""
import os,json,shutil,sys
from lib import WORK
o=sys.argv[1]+'/p'; shutil.rmtree(o,ignore_errors=True); shutil.copytree(WORK + '/out',o)

import shapely; from states import G; from bake import GAIN
names=list(GAIN); X,Z,W,H=-16,-21,41,41; rows=[]   # which state each 8 km square is in, for photos the page loads itself
for j in range(H):
    row=''
    for i in range(W):
        p=shapely.Point((X+i+.5)*8000,-(Z+j+.5)*8000); row+=next((str(n+1) for n,k in enumerate(names) if G[k].contains(p)),'0')
    rows.append(row)
light={'x':X,'z':Z,'rows':rows,'gain':[[1,1,1]]+[list(GAIN[k]) for k in names]}
json.dump([sorted(f[:-5] for f in os.listdir(f'{o}/{i}')) for i in range(3)]+[sorted(f[:-5] for f in os.listdir(o+'/../t')),light],open(o+'/index.json','w'),separators=(',',':'))
