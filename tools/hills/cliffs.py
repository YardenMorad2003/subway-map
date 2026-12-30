#!/usr/bin/env python3
"""Cliffs, rock faces and high stone walls for site/js/cliffs.js: the true ground every 4 m wherever it is steep, from the federal 1 m heights (USGS 3DEP, public domain; the city 2013, New Jersey 2014, some gaps newer).

    pip install rasterio opencv-python-headless
    python3 tools/hills/cliffs.py site/data WORK [WALLS]        after heights.py; WORK is its folder (city.npy) and keeps what is read here, about 700 MB

site/data/cliffs.bin: a first line of JSON, {"side": metres of a square, "step": metres between two places, "tiles": [[i, j], ...], "from": [x, y] of square 0, 0}; then, deflated, for each square (side / step + 1) squared
heights to be ADDED to the ground of hills.bin, in steps of 25 cm, row after row from south to north, each less the one before (the row's first less the one below), all low bytes, then all high bytes; then for each place one byte:
what is steep there, 0 rock, 1 the columns of the Palisades, 2 a wall of stone blocks.
Measured: the heights. Worked out: where the ground is steep (over 39 degrees, at least 4 m high); around it the true ground eases into the smooth one over 26 m.
As in heights.py, cuttings and banks of roads and railways stay level, because the map has its roads on the ground."""
import json, math, os, sys, zlib
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np, rasterio
from rasterio.warp import transform
from rasterio.windows import Window
SITE, WORK = sys.argv[1:3]; WALLS = sys.argv[3] if len(sys.argv) > 3 else None
SIDE, STEP, READ, BLOCK, MORE = 128, 4, 2, 1024, 128; X0, Y0 = -27200, -27200
BASE = '/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/{0}/TIFF/{1}_{2}_{0}.tif'
SOURCES = [('NY_CMPG_2013', 'USGS_one_meter'), ('NJ_SdL5_2014', 'USGS_one_meter'), ('NJ_NE6County_B23', 'USGS_1M_18'), ('NY_SouthEast4County_A22', 'USGS_1M_18'), ('NY_LongIsland_A24', 'USGS_1M_18')]
PER = BLOCK // SIDE; STEEP, HIGH, FULL, EASE = .8, 4, 14, 26
smooth = lambda t: (t := np.clip(t, 0, 1)) * t * (3 - 2 * t); lon = lambda x: x / 84478 - 73.95; lat = lambda y: y / 111049 + 40.73

def coarse():
    """The city's ground as the map has it, from hills.bin."""
    f = open(os.path.join(SITE, 'hills.bin'), 'rb').read(); cut = f.index(b'\n'); x, y, step, w, h, per = json.loads(f[:cut])[0][:6]; d = np.frombuffer(zlib.decompress(f[cut + 1:], -15), np.uint8, 2 * w * h).reshape(2, h, w).astype(np.int32)
    v = (d[0] | d[1] << 8).astype(np.uint16).astype(np.int16).astype(np.int64); v[:, 0] = np.cumsum(v[:, 0]); return np.cumsum(v, 1).astype(np.float32) / per, x, y, step
G, GX, GY, GS = coarse()
def at(grid, x0, y0, step, X, Y): return cv2.remap(grid, ((X - x0) / step).astype(np.float32), ((Y - y0) / step).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

def fetch(x, y):
    """The true ground of a block, every 2 m."""
    kept = os.path.join(WORK, 'cliffs', f'{x}_{y}.npy')
    if os.path.exists(kept): return np.load(kept)
    n = (BLOCK + 2 * MORE) // READ + 1; e = np.arange(n) * READ - MORE; X, Y = np.meshgrid(x + e, y + e); xs, ys = X[[0, 0, -1, -1], [0, -1, 0, -1]], Y[[0, 0, -1, -1], [0, -1, 0, -1]]
    E, N = (np.array(v) for v in transform('EPSG:4326', 'EPSG:26918', lon(xs), lat(ys))); s, t = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n)); put = lambda v: (v[0] * (1 - s) + v[1] * s) * (1 - t) + (v[2] * (1 - s) + v[3] * s) * t; E, N = put(E), put(N); a = np.full((n, n), np.nan, np.float32)
    for name, head in SOURCES:
        for i in range(int(E.min() // 1e4), int(E.max() // 1e4) + 1):
            for j in range(int(N.min() // 1e4), int(N.max() // 1e4) + 1):
                if not np.isnan(a).any(): break
                try: d = rasterio.open(BASE.format(name, head, f'x{i}y{j + 1}'))
                except rasterio.errors.RasterioIOError: continue
                with d:
                    T = d.transform; u, v = (E - T.c) / T.a, (N - T.f) / T.e; c0, c1, r0, r1 = (int(q) for q in (max(0, u.min() - 4), min(d.width, u.max() + 4), max(0, v.min() - 4), min(d.height, v.max() + 4)))
                    if c0 >= c1 or r0 >= r1: continue
                    part = d.read(1, window=Window(c0, r0, c1 - c0, r1 - r0), out_shape=((r1 - r0) // READ, (c1 - c0) // READ)).astype(np.float32)
                part[~(part > -100)] = np.nan; got = cv2.remap(part, ((u - c0) / ((c1 - c0) / part.shape[1]) - .5).astype(np.float32), ((v - r0) / ((r1 - r0) / part.shape[0]) - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=np.nan); a = np.where(np.isnan(a), got, a)
    os.makedirs(os.path.dirname(kept), exist_ok=True); np.save(kept, a); return a

ten = np.load(os.path.join(WORK, 'city.npy')); gy, gx = np.gradient(ten, 10)
def level():
    """How much heights.py has levelled, metres."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)); ease = lambda d: smooth((d - 1.5) / 2); up = cv2.morphologyEx(ten, cv2.MORPH_CLOSE, k) - ten; a = ten + up * ease(up) * (ten > .5); down = a - cv2.morphologyEx(a, cv2.MORPH_OPEN, k); return np.abs(a - down * ease(down) - ten)
LEVEL = level(); steep = np.hypot(gx, gy) > .4

def pits(a):
    """Without the holes that trees on the edge of a cliff have left in the federal grid."""
    up = cv2.morphologyEx(a, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))); count, lab, st, _ = cv2.connectedComponentsWithStats((up - a > 3).astype(np.uint8)); hole = st[:, 4] < 60; hole[0] = False; return np.where(cv2.dilate(hole[lab].astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, up, a)

def lines():
    """The city's streets, and the walls that OpenStreetMap knows (WALLS: the pieces of Overture's `infrastructure`, fetched as in tools/lawns/fetch.sh)."""
    roads = [np.cumsum(np.array(r[2:], float).reshape(-1, 2), 0) / 10 for c in json.load(open(os.path.join(SITE, 'streets.json'))).values() for r in c if isinstance(r, list) and len(r) > 5]; walls = []
    if WALLS:
        import pickle, shapely
        for q in pickle.load(open(WALLS, 'rb')):
            if q['class'] in ('retaining_wall', 'wall', 'city_wall'): walls += [(np.array(shapely.get_coordinates(g)) + [73.95, -40.73]) * [84478, 111049] for g in shapely.get_parts(shapely.from_wkb(q['geometry']))]
    def cells(l):
        out = {}
        for p in l:
            if len(p) < 2: continue
            for u in range(int((p[:, 0].min() - X0 - MORE) // BLOCK), int((p[:, 0].max() - X0 + MORE) // BLOCK) + 1):
                for v in range(int((p[:, 1].min() - Y0 - MORE) // BLOCK), int((p[:, 1].max() - Y0 + MORE) // BLOCK) + 1): out.setdefault((u, v), []).append(p)
        return out
    return cells(roads), cells(walls)
ROADS, KNOWN = lines()
RIVER = np.array([[-27200, -13800], [-13000, -8600], [-6500, -8200], [-5300, 0], [-3600, 4500], [-200, 13500], [1100, 17500], [2100, 23200]], float)   # the state line, near enough
jersey = lambda X, Y: (X < np.interp(Y, RIVER[2:, 1], RIVER[2:, 0])) & (Y > np.interp(X, RIVER[:3, 0], RIVER[:3, 1]))

def kinds(a, m, x, y, X, Y):
    """0 rock, 1 the Palisades and the other lavas of New Jersey, 2 stone blocks: a wall that is mapped, or in the city what holds up a street that runs along its top."""
    n = a.shape[0]; b = ((x - X0) // BLOCK, (y - Y0) // BLOCK); nj = jersey(X, Y); out = np.where(nj, 1, 0).astype(np.uint8)
    def drawn(l): q = np.full((n, n), 255, np.uint8); cv2.polylines(q, [np.round((p - [x - MORE, y - MORE]) / READ).astype(np.int32).reshape(-1, 1, 2) for p in l], False, 0) if l else None; return q
    if KNOWN.get(b): out[cv2.distanceTransform(drawn(KNOWN[b]), cv2.DIST_L2, 5) * READ < 10] = 2
    q = drawn(ROADS.get(b))
    if (q == 0).any() and m.any():
        d, near = cv2.distanceTransformWithLabels(q, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); high = np.zeros(near.max() + 1, np.float32); on = q == 0; high[near[on]] = a[on]; top = cv2.dilate(a, np.ones((9, 9), np.uint8)); out[(d * READ < 21) & (np.abs(top - high[near]) < 2.5) & ~nj] = 2
    return out

def block(x, y):
    a = fetch(x, y); n = a.shape[0]; e = np.arange(n) * READ - MORE; X, Y = np.meshgrid((x + e).astype(np.float32), (y + e).astype(np.float32)); g = at(G, GX, GY, GS, X, Y); a = np.where(np.isnan(a), g, a); a = np.maximum(a, 0); a = pits(a); a = cv2.GaussianBlur(a, (0, 0), .8)
    dy, dx = np.gradient(a, READ); m = (np.hypot(dx, dy) > STEEP) & (at(LEVEL.astype(np.float32), X0 + 5, Y0 + 5, 10, X, Y) < 1.5); m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); count, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8); keep = np.zeros(count, bool)
    for q in range(1, count):
        l, t, w, h, area = st[q]
        if area < 20: continue
        s = np.s_[max(0, t - 2):t + h + 2, max(0, l - 2):l + w + 2]; v = a[s][cv2.dilate((lab[s] == q).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0]; keep[q] = v.max() - v.min() >= HIGH
    m = keep[lab]; far = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5) * READ; w = 1 - smooth((far - FULL) / EASE)
    return a, g, m, (a - g) * w, kinds(a, m, x, y, X, Y)

def tiles():
    want = set(); j, i = np.nonzero(steep)
    for u, v in set(zip((i * 10 // BLOCK).tolist(), (j * 10 // BLOCK).tolist())): want.add((u, v))
    want = [(u, v) for u, v in want if Y0 + v * BLOCK < 21000 and steep[v * BLOCK // 10:(v + 1) * BLOCK // 10 + 1, u * BLOCK // 10:(u + 1) * BLOCK // 10 + 1].sum() >= 6]; print(len(want), 'blocks', flush=True); out = {}; k = STEP // READ; o = MORE // READ; n = SIDE // READ
    def one(b):
        a, g, m, d, kind = block(X0 + b[0] * BLOCK, Y0 + b[1] * BLOCK); return b, {(b[0] * PER + i, b[1] * PER + j): (d[s][::k, ::k], m[s][::k, ::k], a[s][::k, ::k], kind[s][::k, ::k]) for i in range(PER) for j in range(PER) if np.abs(d[(s := np.s_[o + j * n:o + (j + 1) * n + 1, o + i * n:o + (i + 1) * n + 1])]).max() > .3}
    with ThreadPoolExecutor(8) as ex:
        for q, (b, t) in enumerate(ex.map(one, want)):
            out.update(t)
            if q % 100 == 0: print(q, len(out), flush=True)
    return out

def worth(T):
    """Without the small steps: what counts are groups of squares that touch, with at least 40 steep places (640 square metres)."""
    keep, seen = [], set()
    for t in sorted(T):
        if t in seen: continue
        group, todo = [], [t]; seen.add(t)
        while todo:
            q = todo.pop(); group.append(q)
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    if (r := (q[0] + i, q[1] + j)) in T and r not in seen: seen.add(r); todo.append(r)
        if sum(int(T[q][1].sum()) for q in group) >= 40: keep += group
    return sorted(keep)

if __name__ == '__main__':
    T = tiles(); K = worth(T); print(len(T), 'squares,', len(K), 'kept'); body = []
    for k in K:
        q = np.round(T[k][0] * 4).astype(np.int32); d = q.copy(); d[:, 1:] -= q[:, :-1]; d[1:, 0] -= q[:-1, 0]; t = d.astype('<i2').tobytes(); body.append(t[0::2] + t[1::2])
    kind = b''.join(T[k][3].tobytes() for k in K); z = zlib.compressobj(9, zlib.DEFLATED, -15); packed = z.compress(b''.join(body) + kind) + z.flush()
    with open(os.path.join(SITE, 'cliffs.bin'), 'wb') as f: f.write(json.dumps({'side': SIDE, 'step': STEP, 'from': [X0, Y0], 'tiles': K}, separators=(',', ':')).encode() + b'\n' + packed); print('bytes', f.tell())
    if os.environ.get('SEE'): import pickle; pickle.dump(T, open(os.path.join(WORK, 'cliffs.pkl'), 'wb'))
