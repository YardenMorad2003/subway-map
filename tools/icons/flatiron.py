"""Ladies' Mile, Madison Square, NoMad, Gramercy and Murray Hill: the lofts, hotels, stores and apartment houses of 20 to 75 m between 14th and 40th Street, Third and Seventh Avenue. The towers there are in midtown_west.py, midtown_east.py and midrise.py.

Measured: shape, steps and heights (the city's 3-D model), which walls look onto a street (the city's footprints and street lines).
On record: what the fronts of the buildings in the two historic districts are made of, often the colour of their brick and of the walls towards the neighbours, and which have a mansard, a corner tower or a dome (designation reports LP-1609 and LP-2097 of the Landmarks Preservation Commission).
For the others the front's tone is the one that the aerial photos of 2019 to 2024 gave for it (tools/walls), nearest in PAINT. Made up or by eye: how high and steep those roofs are, the plan of windows, its floors, cornices, soot, and the brick of sides that no report describes.

One row for each building in flatiron-rows.txt. Hundreds of them share the few walls here: a colour in PAINT, a plan of windows in PLANS and one of a few heights of floors.
"""
import os

import numpy as np
import shapely

from kit import NAMES, Building, Model, circle, dressed, rect, style
from midrise import inner, shell

# Colours give back the share of light that a wall with its soot does: limestone .3 to .35, new white brick .55, red brick .15 to .2, brownstone .1
PAINT = dict(white='bab7af', pale='aaa69b', lime='948f86', ash='7a7771', sand='918a7b', buff='847969', gold='81715c', tan='716455', orange='7a604f', rose='816b60', red='6e5047', wine='573f39', brown='564a40', stone='635244', grey='6a6967', dark='444240', black='26282a', pink='978377', concrete='868279', steel='868b8f', copper='455a50', rust='463a33', iron='2f3331', gilt='a07a34')
FOOT = dict(sand='lime', buff='tan', gold='tan', orange='red', rose='red', wine='red', brown='tan', stone='tan', pink='lime', grey='ash', dark='iron', black='iron', concrete='ash', steel='ash', white='pale')   # what the lowest two floors are made of
#          bay, window across, window up, a thicker pier every so many bays and its share
PLANS = {
    'triple': dict(bay=1.85, x=(.06, .94), y=(.24, .86), every=3, thick=.34, deep=.4),       # a wide bay from pier to pier with three sashes: the loft of 1900 to 1915
    'pair': dict(bay=2.15, x=(.12, .88), y=(.22, .82), every=2, thick=.36, deep=.4),         # two sashes between brick piers
    'broad': dict(bay=5.6, x=(.09, .91), y=(.16, .84), deep=.45),                          # one wide window, as from Chicago
    'one': dict(bay=2.7, x=(.27, .73), y=(.2, .78), deep=.35),                            # single windows: offices, hotels
    'steel': dict(bay=1.7, x=(.02, .98), y=(.26, .88), every=4, thick=.2, deep=.3),          # steel sash in thin brick: the workshops of the 1920s
    'iron': dict(bay=1.5, x=(.1, .9), y=(.12, .86), deep=.5),                              # cast-iron fronts
    'home': dict(bay=3.3, x=(.31, .69), y=(.27, .77), deep=.3),                           # apartment houses before the war
    'wide': dict(bay=4., x=(.15, .85), y=(.34, .82), deep=.12),                           # white brick of 1950 to 1975
    'new': dict(bay=2.9, x=(.1, .9), y=(.12, .9), deep=.2),                               # brick or stone round big panes, since 1985
    'glass': dict(bay=1.5, x=(.04, .96), y=(.13, .98)),
    'order': dict(bay=3.9, x=(.22, .78), y=(.2, .93), deep=1.2),                          # banks and courts: one row of columns, the wall far behind them
    'nave': dict(bay=4.4, x=(.33, .67), y=(.3, .86), deep=.5),                            # churches: tall narrow windows
}


def wall(paint, plan, floor, sill=None):
    """A front; those that look alike are one."""
    n = f'flatiron {paint} {plan} {floor} {sill or ""}'
    if n in NAMES: return n
    if plan == 'glass': return style(n, PAINT[paint], '30383d', PAINT[sill or 'iron'], floor=floor, shine=.35, gloss=1, vary=.35, **PLANS[plan])
    return style(n, PAINT[paint], '23282b', PAINT[sill] if sill else near(paint) if plan in ('one', 'home', 'wide', 'new') else None, floor=floor, gloss=.65, vary=.6, **PLANS[plan])


def near(paint): return ''.join(f'{round(int(PAINT[paint][i:i + 2], 16) * .93):02x}' for i in (0, 2, 4))   # the same wall between two floors; where it is exactly the same, icons.js makes dark panels of it


def bare(paint): n = f'flatiron {paint}'; return n if n in NAMES else style(n, PAINT[paint], kind='solid')


def brick(paint, floor, yard):
    """Common brick with few windows on the line to the neighbour, more on the yard."""
    floor = 3.8; n = f'flatiron {paint} {"yard" if yard else "line"}'
    return n if n in NAMES else style(n, PAINT[paint], '24282b', near(paint), floor=floor, gloss=.5, vary=.65, deep=.15, bay=2.7 if yard else 7.5, x=(.2, .8) if yard else (.43, .57), y=(.24, .8))


LOW = {}


def read(bin_):
    """The city's model of a building. Those that the small file with the tall buildings leaves out ($TALL, see kit.py) are kept here: centimetres from the middle, corners of each face, the outline, the middle."""
    if not LOW:
        d = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flatiron-shapes.npz')); at, k, o = (np.r_[0, np.cumsum(d[n])] for n in ('corners', 'faces', 'around')); f = np.r_[0, np.cumsum(d['each'])]
        for i, b in enumerate(d['bin']): m = d['mid'][i]; e = d['each'][k[i]:k[i + 1]]; LOW[str(b)] = [p + (*m, 0) for p in np.split(d['xyz'][at[i]:at[i + 1]] / 100., np.cumsum(e)[:-1])] if len(e) else [], shapely.Polygon(d['outline'][o[i]:o[i + 1]] / 100. + m), m
    if str(bin_) in LOW: return LOW[str(bin_)]
    return Model.read(bin_)


def streets(free, d): return all(abs(c) < .35 or 'EWNS'[2 * j + (c < 0)] in free for j, c in enumerate(d))   # whether a wall that looks this way, in the house's own axes, is on a street


def lean(faces, inv, mid, free, high, up, back):
    """A mansard: the top `up` metres of the walls on a street lean back by `back` metres, and the roof ends there. Also returns the eaves: both ends and the way out."""
    inside = inner(faces, inv, mid); cut, eaves = [], []
    for p in faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); n = n / max(np.linalg.norm(n), 1e-9)
        if abs(n[2]) > .1 or abs(p[:, 2].max() - high) > .3 or p[:, 2].min() > high - up - 1: cut.append(p); continue
        u = (p[:, :2] - mid) @ inv; d = n[:2] @ inv; d = d / np.hypot(*d); c = u.mean(0); s = [any(h > high - 3 and r.contains(shapely.Point(c + d * e)) for h, r in inside) for e in (.5, -.5)]; d = -d if s[0] and not s[1] else d
        z = high - up; lo, hi = below(p, z, 1), below(p, z, -1); cut += [q for q in (lo, hi) if len(q) > 2]
        if streets(free, d): t = np.array([-d[1], d[0]]); e = u @ t; eaves.append((t * e.min() + d * (c @ d), t * e.max() + d * (c @ d), d))
    out = []
    for p in cut:
        p = p.copy()
        if p[:, 2].min() >= high - up - .01:
            for v in p:
                if abs(v[2] - high) > .3: continue
                w = (v[:2] - mid) @ inv; near_ = [d for a, b, d in eaves if shapely.distance(shapely.LineString([a, b]), shapely.Point(w)) < .5]
                if near_: v[:2] += np.linalg.lstsq(np.array(near_), np.full(len(near_), -back), rcond=.05)[0] @ inv.T
        out.append(p)
    return out, eaves


def below(p, z, sign):
    """The part of a flat face below a height (sign 1) or above it (-1)."""
    out = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        if (a[2] - z) * sign <= 0: out.append(a)
        if (a[2] - z) * (b[2] - z) < 0: out.append(a + (b - a) * (z - a[2]) / (b[2] - a[2]))
    return np.array(out)


def dormers(b, eaves, low, up, back, look, step=3.6):
    """Small windows with a roof of their own, standing in a mansard."""
    add = lambda k, *q: b.face(q, k); dark = bare('iron')
    for p, q, d in eaves:
        t = q - p; l = np.hypot(*t); k = int((l - 1.2) / step)
        if k < 1: continue
        t = t / l; z0, z1 = low + .3, low + min(up * .68, 3.4); in0, in1 = back * .3 / up, back * (z1 - low) / up
        for i in range(k):
            m = p + t * l * (i + .5) / k; at = lambda s, inwards, z: (*(m + t * s - d * inwards), z); f = in0 + .05
            add(look, at(-.8, f, z0), at(.8, f, z0), at(.8, f, z1), at(-.8, f, z1)); add(dark, at(-.45, f - .04, z0 + .5), at(.45, f - .04, z0 + .5), at(.45, f - .04, z1 - .4), at(-.45, f - .04, z1 - .4))
            add(look, at(-.8, f, z1), at(.8, f, z1), at(.8, in1, z1), at(-.8, in1, z1)); add(look, at(-.8, f, z0), at(-.8, f, z1), at(-.8, in1, z1)); add(look, at(.8, f, z0), at(.8, in1, z1), at(.8, f, z1))


def corner(q, way): d = np.array([('E' in way) - ('W' in way), ('N' in way) - ('S' in way)], float); return q[np.argmax(q @ d)], d / np.hypot(*d)


def turret(b, q, way, wide, low, high, tip, walls, roof):
    """A tower set across a street corner, with a steep roof cut off at the top."""
    p, d = corner(q, way); m = p - d * wide * .5; t = np.degrees(np.arctan2(d[1], d[0])); r = [rect(*m, wide * k, wide * k, t) for k in (1, .62)]; b.prism(r[0], low, high, walls, False); b.loft([(high, r[0]), (tip, r[1])], roof, None)


def dome(b, q, way, r, low, drum, walls, roof, inwards=1.1):
    """A round lantern with a dome on a street corner."""
    p, d = corner(q, way); m = p - d * r * inwards; top = low + drum; ring = lambda k: circle(*m, r * k, 10)
    b.prism(ring(1), low, top, walls, False); b.loft([(top, ring(1.08)), (top + r * .62, ring(.86)), (top + r * 1.05, ring(.45)), (top + r * 1.25, ring(.1))], roof, roof); b.beam((*m, top + r * 1.2), (*m, top + r * 1.8), .25, roof)


def house(name, bin_, high, turn, free, floor, front, plan, trim, side, more=''):
    """high: the main roof; free: the sides with a street, in the house's own axes; trim: the colour of base, top and cornice band. more: words.
    all: every side looks like the front; bare: no cornice; flat: the outline drawn up instead of the city's model; base=, top=: floors in the colour of the trim; plan=: the windows there; sill=, cornice=, shed=, slope=: colour of the panels between floors, the ledge, houses on the roof and faces that lean; out=: how far the ledge stands out
    mansard=up:back:colour, with dormers unless `plain`; turret=corner:wide:above the roof:its own roof:colour; dome=corner:radius:lantern:colour"""
    more = dict(w.split('=') if '=' in w else (w, '') for w in more.split()); faces, g, mid = read(bin_); faces = shell(g, high) if 'flat' in more or not faces else faces; a = np.radians(turn); inv = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); eaves = []; real = high
    if 'mansard' in more: up, back, tiles = more['mansard'].split(':'); up, back = float(up), float(back); faces, eaves = lean(faces, inv, mid, free, high, up, back); high -= up; more['slope'] = tiles
    inside = inner(faces, inv, mid); q = (np.concatenate([np.array(p.exterior.coords)[:, :2] for p in shapely.get_parts(g) if p.geom_type == 'Polygon']) - mid) @ inv
    top = int((high - .5) / floor + 1e-6) * floor; foot = 6.4 if floor < 3.4 else 7.8 if floor < 4 else 8.7; base = max(int(more.get('base', 3)) * floor, foot); crown = top - int(more.get('top', 2)) * floor; sill = more.get('sill'); shaft, stone = wall(front, plan, floor, sill), wall(trim, more.get('plan', plan), floor, sill if trim == front else None)
    if eaves: top = high - 1.4
    cuts = [z for z in (base if trim != front or 'plan' in more else None, crown if trim != front and 'top' in more else None, top) if z]
    rear = dict(zip('NESW', 'SWNE')).get(free)   # behind a house with one front lies a yard, and there the workshops had nearly as many windows as in front
    lot, yard, attic, shed = brick(side, floor, False), brick(side, floor, True), bare(trim), bare(more.get('shed', side))
    def out(n, c, z):
        """Outward direction of a wall, by where there is a roof above."""
        d = np.array(n[:2]) / max(np.hypot(n[0], n[1]), 1e-6); s = [any(h > z and r.contains(shapely.Point(c[:2] + d * e)) for h, r in inside) for e in (.5, -.5)]; return d if s[1] and not s[0] else -d if s[0] and not s[1] else d * np.sign(d @ np.array(c[:2]) or 1)
    def pick(z, n, c, low, high_, area):
        if abs(n[2]) > .97: return None
        if abs(n[2]) > .12: return bare(more['slope']) if 'slope' in more else None if abs(n[2]) > .6 else shed
        d = out(n, c, z); j = int(abs(d[1]) > abs(d[0])); way = ('EW', 'NS')[j][0 if d[j] > 0 else 1]; edge = (q @ d).max() - np.array(c[:2]) @ d
        if low > high - .6 and high_ - low < 12: return shed   # stairs, lifts and tanks on the roof
        if way in free and edge < 11 or 'all' in more: return attic if z > top and high_ < high + 2.5 else stone if z < base or z > crown and 'top' in more else shaft
        return lot if edge < 1.2 and way != rear else yard
    b = dressed(name, faces, mid, pick, turn, 1.2, cuts); b.foot = plan != 'order' and (PAINT[FOOT.get(trim, trim)], foot)
    if 'bare' not in more: cornice(b, high, top, free, bare(more.get('cornice', trim)), float(more.get('out', 1.)))
    if eaves and 'plain' not in more: dormers(b, eaves, high, up, back, attic)
    if 'turret' in more: way, wide, up_, tip, tiles = more['turret'].split(':'); turret(b, q, way, float(wide), high - 6, real + float(up_), real + float(up_) + float(tip), shaft, bare(tiles))
    if 'dome' in more: way, r, drum, tiles = more['dome'].split(':'); dome(b, q, way, float(r), real - .5, float(drum), stone, bare(tiles))
    return b


def cornice(b, high, top, free, look, out):
    """A ledge along the street fronts, just below the edge of the roof: four faces for each straight piece."""
    lines = {}
    for i, p in b.faces:
        if not i or abs(p[:, 2].max() - high) > 2.4 or np.ptp(p[:, 2]) < .3 or p[:, 2].min() < top - .3: continue
        u = p[:, :2]; k = np.argmax([np.hypot(*(v - u[0])) for v in u]); t = u[k] - u[0]; l = np.hypot(*t)
        if l < 3: continue
        t = t / l; n = np.array([t[1], -t[0]]); lines.setdefault((*np.round(n if n @ u[0] > 0 else -n, 1), round(abs(n @ u[0]))), []).append((p, n if n @ u[0] > 0 else -n))
    own = np.radians([90, 0, 270, 180]) ; axes = dict(zip('NESW', np.c_[np.cos(own), np.sin(own)] @ b.R))
    for l in lines.values():
        n = l[0][1]
        if max((n @ axes[w] for w in free), default=0) < .8: continue
        p = np.concatenate([q for q, _ in l]); t = np.array([-n[1], n[0]]); u = p[:, :2] @ t; o = (p[:, :2] @ n).mean(); a, c = u.min() - out * .5, u.max() + out * .5; z = p[:, 2].max(); lo = z - min(1.5, max(.8, (z - top) * .7)); at = lambda s, v, h: (*(t * s + n * (o + v)), h); f = lambda *q: b.faces.append((NAMES[look], np.array(q)))
        f(at(a, out, lo), at(c, out, lo), at(c, out, z), at(a, out, z)); f(at(a, out, z), at(c, out, z), at(c, 0, z), at(a, 0, z)); f(at(a, 0, lo), at(c, 0, lo), at(c, out, lo), at(a, out, lo)); f(at(a, 0, lo), at(a, out, lo), at(a, out, z), at(a, 0, z)); f(at(c, out, lo), at(c, 0, lo), at(c, 0, z), at(c, out, z))


def church(name, bin_, turn, paint, roof, low, naves, towers):
    """The city's model has churches as flat boxes; here with aisles as high as `low`, pitched roofs and towers. naves: x0, x1, y0, y1, eaves, ridge, which way the ridge runs. towers: x0, x1, y0, y1, height, tip of the spire."""
    _, g, mid = read(bin_); b = Building(name, *mid, turn); a = np.radians(turn); inv = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); g = max(shapely.get_parts(g), key=lambda p: p.area).simplify(.6); wall_, stone, tiles = wall(paint, 'nave', 9.), bare(paint), bare(roof)
    b.prism((np.array(g.exterior.coords)[:-1, :2] - mid) @ inv, 0, low, wall_, tiles); b.foot = False
    for x0, x1, y0, y1, eaves, ridge, way in naves:
        turned = (lambda *q: [(v, u, z) for u, v, z in q[::-1]]) if way == 'y' else lambda *q: [*q]
        if way == 'y': x0, x1, y0, y1 = y0, y1, x0, x1
        m = (y0 + y1) / 2; b.face(turned((x0, y0, low), (x1, y0, low), (x1, y0, eaves), (x0, y0, eaves)), stone); b.face(turned((x1, y1, low), (x0, y1, low), (x0, y1, eaves), (x1, y1, eaves)), stone)
        b.face(turned((x0, y0, eaves), (x1, y0, eaves), (x1, m, ridge), (x0, m, ridge)), tiles); b.face(turned((x1, y1, eaves), (x0, y1, eaves), (x0, m, ridge), (x1, m, ridge)), tiles)
        b.face(turned((x1, y0, low), (x1, y1, low), (x1, y1, eaves), (x1, m, ridge), (x1, y0, eaves)), stone); b.face(turned((x0, y1, low), (x0, y0, low), (x0, y0, eaves), (x0, m, ridge), (x0, y1, eaves)), stone)
    for x0, x1, y0, y1, high, tip in towers:
        r = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float); b.prism(r, 0, high, stone, tiles); m = r.mean(0)
        if tip: b.loft([(high, m + (r - m) * .92), (tip, m + (r - m) * .02)], stone, stone)
        for k in range(4):   # belfry openings
            p, q = r[k], r[(k + 1) % 4]; t = q - p; n = np.array([t[1], -t[0]]) / np.hypot(*t) * .05; b.face([(*(p + t * u + n), z) for u, z in ((.3, high - 5.5), (.7, high - 5.5), (.7, high - 1.6), (.3, high - 1.6))], bare('iron'))
    return b


def churches():
    """Sizes: the city's outline and heights; eaves, pitch and belfries by eye."""
    return [
        church('Church of the Incarnation', 1017124, -29, 'brown', 'dark', 9, [(-21, 21, -9.5, 3.5, 12.5, 19.5, 'x')], [(-22.2, -16.4, -13.5, -7.7, 26, 40.8)]),
        church('Calvary Church', 1080803, -29, 'brown', 'dark', 9, [(-21.4, 18, -7.5, 7.5, 13, 20.5, 'x'), (-2, 13.9, -14.7, 14.7, 13, 20, 'y')], [(-21.6, -16.8, -9.7, -4.9, 19.5, 0), (-21.6, -16.8, 5, 9.8, 19.5, 0)]),
        church('Church of the Holy Communion (656 Avenue of the Americas)', 1080658, -29, 'brown', 'dark', 7, [(-12.5, 16, -5.2, 4, 9, 15.8, 'x'), (-.8, 8.4, -9.6, 9.6, 9, 15.4, 'y')], [(-16.2, -12, -9.5, -5.3, 21, 0)]),
        church("Church of St. Stephen", 1018216, -29, 'wine', 'ash', 13, [(-8.2, 10, -28.8, 28, 17, 24.5, 'y'), (-15.6, 18.4, 9, 21, 16, 23, 'x')], [(-8.6, -4.2, -29, -24.6, 25, 0), (6, 10.4, -29, -24.6, 25, 0)]),
        church('Church of St. Francis Xavier', 1015316, -28.8, 'grey', 'ash', 18, [(-9.5, 9.5, -29.5, 25.6, 24, 33, 'y'), (-17.6, 17.6, -18, -6, 24, 31.5, 'x')], [(-15.5, -8.6, 19, 26, 30, 0), (8.6, 15.5, 19, 26, 30, 0)]),
    ]


def buildings():
    rows = [l.split('|') for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flatiron-rows.txt')) if l.strip() and l[0] != '#']
    return [house(r[0].strip(), int(r[1]), float(r[2]), float(r[3]), r[4].strip(), float(r[5]), *(v.strip() for v in r[6:])) for r in rows] + churches()


if __name__ == '__main__':   # writes flatiron-shapes.npz: the models of those rows that the small file with the tall buildings lacks.   TALL= python3 tools/icons/flatiron.py tall-models.pkl
    import pickle
    import re
    import sys
    tall = pickle.load(open(sys.argv[1], 'rb')); here = os.path.dirname(os.path.abspath(__file__)); rows = [l.split('|')[1].strip() for l in open(here + '/flatiron-rows.txt') if l[0] != '#'] + re.findall(r"church\((?:'[^']+'|\"[^\"]+\"), (\d{7})", open(__file__).read()); d = {k: [] for k in ('bin', 'corners', 'faces', 'each', 'xyz', 'around', 'outline', 'mid')}
    for r in rows:
        if r in tall: continue
        f, g, m = Model.read(r); o = np.array(max(shapely.get_parts(g), key=lambda p: p.area).exterior.coords)[:, :2] - m; v = np.concatenate(f) - (*m, 0) if f else np.zeros((0, 3))
        for k, w in zip(d, (int(r), len(v), len(f), [len(p) for p in f], np.round(v * 100), len(o), np.round(o * 100), m)): d[k].append(w)
    np.savez_compressed(here + '/flatiron-shapes.npz', **{k: np.array(v, np.int32) if k in ('bin', 'corners', 'faces', 'around') else np.concatenate(v).astype(np.uint8 if k == 'each' and max(map(max, filter(len, v))) < 256 else np.int16) if k != 'mid' else np.array(v) for k, v in d.items()}); print(len(d['bin']), 'models,', os.path.getsize(here + '/flatiron-shapes.npz') // 1000, 'KB')
