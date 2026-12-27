import numpy as np,cv2
W=np.array([.3,.59,.11],np.float32)
# What grey asphalt looks like in the photos at each brightness: in shadow it is lit by blue sky, in sun it is slightly warm.
GREY=np.array([[0,0,7,40],[15,1,20,51],[28,11,31,61],[42,29,44,69],[57,48,57,78],[72,67,72,87],[90,90,90,97],[115,119,115,116],[148,151,145,140],[185,193,186,178],[255,255,250,244]],np.float32)
GREY[:,1:]*=(GREY[:,:1]/np.maximum(GREY[:,1:]@W,1)[:,None])
def guided(p,r,eps):
    k=(2*r+1,2*r+1); b=lambda v:cv2.blur(v,k,borderType=cv2.BORDER_REFLECT); m=b(p); v=b(p*p)-m*m; a=v/(v+eps); return b(a)*p+b(m-a*m)
def soft(mask,s): return cv2.GaussianBlur(mask.astype(np.float32),(0,0),s)
def neutral(f):
    """The colour without the tint of the light, 1 = grey."""
    L=f@W; lut=np.stack([np.interp(np.arange(256),GREY[:,0],GREY[:,k]) for k in (1,2,3)],1).astype(np.float32); n=lut[np.clip(L,0,255).astype(np.uint8)]
    return (f+14)/(n+14),L
def grade(rgb,cls=None,roof=0.,lift=.34):
    """Evens out the photo's own shadows, and gives leafless trees and winter grass their summer green."""
    f=rgb.astype(np.float32); c,L=neutral(f); g=np.log(np.maximum(L-9,5)); base=guided(g,14,.05); det=g-base; T=np.log(118.)
    dark=np.clip((np.log(62.)-base)/.8,0,1); keep=lift+.1*(roof>.5)
    nb=np.where(base<T,T+(base-T)*keep,T+(base-T)*.8); lo=np.log(74.); nb=lo+np.logaddexp(0,(nb-lo)*4)/4; out=np.exp(nb+det*(1-.4*dark))/255
    c=1+(c-1)*(1.35-1.05*dark[...,None]); o=out[...,None]*c*np.array([1.10,1.105,1.05],np.float32)
    if cls is not None:
        can=soft(cls==1,1.2)*(1-roof*.85); gr=soft(cls==2,1.2)*(1-roof)
        ex=np.clip((c[...,1]-np.maximum(c[...,0],c[...,2]))*5,0,1)   # evergreen, or green already: keep more of its own colour
        n=np.random.default_rng(1).normal(size=(L.shape[0]//6+2,L.shape[1]//6+2)).astype(np.float32); n=cv2.resize(cv2.GaussianBlur(n,(0,0),.9),L.shape[::-1],interpolation=cv2.INTER_CUBIC)
        tree=np.array([.87,1.08,.70],np.float32)*(1+n[...,None]*np.array([.10,.02,.04],np.float32)); lawn=np.array([.93,1.07,.71],np.float32)*(1+n[...,None]*np.array([.06,.0,.03],np.float32))
        tl=np.clip(.305*np.exp(det*1.0)*(1+.16*n),.09,.55); gl=np.clip(.455*np.exp(det*.7+(base-T)*.12),.1,.7)
        k=(can*(.90-.3*ex))[...,None]; o=o*(1-k)+tl[...,None]*tree*k
        k=(gr*(.70-.4*ex))[...,None]; o=o*(1-k)+gl[...,None]*lawn*k
        w=soft(cls==4,1.)[...,None]*(1-np.asarray(roof,np.float32)[...,None] if np.ndim(roof) else 1); o=o*(1-w)+np.array([.27,.36,.39],np.float32)*(1+.25*np.clip(det,-1,1)[...,None])*w
    o=np.clip(o,0,1.4); o=np.where(o>.78,.78+(o-.78)*.55,o)
    return np.clip(o*255,0,255).astype(np.uint8)
