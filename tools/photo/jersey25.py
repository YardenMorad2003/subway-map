"""New Jersey's photo of 2025, 15 cm to a pixel, for the towns nearest the city: site/data/p/n/, squares of 125 m, which computers show from close by (site/js/earth-worker.js, `nj25`).
jersey25.py WORK site/data get | tone | lean | bake | list      in this order; needs numpy, opencv, pillow with AVIF, pyproj, shapely. 249 files of 210 MB pass through, 25 GB stay in WORK; about 25 minutes on four cores.
The state's files lie open on Amazon's servers (free for any use, credit asked: NJOIT, Office of GIS), but every pixel takes eight bytes there, too much for a visitor's line. So the squares are cut here, turned to the map's metres and packed small, about 2 MB a km2.
tone: the photo is darker in the shade and bluer than that of 2020, which shows further away; one curve for each colour, measured on places all over the area, brings it to the same tone.
list: writes which squares there are into p/index.json as its sixth entry: for each column [i, first j, how many, first j, how many ...]. Water squares are left out: 6,500 squares, 160 MB. Everything is measured, nothing made up. 
lean: tall houses lean in this photo too, though by a tenth of their height at most, a third of what they do in that of 2020. Measured with lean.py's own search (which has the how), for drawn houses of 22 m or more, together with their neighbours; bake then lays each roof on its outline. Squares that are there already are left as they are, unless named."""
import io, json, math, os, struct, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
import cv2, numpy as np, pyproj, shapely
from PIL import Image
from shapely.geometry import shape
WORK, SITE = sys.argv[1:3]; KX, KY, C, PX, QUALITY = 84478, 111049, 125, 820, 36; cv2.setNumThreads(1)
PLANE = pyproj.Transformer.from_crs(4326, 3424, always_xy=True); API = 'https://services2.arcgis.com/XVOqAjTOJ5P6ngMu/arcgis/rest/services/'
OLD = 'https://maps.nj.gov/arcgis/rest/services/Basemap/Orthos_Natural_2020_NJ_WM/MapServer/tile/%d/%d/%d'
TOWNS = {'HUDSON': ('Jersey City', 'Hoboken', 'Weehawken', 'Union City', 'West New York', 'Guttenberg', 'North Bergen', 'Bayonne'), 'BERGEN': ('Cliffside Park', 'Edgewater', 'Fairview', 'Fort Lee')}
def ask(layer, **q): return json.load(urllib.request.urlopen(API + layer + '/FeatureServer/0/query?' + urllib.parse.urlencode(q), timeout=60))['features']
def towns():
    f = WORK + '/towns.json'
    if not os.path.exists(f): json.dump(ask('NJ_Municipal_Boundaries_3424', where="COUNTY IN ('HUDSON','BERGEN')", outFields='NAME,COUNTY', outSR=4326, geometryPrecision=6, f='geojson'), open(f, 'w'))
    return shapely.union_all([shapely.transform(shape(t['geometry']), lambda c: np.c_[(c[:, 0] + 73.95) * KX, (c[:, 1] - 40.73) * KY]).buffer(0) for t in json.load(open(f)) if t['properties']['NAME'].startswith(TOWNS[t['properties']['COUNTY']])])
def squares():
    g = towns(); a, b, c, d = g.bounds; I, J = (v.ravel() for v in np.meshgrid(np.arange(a // C, c // C + 1), np.arange(-d // C, -b // C + 1))); shapely.prepare(g)
    return [(int(i), int(j)) for i, j in np.c_[I, J][shapely.intersects(g, shapely.box(I * C, -(J + 1) * C, (I + 1) * C, -J * C))]]
def plane(i, j, n=PX, s=C):
    """Where the pixels of a square lie in the state's own feet."""
    g = (np.arange(n) + .5) / n * s; X, Y = np.meshgrid(i * C + g, -j * C - g); return PLANE.transform(X / KX - 73.95, Y / KY + 40.73)
def grid(E, N): return {(int(e), int(n)) for e in (E.min() // 2500, E.max() // 2500) for n in (N.min() // 2500, N.max() // 2500)}
def fetch(a):
    (e, n), url = a; f = f'{WORK}/raw/{e}_{n}.npy'
    if os.path.exists(f): return
    for k in range(4):
        try: b = urllib.request.urlopen(url, timeout=120).read(); break
        except Exception as x: err = x
    else: return print('lost', url, err)
    o, = struct.unpack('<I', b[4:8]); m, = struct.unpack('<H', b[o:o + 2]); tag = {t: v for t, _, _, v in (struct.unpack('<HHII', b[o + 2 + 12 * k:o + 14 + 12 * k]) for k in range(m))}; assert tag[256] == tag[257] == 5000 and tag[259] == 1 and tag[322] == 256
    A = np.zeros((5120, 5120, 4), np.uint8)
    for k, p in enumerate(np.frombuffer(b, '<u4', 400, tag[324])): A[k // 20 * 256:k // 20 * 256 + 256, k % 20 * 256:k % 20 * 256 + 256] = (np.frombuffer(b, '<u2', 262144, p) >> 8).reshape(256, 256, 4)
    np.save(f + '.part.npy', A[:5000, :5000]); os.rename(f + '.part.npy', f)
def cut(E, N, res=.5):
    """The photo at these places: red, green, blue and near infrared, and where there is one."""
    out = np.zeros(E.shape + (4,), np.uint8); have = np.zeros(E.shape, bool)
    for e, n in grid(E, N):
        f = f'{WORK}/raw/{e}_{n}.npy'
        if not os.path.exists(f): continue
        A = np.load(f, mmap_mode='r'); u = (E - e * 2500) / res - .5; v = ((n + 1) * 2500 - N) / res - .5; here = (u >= -.5) & (u < 4999.5) & (v >= -.5) & (v < 4999.5)
        if not here.any(): continue
        a, c = max(int(u[here].min()) - 3, 0), max(int(v[here].min()) - 3, 0); P = np.array(A[c:int(v[here].max()) + 5, a:int(u[here].max()) + 5])
        q = cv2.remap(P, (u - a).astype('f4'), (v - c).astype('f4'), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); out[here] = q[here]; have |= here & (q[..., :3].max(-1) > 0)
    return out, have
def old(i, j, z=17):
    """The photo of 2020 for a square, 1.25 m to a pixel."""
    n = 100; g = (np.arange(n) + .5) / n * C; u = ((i * C + g) / KX - 73.95 + 180) / 360 * 2 ** z * 256; v = (1 - np.arcsinh(np.tan(np.radians((-j * C - g) / KY + 40.73))) / math.pi) / 2 * 2 ** z * 256
    a, b, c, d = int(u[0] // 256), int(u[-1] // 256), int(v[0] // 256), int(v[-1] // 256); im = np.concatenate([np.concatenate([cv2.imdecode(np.frombuffer(urllib.request.urlopen(OLD % (z, y, x), timeout=30).read(), np.uint8), 1)[..., ::-1] for x in range(a, b + 1)], 1) for y in range(c, d + 1)])
    X, Y = np.meshgrid(u - a * 256 - .5, v - c * 256 - .5); return cv2.remap(im, X.astype('f4'), Y.astype('f4'), cv2.INTER_LINEAR)
def seen(x0, y0, x1, y1):
    """For lean.py: this photo between two places of the map."""
    G = lean.G; X, Y = np.meshgrid(x0 + (np.arange(round((x1 - x0) / G)) + .5) * G, y1 - (np.arange(round((y1 - y0) / G)) + .5) * G); q, have = cut(*PLANE.transform(X / KX - 73.95, Y / KY + 40.73)); return q[..., :3] if have.mean() > .98 else None
def straight(q, i, j):
    """Lays the roofs of tall houses on their outlines."""
    for e, n, *p in ROOFS.get(f'{i}_{j}', ()):
        p = np.array(p).reshape(-1, 2); m = np.zeros((PX, PX), np.uint8); cv2.fillPoly(m, [np.round((p - (i * C, -j * C)) * (1, -1) / C * PX * 16).astype(np.int32)], 1, shift=4); a = np.where(m.any(0))[0]; b = np.where(m.any(1))[0]
        if not len(a): continue
        g = (np.arange(PX) + .5) / PX * C; X, Y = np.meshgrid(i * C + g[a[0]:a[-1] + 1] + e, -j * C - g[b[0]:b[-1] + 1] + n); r, have = cut(*PLANE.transform(X / KX - 73.95, Y / KY + 40.73)); k = have & (m[b[0]:b[-1] + 1, a[0]:a[-1] + 1] > 0); q[b[0]:b[-1] + 1, a[0]:a[-1] + 1][k] = r[k]
def bake(s):
    f = f'{SITE}/p/n/{s[0]}_{s[1]}.avif'
    if os.path.exists(f) and not sys.argv[4:]: return s, os.path.getsize(f)
    q, have = cut(*plane(*s)); water = (q[..., 3] < 90) & (q[..., 3] < .8 * q[..., 1])
    if have.mean() < .999 or water.mean() > .95: return s, 0
    straight(q, *s); im = np.stack([CURVE[k][q[..., k]] for k in range(3)], -1); Image.fromarray(im).save(f, 'AVIF', quality=QUALITY, speed=6, max_threads=1); return s, os.path.getsize(f)
if __name__ == '__main__':
    os.makedirs(WORK + '/raw', exist_ok=True); step = sys.argv[3]; S = squares() if step != 'list' else 0; f = WORK + '/tone.json'
    if step == 'get':
        need = set().union(*(grid(*plane(i, j, 2)) for i, j in S)); links = {}
        for k in range(0, 40000, 2000):
            r = ask('Grid_2025_ortho', where="1=1", outFields='AWS_2025_COG', outSR=3424, returnGeometry='true', resultOffset=k, resultRecordCount=2000, orderByFields='OBJECTID', f='json')
            for t in r: q = np.array(t['geometry']['rings'][0]).mean(0) if len(t['geometry']['rings'][0]) != 5 else np.array(t['geometry']['rings'][0])[:4].mean(0); links[int(q[0] // 2500), int(q[1] // 2500)] = t['attributes']['AWS_2025_COG']
            if len(r) < 2000: break
        jobs = [(k, links[k]) for k in sorted(need) if k in links]; print(len(S), 'squares', len(jobs), 'files,', len(need) - len(jobs), 'places without one', flush=True)
        with ThreadPoolExecutor(6) as t: list(t.map(fetch, jobs))
    if step == 'tone':
        a, b = [], []
        for i, j in S[::len(S) // 240]:
            q, have = cut(*plane(i, j, 100))
            if have.all(): a.append(cv2.blur(q[..., :3], (3, 3)).reshape(-1, 3)); b.append(cv2.blur(old(i, j), (3, 3)).reshape(-1, 3))
        a, b = np.concatenate(a), np.concatenate(b); p = np.r_[0, .5, 1, 2, 4, np.arange(7, 94, 3), 96, 98, 99, 99.5, 100]; out = []
        for k in range(3): x, y = np.percentile(a[:, k], p), np.percentile(b[:, k], p); x, n = np.unique(x, return_index=True); c = np.interp(np.arange(256), np.r_[0, x[1:-1], 255], np.r_[y[0] * .5, y[n][1:-1], 255]); out.append(np.clip(np.round(np.maximum.accumulate(cv2.GaussianBlur(c[None].astype('f4'), (0, 0), 4)[0])), 0, 255).astype(int).tolist())
        json.dump(out, open(f, 'w')); print('mean', a.mean(0).round(), 'to', b.mean(0).round(), [c[::32] for c in out])
    if step == 'lean':
        import lean; lean.patch, lean.HIGH, lean.FLY = seen, 22, 6000; near = set(S); B = [b for b in lean.buildings() if (int(b[1] // C), int(-b[2] // C)) in near]
        with Pool(4) as p: M = p.map(lean.tried, B, 4)
        B, M = [b for b, m in zip(B, M) if m is not None], np.array([m for m in M if m is not None]); lean.M, lean.P, lean.H = M, np.array([b[1:3] for b in B], float), np.array([b[3] for b in B]); A = lean.AT; out = {}; long = []
        for (name, x, y, h, L), m, (e, n, sure) in zip(B, M, lean.agreed(300)):
            a, b = (int(round((v + .5) * 100)) for v in (e, n)); a, b = max(a - 3, 0), max(b - 3, 0); w = m[a:a + 7, b:b + 7]; k = w.argmax(); v = np.array([A[a + k // w.shape[1]], A[b + k % w.shape[1]]])
            if sure < 1.5 or w.max() < 2 or np.hypot(*v) > .3: continue
            long.append(np.hypot(*v))
            for z, g in L[::-1]:
                for q in getattr(g, 'geoms', [g]):
                    if q.area < 25 or z * np.hypot(*v) < 1: continue
                    c = np.array(q.exterior.coords)[:-1]; (x0, y0), (x1, y1) = c.min(0), c.max(0)
                    for i in range(int(x0 // C), int(x1 // C) + 1):
                        for j in range(int(-y1 // C), int(-y0 // C) + 1): out.setdefault(f'{i}_{j}', []).append([round(float(t), 1) for t in (*(z * v), *c.ravel())])
        json.dump(out, open(WORK + '/lean.json', 'w')); print(len(B), 'tall houses,', len(long), 'sure, lean', np.median(long).round(3), 'of their height;', len(out), 'squares'); print(*out, file=open(WORK + '/lean-squares.txt', 'w'))
    if step == 'bake':
        CURVE = np.array(json.load(open(f)), np.uint8); g = WORK + '/lean.json'; ROOFS = json.load(open(g)) if os.path.exists(g) else {}; os.makedirs(SITE + '/p/n', exist_ok=True); part = sys.argv[4:] and [tuple(map(int, a.split('_'))) for a in sys.argv[4:]] or S
        with Pool(4) as p: r = [n for _, n in p.imap_unordered(bake, part, 16) if n]
        print(len(r), 'squares', sum(r) / 1e6, 'MB')
    if step == 'list':
        names = [tuple(map(int, n[:-5].split('_'))) for n in os.listdir(SITE + '/p/n')]; N = np.array(names); low = N.min(0) - 1; m = np.zeros(N.max(0) - low + 2, np.uint8); m[tuple((N - low).T)] = 1; _, at, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
        for i, j in names:   # single squares of sparkling water out in the bay
            if stats[at[i - low[0], j - low[1]], cv2.CC_STAT_AREA] < 40: os.remove(f'{SITE}/p/n/{i}_{j}.avif')
        rows = {}
        for n in sorted(tuple(map(int, n[:-5].split('_'))) for n in os.listdir(SITE + '/p/n')): rows.setdefault(n[0], []).append(n[1])
        out = []
        for i, v in sorted(rows.items()):
            r = [i]
            for j in v:
                if len(r) > 1 and r[-2] + r[-1] == j: r[-1] += 1
                else: r += [j, 1]
            out.append(r)
        g = SITE + '/p/index.json'; d = json.load(open(g)); d[5:] = [out]; json.dump(d, open(g, 'w'), separators=(',', ':')); print(sum(map(len, rows.values())), 'squares,', os.path.getsize(g), 'bytes')
