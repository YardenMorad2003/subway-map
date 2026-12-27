"""Shared by the scripts in this folder: the map's flat metres, web map tiles, and the working folder."""
import math
import os
import numpy as np
import cv2

WORK = os.environ.get('PHOTO_WORK', '/tmp/w')   # raw files and half-made pieces; needs about 45 GB free for the land cover
KX, KY, LO, LA = 84478, 111049, -73.95, 40.73


def tx(x,z): return (np.asarray(x)/KX+LO+180)/360*2**z
def ty(y,z): return (1-np.arcsinh(np.tan(np.radians(np.asarray(y)/KY+LA)))/math.pi)/2*2**z
def mosaic(folder,z,x0,y1,w,h,res):
    """Tiles in `folder` drawn onto a north-up grid whose top left corner is (x0, y1), res metres to a pixel. Returns (rgb, have)."""
    gx=tx(x0+(np.arange(w)+.5)*res,z)*256; gy=ty(y1-(np.arange(h)+.5)*res,z)*256
    a,b,c,d=int(gx[0]//256),int(gx[-1]//256),int(gy[0]//256),int(gy[-1]//256)
    im=np.zeros(((d-c+1)*256,(b-a+1)*256,3),np.uint8); ok=np.zeros(im.shape[:2],np.uint8)
    for i in range(a,b+1):
        for j in range(c,d+1):
            f=f'{folder}/{i}_{j}.jpg'
            if os.path.exists(f) and os.path.getsize(f)>0:
                t=cv2.imread(f,cv2.IMREAD_UNCHANGED)
                if t is None: continue
                o=np.full((256,256),255,np.uint8)
                if t.ndim==2: t=cv2.cvtColor(t,cv2.COLOR_GRAY2BGR)
                if t.shape[2]==4: o=t[:,:,3]; t=t[:,:,:3]
                o[(t.min(2)>252)]=0 if (t.min(2)>252).mean()>.5 else 255
                im[(j-c)*256:(j-c+1)*256,(i-a)*256:(i-a+1)*256]=t[:,:,::-1]; ok[(j-c)*256:(j-c+1)*256,(i-a)*256:(i-a+1)*256]=o
    mx=np.tile((gx-a*256-.5).astype(np.float32),(h,1)); my=np.tile((gy-c*256-.5).astype(np.float32)[:,None],(1,w))
    q=cv2.INTER_LINEAR; step=(gx[1]-gx[0])
    if step>1.6: k=int(round(step)); im=cv2.blur(im,(k,k))
    return cv2.remap(im,mx,my,q),cv2.remap(ok,mx,my,cv2.INTER_NEAREST)>127
