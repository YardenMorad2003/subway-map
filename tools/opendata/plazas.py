#!/usr/bin/env python3
"""Plazas and community gardens: what stands on them, and the ground of plazas that lie on a former roadway.

usage: python3 tools/opendata/plazas.py CITY WORK site/data      (CITY: the folder of the city's lists, WORK: that of check.py; needs numpy, shapely, opencv, mapbox_earcut; five minutes, most of it for the photos of 2022 and 2024)

Writes site/data/y/plazas.json (drawn by site/js/places.js like squares.json) and site/data/y/ground.json (drawn by site/js/new-parks.js). Computers only.
Known: the outlines of the city's pedestrian plazas and of its community gardens, and at the foot of which towers there is a plaza that belongs to the owner but is open to all.
Measured: whether a former roadway is still asphalt or has the pale ground of a plaza, and its colour, in the city's photos of 2022 and 2024, where the sun reaches it.
Made up: every table, parasol, planter, bed and shed, where they stand and their colours; their kinds were looked up in 30 places in the photo of 2024. The plaza at a tower is taken to be the open ground within 30 m of it that is neither street, sidewalk nor parking lot."""
import base64, csv, glob, gzip, json, math, os, pickle, re, sys, zlib

import numpy as np, shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../lawns', HERE + '/../places', HERE + '/..']
from read import streets  # noqa: E402
import kit  # noqa: E402
from kit import Solid, part, put, tone  # noqa: E402
from photo import Photo, mask, pixel  # noqa: E402
from squeeze import text  # noqa: E402
from tight import felled  # noqa: E402

lot = lambda *v: (math.sin(sum(a * b for a, b in zip(v, (12.9898, 78.233, 37.719, 9.17)))) * 43758.5453) % 1
polygons = lambda g: [p for p in shapely.get_parts(shapely.get_parts(g)) if p.geom_type == 'Polygon']
CLOTH = ['2f5b84', '37684a', 'a5432f', 'b98d3c', 'bdb7a8']; STEEL, WOOD, SOIL, STONE, TUB = tone('4c5a52', 'metal'), tone('a58862', 'wood'), tone('4a3a2a', 'matt'), tone('9c9890', 'stone'), tone('8d8a84', 'stone')
LEAF = [tone(c, 'leaf') for c in ('37482a', '43522e', '2e3f27', '525c37')]; FLOWER = [tone(c, 'leaf') for c in ('8f3d35', 'ae913c', '6c4d80', 'b4aea0')]


def seats(s, plain=False):
    if plain: s.box(-.4, .4, -.4, .4, .66, .72, STEEL, 'd'); [s.box(x - .2, x + .2, y - .2, y + .2, .1, .5, STEEL, 'd') for x, y in ((.8, 0), (-.8, 0), (0, .8), (0, -.8))]; return
    s.turned([(.42, .70), (.42, .73)], 10, STEEL, lids='ab'); s.turned([(.03, 0), (.03, .7)], 5, STEEL); s.turned([(.24, 0), (.2, .04)], 8, STEEL, lids='b')
    for k in range(4):
        c = Solid(); c.box(-.2, .2, -.2, .2, .42, .45, STEEL); c.box(-.2, .2, .17, .2, .45, .85, STEEL); [c.box(x - .012, x + .012, y - .012, y + .012, 0, .42, STEEL, 'du') for x in (-.18, .18) for y in (-.18, .18)]; s.put(c, .82 * math.sin(k * 1.571 + .3), .82 * math.cos(k * 1.571 + .3), 0, -math.degrees(k * 1.571 + .3) + 14 * math.sin(k * 5.))


def parasol(s, t, n, fine):
    r = 1.45; s.turned([(r, 2.18), (r * .55, 2.52), (.02, 2.74)] if fine else [(r, 2.18), (.02, 2.72)], n, t)
    s.turned([(.02, 2.70), (r * .98, 2.14)][::-1], n, t) if fine else None
    if fine: s.turned([(r, 2.02), (r, 2.18)], n, t); s.turned([(.025, 0), (.025, 2.7)], 6, STEEL); s.turned([(.3, 0), (.26, .1)], 8, STEEL, lids='b')


def green(s, x, y, z, w, d, h, t, n=7):
    """A cushion of leaves."""
    a = np.arange(n) / n * 2 * math.pi; ring = lambda k, u, j: [(x + math.cos(q) * w / 2 * k * (1 + j * math.sin(q * 3 + u)), y + math.sin(q) * d / 2 * k * (1 + j * math.cos(q * 2 + u)), z + h * u) for q in a]
    s.loft([ring(.9, 0, .1), ring(1, .45, .14), ring(.55, .9, .16)], t, 'b')


def kinds():
    for k, c in enumerate(CLOTH):
        t = tone(c, 'matt'); a, b, f = Solid(), Solid(), Solid(); seats(a); parasol(a, t, 8, True); seats(b, True); parasol(b, t, 8, False); parasol(f, t, 6, False); part(f'parasol {k}', (a, 70), (b, 260), (f, 1100))
    a, b = Solid(), Solid(); seats(a); seats(b, True); part('table', (a, 60), (b, 300))
    for k in range(3):
        a, b = Solid(), Solid()
        for s, n in ((a, 14), (b, 7)): s.turned([(.52, 0), (.68, .62), (.60, .62), (.58, .52)], n, TUB, lids='b'); green(s, 0, 0, .5, 1.25, 1.25, .55 + .2 * k, LEAF[k], n)
        for q in range(9): x, y = .42 * math.sin(q * 2.4) * (q / 9) ** .5, .42 * math.cos(q * 2.4) * (q / 9) ** .5; green(a, x * 1.1, y * 1.1, .85 + .12 * k, .28, .28, .28, FLOWER[k], 5)
        part(f'tub {k}', (a, 90), (b, 900))
        a, b = Solid(), Solid()
        for s in (a, b): s.box(-1.4, 1.4, -.45, .45, 0, .58, [STONE, WOOD, STEEL][k], 'd'); green(s, 0, 0, .5, 2.7, .85, .5 + .25 * k, LEAF[(k + 1) % 4], 12 if s is a else 6)
        for q in range(8): green(a, -1.15 + q * .33, .1 * math.sin(q * 3), .85 + .15 * k, .34, .4, .26, FLOWER[(k + 1) % 4] if q % 2 else LEAF[k], 5)
        part(f'trough {k}', (a, 90), (b, 900))
    a = Solid(); a.block(.62, .62, 0, .56, STONE, ledge=.04); part('granite', (a, 420))
    a, b = Solid(), Solid(); a.block(2.3, .52, .34, .46, STONE, ledge=.02, skip=''); [a.block(.3, .42, 0, .34, STONE, x=x) for x in (-.8, .8)]; b.box(-1.15, 1.15, -.26, .26, 0, .46, STONE, 'd'); part('slab', (a, 80), (b, 420))
    for k in range(4):   # a raised bed: boards, earth, and what grows in it
        a, b = Solid(), Solid(); w, d, h = .62, 1.35, .34
        for s in (a, b): s.box(-w, w, -d, d, 0, h, WOOD, 'du'); s.face([(-w, -d, h - .05), (w, -d, h - .05), (w, d, h - .05), (-w, d, h - .05)], SOIL)
        for q in range(3 if k != 3 else 1):
            for r in range(5): green(a, -.36 + q * .36, -1.08 + r * .54 + .1 * math.sin(q * 4 + r * 7), h - .06, .42, .56, .20 + .26 * lot(k, q, r), LEAF[(q + k) % 4] if (r + q + k) % 6 else FLOWER[(k + q) % 4], 5)
        if k != 3: green(b, 0, 0, h - .06, 1.1, 2.5, .3, LEAF[k], 6)
        if k == 2: [a.beam((x, y, 0), (x * .2, y, 1.9), .04, WOOD) for x in (-.5, .5) for y in (-1., 0, 1.)]; a.beam((0, -1.1, 1.85), (0, 1.1, 1.85), .04, WOOD)   # canes for beans
        part(f'bed {k}', (a, 80), (b, 800))
    for k, (c, r) in enumerate((('6f7f6a', '5a5a58'), ('8a5a48', '6d6a64'), ('7d8fa0', '77736b'))):   # a shed for the tools
        a = Solid(); t, u = tone(c, 'wood'), tone(r, 'matt'); w, d, h, z = 1.25, 1.6, 2.0, 2.75; a.box(-w, w, -d, d, 0, h, t, 'du'); a.face([(-w, d, h), (0, d, z), (w, d, h)][::-1], t); a.face([(-w, -d, h), (w, -d, h), (0, -d, z)], t)
        for q in (-1, 1): e = [(q * (w + .15), -d - .15, h - .06), (q * (w + .15), d + .15, h - .06), (0, d + .15, z + .04), (0, -d - .15, z + .04)]; a.sheet(e, u)
        a.box(-.42, .42, d, d + .03, 0, 1.85, tone('d8d3c6', 'wood'), 'db'); part(f'shed {k}', (a, 1000))
    a, b = Solid(), Solid(); [a.box(x - .06, x + .06, y - .06, y + .06, 0, 2.4, WOOD, 'du') for x in (-1.6, 1.6) for y in (-1.4, 1.4)]; [a.beam((-1.8, y, 2.45), (1.8, y, 2.45), .07, WOOD, .14) for y in (-1.4, 1.4)]; [a.beam((-1.7 + q * .34, -1.7, 2.56), (-1.7 + q * .34, 1.7, 2.56), .05, WOOD, .09) for q in range(11)]
    b.box(-1.7, 1.7, -1.6, 1.6, 2.42, 2.56, WOOD); part('bower', (a, 160), (b, 700))


def spread(q, step, seed, clear=0.):
    """Places in a shape, about `step` apart, each a little off the grid."""
    q = q.buffer(-clear) if clear else q
    if q.is_empty: return []
    x0, y0, x1, y1 = q.bounds; X, Y = np.meshgrid(np.arange(x0 + step * lot(seed, 1), x1, step), np.arange(y0 + step * lot(seed, 2), y1, step)); X, Y = X.ravel(), Y.ravel()
    X = X + [step * .56 * (lot(x, y) - .5) for x, y in zip(X, Y)]; Y = Y + [step * .56 * (lot(y, x) - .5) for x, y in zip(X, Y)]; ok = shapely.contains_xy(q, X, Y); return list(zip(X[ok], Y[ok]))


def tones(l, work):
    """For each shape the colour of its ground where the sun reaches it, and how much of it that is, in the better of two years."""
    z = 19; box = [(*np.floor(p.min(0)).astype(int), *np.ceil(p.max(0)).astype(int)) for p in (pixel(shapely.get_coordinates(g), z) for g in l)]; best = [(0, None)] * len(l)
    for year in (2022, 2024):
        P = Photo(work, year, z); P.fetch(box)
        for n, (g, b) in enumerate(zip(l, box)):
            im = P.cut(*b).astype(float); v = im[mask(g, b[0], b[1], im.shape[:2], z)]
            if len(v) < 30: continue
            L = v @ (.3, .59, .11); sun = v[(L > 88) & (L < 205)]; share = len(sun) / len(v)
            if share > best[n][0] and len(sun) > 25: best[n] = (share, np.median(sun, 0))
    return best


def taken(site):
    """What stands along the streets already, and how much room each needs: trees with their pits, subway stairs, shelters, lamps, food carts."""
    pts, room = [], []
    for f in glob.glob(f'{site}/t/*.json'):
        for k, v in json.load(open(f)).items(): i, j = map(int, k.split('_')); a, b, _ = felled(v); pts.append(np.c_[i * 2000 + a * 2000 / 4096, j * 2000 + b * 2000 / 4096]); room.append(np.full(len(a), 1.3))
    ROOM = {5: 2.6, 6: 1., 7: 1.4, 14: 3.8, 15: 2.8, 18: 2., 21: 1., 27: 1.6, 28: 1.6, 51: 3.}
    for part in [json.load(open(f)) for f in glob.glob(f'{site}/o/*.json')] + [json.load(open(f'{site}/records.json'))['things']]:
        for k, v in part.items():
            if not re.fullmatch(r'-?\d+_-?\d+', k): continue   # names and zones, see things.js
            i, j = map(int, k.split('_')); b = np.frombuffer(zlib.decompress(base64.b64decode(v), -15), np.uint8).reshape(8, -1).astype(int); q = (b[0] < 9) | (b[0] > 13)   # not the parked cars
            pts.append(np.c_[i * 2000 + (b[2] | b[3] << 8)[q] / 65536 * 2000, j * 2000 + (b[4] | b[5] << 8)[q] / 65536 * 2000]); room.append(np.array([ROOM.get(k, .7) for k in b[0][q]]))
    m = json.load(open(f'{site}/works.json'))['kinds']['carts']; X, Y = (np.cumsum(np.frombuffer(base64.b64decode(m[f]), '<i4').astype(float)) / 10 for f in 'xy'); pts.append(np.c_[X, Y]); room.append(np.full(len(X), 2.))
    return shapely.STRtree(shapely.points(np.concatenate(pts))), np.concatenate(pts), np.concatenate(room)


def main(city, work, site):
    D = pickle.load(open(f'{work}/checked.pkl', 'rb')); raw = pickle.load(open(f'{work}/houses.pkl', 'rb')); n = np.array([len(p) for p, _ in raw]); g = shapely.polygons(shapely.linearrings(np.concatenate([p for p, _ in raw]), indices=np.repeat(np.arange(len(n)), n))); high = np.array([z for _, z in raw]); ok = (high > 2.2) & shapely.is_valid(g); g, high = g[ok], high[ok]; H = shapely.STRtree(g)
    s = streets(site); what = np.array(s.p.tolist()); road, walk = s.g[what == 0], s.g[what != 0]; R, W = shapely.STRtree(road), shapely.STRtree(walk); lots = np.array([p for p, _ in D['parking-lots']], object); P = shapely.STRtree(lots); all_ = lambda t, a, q, d=0: shapely.union_all(shapely.buffer(a[t.query(q, 'dwithin', distance=max(d, .01))], d) if d else a[t.query(q, 'intersects')])
    # the last number of put() stays under 128: from there on places.js takes it for the mark of a thing that is floodlit at night
    places = json.load(open(f'{site}/squares.json')); done = shapely.STRtree(shapely.points(np.array([(p[1], p[2]) for p in places['put']]))); kinds(); say = {}; ground = []
    def note(k, n=1): say[k] = say.get(k, 0) + n
    things, at, room_ = taken(site)
    def free(x, y, d, own=1.3):   # `own`: the room it needs itself
        near = things.query(shapely.Point(x, y), 'dwithin', distance=4 + own); return not len(done.query(shapely.Point(x, y), 'dwithin', distance=d)) and not (np.hypot(*(at[near] - (x, y)).T) < room_[near] + own).any()

    l = [p for p, _ in D['pedestrian-plazas']]; on = [p.intersection(all_(R, road, p)) for p in l]; seen = tones([q.buffer(-.8) if q.area > 60 and not q.buffer(-.8).is_empty else p for p, q in zip(l, on)], work)
    for p, q, (share, c) in zip(l, on, seen):
        x, y = p.centroid.x, p.centroid.y; closed = p.difference(q)
        if q.area > 60:   # part of it was a road: pale ground now, or asphalt with cars?
            if c is not None and share > .08 and c @ (.3, .59, .11) > 118 and c[0] - c[2] > 5: closed = p; ground += [(c, v) for v in polygons(q.buffer(.05).buffer(-.3).buffer(.3)) if v.area > 25]; note('roadways that are a plaza')
            else: note('roadways left as they are')
        if closed.is_empty: continue
        inner = closed.difference(all_(H, g, closed, 1.2)).buffer(-1.1); k = int(lot(x, y) * 5); area = inner.area
        if area < 40: continue
        for v in polygons(inner):
            for a, b in spread(v, 4.6, round(x), .8):
                r = lot(a, b, 3)
                if r < .36 and free(a, b, 3.5): put(f'parasol {k}', a, b, 360 * lot(b, a), 0, 1, int(r * 120)); note('parasols')
                elif r < .50 and free(a, b, 3): put('table', a, b, 360 * lot(b, a), 0, 1, int(r * 120)); note('tables')
            edge = v.exterior; t = 1.5
            while t < edge.length and v.area > 80:
                e, f = edge.interpolate(t), edge.interpolate(min(t + .5, edge.length)); near = len(R.query(e, 'dwithin', distance=3.2)) > 0; r = lot(e.x, e.y, 5); turn = math.degrees(math.atan2(f.y - e.y, f.x - e.x))
                if near and free(e.x, e.y, 2.5, .7 if r < .45 else 1.4 if r < .8 else .4): put(f'tub {k % 3}' if r < .45 else f'trough {k % 3}' if r < .8 else 'granite', e.x, e.y, turn, 0, 1, int(r * 120)); note('planters and stones')
                t += (3.4 if r < .8 else 1.8) + 2.5 * lot(e.y, e.x)
    for v in csv.DictReader(gzip.open(f'{city}/private-public-plazas.csv.gz', 'rt')):
        if not any(w in v['kind'] for w in ('Plaza', 'Open Space', 'Concourse')) and v['kind'] or v['kind'] == 'Arcade': note('arcades, nothing to add'); continue
        x, y = (float(v['lon']) + 73.95) * 84478, (float(v['lat']) - 40.73) * 111049; here = shapely.Point(x, y); k = H.query(here, 'intersects')
        if not len(k): k = [H.nearest(here)]
        own = g[max(k, key=lambda i: high[i])]
        if own.distance(here) > 12: note('no tower at the spot'); continue
        near = own.buffer(30); q = near.difference(shapely.union_all([all_(H, g, near, 1.), all_(R, road, near, .6), all_(W, walk, near), all_(P, lots, near, 1.)])).buffer(-2.2).buffer(2.2); got = 0; tint = int(lot(x, y) * 5)
        for p in polygons(q):
            if p.area < 70 or p.area > 5000 or p.distance(own) > 3: continue
            got += p.area; m = shapely.get_coordinates(shapely.minimum_rotated_rectangle(p)); d = m[1] - m[0] if np.hypot(*(m[1] - m[0])) > np.hypot(*(m[2] - m[1])) else m[2] - m[1]; turn = math.degrees(math.atan2(d[1], d[0]))
            u = d / np.hypot(*d); w = np.array([-u[1], u[0]]); o = np.array([p.centroid.x, p.centroid.y]); room = p.buffer(-1.3); q = (m[:4] - o); lo, hi, down, up = (q @ u).min(), (q @ u).max(), (q @ w).min(), (q @ w).max()
            for i, off in enumerate(np.arange(down + 2.2, up - 1.5, 5.6)):   # in rows along the plaza: planters, tables, stone benches, or nothing
                kind = lot(x + i, y)
                for along in np.arange(lo + 2.5, hi - 1.5, 4.4 if kind < .6 else 5.5):
                    a, b = o + u * along + w * off; r = lot(a, b, 7)
                    if kind > .84 or r > .82 or not room.contains(shapely.Point(a, b)) or not free(a, b, 4): continue
                    if kind < .36: put(f'trough {tint % 3}', a, b, turn, 0, 1, int(r * 120)); note('troughs at towers')
                    elif kind < .60: put('slab', a, b, turn, 0, 1, int(r * 120)); note('benches at towers')
                    else: put(f'parasol {tint}' if tint > 2 else 'table', a, b, 360 * r, 0, 1, int(r * 120)); note('tables at towers')
        note('towers with a plaza' if got else 'towers with no open ground left')
    for p, _ in D['community-gardens']:
        x, y = p.centroid.x, p.centroid.y; inner = p.difference(all_(H, g, p, .8)).buffer(-1.)
        if inner.area < 40: note('gardens too narrow'); continue
        m = shapely.get_coordinates(shapely.minimum_rotated_rectangle(p)); u = m[1] - m[0] if np.hypot(*(m[1] - m[0])) > np.hypot(*(m[2] - m[1])) else m[2] - m[1]; u = u / np.hypot(*u); w = np.array([-u[1], u[0]]); turn = math.degrees(math.atan2(u[1], u[0])); c = np.array([x, y]); q = (m[:4] - c); a0, a1, b0, b1 = (q @ u).min(), (q @ u).max(), (q @ w).min(), (q @ w).max(); spots = []
        lie = lot(x, y, 2) < .5; du, dw = (2.15, 3.7) if lie else (3.7, 2.15)
        for a in np.arange(a0 + 1.6, a1 - 1.2, du):
            for b in np.arange(b0 + 1.6, b1 - 1.2, dw):
                e = c + u * a + w * b; box = shapely.Polygon([e + u * i * (.62 if lie else 1.35) + w * j * (1.35 if lie else .62) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
                if inner.contains(box) and free(*e, 0, .3): spots.append((a, b, *e))
        corner = (a0 if lot(x, y, 3) < .5 else a1, b0 if lot(x, y, 4) < .5 else b1); spots.sort(key=lambda s: math.hypot(s[0] - corner[0], (s[1] - corner[1]) * 1.3)); beds = spots[:min(44, round(len(spots) * (.40 + .40 * lot(x, y, 5))))]
        for a, b, ex, ey in beds: r = lot(ex, ey); put(f'bed {int(r * 4)}', ex, ey, turn - (0 if not lie else 0) + (90 if not lie else 0) + 180 * (r > .5) + 2 * (r - .5), 0, .92 + .14 * lot(ey, ex), int(r * 120))
        note('beds', len(beds)); rest = [s for s in spots if s not in beds and (not beds or min(math.hypot(s[0] - q[0], s[1] - q[1]) for q in beds) > 3.4)][::-1]
        for name, luck in ((f'shed {int(lot(x, y, 6) * 3)}', .8), ('bower', .35), ('table', .8), (f'parasol {int(lot(x, y, 8) * 5)}', .4)):
            if not rest or lot(x, y, len(name)) > luck: continue
            a, b, ex, ey = rest[0]
            if name[:4] in ('shed', 'bowe') and not inner.contains(shapely.Point(ex, ey).buffer(1.7)): continue
            put(name, ex, ey, turn + 90 * int(4 * lot(ex, ey)), 0, 1, int(lot(ey, ex) * 120)); note(name.split()[0] + 's in gardens'); rest = [s for s in rest if math.hypot(s[0] - a, s[1] - b) > 4.5]
        note('gardens')
    kit.save(f'{site}/y/plazas.json'); json.dump(text(json.load(open(f'{site}/y/plazas.json'))), open(f'{site}/y/plazas.json', 'w'), separators=(',', ':'), ensure_ascii=False)
    json.dump(dict(shapes=[['%02x%02x%02x' % tuple(int(v) for v in c), *[np.round(shapely.get_coordinates(r)[:-1] * 10).astype(int).ravel().tolist() for r in shapely.get_rings(p)]] for c, p in ground]), open(f'{site}/y/ground.json', 'w'), separators=(',', ':')); print(say, len(ground), 'pieces of ground', sorted({tuple(int(v) for v in c) for c, _ in ground})[:12])


if __name__ == '__main__': main(*sys.argv[1:4])
