"""Land cover classes per 2 km cell at 2048 px (rows from the north)."""
import numpy as np,rasterio,shapely,sys,os
from rasterio.warp import reproject,Resampling
from rasterio.transform import Affine
from concurrent.futures import ProcessPoolExecutor
from lib import KX,KY,LO,LA,WORK
P=WORK + '/lc/Land_Cover/NYC_2017_LiDAR_LandCover.img'
M=128  # margin
def one(c):
    i,j=c; r=2000/2048; q=rasterio.open(P,overview_level=1); n=2048+2*M
    t=Affine(r/KX,0,LO+(i*2000-M*r)/KX,0,-r/KY,LA+((j+1)*2000+M*r)/KY); out=np.zeros((n,n),np.uint8)
    # the window of the source that covers the cell
    from rasterio.warp import transform_bounds; b=transform_bounds('EPSG:4326',q.crs,t.c,t.f+t.e*n,t.c+t.a*n,t.f); w=q.window(*b).round_offsets().round_lengths()
    a=q.read(1,window=w,boundless=False) if w.col_off<q.width and w.row_off<q.height and w.col_off+w.width>0 and w.row_off+w.height>0 else None
    if a is None: return
    w2=w.intersection(rasterio.windows.Window(0,0,q.width,q.height)); a=q.read(1,window=w2)
    reproject(a,out,src_transform=q.window_transform(w2),src_crs=q.crs,dst_transform=t,dst_crs='EPSG:4326',resampling=Resampling.nearest,src_nodata=0,dst_nodata=0)
    np.save(f'{WORK}/cls/{i}_{j}.npy',out)
if __name__=='__main__':
    nyc=shapely.from_wkb(open(WORK + '/nyc.wkb','rb').read()); shapely.prepare(nyc); x0,y0,x1,y1=[int(v//2000) for v in nyc.bounds]
    C=[(i,j) for i in range(x0,x1+1) for j in range(y0,y1+1) if nyc.intersects(shapely.box(i*2000,j*2000,i*2000+2000,j*2000+2000))]
    if len(sys.argv)>1: C=[tuple(map(int,a.split(','))) for a in sys.argv[1:]]
    with ProcessPoolExecutor(4) as p: list(p.map(one,C))
    print(len(C),'cells'); open(WORK + '/cells.txt','w').write('\n'.join(f'{i},{j}' for i,j in C)) if len(sys.argv)==1 else 0
