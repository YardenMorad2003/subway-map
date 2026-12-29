"""Takes the trees out of site/data/t/ that stand on a sports ground: the land cover of 2017 put trees at the edge of courts, and some grounds are newer than it.      usage: python3 tools/trees/courts.py site/data
Asks NYC Open Data for the outlines of the parks' sports grounds of today. A tree goes when its trunk stands more than 1.5 m inside one. Needs numpy and shapely; safe to run again, and to be run again after new trees."""
import csv, io, json, os, sys, urllib.parse, urllib.request
import numpy as np, shapely
from shapely import wkt
from shapely.affinity import affine_transform
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from tight import felled, trees
site = sys.argv[1]; KX, KY, CELL = 84478, 111049, 2000; count = 0; csv.field_size_limit(10 ** 9)
q = urllib.parse.urlencode({'$select': 'multipolygon', '$where': "featurestatus='Active' and multipolygon is not null", '$limit': 50000, '$order': ':id'})
rows = csv.DictReader(io.StringIO(urllib.request.urlopen('https://data.cityofnewyork.us/resource/qnem-b8re.csv?' + q, timeout=120).read().decode()))
grounds = shapely.STRtree([p.buffer(-1.5) for r in rows for p in shapely.get_parts(shapely.make_valid(affine_transform(wkt.loads(r['multipolygon']), [KX, 0, 0, KY, 73.95 * KX, -40.73 * KY]))) if p.geom_type == 'Polygon' and p.area > 100])
for name in sorted(os.listdir(f'{site}/t')):
    all_ = json.load(open(f'{site}/t/{name}')); new = False
    for k in all_:
        i, j = map(int, k.split('_')); a, b, kind = felled(all_[k]); on = np.unique(grounds.query(shapely.points(i * CELL + a * CELL / 4096, j * CELL + b * CELL / 4096), predicate='within')[0])
        if len(on): count += len(on); stay = np.ones(len(a), bool); stay[on] = False; all_[k] = trees(a[stay], b[stay], kind[stay]); new = True
    if new: json.dump(all_, open(f'{site}/t/{name}', 'w'), separators=(',', ':'))
print(count, 'trees left the sports grounds')
