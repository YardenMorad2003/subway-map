"""Little Island, the park on concrete pots in the Hudson at 14th Street, for both versions of the map.

usage: python3 tools/lawns/island.py MAP.osm site      (needs numpy, scipy and shapely; run it after tools/tight.py)
MAP.osm: https://api.openstreetmap.org/api/0.6/map?bbox=-74.0125,40.7405,-74.0075,40.7436

Real, from OpenStreetMap: the outline, beds, lawns, paths, stairs, the seats and stage of the theatre, the two bridges, the kiosks, benches and where each tree stands.
Worked out: the hills. The plaza lies 15 feet above the river and the south-west overlook 62 (published figures); the three long paths climb evenly from the plaza, 5 in 100,
which agrees with the number of steps mapped on the stairs between them; the ground between the paths is stretched like a skin. The map's own ground is about 3 m above the river.
Made up: which pot stands where (their number, 132, is real), their exact shape, the kinds and sizes of the trees and the plants.

site/data/island.json, and a simpler one for the version for phones in site/phone/data: `at`, the middle in map metres; `data`, deflated numbers, little-endian: counts of vertices, triangles, pots and corners of pots (4 x uint32), vertices (3 x int16, cm: east, north, up),
three corners of each triangle (3 x uint16), what each is made of (uint8), corners of each pot (uint8), and the corners (3 x int16, cm: up is the rim). Then the lie of the land on a grid of
1 m, WIDE x WIDE from the south-west: height (uint8, steps of 7 cm) and what grows (uint8: 0 nothing, 1 bed, 2 lawn). `benches` and `lamps`: x, y in dm, a bench also its turn in degrees; `edge`: the outline in dm.
The flat pier, lawns, paths and fences that the map's other data (piers.json, l/) has here are taken out, so run it after pack.py too, and before tools/trees/ashore.py.
The trees go into site/data/t and site/phone/data/t like all others; the page lifts them onto the hills with that grid.
"""
import base64, json, os, sys, xml.etree.ElementTree as ET
import numpy as np, shapely, shapely.affinity
from scipy.ndimage import distance_transform_edt
from scipy.spatial import Voronoi

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from tight import felled, loose, trees, unpack
from pack import CELL, Trail, number, squeeze

SOURCE, SITE = sys.argv[1:3]; AT = np.array([-5120., 1333.]); WIDE, HALF = 140, 70; SHORE = 3.; PLAZA, TOP = 4.7 - SHORE, 18.9 - SHORE; rng = np.random.default_rng(55)
PAVED, BED, LAWN, ROCK, SEAT, STAGE, STEP, EDGE, DECK, RAIL, HUT, MAST = range(12)

root = ET.parse(SOURCE).getroot(); tags = lambda e: {t.get('k'): t.get('v') for t in e.findall('tag')}
node = {n.get('id'): np.array([(float(n.get('lon')) + 73.95) * 84478, (float(n.get('lat')) - 40.73) * 111049]) - AT for n in root.iter('node')}
way = {int(w.get('id')): (np.array([node[n.get('ref')] for n in w.findall('nd')]), tags(w)) for w in root.iter('way')}
line = lambda i: way[i][0]; area = lambda i: shapely.make_valid(shapely.Polygon(line(i))); OUT = area(833335529)
inside = {i: (p, t) for i, (p, t) in way.items() if len(p) > 3 and np.allclose(p[0], p[-1]) and i != 833335529 and OUT.buffer(1).contains(shapely.Polygon(p))}

# --- the hills: heights along the paths, and a skin stretched between them
def climb(path, low, rise): d = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]; return np.c_[path, low + rise * d / d[-1]]
def height(track, p): i = np.argmin(np.hypot(*(track[:, :2] - p).T)); return track[i, 2]
def reach(i, path):
    """A bridge, and the way it goes; it is drawn on for a few metres, because the map's own shore lies a little further back than OpenStreetMap's."""
    s = area(i); l = line(path); l = l if np.hypot(*l[0]) < np.hypot(*l[-1]) else l[::-1]; d = (l[-1] - l[-2]) / np.hypot(*(l[-1] - l[-2])); tip = s.intersection(shapely.Point(l[-1]).buffer(4.9)); return s.union(shapely.union_all([tip, shapely.affinity.translate(tip, *(d * 6))]).convex_hull), l
QUAY = shapely.union_all([g for p in (lambda b: b['land'] + b['parks'])(json.load(open(f'{SITE}/data/base.json'))) if len(p[0]) > 5 and (g := shapely.make_valid(shapely.Polygon(np.cumsum(np.array(p[0], float).reshape(-1, 2), 0) / 10 - AT))).distance(OUT) < 60])
BRIDGES = [(1169234796, 975459586), (1169234797, 833335530)]
def fine(track, by=.5):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(track[:, :2], axis=0).T))]; s = np.linspace(0, d[-1], int(d[-1] / by) + 2); return np.c_[[np.interp(s, d, track[:, k]) for k in range(3)]].T

# --- the flat park that the other data has here
class Text:
    """Reads what pack.py writes."""
    def __init__(self, text): self.b, self.i, self.at = unpack(text), 0, np.zeros(2, int)
    def n(self):
        v, k = 0, 1
        while True:
            c = int(self.b[self.i]); self.i += 1; v += (c & 127) * k; k *= 128
            if c < 128: return -(v + 1) // 2 if v & 1 else v // 2
    def line(self, n, by=1):
        if by > 1: self.at = (self.at + 4) // 8 * 8
        out = []
        for _ in range(n): self.at = self.at + (self.n() * by, self.n() * by); out.append(self.at / 4)
        return np.array(out).reshape(-1, 2)


def opened(l, mouth, corner):
    """The railings along the river leave the bridges open."""
    c = shapely.LineString(l[2] + corner - AT)
    if l[0] > 9 or not c.intersects(mouth): return [l]
    return [(l[0], l[1], shapely.get_coordinates(q) - corner + AT) for q in shapely.get_parts(c.difference(mouth)) if q.length > .4]


def cleared(text, i, j):
    """A square of l/ without what lies on the island."""
    t = Text(text); corner = np.array([i, j]) * CELL; there = lambda c: shapely.contains_xy(OUT.buffer(2), *(c.mean(0) + corner - AT)); coarse = lambda k: 8 if k < 3 or k == 18 else 1
    shapes = [(k, [t.line(t.n(), coarse(k)) for _ in range(t.n())]) for k in (t.n() for _ in range(t.n()))]; lines = [(k, t.n(), t.line(t.n())) for k in (t.n() for _ in range(t.n()))]
    n = t.n(); columns = [np.cumsum([t.n() for _ in range(n)]) for _ in range(3)]; spots = t.line(n); marks = [(k, t.line(1), t.n(), t.n(), t.n()) for k in (t.n() for _ in range(t.n()))]; assert t.i == len(t.b)
    away = [len(shapes), len(lines), n]; shapes = [s for s in shapes if not there(s[1][0])]; lines = [l for l in lines if not there(l[2])]; mouth = shapely.union_all([reach(*b)[0].buffer(-.1) for b in BRIDGES]); lines = [m for l in lines for m in opened(l, mouth, corner)]; keep = ~np.array([there(p[None]) for p in spots], bool).reshape(-1); print('taken out of the flat map:', away[0] - len(shapes), 'surfaces,', away[1] - len(lines), 'lines,', (~keep).sum(), 'things')
    out = bytearray(); w = Trail(out, 0, 0); number(out, len(shapes))
    for k, rings in shapes:
        number(out, k); number(out, len(rings))
        for r in rings: number(out, len(r)); coarse(k) > 1 and w.rough(); w.go(r, coarse(k))
    number(out, len(lines))
    for k, wide, c in lines: number(out, k); number(out, wide); number(out, len(c)); w.go(c)
    number(out, keep.sum())
    for c in columns: [number(out, v) for v in np.diff(c[keep], prepend=0)]
    w.go(spots[keep]); number(out, len(marks))
    for k, p, *rest in marks: number(out, k); w.go(p); [number(out, v) for v in rest]
    return squeeze(out)


def sunk(text):
    """The piers without this one."""
    t = Text(text); all_ = [[t.line(t.n()) for _ in range(t.n())] for _ in range(t.n())]; keep = [q for q in all_ if not OUT.contains(shapely.Point(q[0].mean(0) - AT))]; print(len(all_) - len(keep), 'pier taken out'); out = bytearray(); w = Trail(out, 0, 0); number(out, len(keep))
    for q in keep:
        number(out, len(q))
        for r in q: number(out, len(r)); w.go(r)
    return squeeze(out)


if __name__ == '__main__':
    west = climb(line(975459590), PLAZA, TOP - .5 - PLAZA); east = climb(line(975459588), PLAZA, 6.6); rim = height(west, line(975459597)[0]); north = climb(line(975459597), rim, 12.6 - SHORE - rim)
    print('top of the 46 steps', round(height(west, line(975459594)[-1]) - PLAZA, 1), 'm above the plaza, counted', round(46 * .165, 1), '| of the 32', round(height(west, line(975459591)[-1]) - height(west, line(975459591)[0]), 1), 'm, counted', round(32 * .165, 1), '| of the 27', round(height(north, line(975459600)[-1]) - PLAZA, 1), 'm, counted', round(27 * .165, 1), '| of the 19', round(height(north, line(975459598)[-1]) - height(north, line(975459598)[0]), 1), 'm, counted', round(19 * .165, 1))
    level = lambda i, z: np.c_[line(i), np.full(len(line(i)), z)]
    fixed = np.concatenate([fine(t) for t in (west, east, north, level(833335532, PLAZA), level(1023764870, PLAZA), level(975459595, PLAZA), level(1023876982, PLAZA + .2))] + [np.r_[line(975459590)[-1], TOP - .4][None]])
    if 975459592 in way: fixed = np.r_[fixed, [[*q, height(west, q)] for q in line(975459592)]]
    g = np.arange(WIDE) - HALF + .5; GX, GY = np.meshgrid(g, g); H = np.full((WIDE, WIDE), np.nan); held = np.zeros_like(H); n = np.zeros_like(H)
    for x, y, z in fixed:
        i, j = int(np.floor(x)) + HALF, int(np.floor(y)) + HALF; held[j, i] += z; n[j, i] += 1
    H = np.where(n > 0, held / np.maximum(n, 1), np.nan); stage = area(1234760723); theatre = area(963397721); on = shapely.contains_xy(stage.buffer(.5), GX, GY); H[on] = PLAZA + .2
    for (x, y), z in (((18, -64), PLAZA + 3.6), ((64, 19), PLAZA + 1.9), ((-65, -19), TOP - .2), ((-20, 65), 12.6 - SHORE), ((23, 49), PLAZA + 1.6), ((-48, 27), rim), ((-42, -22), TOP - 2.2), ((8, -45), PLAZA + .3), ((36, -38), PLAZA + 3.9), ((57, 0), PLAZA + 1.7)): H[int(y) + HALF, int(x) + HALF] = z   # the edge, from photographs
    know = ~np.isnan(H); near = distance_transform_edt(~know, return_indices=True)[1]; H = H[tuple(near)]; keep = H.copy()
    for _ in range(4000): P = np.pad(H, 1, mode='edge'); H = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 4; H[know] = keep[know]
    P = np.pad(H, 1, mode='edge'); H = (H * 4 + P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 8
    def up(p):
        p = np.asarray(p, float).reshape(-1, 2); u = np.clip(p + HALF - .5, 0, WIDE - 1.001); i, f = np.floor(u).astype(int), u % 1; a, b = f.T; i, j = i.T
        return H[j, i] * (1 - a) * (1 - b) + H[j, i + 1] * a * (1 - b) + H[j + 1, i] * (1 - a) * b + H[j + 1, i + 1] * a * b

    # The way in from the south bridge runs under the hill, as in a tunnel: its first metres from the plaza lie open, the rest has the hill for a roof.
    p = line(975459587); into = (p[1] - p[0]) / np.hypot(*(p[1] - p[0])); aside = np.array([-into[1], into[0]]) * 2.5; way_in = lambda a, b, p=p: shapely.Polygon([p[0] + into * d + aside * e for d, e in ((a, 1), (a, -1), (b, -1), (b, 1))]); PASS, CUT = way_in(-1.5, 30).intersection(OUT), way_in(-1.5, 4)

    # --- what the ground is
    kind = lambda t: BED if t.get('natural') == 'scrub' or t.get('landuse') == 'forest' else LAWN if t.get('landuse') == 'grass' else ROCK if t.get('natural') == 'bare_rock' else None
    beds = [area(i) for i, (p, t) in inside.items() if kind(t) == BED]; lawn = shapely.union_all([area(i) for i, (p, t) in inside.items() if kind(t) == LAWN] + [area(1023876990), area(1023876991)]); rock = shapely.union_all([area(i) for i, (p, t) in inside.items() if kind(t) == ROCK])
    ways = shapely.union_all([shapely.LineString(p).buffer(1.25) for p, t in way.values() if t.get('highway') == 'footway' and t.get('access') != 'private' and t.get('foot') != 'no' and OUT.intersects(shapely.LineString(p)) and len(p) > 1])
    rows = [i for i in range(1234760709, 1234760714)]; seats = shapely.union_all([area(i) for i in rows]); bowl = theatre.union(stage).buffer(.3).intersection(OUT); glade = area(1023876983)
    left, ground = OUT.difference(bowl).difference(glade).difference(CUT), []
    for what, s in ((PAVED, ways), (ROCK, rock), (LAWN, lawn), (BED, shapely.union_all(beds))): ground.append((what, left.intersection(s))); left = left.difference(s)
    for q in shapely.get_parts(left): ground.append((BED if q.area < 25 or q.buffer(-1.2).is_empty or q.distance(OUT.exterior) < .1 and q.centroid.x < 20 else PAVED, q))
    print({k: round(sum(s.area for w, s in ground if w == k)) for k in range(4)}, 'm2 of paving, beds, lawn, rock')

    # --- the pots: 132 places spread evenly under the park
    x = rng.uniform(-HALF, HALF, (9000, 2)); x = x[shapely.contains_xy(OUT, *x.T)]; P = x[:132]
    def cells(P): box = np.r_[P, [(-900, 0), (900, 0), (0, -900), (0, 900)]]; v = Voronoi(box); return [shapely.Polygon(v.vertices[v.regions[v.point_region[i]]]).intersection(OUT) for i in range(len(P))]
    for _ in range(60): P = np.array([max(shapely.get_parts(c), key=lambda q: q.area).centroid.coords[0] for c in cells(P)])
    pots, low = [], []
    for c in cells(P):
        c = max(shapely.get_parts(c), key=lambda q: q.area).convex_hull.simplify(.9); c = np.array(c.exterior.coords)[:-1]; c = c if shapely.is_ccw(shapely.LinearRing(c)) else c[::-1]; pots.append(np.c_[c, np.where(shapely.contains_xy(bowl, *c.T), PLAZA + .2, up(c)) - .5])
        if shapely.Polygon(c).intersection(PASS).area > 1: pots[-1][:, 2] = PLAZA - .5; low.append(pots[-1])
    print(len(pots), 'pots with', sorted({len(p) for p in pots}), 'sides')

    def built(BY, simple):
        """The land and all that is built on it, in tiles of BY metres."""
        V, T, M, seen = [], [], [], {}
        def corner(p):
            k = tuple(int(round(v * 100)) for v in p)
            if k not in seen: seen[k] = len(V); V.append(k)
            return seen[k]
        def face(points, what):
            c = [corner(p) for p in points]
            for i in range(1, len(c) - 1):
                if len({c[0], c[i], c[i + 1]}) == 3: T.append((c[0], c[i], c[i + 1])); M.append(what)
        def flat(s, what, z):
            for q in shapely.get_parts(s):
                if q.geom_type == 'Polygon' and q.area > .02:
                    for t in shapely.get_parts(shapely.constrained_delaunay_triangles(q)): p = np.array(t.exterior.coords)[:3]; p = p if shapely.is_ccw(t.exterior) else p[::-1]; face(np.c_[p, z(p) if callable(z) else np.full(3, z)], what)
        tiles = [shapely.box(x, y, x + BY, y + BY) for x in np.arange(-72, 72, BY) for y in np.arange(-72, 72, BY)]
        for what, s in ground:
            s = s.simplify(.4 if simple else .12); shapely.prepare(s)
            for t in tiles:
                if s.intersects(t): flat(s.intersection(t), what, up)
        # The theatre: rows of benches that climb away from the stage, and the wood of the stage.
        mid = np.array([-32., 41.]); flat(stage.intersection(OUT), STAGE, PLAZA + .5); flat(bowl.difference(stage), PAVED, lambda p: np.minimum(PLAZA + .25 + np.maximum(np.hypot(*(p - mid).T) - 9, 0) * .02, up(p)))
        out = lambda s: np.array([np.hypot(*(np.array(q.exterior.coords) - mid).T).max() for q in shapely.get_parts(s)]).max(); near_ = min(shapely.Point(mid).distance(q) for q in shapely.get_parts(seats)); far = out(seats); many = int(round((far - near_) / 1.35)); lift = 3.7 / many
        def tier(s, z, low, what):
            flat(s, what, z)
            for q in shapely.get_parts(s):
                if q.geom_type == 'Polygon' and q.area > .1: r = np.array(q.exterior.coords); [face([(*a, low), (*b, low), (*b, z), (*a, z)][::1 if shapely.is_ccw(q.exterior) else -1], what) for a, b in zip(r, r[1:])]
        for k in range(many): a, b = near_ + (far - near_) * k / many, near_ + (far - near_) * (k + 1) / many; tier(seats.intersection(shapely.Point(mid).buffer(b + .01, 24).difference(shapely.Point(mid).buffer(a, 24))).simplify(.05), PLAZA + .55 + lift * (k + 1), PLAZA + .2, SEAT)
        print('theatre:', many, 'rows,', round(lift, 2), 'm each, from', round(near_, 1), 'to', round(far, 1), 'm')
        q = np.array(glade.centroid.coords[0]); shapely.prepare(glade)
        for k in range(4): strip = shapely.box(-20, -60, 20, -30).intersection(glade.buffer(0)).intersection(shapely.Point(8, -45).buffer(9 + 1.6 * (k + 1)).difference(shapely.Point(8, -45).buffer(9 + 1.6 * k if k else 0))); tier(strip, PLAZA + .6 + .4 * k, PLAZA - .2, SEAT)
        # The way in: floor, walls and the hill's underside.
        flat(PASS, PAVED, PLAZA + .02); [flat(PASS.difference(CUT).intersection(t), EDGE, lambda p: up(p) - .6) for t in tiles if t.intersects(PASS)]
        def upright(a, b, low, high, what):
            c = shapely.get_coordinates(shapely.segmentize(shapely.LineString([a, b]), 2)); [face([(*u, low(u)), (*v, low(v)), (*v, high(v)), (*u, high(u))], what) for u, v in zip(c, c[1:])]
        floor, top = lambda q: PLAZA - .5, lambda q: max(up(q)[0], PLAZA); q0 = line(975459587)[0]
        for e in (-1, 1): side = shapely.LineString([q0 - into * 1.5 + aside * e, q0 + into * 30 + aside * e]).intersection(OUT); c = shapely.get_coordinates(side); upright(c[0], c[-1], floor, top, EDGE)
        upright(q0 + into * 4 - aside, q0 + into * 4 + aside, lambda q: up(q)[0] - .6, top, EDGE)
        for c in low:
            for q in shapely.get_parts(shapely.Polygon(c[:, :2]).exterior.difference(PASS.buffer(.02))):
                q = shapely.get_coordinates(q); [upright(a, b, floor, lambda q: max(up(q)[0] - .5, PLAZA - .5), EDGE) for a, b in zip(q, q[1:])]
        # Stairs: 16.5 cm to a step.
        for i, (p, t) in way.items():
            if t.get('highway') != 'steps' or not OUT.contains(shapely.LineString(p)) or theatre.buffer(.5).contains(shapely.LineString(p)): continue
            l = shapely.LineString(p); z0, z1 = up(p[0])[0], up(p[-1])[0]; n = max(int(round(abs(z1 - z0) / .165)), 1); wood = ROCK if t.get('surface') == 'stepping_stones' else STEP
            for k in range(n):
                a, b = (np.array(shapely.line_interpolate_point(l, v / n, normalized=True).coords[0]) for v in (k, k + 1)); d = b - a; d /= np.hypot(*d) + 1e-9; s = np.array([-d[1], d[0]]) * 1.05; z = z0 + (z1 - z0) * (k + 1 if z1 > z0 else k) / n; z = max(z, up((a + b) / 2)[0] + .06); z -= .0
                face([(*(a - s), z), (*(b - s), z), (*(b + s), z), (*(a + s), z)], wood); lo = z - .3; e = a if z1 > z0 else b; w = s if z1 > z0 else -s; face([(*(e - w), lo), (*(e - w), z), (*(e + w), z), (*(e + w), lo)][::-1], wood)
                for side in (-1, 1): face([(*(a + s * side), lo), (*(b + s * side), lo), (*(b + s * side), z), (*(a + s * side), z)][::-side], wood)
        # The edge of the planting, a kiosk or two, the masts of the stage lights.
        r = np.array(OUT.simplify(.1).exterior.coords); r = r if OUT.exterior.is_ccw else r[::-1]; top = up(r)
        bowled = shapely.contains_xy(bowl.buffer(.4), r[:, 0], r[:, 1]); top = np.where(bowled, PLAZA + .5, top)
        for a, b, y, z in zip(r, r[1:], top, top[1:]): face([(*a, y - .55), (*b, z - .55), (*b, z), (*a, y)], EDGE)
        for i, (p, t) in inside.items():
            if t.get('shop') == 'kiosk': s = shapely.Polygon(p); z = up(s.centroid.coords[0])[0]; tier(s, z + 2.9, z - .2, HUT); tier(s.buffer(.5, join_style='mitre'), z + 3.1, z + 2.9, DECK)
        def bar(a, b, w, what):
            a, b = np.array(a, float), np.array(b, float); d = b - a; d /= np.linalg.norm(d); s = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); s *= w / np.linalg.norm(s); u = np.cross(s, d); c = [s + u, -s + u, -s - u, s - u]
            for i in range(4): face([a + c[i], a + c[(i + 1) % 4], b + c[(i + 1) % 4], b + c[i]][::-1], what)
        for n in root.iter('node'):
            t = tags(n); p = node[n.get('id')]
            if t.get('highway') == 'street_lamp' and theatre.buffer(8).contains(shapely.Point(p)): z = up(p)[0]; bar((*p, z - 1), (*p, z + 11), .11, MAST); bar((*(p + (-1.2, -.6)), z + 10.6), (*(p + (1.2, .6)), z + 10.6), .16, MAST)
        # The two bridges: a deck with rails, on piles, down to the walk along the river.
        for i, path in BRIDGES:
            s, l = reach(i, path); L = shapely.LineString(l); start = 14. if path == 833335530 else 4.; z = lambda p: PLAZA * (1 - np.clip((shapely.line_locate_point(L, shapely.points(p)) - start) / (L.length - start - 3), 0, 1)) + .03
            s = max(shapely.get_parts(s.difference(OUT).difference(QUAY.buffer(-.15))), key=lambda q: q.area)
            for t in tiles + [shapely.box(x, y, x + BY, y + BY) for x in np.arange(72, 111, BY) for y in np.arange(-72, 72, BY)]:
                if s.intersects(t): flat(s.intersection(t), DECK, z)
            c = np.array(max(shapely.get_parts(s), key=lambda q: q.area).exterior.coords); c = c if shapely.is_ccw(shapely.LinearRing(c)) else c[::-1]; c = shapely.get_coordinates(shapely.segmentize(shapely.LinearRing(c), 2.4)); h = z(c)
            for a, b, y, w in zip(c, c[1:], h, h[1:]):
                face([(*a, y - .7), (*b, w - .7), (*b, w), (*a, y)], EDGE); m = (a + b) / 2
                if OUT.distance(shapely.Point(m)) < .6 or QUAY.distance(shapely.Point(m)) < .4: continue
                for e in () if simple else (.35, .6, .85): face([(*a, y + e), (*b, w + e), (*b, w + e + .03), (*a, y + e + .03)], RAIL)
                bar((*a, y + 1.08), (*b, w + 1.08), .035, RAIL); bar((*a, y), (*a, y + 1.08), .025, RAIL)
            for d in np.arange(6, L.length - 4, 11.):
                p = np.array(L.interpolate(d).coords[0]); q = np.array(L.interpolate(d + .5).coords[0]) - p; w = np.array([-q[1], q[0]]) / np.hypot(*q) * 2.6
                if s.contains(shapely.Point(p)):
                    for e in (-1, 1): f = p + w * e; bar((*f, -2.6), (*f, z(f[None])[0] - .5), .4, EDGE)
        return V, T, M

    # --- the page's map of the hills, and what grows
    grows = np.zeros((WIDE, WIDE), np.uint8)
    for what, s in ground:
        if what in (BED, LAWN): grows[shapely.contains_xy(s.buffer(-.25), GX, GY)] = 1 if what == BED else 2
    benches, lamps = [], []
    for n in root.iter('node'):
        p = node[n.get('id')]; t = tags(n); q = shapely.Point(p)
        if t.get('amenity') == 'bench' and OUT.contains(q):
            a = np.array(ways.boundary.interpolate(ways.boundary.project(q)).coords[0]) - p; a = -a if ways.contains(q) else a; benches += [round(p[0] * 10), round(p[1] * 10), round(float(np.degrees(np.arctan2(a[1], a[0]))))]
        if t.get('highway') == 'street_lamp' and OUT.contains(q) and not theatre.buffer(8).contains(q): lamps += [round(p[0] * 10), round(p[1] * 10)]
    i16 = lambda v: np.round(np.asarray(v)).astype('<i2').tobytes(); edge = np.round(shapely.get_coordinates(OUT.exterior) * 10).astype(int).ravel().tolist()
    for f, BY, simple in ((f'{SITE}/data/island.json', 3., False), (f'{SITE}/phone/data/island.json', 5., True)):
        V, T, M = built(BY, simple); body = np.array([len(V), len(T), len(pots), sum(map(len, pots))], '<u4').tobytes() + i16(V) + np.array(T, '<u2').tobytes() + np.array(M, np.uint8).tobytes() + bytes(map(len, pots)) + i16(np.concatenate(pots) * 100) + np.clip(np.round(H / .07), 0, 255).astype(np.uint8).tobytes() + grows.tobytes()
        json.dump(dict(at=AT.tolist(), data=squeeze(body), benches=benches, lamps=lamps, edge=edge), open(f, 'w'), separators=(',', ':')); print(f, len(V), 'corners,', len(T), 'triangles,', os.path.getsize(f) // 1000, 'KB')

    # --- what the other data has here
    f = f'{SITE}/data/l/-1_0.json'; square = json.load(open(f)); square['-3_0'] = cleared(square['-3_0'], -3, 0); json.dump(square, open(f, 'w'), separators=(',', ':'))
    f = f'{SITE}/data/piers.json'; d = json.load(open(f)); d[0] = sunk(d[0]); json.dump(d, open(f, 'w'), separators=(',', ':'))
    f = f'{SITE}/phone/data/piers.json'; d = json.load(open(f)); d['land'] = [p for p in d['land'] if not OUT.contains(shapely.Point(np.cumsum(np.array(p[0], float).reshape(-1, 2), 0).mean(0) / 10 - AT))]; json.dump(d, open(f, 'w'), separators=(',', ':'))

    # --- the trees
    AIRY, EGG, ROUND, NEEDLE, SMALL = 0, 2, 5, 6, 7; spots = [node[n.get('id')] + AT for n in root.iter('node') if tags(n).get('natural') == 'tree' and OUT.contains(shapely.Point(node[n.get('id')]))]; X = np.array(spots); n = len(X); sort = rng.choice([AIRY, EGG, ROUND, NEEDLE, SMALL], n, p=[.22, .2, .2, .13, .25]); size = rng.integers(3, 9, n)
    u, v = np.round((X + (6000, 0)) / 2000 * 4096).astype(int).T; mine = size | sort << 4; box = lambda x, y: shapely.contains_xy(OUT, x / 4096 * 2000 - 6000 - AT[0], y / 4096 * 2000 - AT[1])
    for folder in (f'{SITE}/data', f'{SITE}/phone/data'):
        f = f'{folder}/t/-1_0.json'; square = json.load(open(f)); tight = 't' in json.load(open(f'{folder}/index.json')).get('tight', []); x, y, k = (felled if tight else loose)(square['-3_0']); keep = ~box(x, y); x, y, k = np.r_[x[keep], u], np.r_[y[keep], v], np.r_[k[keep], mine if tight else np.round(size / 15 * 63).astype(int) | (sort == NEEDLE) << 6]   # the version for phones knows only sizes and needles
        if tight: square['-3_0'] = trees(x, y, k)
        else: o = np.random.default_rng(1).permutation(len(x)); x, y, k = x[o], y[o], k[o]; square['-3_0'] = base64.b64encode(np.stack([x & 255, x >> 8 | (y & 15) << 4, y >> 4, k], 1).astype(np.uint8).tobytes()).decode()
        json.dump(square, open(f, 'w'), separators=(',', ':'))
    print(n, 'trees')
