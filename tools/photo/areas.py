"""Which map tiles to download.   areas.py site/data <data/census>/nta_areas.json"""
import json,math,sys,shapely
from lib import KX,KY,LO,LA,WORK
site,ntas=sys.argv[1].rstrip('/')+'/',sys.argv[2]
def ring(a):
    out=[];x=y=0
    for i in range(0,len(a),2): x+=a[i];y+=a[i+1];out.append((x/10,y/10))
    return out
def tx(x,z): return (x/KX+LO+180)/360*2**z
def ty(y,z): return (1-math.asinh(math.tan(math.radians(y/KY+LA)))/math.pi)/2*2**z
def ix(i,z): return (i/2**z*360-180-LO)*KX
def iy(j,z): return (math.degrees(math.atan(math.sinh(math.pi*(1-2*j/2**z))))-LA)*KY
def polys(f):
    v=json.load(open(site+f))['land'];return list(shapely.make_valid([shapely.Polygon(ring(p[0]),[ring(h) for h in p[1:] if len(h)>=6]) for p in v if len(p[0])>=6]))
nta=json.load(open(ntas))['rows']
nyc=shapely.union_all(shapely.make_valid([shapely.Polygon(ring(p[0])) for r in nta for p in r[7]])).buffer(200).simplify(20)
open(WORK+'/nyc.wkb','wb').write(shapely.to_wkb(nyc)); print('nyc',nyc.area/1e6,nyc.bounds)
def cover(g,z,out):
    x0,y0,x1,y1=g.bounds;T=[];shapely.prepare(g)
    for i in range(int(tx(x0,z)),int(tx(x1,z))+1):
        for j in range(int(ty(y1,z)),int(ty(y0,z))+1):
            if g.intersects(shapely.box(ix(i,z),iy(j+1,z),ix(i+1,z),iy(j,z))): T.append(f'{i},{j}')
    open(WORK+'/'+out,'w').write('\n'.join(T)); print(out,len(T))
cover(nyc,17,'l_nyc17.txt')
land=shapely.union_all(polys('base.json')+[p.intersection(shapely.box(-130000,-135000,190000,150000)) for p in polys('wide.json')]).buffer(150)
box=shapely.box(-24000,-28000,24000,20000)
rest=land.intersection(box).difference(nyc.buffer(-400)); cover(rest,15,'l_box15.txt')
open(WORK+'/land.wkb','wb').write(shapely.to_wkb(land))

blocks=[tuple(map(int,k.split('_'))) for k in json.load(open(site+'index.json'))['m']]; metro=shapely.union_all([shapely.box(i*12000,j*12000,(i+1)*12000,(j+1)*12000) for i,j in blocks]).buffer(9000).intersection(land)
cover(metro.simplify(60),13,'l_met13.txt'); cover(shapely.box(-200000,-170000,215000,175000).intersection(land).simplify(200),10,'l_all10.txt')
