"""Downloads the city's part of one of Overture Maps' themes.

usage: python3 tools/streets/overture.py theme=base/type=infrastructure/ COLUMNS,WITH,COMMAS OUT.pkl      (needs pyarrow and shapely)
"""
import sys, io, os, collections, pickle; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'metro'))
import fetch_buildings as F, pyarrow.parquet as pq, urllib.request, urllib.parse, re, shapely
from concurrent.futures import ThreadPoolExecutor
def keys(prefix):
    out=[]; tok=None
    while True:
        u=F.HOST+'?list-type=2&prefix='+urllib.parse.quote(f'release/{F.RELEASE}/{prefix}')+(('&continuation-token='+urllib.parse.quote(tok)) if tok else '')
        s=urllib.request.urlopen(u,timeout=60).read().decode(); out+=[(k,int(n)) for k,n in re.findall(r'<Key>([^<]*)</Key>.*?<Size>(\d+)</Size>',s,re.S) if k.endswith('.parquet')]
        m=re.search(r'<NextContinuationToken>([^<]*)',s)
        if not m: return out
        tok=m[1]
def groups(k,n):
    f=pq.ParquetFile(io.BufferedReader(F.Remote(k,n),1<<20)); md=f.metadata; W,S,E,N=F.CITY; hit=[]
    names={md.row_group(0).column(i).path_in_schema:i for i in range(md.num_columns)} if md.num_row_groups else {}
    for g in range(md.num_row_groups):
        r=md.row_group(g); st=lambda c: r.column(names['bbox.'+c]).statistics
        if st('xmin').min<=E and st('xmax').max>=W and st('ymin').min<=N and st('ymax').max>=S: hit.append(g)
    return f,hit
if __name__=='__main__':
    kind,cols,out=sys.argv[1],sys.argv[2].split(','),sys.argv[3]
    ks=keys(kind); print(len(ks),'files')
    with ThreadPoolExecutor(24) as ex: gs=list(ex.map(lambda a:(a,groups(*a)[1]),ks))
    todo=[(k,g) for k,hit in gs for g in hit]; print(len(todo),'groups')
    def get(a):
        (k,n),g=a; f=pq.ParquetFile(io.BufferedReader(F.Remote(k,n),1<<22)); return f.read_row_group(g,columns=cols).to_pylist()
    with ThreadPoolExecutor(8) as ex: rows=[r for part in ex.map(get,todo) for r in part]
    W,S,E,N=F.CITY; rows=[r for r in rows if r['bbox']['xmin']<=E and r['bbox']['xmax']>=W and r['bbox']['ymin']<=N and r['bbox']['ymax']>=S]
    pickle.dump(rows,open(out,'wb')); print(len(rows)); print(collections.Counter((r.get('subtype'),r.get('class'),r.get('subclass')) for r in rows).most_common(60))
