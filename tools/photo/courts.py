"""Sports grounds that were rebuilt after the city's photo of 2016: a court then grey and now blue, a field then dust or asphalt and now artificial grass. They get the photo of 2022 or 2024.
courts.py WORK site/data      after newer.py, pools.mjs and sites.py; can be run again. WORK keeps the photo's tiles (about 90 MB). Needs numpy, opencv and shapely; a minute.
Asks NYC Open Data for the outlines of the parks' sports grounds of today, and looks at each in the photos of 2016, 2022 and 2024, brought to the same tone. A ground is new when a later photo shows clearly more green or paint than that of 2016, isn't
under construction there and doesn't lie in the shade of a house. Written to site/data/p/new.json like the shapes of newer.py, with 4 m around each ground, so that courts side by side become one shape. All measured."""
import collections, csv, io, json, math, os, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
import cv2, numpy as np, shapely
from shapely import wkt
from shapely.affinity import affine_transform
WORK, SITE = sys.argv[1:3]; KX, KY, C, N = 84478, 111049, 500, 2 ** 17 * 256; place = [KX, 0, 0, KY, 73.95 * KX, -40.73 * KY]; csv.field_size_limit(10 ** 9); cv2.setNumThreads(1)
PHOTO = 'https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_20%d/MapServer/tile/17/%d/%d'
TONE = {16: (1.054, 0, 1.061, 0, .99, 0), 22: (1.07, -20, 1.11, -28, 1.117, -36), 24: (.896, 19, .935, 18, 1.013, -1)}   # as in earth-worker.js
def pixel(x, y): return (x / KX - 73.95 + 180) / 360 * N, (1 - math.asinh(math.tan(math.radians(y / KY + 40.73))) / math.pi) / 2 * N
def around(g): a, b, c, d = g.bounds; u, v = pixel(a, d); w, z = pixel(c, b); return int(u), int(v), int(w) + 1, int(z) + 1
def tile(a):
    y, i, j = a; f = f'{WORK}/{y}_{i}_{j}'
    if os.path.exists(f): return
    try: b = urllib.request.urlopen(PHOTO % (y, j, i), timeout=20).read()
    except Exception: b = b''
    open(f, 'wb').write(b)
def grounds():
    q = urllib.parse.urlencode({'$select': 'multipolygon,surface_type,primary_sport', '$where': "featurestatus='Active' and multipolygon is not null", '$limit': 50000, '$order': ':id'})
    for r in csv.DictReader(io.StringIO(urllib.request.urlopen('https://data.cityofnewyork.us/resource/qnem-b8re.csv?' + q, timeout=120).read().decode())):
        for p in shapely.get_parts(shapely.make_valid(affine_transform(wkt.loads(r['multipolygon']), place))):
            if p.geom_type == 'Polygon' and p.area > 150: yield p, 'Synthetic' in r['surface_type']
def later(a):
    """22 or 24, when that photo shows this ground as new; else 0."""
    g, turf = a; u0, v0, u1, v1 = around(g); W, H = u1 - u0, v1 - v0; m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round([(px - u0, py - v0) for px, py in (pixel(*e) for e in g.exterior.coords)]).astype(np.int32)], 1); m = m > 0; look = {}
    if m.sum() < 60: return 0
    for y, t in TONE.items():
        im = np.zeros((H, W, 3), np.uint8)
        for i in range(u0 // 256, (u1 - 1) // 256 + 1):
            for j in range(v0 // 256, (v1 - 1) // 256 + 1):
                s = cv2.imread(f'{WORK}/{y}_{i}_{j}')
                if s is None: return 0
                p, q = i * 256 - u0, j * 256 - v0; a, b, c, d = max(p, 0), min(p + 256, W), max(q, 0), min(q + 256, H); im[c:d, a:b] = s[c - q:d - q, a - p:b - p, ::-1]
        V = (cv2.GaussianBlur(im.astype(np.float32), (0, 0), 1.) * np.float32(t[::2]) + np.float32(t[1::2]))[m]; L = np.maximum(V @ np.float32([.3, .59, .11]), 8); c = np.stack([V[:, 0] - V[:, 1], V[:, 2] - V[:, 1]], 1) / (L[:, None] + 25); s = np.hypot(*c.T)
        look[y] = L, c, min(1, (c[:, 0] < -.10).mean() * (L.mean() > 62) + (s > .32).mean()), ((c[:, 0] > .02) & (c[:, 1] < -.12) & (s < .32)).mean()   # brightness, colour, how much of it is green or painted, how much is earth
    old = look[16]; ok = {y: look[y][2] > .25 and look[y][3] < .45 and look[y][0].mean() > 76 and ((look[y][0] < .58 * old[0]) | (look[y][0] < 52)).mean() < .15 for y in (22, 24)}
    y = 24 if ok[24] and not (ok[22] and look[22][2] > look[24][2] + .3) else 22 if ok[22] else 0
    if not y: return 0
    new = (np.hypot(*(look[y][1] - old[1]).T) > .16).mean(); return y if look[y][2] - old[2] > .25 and new > .25 or turf and new > .6 else 0
if __name__ == '__main__':
    os.makedirs(WORK, exist_ok=True); G = list(grounds()); want = set()
    for g, _ in G: u0, v0, u1, v1 = around(g); want |= {(y, i, j) for y in TONE for i in range(u0 // 256, (u1 - 1) // 256 + 1) for j in range(v0 // 256, (v1 - 1) // 256 + 1)}
    with ThreadPoolExecutor(32) as t: list(t.map(tile, want))
    with Pool(4) as p: Y = p.map(later, G, 16)
    f = SITE + '/p/new.json'; out = json.load(open(f)); n = 0; know = {k: {json.dumps(q) for q in l} for k, l in out.items()}
    for y in (22, 24):
        whole = shapely.union_all([g.buffer(6, join_style=2) for (g, _), k in zip(G, Y) if k == y]).buffer(-2, join_style=2).simplify(.6)
        for g in shapely.get_parts(whole):
            a, b, c, d = g.bounds
            for i in range(math.floor(a / C), math.floor(c / C) + 1):
                for j in range(math.floor(-d / C), math.floor(-b / C) + 1):
                    for p in shapely.get_parts(shapely.Polygon(g.exterior).intersection(shapely.box(i * C, -(j + 1) * C, (i + 1) * C, -j * C))):
                        if p.geom_type != 'Polygon' or p.area < 4: continue
                        k = f'{i}_{j}'; q = [y] + [round(v) for e, s in p.exterior.coords[:-1] for v in (e - i * C, -s - j * C)]
                        if json.dumps(q) not in know.get(k, ()): l = out.setdefault(k, []); l.insert(next((e for e, o in enumerate(l) if o[0] > 90), len(l)), q); n += 1   # below what is painted
    json.dump(out, open(f, 'w'), separators=(',', ':')); print(len(G), 'grounds,', Y.count(22), 'from 2022,', Y.count(24), 'from 2024;', n, 'shapes,', os.path.getsize(f), 'bytes')
