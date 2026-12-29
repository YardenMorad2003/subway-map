"""Finds the cars in the city's parking lots, one by one, in the city's photo of 2024 (22 cm a pixel).

usage: python3 tools/life/lots.py WORK CARS.npz                  the city: about 900 MB and half an hour on four cores; needs numpy, shapely and opencv; then tools/life/lots_put.py
       python3 tools/life/lots.py WORK CARS-NJ.npz site/data     New Jersey's lots on OpenStreetMap, in the state's photo of 2020 (needs osmium, too)
Sources: the outlines of the lots, "NYC Planimetric Database: Parking Lot" (data.cityofnewyork.us, 7cgt-uhhz), and the tiles of NYC_Orthos_2024, both by the NYC Office of Technology and Innovation; for New Jersey OpenStreetMap (ODbL) and
Orthos_Natural_2020 by the NJ Office of GIS, taken in the spring of 2020, when many lots stood empty.
How: each lot's photo is turned so that the main lines of the lot stand upright. A car is where both long sides and both ends show an edge, as far apart as a car is long and wide, and what lies between them differs from the
asphalt. Checked by eye in some thirty lots: most cars are found, few in deep shade; a row of trash containers or a wall may pass for a car. Buses and trailers, whose roofs are even over more than 7.6 m, are left out, and what stands among three of them.
Holds for each car: x, y (map metres), the line it stands along (radians, 0 = east), how sure, red, green, blue of its roof."""
import json
import math
import os
import subprocess
import sys
import time
import urllib.request
from multiprocessing import Pool

import cv2
import numpy as np
import shapely

N=2**19
def px(x,y): lon=x/84478-73.95; lat=y/111049+40.73; return (lon+180)/360*N*256,(1-np.arcsinh(np.tan(np.radians(lat)))/np.pi)/2*N*256
MPP=40075016.7*math.cos(math.radians(40.73))/N/256   # metres a pixel... in map units about the same
def load(x0,y0,x1,y1,src):
    """the photo over a rectangle of tile pixels"""
    a,b,c,d=int(x0//256),int(y0//256),int(x1//256),int(y1//256); im=np.zeros(((d-b+1)*256,(c-a+1)*256,3),np.uint8)
    for i in range(a,c+1):
        for j in range(b,d+1):
            t=cv2.imread(f'{src}/{i}_{j}.jpg')
            if t is not None: im[(j-b)*256:(j-b+1)*256,(i-a)*256:(i-a+1)*256]=t
    return im,a*256,b*256
S=.2; W,L=1.85,4.6
def turned(im,mask,deg):
    """the picture turned so that cars at this angle stand upright, S metres a pixel; and the way back"""
    h,w=im.shape[:2]; k=MPP/S; M=cv2.getRotationMatrix2D((w/2,h/2),deg,k); c,s=abs(M[0,0]),abs(M[0,1]); W2,H2=int(w*c+h*s)+2,int(w*s+h*c)+2; M[0,2]+=W2/2-w/2; M[1,2]+=H2/2-h/2
    return cv2.warpAffine(im,M,(W2,H2),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),cv2.warpAffine(mask,M,(W2,H2),flags=cv2.INTER_NEAREST),cv2.invertAffineTransform(M)
def axis(L_,mask):
    g=cv2.GaussianBlur(L_,(0,0),1); gx=cv2.Sobel(g,cv2.CV_32F,1,0); gy=cv2.Sobel(g,cv2.CV_32F,0,1); m=np.hypot(gx,gy)*(mask>0); m[m<np.percentile(m[mask>0],70)]=0; a=np.degrees(np.arctan2(gy,gx))%180
    h=np.bincount((a.ravel()*1).astype(int)%180,m.ravel(),180); k=np.exp(-.5*(np.arange(-8,9)/2.5)**2); h=np.convolve(np.r_[h[-8:],h,h[:8]],k,'same')[8:-8]; return h
def box(a,w,h): return cv2.blur(a,(max(1,int(round(w))),max(1,int(round(h)))),borderType=cv2.BORDER_REPLICATE)
def shift(a,dx,dy): return np.roll(np.roll(a,dy,0),dx,1)
def score(rgb,road,gain=1.):
    """for each pixel: how much a car standing upright, its middle here, is seen"""
    f=cv2.GaussianBlur(rgb,(0,0),.7).astype(np.float32); big=gain if np.ndim(gain) else 1.; gx=np.stack([cv2.Sobel(f[...,c],cv2.CV_32F,1,0)/8 for c in range(3)],-1).mean(-1); gy=np.stack([cv2.Sobel(f[...,c],cv2.CV_32F,0,1)/8 for c in range(3)],-1).mean(-1)
    ll=int(L/S*.7); ww=int(W/S*.7); gx=gx*big; gy=gy*big; sx=(.5*np.abs(box(gx,1,ll))+.5*box(np.abs(gx),1,ll)); sy=(.5*np.abs(box(gy,ww,1))+.5*box(np.abs(gy),ww,1))
    near=lambda a,dx,dy,v: np.max([shift(a,dx+(k if v else 0),dy+(0 if v else k)) for k in range(-2,3)],0) if v else np.max([shift(a,0,dy+k) for k in range(-4,5)],0)
    hw,hl=int(round(W/2/S)),int(round(L/2/S)); left,right=near(sx,hw,0,True),near(sx,-hw,0,True); top,bot=near(sy,0,hl,False),near(sy,0,-hl,False)
    g=f.mean(-1); d=np.min([np.abs(g-r) for r in road],0) if len(road) else g*0; sat=f.max(-1)-f.min(-1); inside=box(np.maximum(d,1.0*np.maximum(sat-22,0))*big,W/S*.5,L/S*.75)
    q=lambda a,t: np.clip(a/t,0,1); lr=np.sqrt(q(left,30)*q(right,30)); tb=np.sqrt(q(top,24)*q(bot,24)); return (lr*.45+tb*.2+q(inside,60)*.35)*np.clip((inside-16)/12,0,1), lr, tb, inside
def raster(p,ox,oy,shape):
    m=np.zeros(shape,np.uint8)
    for q in getattr(p,'geoms',[p]):
        if q.is_empty or q.geom_type!='Polygon': continue
        def pts(r): c=np.asarray(r.coords); a,b=px(c[:,0],c[:,1]); return np.c_[a-ox,b-oy].round().astype(np.int32)
        cv2.fillPoly(m,[pts(q.exterior)],255)
        for r in q.interiors: cv2.fillPoly(m,[pts(r)],0)
    return m
def roads(g,m):
    v=g[m>0].astype(int); h=np.bincount(v,minlength=256).astype(float); k=np.exp(-.5*(np.arange(-12,13)/4)**2); h=np.convolve(h,k/k.sum(),'same'); a=int(h.argmax()); out=[a]; h2=h.copy(); h2[max(0,a-35):a+35]=0; b=int(h2.argmax())
    if h2[b]>.45*h[a] and b<a: out.append(b)   # the part in the shade
    return out
def detect(p,src,least):
    """[(x tile px, y tile px, angle in the picture, score)] of the cars in a lot"""
    x0,y0,x1,y1=p.bounds; a,b=px(x0-4,y1+4); c,d=px(x1+4,y0-4); im,ox,oy=load(a,b,c,d,src); a,b,c,d=int(a-ox),int(b-oy),int(c-ox),int(d-oy); im=im[b:d,a:c]; ox+=a; oy+=b
    m=raster(p,ox,oy,im.shape[:2])
    if (m>0).sum()<200: return [],(im,ox,oy)
    g=im.mean(-1).astype(np.float32); road=roads(g,m); h=axis(g,m); h4=h+np.roll(h,90); peaks=[]; q=h4[:90].copy()
    while len(peaks)<4 and q.max()>.38*h4.max():
        k=int(q.argmax()); peaks.append(k)
        for e in range(-9,10): q[(k+e)%90]=0
    found=[]; inner=cv2.erode(m,np.ones((3,3),np.uint8),iterations=int(round(1.1/MPP))); gain=np.full_like(g,np.clip(58/max(road[0],1),1,2.4))
    if len(road)>1: med=cv2.medianBlur(g.clip(0,255).astype(np.uint8),41).astype(np.float32); gain[np.abs(med-road[1])<np.abs(med-road[0])]=min(2.6,road[0]/max(road[1],20))
    for k in peaks:
        for deg in (k,k+90):
            t,mt,back=turned(im,m,deg); mi=cv2.warpAffine(inner,cv2.invertAffineTransform(back),(t.shape[1],t.shape[0]),flags=cv2.INTER_NEAREST); gt=cv2.warpAffine(gain,cv2.invertAffineTransform(back),(t.shape[1],t.shape[0]),flags=cv2.INTER_LINEAR,borderValue=1.); s,lr,tb,ins=score(t,road,gt); s=s*(mi>0); s=cv2.GaussianBlur(s.astype(np.float32),(0,0),1); top=(s>=cv2.dilate(s,np.ones((9,5))))&(s>least); y,x=np.nonzero(top)
            for X,Y,v in zip(x,y,s[y,x]): u=back@np.array([X,Y,1.]); found.append((float(v),u[0],u[1],deg))
    found.sort(reverse=True); keep=[]; boxes=[]
    for v,x,y,deg in found:
        r=((x,y),((W-.25)/MPP,(L-.7)/MPP),deg); ok=True   # the turned car upright is the original turned back
        for (r2,x2,y2) in boxes:
            if (x-x2)**2+(y-y2)**2<(5.2/MPP)**2:
                if (x-x2)**2+(y-y2)**2<(1.7/MPP)**2: ok=False; break
                n,pts=cv2.rotatedRectangleIntersection(r,r2)
                if n and pts is not None and len(pts)>2 and cv2.contourArea(cv2.convexHull(pts))>.12*W*L/MPP**2: ok=False; break
        if ok: boxes.append((r,x,y)); keep.append((x+ox,y+oy,deg,v))
    return keep,(im,ox,oy)


def parts(p,size=110):
    x0,y0,x1,y1=p.bounds
    if max(x1-x0,y1-y0)<size*1.5: return [(p,None)]
    out=[]
    for i in range(int((x1-x0)//size)+1):
        for j in range(int((y1-y0)//size)+1):
            b=shapely.box(x0+i*size,y0+j*size,x0+(i+1)*size,y0+(j+1)*size); q=p.intersection(shapely.buffer(b,5))
            if q.area>40: out.append((q,b.bounds))
    return out
def one(a):
    p,b,src=a; out=[]
    try: k,(im,ox,oy)=detect(p,src,.68)
    except Exception as e: return [('bad',repr(e))]
    if not k: return out
    g=im.mean(-1)
    for x,y,deg,v in k:
        M=cv2.getRotationMatrix2D((x-ox,y-oy),deg,1.); w,h=5,13; M[0,2]+=w/2-(x-ox); M[1,2]+=h/2-(y-oy); c=cv2.warpAffine(im,M,(w,h),borderMode=cv2.BORDER_REPLICATE).reshape(-1,3).astype(float)
        c=c[np.argsort(c.mean(1))][len(c)//4:]; c=np.median(c,0)[::-1]   # without the darkest part, which is glass
        n=int(13/MPP); M=cv2.getRotationMatrix2D((x-ox,y-oy),deg,1.); M[0,2]+=1.5-(x-ox); M[1,2]+=n/2-(y-oy); line=cv2.warpAffine(im,M,(3,n),borderMode=cv2.BORDER_REPLICATE).astype(float).mean(1); r=int(7.6/MPP); long=min((line[q:q+r].std(0).max() if line[q:q+r].mean()>105 else 99) for q in range(0,n-r,2))<13
        lon=x/256/N*360-180; lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*y/256/N)))); X,Y=(lon+73.95)*84478,(lat-40.73)*111049
        if b and not (b[0]<=X<b[2] and b[1]<=Y<b[3]): continue
        out.append((X,Y,math.radians(90-deg)%math.pi,v,*c,long))
    return out


def flat(shapes): return [p for s in shapes for p in shapely.get_parts(shapely.make_valid(shapely.transform(s,lambda c:np.c_[(c[:,0]+73.95)*84478,(c[:,1]-40.73)*111049]))) if p.geom_type=='Polygon' and p.area>300 and p.buffer(-2.5).area>60]
def city(work):
    f=work+'/lots.geojson'
    if not os.path.exists(f): urllib.request.urlretrieve('https://data.cityofnewyork.us/resource/7cgt-uhhz.geojson?$limit=60000',f)
    return flat(shapely.from_geojson(open(f).read()).geoms)
def jersey(work,site):
    """parking lots on OpenStreetMap, in the squares of New Jersey whose streets we have"""
    import osmium
    f=work+'/ny.osm.pbf'; found=[]; wkb=osmium.geom.WKBFactory()
    if not os.path.exists(f): urllib.request.urlretrieve('https://download.bbbike.org/osm/bbbike/NewYork/NewYork.osm.pbf',f)
    class Read(osmium.SimpleHandler):
        def area(self,a):
            if a.tags.get('amenity')=='parking' and a.tags.get('parking','surface') in ('surface','yes') or a.tags.get('landuse')=='vehicle_storage':
                try: found.append(shapely.from_wkb(bytes.fromhex(wkb.create_multipolygon(a))))
                except RuntimeError: pass   # an outline that does not close
    Read().apply_file(f,locations=True); index=json.load(open(site+'/index.json')); have=set(index['o'])|set(index['v'])|set(index['g']); near=shapely.STRtree(city(work)); out=[]
    for p in flat(found):
        x,y=p.centroid.coords[0]
        if x<-3500 and f'{int(x//2000)}_{int(y//2000)}' in have and not len(near.query(p,'intersects')): out.append(p)
    return out
def even(rgb):
    """Colours without the blue of the shade: for each brightness the most common tint counts as grey. Black paint, which the air makes a dark grey in the photo, is black again."""
    light=rgb.mean(1); steps=np.arange(0,256,12); at=[np.median((rgb-light[:,None])[(light>=s)&(light<s+24)],0) if ((light>=s)&(light<s+24)).sum()>50 else np.zeros(3) for s in steps]
    return np.clip((rgb-np.stack([np.interp(light,steps+12,[a[c] for a in at]) for c in range(3)],1)-45)*1.158+15,0,255)
def main(work,out,site=None):
    os.makedirs(work,exist_ok=True); src=work+('/nj19' if site else '/t19'); g=jersey(work,site) if site else city(work)
    want=set()
    for p,_ in (q for p in g for q in parts(p)): x0,y0,x1,y1=p.bounds; a,b=px(x0-4,y1+4); c,d=px(x1+4,y0-4); want|={(i,j) for i in range(int(a//256),int(c//256)+1) for j in range(int(b//256),int(d//256)+1)}
    subprocess.run([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','photo','tiles.py'),'nj' if site else 'nyc','19',src],input='\n'.join(f'{a},{b}' for a,b in sorted(want)),text=True,check=True)
    cv2.setNumThreads(1); t=time.time()
    with Pool() as pool: found=[q for r in pool.imap_unordered(one,[(*a,src) for p in g for a in parts(p)],chunksize=20) for q in r if q[0]!='bad']
    a=np.array(found); a=a[np.argsort(-a[:,3])]; P=shapely.points(a[:,0],a[:,1]); i,j=shapely.STRtree(P).query(P,'dwithin',distance=1.75); drop=np.zeros(len(a),bool)
    for q,r in sorted(zip(i,j)):
        if q<r and not drop[q]: drop[r]=True
    a=a[~drop]; P=shapely.points(a[:,0],a[:,1]); w=shapely.STRtree(P[a[:,7]>0]); near=lambda m: np.bincount(w.query(P,'dwithin',distance=m)[0],minlength=len(a)); a=a[(near(3.)==0)&(near(14.)<3)]
    a[:,4:7]=even(a[:,4:7]); np.savez_compressed(out,cars=a[:,:7].astype(np.float32)); print(len(a),'cars',round(time.time()-t),'s')


if __name__=='__main__': main(*sys.argv[1:4])
