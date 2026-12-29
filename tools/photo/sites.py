"""Houses that were finished after the city's last photo (spring 2024) lie under their own building site: the photo shows earth, boards and cranes on their roofs. This gives them a plain light roof.
sites.py site/data      after newer.py and pools.mjs; can be run again. Needs numpy, scipy, pandas (for missing.py), pillow and shapely.
Asks NYC Open Data for the outlines of what was built since 2022, keeps those that our map draws (d/ and icons.json), and looks at each in the city's photo of 2024: much brown, or no bright roof on a house of 2024, is a building site, and so is every house of 2025 or later.
Written to site/data/p/new.json with 96 (roof) and 95 (a strip of pavement around it) instead of a year; earth-worker.js paints those. Measured: the outlines, and which photos show a site. Made up: the look of the new roof."""
import bisect, csv, glob, io, json, math, os, statistics, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
import shapely
from shapely import wkt
from shapely.affinity import affine_transform
from shapely.geometry import box
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shapes')); from missing import Square
KX, KY, C, CELL, Z = 84478, 111049, 500, 2000, 19; place = [KX, 0, 0, KY, 73.95 * KX, -40.73 * KY]; site = sys.argv[1]; csv.field_size_limit(10 ** 9)
PHOTO = 'https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_2024/MapServer/tile/%d/%d/%d'

q = {'$select': 'the_geom,construction_year,bin', '$where': "construction_year>=2005 or (construction_year is null and (geom_source is null or geom_source='Other (Manual)'))", '$limit': 100000, '$order': ':id'}
rows = list(csv.DictReader(io.StringIO(urllib.request.urlopen('https://data.cityofnewyork.us/resource/5zhs-2jue.csv?' + urllib.parse.urlencode(q), timeout=120).read().decode()))); known = sorted((int(r['bin']), int(r['construction_year'])) for r in rows if r['construction_year'])
def built(r):
    """Many new ones have no year, but the city numbers its buildings one after another, so those with the nearest numbers tell, as in newer.py."""
    if r['construction_year']: return int(r['construction_year'])
    b = int(r['bin']); i = bisect.bisect(known, (b, 0)); near = [y for n, y in known[max(0, i - 20):i + 20] if n // 10 ** 6 == b // 10 ** 6]; return 2024 if not near or b % 10 ** 6 == 0 or statistics.median(near) > 2017 else 0
for r in rows: r['construction_year'] = built(r)
rows = [r for r in rows if r['construction_year'] >= 2022]
rows = [(wkt.loads(r['the_geom']), int(r['construction_year'])) for r in rows if r['the_geom']]; rows = [(g, affine_transform(g, place), y) for g, y in rows]; rows = [r for r in rows if r[1].area > 90]

# What the map draws there.
drawn, squares = [], {}
for g, m, y in rows:
    p = m.representative_point(); k = (math.floor(p.x / CELL), math.floor(p.y / CELL)); squares.setdefault(k, []).append(len(drawn)); drawn.append(False)
for f in glob.glob(f'{site}/d/*.json'):
    for k, text in json.load(open(f)).items():
        i, j = map(int, k.split('_')); those = squares.get((i, j), [])
        if not those: continue
        S, _ = Square(text).shapes((i * CELL, j * CELL)); tree = shapely.STRtree(S)
        for n in those: m = rows[n][1]; near = S[tree.query(m)]; drawn[n] = len(near) > 0 and shapely.union_all(shapely.intersection(near, m)).area > .35 * m.area
own = shapely.points([b[1:3] for b in json.load(open(f'{site}/icons.json'))['list']]); tree = shapely.STRtree(own); drawn = [d or len(tree.query(r[1].buffer(4), 'contains')) > 0 for d, r in zip(drawn, rows)]
rows = [r for r, d in zip(rows, drawn) if d]; print(len(drawn), 'new buildings,', len(rows), 'on the map')

N = 2 ** Z * 256; at = lambda lo, la: ((lo + 180) / 360 * N, (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * N); have = {}
def tile(k):
    if k not in have:
        for go in range(3):
            try: have[k] = Image.open(io.BytesIO(urllib.request.urlopen(PHOTO % (Z, k[1], k[0]), timeout=30).read())).convert('RGB'); break
            except Exception: have[k] = None
    return have[k]
def building(row):
    g, _, year = row
    if year > 2024: return True   # whatever the photo of spring 2024 shows there, it is not the finished roof
    a, b, c, d = g.bounds; x0, y0 = at(a, d); x1, y1 = at(c, b); im = Image.new('RGB', (math.ceil(x1 - x0) + 2, math.ceil(y1 - y0) + 2)); mask = Image.new('L', im.size); draw = ImageDraw.Draw(mask)
    for i in range(int(x0 // 256), int(x1 // 256) + 1):
        for j in range(int(y0 // 256), int(y1 // 256) + 1):
            t = tile((i, j))
            if t is None: return False
            im.paste(t, (round(i * 256 - x0), round(j * 256 - y0)))
    inner = g.buffer(-1e-5)
    for p in getattr(inner, 'geoms', [inner]):
        for n, r in enumerate([p.exterior, *p.interiors] if not p.is_empty else []): draw.polygon([(u - x0, v - y0) for u, v in (at(*c) for c in r.coords)], fill=0 if n else 255)
    v = np.asarray(im).astype(float)[np.asarray(mask) > 0]
    if len(v) < 40: return False
    L = v @ [.3, .59, .11]; warm = v[:, 0] - v[:, 2]; lit = L > 70
    if lit.mean() < .2: return False   # all in the shade: nobody can tell
    bright, brown = (L > 185).mean(), ((warm > 22) & lit & (L < 215)).mean(); return bool(brown > .2 and np.median(warm[lit]) >= 18 and (year > 2023 or bright < .4) or year == 2024 and bright < .2 and brown > .1)
with ThreadPoolExecutor(32) as pool: sites = list(pool.map(building, rows))

file = f'{site}/p/new.json'; out = {k: [s for s in v if s[0] not in (95, 96)] for k, v in json.load(open(file)).items()}; n = 0; roofs = [r[1] for r, s in zip(rows, sites) if s]; whole = shapely.union_all(roofs)
for code, shape in (95, shapely.union_all([g.buffer(5, join_style=2) for g in roofs])), (96, whole):
    for g in getattr(shape.simplify(.4), 'geoms', [shape]):
        a, b, c, d = g.bounds
        for i in range(math.floor(a / C), math.floor(c / C) + 1):
            for j in range(math.floor(-d / C), math.floor(-b / C) + 1):
                part = g.intersection(box(i * C, -(j + 1) * C, (i + 1) * C, -j * C))
                for p in getattr(part, 'geoms', [part]):
                    if p.geom_type == 'Polygon' and p.area > 4: out.setdefault(f'{i}_{j}', []).append([code] + [round(v) for x, y in p.exterior.coords[:-1] for v in (x - i * C, -y - j * C)]); n += 1
json.dump({k: v for k, v in out.items() if v}, open(file, 'w'), separators=(',', ':')); print(len(roofs), 'building sites covered,', n, 'shapes')
if len(sys.argv) > 2: json.dump([[round(g.centroid.x), round(g.centroid.y), round(g.area)] for g in sorted(roofs, key=lambda g: -g.area)], open(sys.argv[2], 'w'))
