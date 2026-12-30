"""Makes the copy of the map for the Claude page, which allows 512 files and 256 MB.   claude_page.py site OUT

The finest photos stay out (the page shows the next level instead), distant photos are saved smaller, trees are thinned, and small files of buildings, streets, parks and street things are joined.
Last, all data are packed again as tightly as they go and written as denser text (tools/squeeze.py, tools/dense.mjs), which takes some minutes and frees about 12 percent.
"""
import json,os,shutil,subprocess,sys
import cv2,numpy as np
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); import squeeze,tight
site,out=sys.argv[1:3]; shutil.rmtree(out,ignore_errors=True); shutil.copytree(site,out,ignore=shutil.ignore_patterns('p','t')); D=out+'/data/'; S=site+'/data/'
load=lambda f:json.load(open(f)); size=lambda f:os.path.getsize(f)
def dump(f,v): os.makedirs(os.path.dirname(f),exist_ok=True); json.dump(v,open(f,'w'),separators=(',',':'))
index=load(D+'index.json'); index['joined']={}
for kind,small in (('m',600_000),('f',330_000),('g',450_000),('o',100_000),('l',300_000),('r',330_000)):
    todo=sorted((f for f in os.listdir(D+kind) if size(D+kind+'/'+f)<small),key=lambda f:[int(v)//4 for v in f[:-5].split('_')]); part={}; names=[]; total=0; n=0
    def close():
        global part,names,total,n
        if names: dump(f'{D}{kind}/s{n}.json',part); index['joined'].update({f'{kind}/{f}':f'{kind}/s{n}.json' for f in names}); n+=1
        part,names,total={},[],0
    for f in todo:
        if total+size(D+kind+'/'+f)>1_000_000: close()
        v=load(D+kind+'/'+f); assert all(k=='palette' and part[k]==v[k] for k in set(v)&set(part)); part.update(v); names.append(f); total+=size(D+kind+'/'+f); os.remove(D+kind+'/'+f)
    close()
dump(D+'index.json',index)
photos=load(S+'p/index.json'); photos[0]=[]; photos=photos[:5]
for i,q in ((1,50),(2,42)):
    os.makedirs(f'{D}p/{i}',exist_ok=True)
    for k in photos[i]: cv2.imwrite(f'{D}p/{i}/{k}.webp',cv2.imread(f'{S}p/{i}/{k}.webp'),[cv2.IMWRITE_WEBP_QUALITY,q])
for f in ('3','3s'): shutil.copyfile(S+f'p/{f}.webp',D+f'p/{f}.webp')
dump(D+'p/index.json',photos)
SHARE=float(os.environ.get('TREES','.4'))
def thin(v):
    x,y,kind=tight.felled(v); keep=np.arange(len(x))*SHARE%1<SHARE; return tight.trees(x[keep],y[keep],kind[keep])   # an even sample, because neighbours in the list are neighbours on the ground
for f in os.listdir(S+'t'): dump(D+'t/'+f,{k:thin(v) for k,v in load(S+'t/'+f).items()})
squeeze.run([D]); subprocess.run(['node',os.path.join(os.path.dirname(squeeze.__file__),'dense.mjs'),D],check=True)
files=[size(os.path.join(d,f)) for d,_,fs in os.walk(out) for f in fs]; print(len(files),'files',round(sum(files)/2**20,1),'MB; largest',round(max(files)/1e6,1),'MB'); print({k:round(sum(size(os.path.join(d,f)) for d,_,fs in os.walk(D+k) for f in fs)/1e6,1) for k in ('d','m','f','p','t','h')})
