"""Houses torn down since the city's photo of 2016, which computers show from close by: their roofs lay flat on the ground of what is an empty lot today. Large lots get the photo of 2024 (code 24, as in newer.py), small ones and those that the list dates 2022 or later plain gravel (one in six of the houses of 2022 and 2023 still stands in the photo of spring 2024) (code 94; earth-worker.js paints it).
Houses the map still draws on these lots go, too, also those torn down since 2013.
gone.py site/data      after newer.py, pools.mjs, sites.py and tools/icons/ghosts.py, before tools/signs/move.py and tools/fronts/prune.mjs; can be run again. Needs numpy, shapely, pandas and node.
Asks NYC Open Data for the outlines of torn down buildings (ipkp-snf6) and of those that stand today (5zhs-2jue), and keeps what is empty now. Written into site/data/p/new.json. Measured: the outlines and years. Made up: the gravel."""
import csv, io, json, math, os, subprocess, sys, tempfile, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import shapely
from shapely.affinity import affine_transform
from shapely.geometry import Polygon, box, shape
ICONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'icons'); sys.path.insert(0, ICONS); from clear import far, near
KX, KY, C = 84478, 111049, 500; place = [KX, 0, 0, KY, 73.95 * KX, -40.73 * KY]; site = sys.argv[1]; file = f'{site}/p/new.json'


def ask(name, **q):
    for go in range(4):   # the city's server now and then breaks off in the middle
        try: b = urllib.request.urlopen(f'https://data.cityofnewyork.us/resource/{name}.geojson?' + urllib.parse.urlencode({'$' + k: v for k, v in q.items()}), timeout=170).read(); break
        except Exception:
            if go == 3: raise
    return [f for f in json.loads(b)['features'] if f['geometry']]


def there(f): g = affine_transform(shape(f['geometry']), place); return g if g.is_valid else g.buffer(0)


old = [(there(f), int(f['properties']['demolition_year'])) for f in ask('ipkp-snf6', select='the_geom,demolition_year', where="demolition_year between '2013' and '2030' and shape_area > 60", limit=60000, order=':id')]   # the city measures these areas on the web's map projection, 1.74 to a square metre, so this is 35 m2. Until December 30, 2026 it said 860, taken for square feet: 18,000 houses under 495 m2 were never looked at, and 3,100 of them still stood on the map
def today(k):
    """A part of the city's outlines of today as text, which shapely reads all at once: a fifth of the time that one by one took."""
    for go in range(4):
        try: b = urllib.request.urlopen('https://data.cityofnewyork.us/resource/5zhs-2jue.csv?' + urllib.parse.urlencode({'$select': 'the_geom', '$limit': 100000, '$offset': 100000 * k, '$order': ':id'}), timeout=170).read().decode(); break
        except Exception:
            if go == 3: raise
    return shapely.make_valid(shapely.transform(shapely.from_wkt(np.array([r[0] for r in csv.reader(io.StringIO(b)) if r and r[0][:5] == 'MULTI'], object)), lambda p: (p + (73.95, -40.73)) * (KX, KY)))


csv.field_size_limit(10 ** 9)
with ThreadPoolExecutor(4) as pool: now = np.concatenate(list(pool.map(today, range(12))))
print(len(old), 'torn down,', len(now), 'stand today'); new = json.load(open(file)); new = {k: [s for s in v if s[0] != 94 and not (s[0] == 24 and s[-1] == s[-3] and s[-2] == s[-4])] for k, v in new.items()}   # ours end with the same corner twice, so that they can be told from those of newer.py
done = [Polygon([(int(k.split('_')[0]) * C + s[n], -int(k.split('_')[1]) * C - s[n + 1]) for n in range(1, len(s), 2)]).buffer(0) for k, v in new.items() for s in v if len(s) > 6 and s[0] != 93]   # 93: a roof with a tone of its own, from tools/roofs/smudge.py
stand = shapely.STRtree([*now, *done]); all_ = stand.geometries; here = shapely.STRtree(now); by, away = {}, []
drawn = shapely.STRtree(shapely.points([b[1:3] for b in json.load(open(f'{site}/icons.json'))['list']]))   # by hand, after a look at the place: those stay
for g, year in old:
    if len(drawn.query(g.buffer(5), 'contains')): continue
    others = all_[stand.query(g, 'intersects')]; rest = g.difference(shapely.union_all(shapely.buffer(others, .6))).buffer(-1.2).buffer(1.2) if len(others) else g
    for p in getattr(rest, 'geoms', [rest]) if year > 2015 else ():   # what went before is not in the photo, only on the map, whose shapes are of 2014
        if p.area > 80 and p.area > .3 * g.area: by.setdefault(24 if year < 2022 else 94, []).append(p)
    built = now[here.query(g, 'intersects')]   # only houses count here: a lot that has the newer photo already is empty all the same
    left = g.difference(shapely.union_all(built)) if len(built) else g
    if left.area > .6 * g.area: away.append(left.buffer(1.5, join_style='mitre').difference(shapely.union_all(built)) if len(built) else g.buffer(1.5, join_style='mitre'))   # what was built on a part of the lot stays
lots = {code: [Polygon(p.exterior) for p in shapely.get_parts(shapely.union_all(shapely.buffer(v, 1.6, join_style='mitre')).simplify(.8))] for code, v in by.items()}; print({k: len(v) for k, v in lots.items()}); n = 0
for code, shapes in lots.items():
    for g in shapes:
        kind = 24 if code == 24 and g.area > 260 else 94; a, b, c, d = g.bounds
        for i in range(math.floor(a / C), math.floor(c / C) + 1):
            for j in range(math.floor(-d / C), math.floor(-b / C) + 1):
                part = g.intersection(box(i * C, -(j + 1) * C, (i + 1) * C, -j * C))
                for p in getattr(part, 'geoms', [part]):
                    if p.geom_type != 'Polygon' or p.area < 4: continue
                    q = [round(v) for x, y in p.exterior.coords[:-1] for v in (x - i * C, -y - j * C)]; new.setdefault(f'{i}_{j}', []).append([kind, *q, *q[-2:]]); n += 1
json.dump({k: v for k, v in new.items() if v}, open(file, 'w'), separators=(',', ':')); print(n, 'shapes,', round(sum(g.area for v in lots.values() for g in v) / 1e4, 1), 'ha')
marks = np.array(away); places = near(site, marks)
if places:
    with tempfile.NamedTemporaryFile('w', suffix='.json') as t: json.dump(places, t); t.flush(); subprocess.run(['node', f'{ICONS}/../places/clear.mjs', site, t.name], check=True, stdout=subprocess.DEVNULL)
print(len(places), 'houses taken out of d/,', len(near(site, marks)), 'left there,', far(site, marks, 'm'), 'out of m/,', far(site, marks, 'f'), 'out of f/')
if len(sys.argv) > 2: json.dump(sorted(([round(g.area), round(g.centroid.x), round(g.centroid.y), code] for code, v in lots.items() for g in v), reverse=True), open(sys.argv[2], 'w'))
