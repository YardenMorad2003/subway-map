"""Downloads map tiles into a folder: tiles.py nyc|usgs Z OUT < list of x,y"""
import sys,os,urllib.request,concurrent.futures as cf,time
kind,z,out=sys.argv[1:4];os.makedirs(out,exist_ok=True)
U={'nyc':'https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_2024/MapServer/tile/{z}/{y}/{x}','usgs':'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}','nj':'https://maps.nj.gov/arcgis/rest/services/Basemap/Orthos_Natural_2020_NJ_WM/MapServer/tile/{z}/{y}/{x}'}[kind]
todo=[tuple(map(int,l.split(','))) for l in sys.stdin if l.strip()]
def get(t):
    x,y=t;f=f'{out}/{x}_{y}.jpg'
    if os.path.exists(f): return 0
    for k in range(5):
        try:
            d=urllib.request.urlopen(U.format(z=z,x=x,y=y),timeout=40).read();open(f+'.t','wb').write(d);os.replace(f+'.t',f);return len(d)
        except urllib.error.HTTPError as e:
            if e.code==404: open(f,'wb').close();return 0
            time.sleep(1+k)
        except Exception: time.sleep(1+k)
    return -1
t0=time.time()
with cf.ThreadPoolExecutor(24) as p: r=list(p.map(get,todo))
print(kind,z,len(todo),'tiles',sum(v for v in r if v>0)//10**6,'MB failed',r.count(-1),round(time.time()-t0),'s')
