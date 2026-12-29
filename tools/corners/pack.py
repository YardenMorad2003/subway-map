"""Packs the signs on New York's street corners and curbs, from the city's own list of them.

usage: python3 tools/corners/pack.py WORK site/data      (needs numpy, shapely, pandas, pyproj and pillow; WORK/raw holds what fetch.sh downloaded; run it after tools/streets and tools/things)

The city's list says for every sign which corner of which crossing it is on, or how many feet from it and on which side of the street, and where its arrow points.
That is measured; it names no exact spot, so we put the pole just behind the curb that is drawn there (site/data/g/), or on the signal that already stands at the
corner (site/data/o/). Worked out: which way a sign without an arrow faces (towards the traffic it is for).

site/data/c/{i // 6}_{j // 6}.json holds, for every square of 2000 m, its poles, written with coder.py; pack() below says in which order, and unpack() in site/js/corner-signs.js reads it.
site/data/c/index.json: `faces`, deflated: every different face in the city (signs.py says how they are written), sorted by make, each as the number of letters it shares with the one before and
the rest; `first`, the guesses the coder starts from; and `files`.
"""
import base64, collections, glob, json, math, os, re, sys, zlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, pyproj, shapely
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from signs import CODES, name, parking, plain; from coder import Coder, text
WORK, SITE = sys.argv[1:3]; CELL, EDGE, PX = 2000, 80, .25; COMPASS = {'N': (0, 1), 'S': (0, -1), 'E': (1, 0), 'W': (-1, 0)}
RULES, LIMIT = 'PBSXMCLTAO', 1.5e6
BACK = .65   # metres from the curb to a pole
unzip = lambda t: zlib.decompress(base64.b64decode(t), -15)


def table():
    """The city's list, one row for each sign worth drawing."""
    d = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in sorted(glob.glob(f'{WORK}/raw/sg_*.csv'))], ignore_index=True); known = {plain(p.get(k)) for p in streets()[1] for k in ('full_street_name', 'stname_label')}; seen, told = {}, collections.Counter()
    def face(code, text):
        if code.startswith('SN'):
            make = re.match(r'SN-\d+([A-Z]*)', code); make = make[1] if make else ''; n = name(text)
            if make.startswith('LL') or plain(text) not in known and n not in ('Avenue of the Americas', 'Museum Mile', 'Fashion Av'): told['names given in honour of someone, or not in the list of streets'] += 1; return None   # often private people: not on this map
            return {'HD': 'h', 'SL': 'h', 'OS': 'o'}.get(make, 'g') + n
        if code in CODES: return CODES[code]
        return parking(text) if re.match('PS|SP|R7', code) else None
    key = list(zip(d.sign_code, d.sign_description))
    for k in key:
        if k not in seen: seen[k] = face(*k)
    d['face'] = [seen[k] for k in key]
    for (c, t), f in seen.items():
        if f and f[0] == 'g' and len(f) > 34: seen[c, t] = None
    lon, lat = pyproj.Transformer.from_crs(2263, 4326, always_xy=True).transform(d.sign_x_coord.astype(float).values, d.sign_y_coord.astype(float).values); d['x'] = (lon + 73.95) * 84478; d['y'] = (lat - 40.73) * 111049
    d = d[d.face.notna()].reset_index(drop=True)
    # The list's own places are up to 40 m off at some crossings; the two streets' names say which one is meant.
    ends, cross = collections.defaultdict(set), collections.defaultdict(set); short = {t: plain(t) for t in {*d.on_street, *d.from_street}}
    for l, p in zip(*streets()):
        for e in (l[0], l[-1]): ends[tuple(e.round(1))] |= {plain(p.get('full_street_name')), plain(p.get('stname_label'))}
    for k, v in ends.items():
        for a in v:
            for b in v:
                if a < b: cross[a, b].add(k)
    x, y = d.x.values.copy(), d.y.values.copy(); at = (d.side_of_street == '@') | (d.sign_location != ''); memo = {}
    for i in np.flatnonzero(at):
        k = (d.on_street[i], d.from_street[i], x[i], y[i])
        if k not in memo:
            c = cross.get(tuple(sorted((short[k[0]], short[k[1]])))); memo[k] = None
            if c: c = np.array(list(c)); r = np.hypot(c[:, 0] - k[2], c[:, 1] - k[3]); n = r.argmin(); memo[k] = c[n] if r[n] < 160 else None
        if memo[k] is not None: x[i], y[i] = memo[k]; told['crossing found by its name'] += 1
        else: told['crossing found by its place'] += 1
    d['x'], d['y'] = x, y; print(len(d), 'signs;', dict(told)); return d


def streets():
    global _streets
    if '_streets' not in globals():
        g, p = [], []
        for f in json.load(open(f'{WORK}/raw/inkn-q76z.geojson'))['features']:
            q = f['properties']
            if not f['geometry'] or q.get('rw_type') in ('6', '7', '14') or q.get('status') != '2': continue
            for line in f['geometry']['coordinates']:
                a = np.array(line, float)[:, :2]; g.append(np.c_[(a[:, 0] + 73.95) * 84478, (a[:, 1] - 40.73) * 111049]); p.append(q)
        _streets = g, p
    return _streets


def surfaces(site):
    """The roads as they are drawn: for each square, rings of corners in metres."""
    out = {}
    for f in glob.glob(site + '/g/*.json'):
        for k, t in json.load(open(f)).items():
            b = unzip(t); n = int.from_bytes(b[:4], 'little'); at = 8; i, j = map(int, k.split('_')); rings = []
            def number():
                nonlocal at; v = s = 0
                while True:
                    c = b[at]; at += 1; v |= (c & 127) << s; s += 7
                    if c < 128: return -(v + 1) // 2 if v & 1 else v // 2
            for t in range(16):
                ox, oy = i * CELL + t % 4 * 500, j * CELL + t // 4 * 500
                for _ in range(number()):
                    kind = number(); number(); own = []
                    for _ in range(number()):
                        x = y = 0; r = []
                        for _ in range(number()): x += number(); y += number(); r.append((ox + x / 10, oy + y / 10))
                        own.append(r)
                    if kind == 0: rings.append(own)
            assert at == 8 + n; out[i, j] = rings
    return out


def signals(site):
    out = {}
    for f in glob.glob(site + '/o/*.json'):
        for k, t in json.load(open(f)).items():
            if not k[-1].isdigit(): continue   # names and quarters, see tools/things/more.mjs
            b = np.frombuffer(unzip(t), 'u1').reshape(8, -1); s = (b[0] == 1) | (b[0] == 2); i, j = map(int, k.split('_')); out[i, j] = np.c_[(b[2] + 256. * b[3]) / 65536 * CELL + i * CELL, (b[4] + 256. * b[5]) / 65536 * CELL + j * CELL, b[6] / 256 * 2 * np.pi, b[0]][s]
    return out


def around(d, i, j, wide=1): return [v for a in range(-wide, wide + 1) for b in range(-wide, wide + 1) for v in d.get((i + a, j + b), ())]
unit = lambda v: v / (np.hypot(*v) or 1)
turn = lambda v: math.atan2(v[1], v[0])


def square(job):
    i, j, rows, stops, rings, lamps, lines, abouts = job; X, Y = i * CELL - EDGE, j * CELL - EDGE; n = int((CELL + 2 * EDGE) / PX); pic = Image.new('L', (n, n)); draw = ImageDraw.Draw(pic); told = collections.Counter()
    for own in rings:
        for q, r in enumerate(own): draw.polygon([((x - X) / PX, (y - Y) / PX) for x, y in r], fill=0 if q else 1)
    road = np.asarray(pic); lamps = np.array(lamps).reshape(-1, 4); geo = np.array([shapely.LineString(l) for l in lines], object); tree = shapely.STRtree(geo); named = [{plain(p.get('full_street_name')), plain(p.get('stname_label'))} for p in abouts]
    def on(p): a, b = int((p[0] - X) / PX), int((p[1] - Y) / PX); return 0 <= a < n and 0 <= b < n and road[b, a] > 0
    def out_of(p, u, most=32, start=False):
        """From p along u: where the road ends for good. A narrow island doesn't count."""
        t, was, end = 0., on(p) or start, None
        while t < most:
            t += PX; now = on(p + u * t)
            if was and not now: was, end = False, t
            if now: was, end = True, None
            elif end is not None and t - end > 1.2: return end - PX / 2
        return end
    def legs(p, reach=22):
        """The streets at a crossing: names, way out of it, and whether traffic goes out (1), in (-1) or both ways (0)."""
        found = []
        for k in tree.query(shapely.Point(p), 'dwithin', reach):
            c = lines[k]; f = {'FT': 1, 'TF': -1}.get(abouts[k].get('trafdir'), 0)
            if abouts[k].get('trafdir') == 'NV': continue
            for a, b, w in ((c[0], shapely.get_coordinates(geo[k].interpolate(min(25, geo[k].length)))[0], f), (c[-1], shapely.get_coordinates(geo[k].interpolate(max(0, geo[k].length - 25)))[0], -f)):
                if np.hypot(*(a - p)) < reach and np.hypot(*(b - a)) > 3: found.append((named[k], unit(b - a), w))
        return found
    def way(street, p, reach=60, side=None):
        """Which way the street of that name runs near p, and whether traffic follows (1), comes back (-1) or both (0)."""
        best = None; s = plain(street)
        for k in tree.query(shapely.Point(p), 'dwithin', reach):
            d = geo[k].distance(shapely.Point(p)) + (0 if s in named[k] else 1000)
            if best is None or d < best[0]: best = d, k
        if best is None or best[0] > 1015: return None
        if side is not None:   # a street with a strip in the middle has two lines: take the one on the side meant
            here = lambda k: shapely.get_coordinates(geo[k].interpolate(geo[k].project(shapely.Point(p))))[0]; own = [k for k in tree.query(shapely.Point(p), 'dwithin', 32) if s in named[k]] or [best[1]]; best = 0, max(own, key=lambda k: round(here(k) @ side) - 2 * abs((here(k) - p) @ (side[1], -side[0])))
        l = geo[best[1]]; s = l.project(shapely.Point(p)); a, b = (shapely.get_coordinates(l.interpolate(v))[0] for v in (max(0, s - 6), min(l.length, s + 6))); return unit(b - a), {'FT': 1, 'TF': -1}.get(abouts[best[1]].get('trafdir'), 0), shapely.get_coordinates(l.interpolate(s))[0]
    poles = {}   # (x, y rounded) -> [place, facing, kind, {(face, way, arrow)}]
    def pole(p, facing, kind, key=None):
        k = key or (round(p[0] / 1.5), round(p[1] / 1.5)); return poles.setdefault(k, [p, facing, kind, {}])
    def put(q, face, facing, arrow=0): q[3][face, round(turn(facing) / 2 / math.pi * 256) % 256, arrow] = 1
    def arrow_of(letter, facing):
        if letter not in COMPASS: return 3
        right = np.array([-facing[1], facing[0]]); return 2 if right @ COMPASS[letter] > 0 else 1
    corners = {}
    def corner(c, ls, a, b, tag):
        """The pole at one corner of a crossing: a signal if one stands there."""
        if tag in corners: return corners[tag]
        u = unit(a + b); t = out_of(c, u)
        if t is None: corners[tag] = None; return None
        p = c + u * (t + BACK * 1.15); near = np.hypot(*(lamps[:, :2] - p).T) if len(lamps) else np.array([]); k = int(np.argmin(near)) if len(near) and near.min() < 8.5 else -1
        corners[tag] = pole(lamps[k, :2], unit(c - p), 2, ('signal', k)) if k >= 0 else pole(p, unit(c - p), 1, ('corner', round(p[0]), round(p[1]))); return corners[tag]
    for r in rows.itertuples():
        c = np.array([r.x, r.y]); far = float(r.distance_from_intersection or 0) * .3048; where = r.sign_location.replace('OPP ', ''); f = r.face; m = f[0]
        if r.side_of_street == '@' or where:
            ls = legs(c)
            if not ls: told['no crossing'] += 1; continue
            # The two streets, the way the city calls them: north is up the avenues in Manhattan.
            def axis(s): v = [l for l in ls if plain(s) in l[0]]; return v[0][1] if v else None
            a, b = axis(r.on_street), axis(r.from_street)
            if a is None and b is None: a = ls[0][1]
            if a is None or b is None or abs(a @ b) > .94: v = b if a is None else a; o = [l[1] for l in ls if abs(l[1] @ v) < .8]; a, b = v, o[0] if o else np.array([-v[1], v[0]])
            up, over = (a, b) if abs(a[1]) >= abs(b[1]) else (b, a); up = up * np.sign(up[1] or 1); over = over * np.sign(over[0] or 1); W = {'N': up, 'S': -up, 'E': over, 'W': -over}
            if (z := re.match(r'([NS])/([EW]) C', where)): A, B = W[z[1]], W[z[2]]
            elif (z := re.match(r'([NSEW]) ([NSEW])SD', where)):
                A, B = W[z[1]], W[z[2]]; p = c + A * (far + 7); t = out_of(p, B)
                if t is None: told['no curb'] += 1; continue
                q = pole(p + B * (t + BACK), -B, 0); on_right = np.array([-B[1], B[0]]); toward = [l[2] for l in ls if l[1] @ A > .9]; run = on_right if not toward or not toward[0] else A * toward[0]   # traffic keeps right
                put(q, f, -B if m in 'PBSXMCLTAO' else -run, 3 if m in 'PBSXMCLTAO' else 0); continue
            elif (z := re.match(r'([NSEW]) CURB', where)): A = B = W[z[1]]
            else: told['place not said clearly'] += 1; continue
            q = corner(c, ls, A, B, (round(c[0]), round(c[1]), where)); 
            if not q: told['no curb'] += 1; continue
            p = q[0]
            if m in 'gho':   # a street's name runs along its street, from the pole towards the crossing
                s = axis(r.sign_description)
                if s is None: s = next((l[1] for l in ls if plain(f[1:]) in l[0]), None)
                if s is None: s = a if plain(r.on_street) == plain(f[1:]) else b if plain(r.from_street) == plain(f[1:]) else None
                if s is None: told['name of another street'] += 1; continue
                s = s * (np.sign(s @ (c - p)) or 1)
                if m == 'o':   # the large ones hang from the arm of a signal that reaches over the road the same way; without one, a small one does
                    arm = [k for k in range(len(lamps)) if lamps[k, 3] == 1 and np.hypot(*(lamps[k, :2] - p)) < 14 and np.array([-np.sin(lamps[k, 2]), np.cos(lamps[k, 2])]) @ s > .9]; f = f if arm else 'g' + f[1:]
                    if arm: k = arm[0]; q = pole(lamps[k, :2], unit(c - lamps[k, :2]), 2, ('signal', k))
                put(q, f, s); continue
            if f == '=oneway':
                l = r.arrow_direction[:1]
                if l not in W: told['no arrow'] += 1; continue
                d = W[l]; side = np.array([-d[1], d[0]]); side = side * (np.sign(side @ (c - p)) or 1); put(q, f, side, 2 if np.array([-side[1], side[0]]) @ d > 0 else 1); continue
            # Everything else is for the drivers who come along one of the two streets beside the corner: on the right, or on the left where the street is one-way.
            legA, legB = ([l for l in ls if l[1] @ v > .85] for v in (A, B)); right = lambda v, o: np.array([-v[1], v[0]]) @ o > 0   # does the corner on side `o` lie to the right of someone coming in along `v`?
            into = [(v, o, l) for v, o, l in ((A, B, legA), (B, A, legB)) if l]
            if f == '=enter': pick = next(((v, -v) for v, o, l in into if l[0][2] == -1), None)
            else: pick = next(((v, v) for v, o, l in into if l[0][2] <= 0 and right(v, o)), None) or next(((v, v) for v, o, l in into if l[0][2] == -1), None)
            if pick is None: pick = (A, A) if f != '=enter' else (A, -A)
            v, facing = pick; o = B if v is A else A; g = c + v * (max(abs((p - c) @ v), 5) + 2.6); t = out_of(g, o)
            if t is not None and t < 26: q = pole(g + o * (t + BACK), -o, 0)
            put(q, f, facing, 3 if m in 'PBSXMCLTAO' else 0)
        else:
            w = way(r.on_street, c, 60, np.array(COMPASS.get(r.side_of_street, (0, 0)), float))
            if w is None: told['no street'] += 1; continue
            d, flow, mid = w; nrm = np.array([-d[1], d[0]]); s = np.array(COMPASS.get(r.side_of_street, (0, 0)))
            if not s.any(): told['no side'] += 1; continue
            nrm = nrm * (np.sign(nrm @ s) or 1); c = mid; t = out_of(c, nrm)
            for go in (5, -5, 10, -10, 15, -15, 20, -20) if t is None else ():   # beside a crossing the way to the curb leads down the other street
                t = out_of(mid + d * go, nrm)
                if t is not None: c = mid + d * go; break
            if t is None: told['no curb'] += 1; continue
            q = pole(c + nrm * (t + BACK), -nrm, 0)
            if m in 'PBSXMCLTAO': put(q, f, -nrm, arrow_of(r.arrow_direction[:1], -nrm)); continue
            keep = np.array([-nrm[1], nrm[0]]); keep = d * flow if flow else keep
            if f == '=oneway' and r.arrow_direction[:1] in COMPASS: put(q, f, -nrm, arrow_of(r.arrow_direction[:1], -nrm))
            else: put(q, f, -keep)
    for x, y, street, f in stops:   # the stops of the buses; the pole stands where the front door opens
        c = np.array([x, y]); w = way(street, c, 40)
        if w is None: continue
        d, flow, mid = w; nrm = np.array([-d[1], d[0]]); nrm = nrm * (np.sign(nrm @ (c - mid)) or 1); t = out_of(mid, nrm)
        if t is None: continue
        p = c + nrm * (t + BACK - (c - mid) @ nrm); run = np.array([-nrm[1], nrm[0]]); put(pole(p, -nrm, 3, ('bus', round(x), round(y))), f, -run)
    # Sort what hangs on each pole, leave out what would be a third or fourth of its kind.
    out = []; ORDER = 'ogh=twuABPSXMCLTO'
    for p, facing, kind, signs in poles.values():
        if not signs: continue
        l = sorted(signs, key=lambda s: (ORDER.index(s[0][0]), s)); names = [s for s in l if s[0][0] in 'ogh']; rules = [s for s in l if s[0][0] in 'ABPSXMCLTO']; other = [s for s in l if s not in names and s not in rules]
        out.append((p[0], p[1], round(turn(facing) / 2 / math.pi * 256) % 256, kind, list({s[0]: s for s in names}.values())[:4] + other[:6] + rules[:3]))
    return out, told


MAKES = 'goh=twuABPSXMCLTO'; HALF = 12   # the kinds of face, and how often a square is halved each way: to 49 cm


def pack(poles, place, first):
    """One square. Poles: how many (16 bits), then how many of them lie in the lower half, west before south, and so on down to 49 cm. Where one stands: its kind (0 a square post, 1 a round pole,
    2 a signal that is there already, 3 a bus stop), for a signal the place within the 49 cm (4 bits each way), and its signs - 1. Of a sign: the make; which face, by how many others of that group
    came since it was last seen (`recent`; 63: not among the last 63, its number follows); which way it faces: a quarter turn holds 32 steps, the step comes likewise from the last 15 of them, and then which quarter; its arrow (1 left, 2 right, 3 both).
    A street's name counts as one face whatever its colour."""
    c = Coder(first); c.even(len(poles), 16); recent = {k: [] for k in 'g=u*'}; ways = []; grid = 1 << HALF; unit = CELL / grid; last = [0]
    at = [(min(grid - 1, int(p[0] // unit)), min(grid - 1, int(p[1] // unit))) for p in poles]
    def again(l, v, most):
        """Its place among the latest, moved to the front."""
        k = l.index(v) if v in l else most
        if k < most: l.pop(k)
        l.insert(0, v); del l[most:]; return k
    def show(q):
        x, y, kind, signs = poles[q]; c.tree(16 * last[0], kind, 2); last[0] = kind; n = min(8, len(signs)) - 1; c.tree(100 + 8 * kind, n, 3)
        if kind == 2: c.even(int((x % unit) / unit * 16), 4); c.even(int((y % unit) / unit * 16), 4)
        was = 0
        for k, (f, way, arrow) in enumerate(signs[:8]):
            m = MAKES.index(f[0]); c.tree(200 + 32 * (was + 20 * min(k, 1) + 40 * kind if k else kind), m, 5); g = 'g' if f[0] in 'goh' else f[0] if f[0] in '=u' else '*'; v = place[g][f[1:] if g == 'g' else f]
            if g == '=': c.tree(6000 + 64 * (was if k else 20), v, 6)
            else:
                r = again(recent[g], v, 63); c.tree(8000 + 64 * (m * 3 + min(k, 2)), r, 6)
                if r == 63: c.even(v, 14)
            w = way >> 1; near = next((v for v in ways if (w - v + 1) % 32 < 3), None); r = 15 if near is None else ways.index(near)   # streets that run almost alike count as one, 3 degrees at most
            if near is not None: w = next(v for v in range(near, near + 128, 32) if (w - v + 1) % 128 < 3) % 128
            again(ways, w % 32, 15); c.tree(12000 + 16 * (m * 3 + min(k, 2)), r, 4)
            if r == 15: c.even(w % 32, 5)
            c.tree(13000 + 4 * (m * 5 + (quarter + 1 if k else 0)), w >> 5, 2); quarter = w >> 5
            if m > 2 and m != 6: c.tree(14000 + 4 * (m if m != 3 else 32 + v), arrow, 2)
            was = m + 1
    def split(own, level, x, y):
        if level == 2 * HALF: return [show(q) for q in own]
        n = len(own); axis = level % 2; bit = HALF - 1 - level // 2; low = [q for q in own if not at[q][axis] >> bit & 1]; high = [q for q in own if at[q][axis] >> bit & 1]; k = len(low); room = max(1, n.bit_length())
        if n == 1: c.bit(20000 + level, k)
        elif n < 16: c.tree(21000 + 16 * (n + 16 * level), k, room)
        else: c.even(k, room)
        if low: split(low, level + 1, x, y)
        if high: split(high, level + 1, x, y)
    if poles: split(list(range(len(poles))), 0, 0, 0)
    return c


def buses():
    """Where buses stop, and which: (x, y, street, face)."""
    at = {}
    for f in glob.glob(f'{WORK}/raw/stops_*.txt'):
        for m in re.finditer(r'^(\d+),.*?,\s*(-?\d+\.\d+),\s*(-?\d+\.\d+)', open(f, encoding='utf-8-sig').read(), re.M): at[m[1]] = ((float(m[3]) + 73.95) * 84478, (float(m[2]) - 40.73) * 111049)
    out = []
    for r in json.load(open(f'{WORK}/raw/bus.json')):
        routes = sorted({re.sub(r'^([A-Z]+)0+', r'\1', v) for v in re.findall(r'\b(?:BXM|BX|BM|QM|SIM|B|M|Q|S|X)\d+(?:/\d+)?\w?(?:-SBS|\+)?', (r.get('routes') or '').upper())}, key=lambda v: (re.match('[A-Z]+', v)[0], int(re.search(r'\d+', v)[0])))
        if r['bus_stop_id'] in at and routes: out.append((*at[r['bus_stop_id']], r.get('main_street', ''), 'u' + ','.join(v.replace('BXM', 'BxM').replace('BX', 'Bx') for v in routes[:6])))
    return out


def one(job): c = pack(*job); return c.done(), {k: (v[0] + v[1]) >> 9 for k, v in c.p.items()}


def write(found, pool):
    faces = {s[0] for v in found.values() for p in v for s in p[3]}; natural = lambda t: [(0, int(v), '') if v.isdigit() else (1, 0, v) for v in re.findall(r'\d+|\D+', t)]
    group = {'g': sorted({f[1:] for f in faces if f[0] in 'goh'}, key=natural), **{k: sorted((f for f in faces if f[0] == k), key=natural) for k in '=u'}, '*': sorted(f for f in faces if f[0] not in 'goh=u')}; place = {k: {f: n for n, f in enumerate(v)} for k, v in group.items()}
    cells = sorted(k for k, v in found.items() if v); jobs = [(found[k], place) for k in cells]; seen = collections.defaultdict(list)
    for _, p in pool.map(one, [(*a, {}) for a in jobs], chunksize=8):   # once to learn what to expect, once to write
        for k, v in p.items(): seen[k].append(v)
    first = {k: max(1, min(255, round(float(np.mean(v))))) for k, v in seen.items() if len(v) > 3}; files = collections.defaultdict(dict)
    # Signs about parking are more than half of it all. They go to the busiest squares, those with most meters, loading zones and rules other than street cleaning, until the whole reaches LIMIT.
    traffic = {k: [(x, y, kind, own) for x, y, kind, signs in found[k] if (own := [s for s in signs if s[0][0] not in RULES])] for k in cells}; full = {k: text(b) for k, (b, _) in zip(cells, pool.map(one, [(*a, first) for a in jobs], chunksize=8))}
    few = {k: text(b) for k, (b, _) in zip(cells, pool.map(one, [(traffic[k], place, first) for k in cells], chunksize=8))}; total = sum(map(len, few.values())) + 50000; kept = []
    for k in sorted(cells, key=lambda k: -sum(s[0][0] in RULES and s[0][0] != 'B' for p in found[k] for s in p[3])):
        if total + len(full[k]) - len(few[k]) > LIMIT: break
        total += len(full[k]) - len(few[k]); kept.append(k)
    print(len(kept), 'of', len(cells), 'squares keep their parking signs:', sum(len(found[k]) for k in kept) + sum(len(traffic[k]) for k in cells if k not in kept), 'poles'); print(sorted(kept))
    for i, j in cells: files[f'{i // 6}_{j // 6}'][f'{i}_{j}'] = (full if (i, j) in kept else few)[i, j]
    was = ''; lines = []
    for f in [w for v in group.values() for w in [*v, '']]:
        n = 0
        while n < min(len(f), len(was), 90) and f[n] == was[n]: n += 1
        lines.append(chr(33 + n) + f[n:] if f else ''); was = f
    squeeze = lambda b: text((lambda z: z.compress(b) + z.flush())(zlib.compressobj(9, zlib.DEFLATED, -15, 9))); keys = sorted(first); index = {'faces': squeeze('\n'.join(lines).encode()), 'first': squeeze(b''.join((a - b).to_bytes(2, 'little') for a, b in zip(keys, [0, *keys])) + bytes(first[k] for k in keys)), 'files': sorted(files)}
    os.makedirs(SITE + '/c', exist_ok=True); [os.remove(f) for f in glob.glob(SITE + '/c/*.json')]; size = {}
    for k, v in [*files.items(), ('index', index)]: t = json.dumps(v, separators=(',', ':')); size[k] = len(t); open(f'{SITE}/c/{k}.json', 'w').write(t)
    print({k: len(v) for k, v in group.items()}, 'faces,', len(size), 'files,', round(sum(size.values()) / 1e6, 2), 'MB', size)


if __name__ == '__main__':
    if sys.argv[3:] == ['again']:   # only the last step, from what the last run found
        with ProcessPoolExecutor(4) as pool: write({tuple(map(int, k.split('_'))): v for k, v in json.load(open(f'{WORK}/corners.json')).items()}, pool)
        sys.exit()
    d = table(); lines, abouts = streets(); roads = surfaces(SITE); lamps = signals(SITE); d['i'], d['j'] = (np.floor(d[k] / CELL).astype(int) for k in 'xy'); bus = collections.defaultdict(list); stops = buses(); print(len(stops), 'bus stops')
    for s in stops: bus[int(s[0] // CELL), int(s[1] // CELL)].append(s)
    by = collections.defaultdict(list)
    for l, p in zip(lines, abouts):
        for k in {(int(x // CELL), int(y // CELL)) for x, y in np.r_[l, l - 60, l + 60]}: by[k].append((l, p))
    only = [tuple(map(int, a.split('_'))) for a in sys.argv[3:]]; groups = {k: v for k, v in d.groupby(['i', 'j'])}; told = collections.Counter(); found = collections.defaultdict(list)
    jobs = [(i, j, groups.get((i, j), d[:0]), bus[i, j], around(roads, i, j), around(lamps, i, j), [l for l, _ in by[i, j]], [{k: p.get(k) for k in ('full_street_name', 'stname_label', 'trafdir')} for _, p in by[i, j]]) for i, j in only or sorted(roads)]
    with ProcessPoolExecutor(4) as pool:
        for out, t in pool.map(square, jobs):
            told += t
            for x, y, _, kind, signs in out: found[int(x // CELL), int(y // CELL)].append((x % CELL, y % CELL, kind, signs))
        print(sum(map(len, found.values())), 'poles,', sum(len(p[3]) for v in found.values() for p in v), 'signs; left out:', dict(told)); json.dump({f'{i}_{j}': v for (i, j), v in found.items()}, open(f'{WORK}/corners.json', 'w'), default=float)
        write(found, pool)
