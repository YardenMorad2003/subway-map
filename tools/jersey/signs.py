"""Puts up signs at New Jersey's crossings: names of streets, stop signs, one-way arrows and "do not enter". Writes site/data/nj-signs.json, read by site/js/corner-signs.js next to the city's.

usage: python3 tools/jersey/signs.py WORK site/data      (after tools/jersey/things.py; needs numpy, shapely, opencv, numba, pandas, pyproj and pillow, because it packs with tools/corners/pack.py)

Known: the names, which streets are one-way, and about a quarter of the stop signs (OpenStreetMap). Worked out: the other stop signs (see halts() in streets.py), and which corner each pole stands on. All are drawn in the style of the city's signs.
It holds `faces` and `first` as c/index.json does, and `cells`, the poles of each square.
"""
import collections, json, math, os, pickle, re, sys, zlib
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np, shapely
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'streets')]
from streets import state
import importlib.util; spec = importlib.util.spec_from_file_location('corners_pack', os.path.join(HERE, '..', 'corners', 'pack.py')); C = importlib.util.module_from_spec(spec); sys.modules['corners_pack'] = C; spec.loader.exec_module(C)
CELL, EDGE, PX, BACK = 2000, 80, .25, .65; WORK, SITE = sys.argv[1:3]; unit = C.unit; turn = lambda v: round(math.atan2(v[1], v[0]) / 2 / math.pi * 256) % 256; chance = lambda p: (math.sin(p[0] * 12.9898 + p[1] * 78.233) * 43758.5453) % 1
name = lambda t: ' '.join('Ave' if w == 'Av' else 'Ln' if w == 'La' else w.lower() if re.fullmatch(r'\d+(ST|ND|RD|TH)', w) else w for w in C.name(t).split())


def square(job):
    (i, j), nodes, lamps, rings = job; X, Y = i * CELL - EDGE, j * CELL - EDGE; n = int((CELL + 2 * EDGE) / PX); road = np.zeros((n, n), np.uint8); out = {}
    for g in shapely.get_parts(shapely.from_wkb(rings)):
        for q in shapely.get_parts(g):
            if q.geom_type == 'Polygon': one = np.zeros_like(road) if q.interiors else road; cv2.fillPoly(one, [np.round((shapely.get_coordinates(r) - (X, Y)) / PX * 16 - 8).astype(np.int32) for r in [q.exterior, *q.interiors]], 1, shift=4); road |= one
    on = lambda p: road[int((p[1] - Y) / PX), int((p[0] - X) / PX)] > 0
    def edge(p, u, most=24):
        """How far the road goes from p along u; a narrow island doesn't count."""
        end = None
        for t in np.arange(0, most, PX):
            if on(p + u * t): end = None
            elif end is None: end = t
            elif t - end > 1.2: return end
    def pole(p, facing, kind=1, key=None): return out.setdefault(key or (round(p[0] / 1.5), round(p[1] / 1.5)), [p, facing, kind, {}])
    def put(q, face, facing, arrow=0): q[3][face, turn(facing), arrow] = 1
    for c, legs in nodes:
        c = np.array(c); legs = sorted(legs, key=lambda l: math.atan2(l['v'][1], l['v'][0])); names = {l['name'] for l in legs if l['name']}; corners = []
        for a, b in zip(legs, legs[1:] + legs[:1]):
            if not .35 < (math.atan2(b['v'][1], b['v'][0]) - math.atan2(a['v'][1], a['v'][0])) % (2 * math.pi) < 2.6: continue
            u = unit(a['v'] * b['w'] + b['v'] * a['w']); t = edge(c, u)
            if t is None: continue
            p = c + u * (t + BACK * 1.15); near = np.hypot(*(lamps[:, :2] - p).T) if len(lamps) else np.array([9.]); k = int(np.argmin(near)); corners.append(pole(lamps[k, :2], unit(c - p), 2, ('signal', k)) if near[k] < 8.5 else pole(p, unit(c - p)))
        lit = legs[0]['lit']
        for q in (corners[:1] + corners[2:3] if lit else corners[:1]) if len(names) > 1 else ():
            for m in sorted(names)[:3]:
                l = next(l for l in legs if l['name'] == m); s = l['v'] * (np.sign(l['v'] @ (c - q[0])) or 1); f = name(m)
                if len(f) < 30: put(q, 'g' + f, s)
        for k, l in enumerate(legs):
            v = l['v']; far = max([o['w'] / 2 / max(.5, abs(o['v'][0] * v[1] - o['v'][1] * v[0])) for o in legs if abs(o['v'] @ v) < .87], default=5.) + 3.4; right = np.array([-v[1], v[0]])   # of those who arrive
            def beside(side): t = edge(c + v * far, side); return None if t is None or l['long'] < far + 4 else c + v * far + side * (t + BACK)
            if l['halt'] and (p := beside(right)) is not None: put(pole(p, v), '=stop', v)
            if l['flow'] < 0 and (lit or chance(c + v) < .5) and (p := beside(-right)) is not None: put(pole(p, -v), '=enter', -v)
            if l['flow'] > 0 and corners:
                q = max(corners, key=lambda q: abs((q[0] - c) @ right) - ((q[0] - c) @ v) * .3); side = right * (np.sign(right @ (c - q[0])) or 1); put(q, '=oneway', side, 2 if np.array([-side[1], side[0]]) @ v > 0 else 1)
    poles = []; ORDER = 'g='
    for p, facing, kind, signs in out.values():
        if signs and i * CELL <= p[0] < (i + 1) * CELL and j * CELL <= p[1] < (j + 1) * CELL: poles.append((p[0] - i * CELL, p[1] - j * CELL, kind, sorted(signs, key=lambda s: (ORDER.index(s[0][0]), s))[:7]))
    return (i, j), poles


if __name__ == '__main__':
    home = state(WORK); shapely.prepare(home); segs = [s for s in pickle.load(open(f'{WORK}/segs.pkl', 'rb')) if not s['up']]; road = shapely.from_wkb(pickle.load(open(f'{WORK}/road.pkl', 'rb'))[0]); tree = shapely.STRtree(road); at = collections.defaultdict(list)
    for s in segs:
        if s['kind'] not in ('motorway', 'trunk', 'motorway_link', 'trunk_link'):
            g = shapely.LineString(s['m']); long = g.length
            for e, n in enumerate((s['a'], s['b'])): a, b = (shapely.get_coordinates(g.interpolate(v))[0] for v in ((0, min(22, long)) if e == 0 else (long, max(0, long - 22)))); at[n].append(dict(p=a, v=unit(b - a), w=s['w'], name=s['name'], flow=(1 if e == 0 else -1) if s['one'] else 0, halt=s['halt'][e], lit=s['lit'][e], long=long))
    cells = [tuple(map(int, c.split('_'))) for c in open(f'{WORK}/cells.txt').read().split()]; lamps = C.signals(SITE); by = collections.defaultdict(list)
    for legs in at.values():
        if len(legs) > 2: c = np.mean([l['p'] for l in legs], 0); shapely.contains_xy(home, *c) and by[int(c[0] // CELL), int(c[1] // CELL)].append((c.tolist(), legs))
    jobs = [(k, by[k], np.array(C.around(lamps, *k)).reshape(-1, 4), shapely.to_wkb(road[tree.query(shapely.box(k[0] * CELL - EDGE, k[1] * CELL - EDGE, (k[0] + 1) * CELL + EDGE, (k[1] + 1) * CELL + EDGE))])) for k in cells if by[k]]
    with ProcessPoolExecutor(4) as pool:
        found = {k: v for k, v in pool.map(square, jobs) if v}; faces = {s[0] for v in found.values() for p in v for s in p[3]}; group = {'g': sorted(f[1:] for f in faces if f[0] == 'g'), '=': sorted(f for f in faces if f[0] == '='), 'u': [], '*': []}; place = {k: {f: n for n, f in enumerate(v)} for k, v in group.items()}
        work = [(v, place) for v in found.values()]; seen = collections.defaultdict(list)
        for _, p in pool.map(C.one, [(*w, {}) for w in work]):
            for k, v in p.items(): seen[k].append(v)
        first = {k: max(1, min(255, round(float(np.mean(v))))) for k, v in seen.items() if len(v) > 3}; done = {f'{i}_{j}': C.text(b) for (i, j), (b, _) in zip(found, pool.map(C.one, [(*w, first) for w in work]))}
    was = ''; lines = []
    for f in [w for v in group.values() for w in [*v, '']]:   # as write() in tools/corners/pack.py
        n = 0
        while n < min(len(f), len(was), 90) and f[n] == was[n]: n += 1
        lines.append(chr(33 + n) + f[n:] if f else ''); was = f
    def squeeze(b):   # the browser refuses a byte too many, which text() leaves behind at some lengths: then empty blocks at the start make it longer
        z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); q = z.compress(b) + z.flush()
        while -(-len(q) * 8 // 13) * 13 // 8 != len(q): q = b'\0\0\0\xff\xff' + q
        return C.text(q)
    keys = sorted(first); t = json.dumps({'faces': squeeze('\n'.join(lines).encode()), 'first': squeeze(b''.join((a - b).to_bytes(2, 'little') for a, b in zip(keys, [0, *keys])) + bytes(first[k] for k in keys)), 'cells': done}, separators=(',', ':')); open(f'{SITE}/nj-signs.json', 'w').write(t)
    print(sum(map(len, found.values())), 'poles,', collections.Counter(s[0] if s[0][0] == '=' else 'names' for v in found.values() for p in v for s in p[3]), len(group['g']), 'names,', len(t) // 1024, 'KB')
