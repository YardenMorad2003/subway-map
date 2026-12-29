"""What was built after the city's photo of 2016, which computers show from close by (site/js/earth-worker.js): there the photo of 2022 or 2024 is laid over it.   newer.py site/data/p/new.json site/data/p/tall.json
Asks NYC Open Data for the building footprints of 2016 to 2025. Written: {"cell": [[22 or 24, x, y, x, y, ...], ...]}, cells of 500 m, places in metres east and south of the cell's north-west corner.
The second file says how high the highest roof is in every 62.5 m, so that earth.js knows which roofs stand near the camera: {"cell": 64 characters, row by row from the north-west}, code 40 + metres / 5. Needs shapely."""
import bisect, collections, csv, io, json, math, statistics, sys, urllib.parse, urllib.request
from shapely import wkt
from shapely.affinity import affine_transform
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
KX, KY, C = 84478, 111049, 500
place = [KX, 0, 0, KY, 73.95 * KX, -40.73 * KY]
# Grounds that changed as a whole, by eye: a middle (lat, lon), half the width and height in metres, how far it is turned.
GROUNDS = {22: [(40.7533, -74.0023, 150, 170, 29), (40.7523, -73.9988, 150, 110, 29), (40.7420, -74.0102, 70, 90, 0), (40.7143, -73.9674, 70, 330, 29), (40.7555, -73.9562, 110, 230, 35), (40.7408, -73.9612, 100, 240, 15), (40.6992, -73.9985, 130, 330, 35)],
           24: [(40.7718, -73.8672, 900, 520, -35), (40.7393, -74.0106, 90, 110, 0), (40.7108, -74.0122, 90, 130, 25),
                (40.7494, -73.8463, 270, 250, 0), (40.7567, -73.8416, 230, 190, 0), (40.6444, -74.0747, 175, 220, 0), (40.5740, -73.9808, 200, 150, 0), (40.6329, -74.1908, 800, 105, 34),
                (40.7259, -73.9300, 400, 95, -45), (40.6282, -74.0738, 70, 400, 0)]}   # the US Open's grounds, Willets Point, Empire Outlets, Coney Island's rides, below the new Goethals and Kosciuszko bridges, Stapleton's shore

GROUNDS[22] += [(40.75118, -73.96649, 62, 62, 28), (40.70578, -74.00185, 75, 85, -37)]   # building sites in 2016: the United Nations' lawn, South Street Seaport's piers


def turned(la, lo, w, h, a):
    x, y, a = (lo + 73.95) * KX, (la - 40.73) * KY, math.radians(a); c, s = math.cos(a), math.sin(a)
    return Polygon([(x + u * c + v * s, y - u * s + v * c) for u, v in ((-w, -h), (w, -h), (w, h), (-w, h))])


q = {'$select': 'the_geom,construction_year,bin', '$where': "construction_year between 2005 and 2025 or (construction_year is null and geom_source='Other (Manual)')", '$limit': 100000, '$order': ':id'}
rows = csv.DictReader(io.StringIO(urllib.request.urlopen('https://data.cityofnewyork.us/resource/5zhs-2jue.csv?' + urllib.parse.urlencode(q), timeout=120).read().decode())); csv.field_size_limit(10 ** 9)
found = {22: [turned(*g) for g in GROUNDS[22]], 24: [turned(*g) for g in GROUNDS[24]]}
rows = list(rows); known = sorted((int(r['bin']), int(r['construction_year'])) for r in rows if r['construction_year']); bins = [b for b, _ in known]
def year(r):
    """When it was built. A thousand new ones have no year, but the city numbers its buildings one after another, so those with the nearest numbers tell."""
    if r['construction_year']: return int(r['construction_year'])
    b = int(r['bin']); i = bisect.bisect(bins, b); near = [y for n, y in known[max(0, i - 20):i + 20] if n // 10 ** 6 == b // 10 ** 6]; y = statistics.median(near) if near and b % 10 ** 6 else 0
    return y if y < 2016 or y > 2020 else 2021 if y > 2017 else 2016   # when in doubt the later photo, or it may show a building site


for r in rows:
    if year(r) < 2016: continue
    g = affine_transform(wkt.loads(r['the_geom']), place)
    if g.area > 180: found[24 if year(r) > 2020 else 22].append(g.buffer(min(9, 2 + math.sqrt(g.area) * .06), join_style=2))   # with some of the ground around it, which changed too
out = collections.defaultdict(list); n = 0
for year, shapes in found.items():
    whole = unary_union(shapes).simplify(1.5)
    for g in whole.geoms:
        g = Polygon(g.exterior); a, b, c, d = g.bounds
        for i in range(math.floor(a / C), math.floor(c / C) + 1):
            for j in range(math.floor(-d / C), math.floor(-b / C) + 1):
                part = g.intersection(box(i * C, -(j + 1) * C, (i + 1) * C, -j * C))
                for p in getattr(part, 'geoms', [part]):
                    if p.geom_type != 'Polygon' or p.area < 4: continue
                    out[f'{i}_{j}'].append([year] + [round(v) for x, y in p.exterior.coords[:-1] for v in (x - i * C, -y - j * C)]); n += 1
json.dump(out, open(sys.argv[1], 'w'), separators=(',', ':')); print(n, 'shapes in', len(out), 'cells')

S, high = 62.5, {}
q = {'$select': 'the_geom,height_roof', '$where': 'height_roof > 80', '$limit': 200000, '$order': ':id'}   # feet
for r in csv.DictReader(io.StringIO(urllib.request.urlopen('https://data.cityofnewyork.us/resource/5zhs-2jue.csv?' + urllib.parse.urlencode(q), timeout=300).read().decode())):
    g = affine_transform(wkt.loads(r['the_geom']), place); h = float(r['height_roof']) * .3048; a, b, c, d = g.bounds
    for i in range(math.floor(a / S), math.floor(c / S) + 1):
        for j in range(math.floor(-d / S), math.floor(-b / S) + 1):
            if g.intersects(box(i * S, -(j + 1) * S, (i + 1) * S, -j * S)): high[i, j] = max(high.get((i, j), 0), h)
rows = {}
for (i, j), h in high.items(): rows.setdefault(f'{i // 8}_{j // 8}', ['('] * 64)[j % 8 * 8 + i % 8] = chr(min(126, 40 + math.ceil(h / 5))).replace('\\', ']')
json.dump({k: ''.join(v) for k, v in rows.items()}, open(sys.argv[2], 'w'), separators=(',', ':')); print(len(high), 'places with a roof over 24 m')
