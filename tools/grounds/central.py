"""Central Park's sights that parks.py does not have: Bethesda Terrace with its stairs and arcade, the footbridges and arches, the Loeb Boathouse, the Dairy and other small houses, Strawberry Fields' mosaic, the rocks.

Measured (OpenStreetMap, central-outlines.json, collected by central_gather.py): where everything stands, the outlines of houses, bridges and rocks, the lines of the stairs and their number of steps, the heights that OpenStreetMap gives.
By memory and by eye, from general knowledge of the park: what each thing looks like (roofs, arches, colours, railings), how many arches the arcade shows to the lake, how high the rocks are.
Made up, because the map's ground is flat: the park's drives don't rise on the map, so Terrace Drive climbs grass banks to the real height of the Terrace (5.2 m) and the arcade's south end opens level with the Mall instead of at the foot of a stair.
With hills (`?hills`) the same parts stand level on the ground at their middle (LEVEL below, see places.js), and the real slope covers the banks.
"""
import json
import os

import numpy as np
import shapely

from stands import CONCRETE, DARK, GREY, PALE, STEEL, WHITE, Solid, at, ccw, circle, part, put, tone, turned, unit

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = json.load(open(os.path.join(HERE, 'central-outlines.json'))) if os.path.exists(os.path.join(HERE, 'central-outlines.json')) else {}
LEVEL = 512   # added to a place's seed: with hills the whole part stands at the height of the ground at its own middle
SAND, SANDCAP, SANDDARK = tone('b3a27e', 'blocks'), tone('c2b392', 'stone'), tone('8f8168', 'stone')   # New Brunswick sandstone, olive buff
PAVE, ROAD, BANK, HOLE, TILE_ = tone('a39f93', 'blocks'), tone('5d5d5b', 'matt'), tone('4b5a31', 'lawn'), tone('232422', 'matt'), tone('b08a4e', 'blocks')
TREES = []   # [x, y, half width, half depth, turn]: ground on which no tree may stand


def wall(s, a, b, z0, z1, t, arches=(), n=8, deep=0., inside=None, pointed=False):
    """An upright wall from a to b, seen from the left of that way. `arches`: (middle along the wall, width, height of the spring, rise) for each opening; `deep`: how far the openings reach back, `inside` their tone."""
    a, b = np.asarray(a, float), np.asarray(b, float); l = np.hypot(*(b - a)); d = (b - a) / l; back = np.array([d[1], -d[0]]) * deep; P = lambda u, z, o=0.: (*(a + d * u + back * o), z); u = 0.
    for m, w, spring, rise in sorted(arches):
        u0, u1 = m - w / 2, m + w / 2
        if u0 > u + 1e-6: s.face([P(u, z0), P(u0, z0), P(u0, z1), P(u, z1)][::-1], t)
        curve = [(u0 + w * (1 - np.cos(v)) / 2, spring + rise * np.sin(v)) for v in np.linspace(0, np.pi, n + 1)] if not pointed else [(u0 + w * f, spring + rise * (1 - abs(2 * f - 1) ** 1.8)) for f in np.linspace(0, 1, n + 1)]; line = [(u0, z0)] + curve + [(u1, z0)] if spring > z0 else curve
        s.face(([P(*c) for c in curve] + [P(u1, z1), P(u0, z1)])[::-1], t); u = u1
        if deep:
            for (p, q) in zip(line, line[1:]): s.face([P(*p), P(*p, 1.), P(*q, 1.), P(*q)][::-1], t if inside is None else inside)
    if l > u + 1e-6: s.face([P(u, z0), P(l, z0), P(l, z1), P(u, z1)][::-1], t)


def low_wall(s, pts, z, h, w, t, cap=None, closed=False):
    """A parapet or balustrade h high and w thick along a line of (x, y) or (x, y, z); `cap` a lighter coping."""
    p = [np.asarray(q, float) for q in pts]; p = [np.r_[q, z] if len(q) == 2 else q for q in p]; p = p + p[:1] if closed else p
    for a, b in zip(p, p[1:]):
        d = unit((b - a)[:2]); e = np.array([-d[1], d[0], 0]) * w / 2; up = np.array([0, 0, h]); A, B = a - e, b - e; C, D = b + e, a + e
        s.face([D, C, C + up, D + up][::-1], t); s.face([A, B, B + up, A + up], t); s.face([A + up, B + up, C + up, D + up], t if cap is None else cap)
        if not closed: s.face([A, A + up, D + up, D][::-1], t); s.face([B, B + up, C + up, C], t)


def pier(s, x, y, z, h, w, t, cap=SANDCAP, ball=False):
    """A square pier with a coping that juts out; `ball` puts a stone ball or urn on it."""
    s.block(w, w, z, z + h, t, x, y); s.moulded(w, w, [(0, z + h), (.09, z + h + .05), (.09, z + h + .2), (-.12, z + h + .34)], cap, x, y)
    if ball: s.turned([(.12, z + h + .34), (.3, z + h + .6), (.3, z + h + .82), (.05, z + h + 1.02)], 6, cap, x, y, 'b')


def flight(s, x0, x1, y0, y1, z0, z1, n, t, plain=False):
    """Steps from (y0, z0) to (y1, z1) between x0 and x1; `plain`: one slope."""
    if plain: s.face([(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)] if (y1 > y0) == (x1 > x0) else [(x1, y0, z0), (x0, y0, z0), (x0, y1, z1), (x1, y1, z1)], t); return
    dy, dz = (y1 - y0) / n, (z1 - z0) / n; flip = (y1 > y0) != (x1 > x0); F = lambda p: s.face(p[::-1] if flip else p, t)
    for i in range(n):
        y, z = y0 + dy * i, z0 + dz * i; lo, hi = (z + dz, z) if dz < 0 else (z, z + dz)   # the tread lies at the higher end of a step going down
        if dz < 0: F([(x0, y, z), (x1, y, z), (x1, y + dy, z), (x0, y + dy, z)]); F([(x0, y + dy, z), (x1, y + dy, z), (x1, y + dy, z + dz), (x0, y + dy, z + dz)][::-1] if False else [(x0, y + dy, z + dz), (x1, y + dy, z + dz), (x1, y + dy, z), (x0, y + dy, z)])
        else: F([(x0, y, z), (x1, y, z), (x1, y, z + dz), (x0, y, z + dz)][::-1]); F([(x0, y, z + dz), (x1, y, z + dz), (x1, y + dy, z + dz), (x0, y + dy, z + dz)])


H = 5.2; HALF, DRIVE0, DRIVE1, RAMP = 26., -27., -12., 44.   # the Terrace in its own axes: y toward the lake, 0 at the arcade's mouth; the drive lies between DRIVE0 and DRIVE1


def terrace(q):
    """Bethesda Terrace: the upper terrace and Terrace Drive on the arcade, the two great stairs down to the fountain, balustrades and piers."""
    s = Solid(); X0, X1 = 14., 21.; top, land0, land1, foot = -4.7, 2.3, 5.3, 12.3; zs = lambda y: H if y <= top else H / 2 + (land0 - y) / (land0 - top) * H / 2 if y < land0 else H / 2 if y <= land1 else max(0., (foot - y) / (foot - land1) * H / 2)
    # the deck: paving on the upper terrace, asphalt on the drive, which falls to the ground on both sides
    s.face(at([(-HALF, DRIVE1), (-X1, DRIVE1), (-X1, top), (-X0, top), (-X0, DRIVE1), (X0, DRIVE1), (X0, top), (X1, top), (X1, DRIVE1), (HALF, DRIVE1), (HALF, 0), (X1, 0), (X1, top), (X0, top), (X0, 0), (-X0, 0), (-X0, top), (-X1, top), (-X1, 0), (-HALF, 0)][:0] or [(-HALF, DRIVE1), (HALF, DRIVE1), (HALF, 0), (X1, 0), (X1, top), (X0, top), (X0, 0), (-X0, 0), (-X0, top), (-X1, top), (-X1, 0), (-HALF, 0)], H), PAVE)
    s.face(at([(-HALF, DRIVE0), (HALF, DRIVE0), (HALF, DRIVE1), (-HALF, DRIVE1)], H), ROAD)
    for g in (1, -1):
        r = [(g * HALF, DRIVE0, H), (g * (HALF + RAMP), DRIVE0, .05), (g * (HALF + RAMP), DRIVE1, .05), (g * HALF, DRIVE1, H)]; s.face(r if g > 0 else r[::-1], ROAD)
        # grass banks beside the ramps and round the end of the terrace
        n_ = [(g * HALF, DRIVE1, H), (g * (HALF + RAMP), DRIVE1, .05), (g * (HALF + RAMP), DRIVE1 + 2, 0), (g * (HALF + 9), 0, 0), (g * HALF, 0, H)]; s.face(n_ if g > 0 else n_[::-1], BANK)
        e_ = [(g * HALF, 0, H), (g * (HALF + 9), 0, 0), (g * (HALF + 5), 7, 0), (g * HALF, 7.5, 0)]; s.face(e_ if g > 0 else e_[::-1], BANK)
        so = [(g * 7.5, DRIVE0, H), (g * 7.5, DRIVE0 - 9, 0), (g * (HALF + RAMP), DRIVE0 - 2, 0), (g * (HALF + RAMP), DRIVE0, .05), (g * HALF, DRIVE0, H)]; s.face(so if g > 0 else so[::-1], BANK)
        # wing walls of the south portal
        w_ = [(g * 7.5, DRIVE0, 0), (g * 7.5, DRIVE0 - 9, 0), (g * 7.5, DRIVE0, H + .9)]; s.sheet(w_, SAND)
    # the front to the fountain: three arches between the stairs
    wall(s, (-X0, 0), (X0, 0), 0, H, SAND, [(6., 5., 2.3, 2.5), (14., 5.6, 2.3, 2.7), (22., 5., 2.3, 2.5)], [10, 5][q], 1.1 if q == 0 else 0.)
    for g in (1, -1):
        a, b = (g * X1, 0), (g * HALF, 0); wall(s, *((a, b) if g > 0 else (b, a)), 0, H, SAND); a, b = (g * HALF, 0), (g * HALF, 7.5); wall(s, *((a, b) if g < 0 else (b, a)), 0, H, SAND); s.face([(g * HALF, 0, H), (g * HALF, 7.5, 0), (g * HALF, 0, 0)][::g], SAND)
    wall(s, (7.5, DRIVE0), (-7.5, DRIVE0), 0, H, SAND, [(7.5, 6., 2.3, 2.7)], [10, 5][q], 1.1 if q == 0 else 0.)
    if q == 0:   # the hall under the drive: side walls, the tiled ceiling, two rows of piers
        for g in (1, -1): a, b = (g * 12, DRIVE0 + 1.1), (g * 12, -1.1); wall(s, *((a, b) if g > 0 else (b, a)), 0, 4.95, SANDDARK)
        s.face(at([(-12, DRIVE0), (12, DRIVE0), (12, 0), (-12, 0)], 4.95)[::-1], TILE_); [s.face([(g * 7.5, DRIVE0 + 1.1, 0), (g * 12, DRIVE0 + 1.1, 0), (g * 12, DRIVE0 + 1.1, 4.95), (g * 7.5, DRIVE0 + 1.1, 4.95)][::-g], SANDDARK) for g in (1, -1)]; [s.face([(g * 11, -1.1, 0), (g * 12, -1.1, 0), (g * 12, -1.1, 4.95), (g * 11, -1.1, 4.95)][::g], SANDDARK) for g in (1, -1)]
        for x in (-4.2, 4.2):
            for y in np.linspace(DRIVE0 + 4.5, -4.5, 5): s.block(.8, .8, 0, 4.95, SAND, x, y, 'du')
    else:
        for m, w in ((-8, 5.), (0, 5.6), (8, 5.)): s.face([(m - w / 2, -.6, 0), (m + w / 2, -.6, 0), (m + w / 2, -.6, 4.9), (m - w / 2, -.6, 4.9)], HOLE)
        s.face([(3, DRIVE0 + .6, 0), (-3, DRIVE0 + .6, 0), (-3, DRIVE0 + .6, 4.9), (3, DRIVE0 + .6, 4.9)], HOLE)
    # the two stairs, each in two flights, between walls that carry sloping balustrades
    for g in (1, -1):
        x0, x1 = sorted((g * X0, g * X1)); n = 16
        for (y0, y1, z0, z1) in ((top, land0, H, H / 2), (land1, foot, H / 2, 0.)): flight(s, x0, x1, y0, y1, z0, z1, n, SANDCAP, q > 0)
        s.face(at([(x0, land0), (x1, land0), (x1, land1), (x0, land1)], H / 2), PAVE)
        for x, out in ((g * X0, -g), (g * X1, g)):   # out: the side its outer face looks to
            line = [(x, top, H), (x, land0, H / 2), (x, land1, H / 2), (x, foot, 0)]
            for (a, b) in zip(line, line[1:]):
                if b[1] > 0:   # below the stair, outside the terrace
                    a_ = a if a[1] >= 0 else (x, 0, zs(0)); f = [(x, a_[1], 0), (x, b[1], 0), (x, b[1], b[2]), (x, a_[1], a_[2])]; s.face(f if out > 0 else f[::-1], SAND)
                if a[1] < 0:   # above the stair, inside the terrace
                    b_ = b if b[1] <= 0 else (x, 0, zs(0)); f = [(x, a[1], a[2]), (x, b_[1], b_[2]), (x, b_[1], H), (x, a[1], H)]; s.face(f[::-1] if out > 0 else f, SAND)
            if q == 0:
                low_wall(s, [(x, 0, zs(0)), (x, land0, H / 2), (x, land1, H / 2), (x, foot - .6, .25)], 0, 1.0, .42, SAND, SANDCAP); low_wall(s, [(x, top, H), (x, 0, H)], 0, 1.0, .42, SAND, SANDCAP)
                pier(s, x, foot, 0, 2.3, 1.25, SAND, ball=True); pier(s, x, (land0 + land1) / 2, H / 2, 1.5, .9, SAND); pier(s, x, top - .3, H, 1.6, 1.0, SAND, ball=True)
    # balustrades of the upper terrace and parapets of the drive
    rails = [[(-X0, 0), (X0, 0)], [(X1, 0), (HALF, 0), (HALF, DRIVE1)], [(-X1, 0), (-HALF, 0), (-HALF, DRIVE1)], [(-HALF, DRIVE0), (HALF, DRIVE0)]]
    for r in rails: low_wall(s, r, H, 1.0, .42, SAND, SANDCAP)
    if q == 0:
        for x in (-X0, -X0 / 2, 0, X0 / 2, X0): pier(s, x, 0, H, 1.35, .8, SAND)
        for g in (1, -1): pier(s, g * HALF, 0, H, 1.5, .9, SAND, ball=True); pier(s, g * HALF, DRIVE1, H, 1.5, .9, SAND); pier(s, g * HALF, DRIVE0, H, 1.5, .9, SAND); pier(s, g * 7.5, DRIVE0, H, 1.5, .9, SAND)
        for g in (1, -1):   # the two masts with their long banners at the water's edge are left to squares.py; here the parapets of the ramps
            low_wall(s, [(g * HALF, DRIVE0, H), (g * (HALF + RAMP), DRIVE0, .05)], 0, .55, .3, SANDDARK); low_wall(s, [(g * HALF, DRIVE1, H), (g * (HALF + RAMP), DRIVE1, .05)], 0, .55, .3, SANDDARK)
    return s


AXIS = dict(terrace=(-1775., 4871., -15.07))   # where the arcade opens to the fountain, and how far its axis is turned from north (degrees against the clock)


def two(name, make, near, far, x, y, turn=0., level=True, **k): part(name, (make(0), near), (make(1), far), **k); put(name, round(x, 1), round(y, 1), turn, seed=LEVEL if level else 0)


def build():
    x, y, t = AXIS['terrace']; two('bethesda terrace', terrace, 450, 5000, x, y, t, reach=3.); c = turned([(0, -10)], t, x, y)[0]; TREES.append([round(c[0], 1), round(c[1], 1), HALF + RAMP + 2, 24., t])


GONE = []


# ---- houses, bridges, rocks ----
from parks import arched, grown, hipped, parapet, posts, prism, ridge_roof   # noqa: E402

BRICK, BRICK2, CREAM, STONE, SCHIST, WOOD, BARK, SLATE, COPPER, IRON, GREENIRON = tone('96503f', 'blocks'), tone('a9604a', 'blocks'), tone('d8d2c2', 'stone'), tone('b5b0a2', 'blocks'), tone('86847c', 'blocks'), tone('6b4b36', 'wood'), tone('5a4a3a', 'wood'), tone('5a5f61', 'matt'), tone('6f9a86', 'matt'), tone('d6d1c2', 'matt'), tone('596a5a', 'matt')
ROCK, ROCK2 = tone('8b8a84', 'rock'), tone('77766f', 'rock')
ring = lambda k: ccw(OUT['houses'][k]['ring'])
spot = lambda k: (OUT['houses'][k]['x'], OUT['houses'][k]['y'])


def roof_any(s, p, z, Z, t, inset, eave=.5):
    """A roof over any outline: it rises from the eaves to a flat or a ridge `inset` metres inside."""
    P = shapely.Polygon(p); inner = None
    while inset > .4:
        inner = shapely.simplify(shapely.buffer(P, -inset, join_style='mitre'), .3)
        if not inner.is_empty and inner.area > 1: break
        inset *= .75
    out = shapely.buffer(P, eave, join_style='mitre'); o = shapely.get_coordinates(out)[:-1]; i = np.concatenate([shapely.get_coordinates(g.exterior)[:-1] for g in shapely.get_parts(inner) if g.geom_type == 'Polygon']); high = {tuple(np.round(q, 3)) for q in i}
    for tr in shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.difference(out, shapely.buffer(inner, -.01)))) if hasattr(shapely, 'constrained_delaunay_triangles') else []:
        v = ccw(shapely.get_coordinates(tr)[:3]); s.face([(*q, Z if min(np.hypot(*(i - q).T)) < .05 else z) for q in v], t)
    for g in shapely.get_parts(inner):
        if g.geom_type == 'Polygon': s.face(at(ccw(shapely.get_coordinates(g.exterior)), Z), t)
    s.face(at(ccw(o), z - .03)[::-1], DARK)


def house(k, q, wall, roof, part_=.55, inset=3., kind='any', dark=False):
    s = Solid(); p = ring(k); h = OUT['houses'][k].get('high', 6.); z = h * part_; prism(s, p, 0, z, wall, lid=False)
    if kind == 'ridge': ridge_roof(s, p, z, h, roof, .5, .35)
    elif kind == 'hip': hipped(s, p, z, h, roof, .06, .6)
    else: roof_any(s, p, z, h, roof, inset)
    if q == 0 and dark:   # a dark band of windows and doors
        P = shapely.Polygon(p); l = np.hypot(*(np.roll(p, -1, 0) - p).T)
        for i in np.argsort(-l)[:6]:
            a, b = p[i], p[(i + 1) % len(p)]; v = (b - a) / l[i]; n = np.array([v[1], -v[0]]) * .05
            for j in range(int(l[i] / 3.2)): u = a + v * (1.6 + j * 3.2 + (l[i] % 3.2) / 2 - .0) + n; s.face([(*(u - v * .6), .9), (*(u + v * .6), .9), (*(u + v * .6), min(z - .5, 2.9)), (*(u - v * .6), min(z - .5, 2.9))], HOLE)
    return s


def shelter(k, q, post, roof, z=2.7, Z=4.4, every=2.2):
    """An open pavilion: posts under a roof."""
    s = Solid(); p = ring(k); hull = ccw(shapely.get_coordinates(shapely.convex_hull(shapely.Polygon(p)))); posts(s, grown(hull, -.25), 0, z, .11 if q == 0 else .16, post, every if q == 0 else every * 2, 4); hipped(s, hull, z, Z, roof, .05, .5); return s


def blockhouse(q):
    """Blockhouse No. 1 of 1814 in the North Woods: four walls of rough stone without a roof."""
    s = Solid(); parapet(s, ring('blockhouse'), 0, 5.8, 1., SCHIST); return s


def imagine(q):
    """The Imagine mosaic of Strawberry Fields: a round of black and white stone, rays round a small middle. Pattern by memory."""
    s = Solid(); n = 32; a = np.arange(n + 1) / n * 2 * np.pi; white, black, grey = tone('dcd9d0', 'stone'), tone('3a3a39', 'stone'), tone('9a988f', 'stone'); R = 1.72; s.face(at(circle(R + .12, n), .03), grey)
    for i in range(n):
        if i % 2 == 0: s.face([(.62 * np.cos(a[i]), .62 * np.sin(a[i]), .05), (R * np.cos(a[i] - .03), R * np.sin(a[i] - .03), .05), (R * np.cos(a[i + 1] + .03), R * np.sin(a[i + 1] + .03), .05), (.62 * np.cos(a[i + 1]), .62 * np.sin(a[i + 1]), .05)], black)
    s.face(at(circle(R, n), .04), white); s.face(at(circle(.62, 16), .055), black); s.face(at(circle(.5, 16), .06), white); return s


def rock(r, G, q):
    """A hump of Manhattan schist over a mapped outline of bare rock. How high it is and where its top lies are made up."""
    p = ccw(r['ring']); P = shapely.Polygon(p); area = P.area; h = min(4.8, .11 * np.sqrt(area)) * G.uniform(.7, 1.2) * (1.5 if 'name' in r else 1.); l = shapely.LinearRing(p); n = int(np.clip(l.length / [5., 11.][q], 6, [22, 10][q])); o = np.array([l.interpolate(i / n, normalized=True).coords[0] for i in range(n)]); c = np.array(shapely.Polygon(o).representative_point().coords[0]) * .5 + o.mean(0) * .5; top = c + G.uniform(-.15, .15, 2) * np.sqrt(area)
    k = G.uniform(.62, .82, n); mid = c + (o - c) * k[:, None]; zm = h * G.uniform(.45, .8, n); k2 = G.uniform(.25, .42, n); inn = top + (o - top) * k2[:, None]; zi = h * G.uniform(.82, 1., n); out = []   # a steep foot, a rounded back, a nearly flat top
    for i in range(n): j = (i + 1) % n; out.append(([(*o[i], -.05), (*o[j], -.05), (*mid[j], zm[j]), (*mid[i], zm[i])], ROCK if i % 3 else ROCK2)); out.append(([(*mid[i], zm[i]), (*mid[j], zm[j]), (*inn[j], zi[j]), (*inn[i], zi[i])], ROCK)); out.append(([(*inn[i], zi[i]), (*inn[j], zi[j]), (*top, h)], ROCK))
    return out


def parapets(k, q, t, cap, rail=None):
    """The two parapets of a drive that crosses a path on an arch. On the flat map the path can't pass below, so the arch itself is left out."""
    s = Solid(); o = OUT['decks'][k]; p = ccw(o['ring']); d = unit(np.array(o.get('way') or (1., 0.))); e = np.array([-d[1], d[0]]); u, v = p @ d, p @ e
    for g in (1, -1):
        side = v.max() if g > 0 else v.min(); on = p[np.abs(v - side) < max(2.5, np.ptp(v) * .2)]; a, b = (on @ d).min(), (on @ d).max(); A, B = d * a + e * side, d * b + e * side
        if rail is None: low_wall(s, [A, B], 0, 1.05, .5, t, cap)
        else:
            low_wall(s, [A, B], 0, .35, .5, t, cap)
            if q == 0: s.beam((*A, 1.1), (*B, 1.1), .08, rail); [s.beam((*(A + (B - A) * f), .35), (*(A + (B - A) * f), 1.1), .05, rail) for f in np.linspace(0, 1, max(2, int((b - a) / 1.2)))]
        if q == 0: pier(s, *A, 0, 1.25, .8, t, cap); pier(s, *B, 0, 1.25, .8, t, cap)
    return s


def span(k, q, w, rise, deck, side, op=.6, open_=True, thick=.6, rail=1.1):
    a, b = np.array(OUT['spans'][k], float); m = (a + b) / 2; s = Solid(); arched(s, a - m, b - m, w, rise, thick, deck, side, rail=rail, op=op, n=[16, 8][q], open_=open_ and q == 0); return s, m


def more():
    far = 4000
    for k, wall, roof, o in (('loeb boathouse', BRICK2, COPPER, dict(part_=.55, inset=5., dark=True)), ('tavern', BRICK, SLATE, dict(part_=.5, inset=4., dark=True)), ('dairy', STONE, SLATE, dict(part_=.42, inset=3.2, dark=True)), ('kerbs boathouse', BRICK, COPPER, dict(part_=.6, kind='ridge', dark=True)), ('chess house', BRICK2, SLATE, dict(part_=.6, kind='hip', dark=True)),
                             ('swedish cottage', WOOD, BARK, dict(part_=.45, kind='ridge', dark=True)), ('mineral springs', BRICK, SLATE, dict(part_=.5, inset=4., dark=True))):
        two(k, lambda q: house(k, q, wall, roof, **o), 500, far, *spot(k)); GONE.append([[round(OUT['houses'][k]['x'] + x, 1), round(OUT['houses'][k]['y'] + y, 1)] for x, y in OUT['houses'][k]['ring']])
    for k, post, roof in (('ladies pavilion', GREENIRON, SLATE), ('cop cot', BARK, WOOD), ('summerhouse', BARK, WOOD)): two(k, lambda q: shelter(k, q, post, roof), 300, 1500, *spot(k)); GONE.append([[round(OUT['houses'][k]['x'] + x, 1), round(OUT['houses'][k]['y'] + y, 1)] for x, y in OUT['houses'][k]['ring']])
    two('blockhouse', blockhouse, 400, far, *spot('blockhouse')); GONE.append([[round(OUT['houses']['blockhouse']['x'] + x, 1), round(OUT['houses']['blockhouse']['y'] + y, 1)] for x, y in OUT['houses']['blockhouse']['ring']])
    part('imagine', (imagine(0), 500), shade=False); put('imagine', *spot('imagine')); TREES.append([*spot('imagine'), 3.5, 3.5, 0])
    for k, w, rise, deck, side, o in (('pinebank arch', 4., 3.2, WOOD, IRON, {}), ('bridge 24', 3.6, 2.6, WOOD, IRON, {}), ('bridge 27', 4., 3.2, WOOD, IRON, {}), ('bridge 28', 4., 3.4, WOOD, IRON, {}), ('glade arch', 6., 3., PALE, STONE, dict(op=.3, open_=False, thick=1.)), ('ramble arch', 2.6, 2.3, PALE, SCHIST, dict(op=.35, open_=False, thick=.8, rail=.7)), ('ramble rustic', 2., .7, WOOD, BARK, dict(op=.8, thick=.3))):
        v = [span(k, q, w, rise, deck, side, **o) for q in (0, 1)]; part(k, (v[0][0], 400), (v[1][0], 1400)); put(k, *np.round(v[0][1], 1), seed=LEVEL); a_, b_ = np.array(OUT['spans'][k], float); TREES.append([*np.round(v[0][1], 1), round(float(np.hypot(*(b_ - a_))) / 2 + 1, 1), w / 2 + 1.5, round(float(np.degrees(np.arctan2(*(b_ - a_)[::-1]))), 1)])
    for k, t, cap, rail in (('willowdell', BRICK, SANDCAP, None), ('denesmouth', SAND, SANDCAP, None), ('greengap', SCHIST, STONE, None), ('winterdale', STONE, CREAM, GREENIRON), ('trefoil', tone('7b5a4a', 'blocks'), SANDDARK, None), ('springbanks', SCHIST, SCHIST, None), ('glen span', SCHIST, SCHIST, None), ('huddlestone', SCHIST, SCHIST, None)):
        o = OUT['decks'][k]; two(k + ' arch', lambda q: parapets(k, q, t, cap, rail), 350, 1400, o['x'], o['y'], level=False)
    left = list(OUT['rocks']); G = np.random.default_rng(7); i = 0
    while left:
        c = np.round(np.mean(left[0]['ring'], 0)); near = [r for r in left if np.hypot(*(np.mean(r['ring'], 0) - c)) < 220]; left = [r for r in left if r not in near]; v = []
        for r in near:   # bare rock: no tree grows out of it
            b = ccw(shapely.get_coordinates(shapely.oriented_envelope(shapely.Polygon(r['ring'])))); m = b.mean(0); u, w_ = b[1] - b[0], b[2] - b[1]; TREES.append([round(m[0], 1), round(m[1], 1), round(float(np.hypot(*u)) * .4, 1), round(float(np.hypot(*w_)) * .4, 1), round(float(np.degrees(np.arctan2(u[1], u[0]))), 1)])
        for q in (0, 1):
            s = Solid(); g = np.random.default_rng(100 + i)
            for r in near: s.l += [(np.asarray(f, float) - (*c, 0), t) for f, t in rock(r, g, q)]
            v.append(s)
        part(f'rocks {i}', (v[0], 500), (v[1], 1400), soft=50., step=.02); put(f'rocks {i}', *c); i += 1


_first = build
def build(): _first(); more()


# ---- second part: the Mall's benches and lamps, Jane's Carousel in Brooklyn Bridge Park ----
MALL = [(-1901, 4443), (-1876, 4529), (-1824, 4703), (-1813, 4740), (-1807, 4761), (-1793, 4807), (-1789, 4822)]   # the middle of the Mall's walk (OpenStreetMap), from the statues in the south to the stair above Bethesda Terrace
MALL_WIDE, MALL_FROM, MALL_TO = 5.6, 95., 8.   # half the width of the walk; benches begin this far from the south end and stop this far before the north end
LAMPGREEN, GLASS_, BENCHWOOD, BENCHIRON = tone('2f3a33', 'matt'), tone('f6e7bf', 'lamp'), tone('5f4a36', 'wood'), tone('2c2f2e', 'matt')


def along(line, every, start=0., end=0.):
    """Places every so many metres along a line, with the way the line runs there."""
    l = shapely.LineString(line); n = int((l.length - start - end) / every); out = []
    for i in range(n + 1): s_ = start + i * every; p = np.array(l.interpolate(s_).coords[0]); q = np.array(l.interpolate(min(s_ + 1, l.length)).coords[0]) - np.array(l.interpolate(max(s_ - 1, 0)).coords[0]); out.append((p, unit(q)))
    return out


def mall(q):
    """The Mall: a row of benches along both edges of the walk, and the park's lamps between them. That benches line the Mall is real; where each one and each lamp stands is made up."""
    s = Solid(); c = np.mean(MALL, 0)
    for p, d in along(MALL, 2.3, MALL_FROM, MALL_TO):
        e = np.array([-d[1], d[0]])
        for g in (1, -1):
            o = p - c + e * g * (MALL_WIDE - .45); f = -e * g; P = lambda u, v, z: (*(o + d * u + f * v), z)   # f: the way the bench looks
            seat = [P(-.95, -.22, .43), P(.95, -.22, .43), P(.95, .24, .43), P(-.95, .24, .43)]; s.face(seat if g < 0 else seat[::-1], BENCHWOOD); back = [P(-.95, -.24, .45), P(.95, -.24, .45), P(.95, -.34, .88), P(-.95, -.34, .88)]; s.sheet(back, BENCHWOOD)
            if q == 0:
                front = [P(-.95, .24, .43), P(.95, .24, .43), P(.95, .24, .37), P(-.95, .24, .37)]; s.sheet(front, BENCHWOOD)
                for u in (-.9, .9): s.sheet([P(u, .22, 0), P(u, .22, .43), P(u, -.24, .43), P(u, -.34, .88), P(u, -.3, 0)], BENCHIRON)
    for i, (p, d) in enumerate(along(MALL, 24., 30., 6.)):
        e = np.array([-d[1], d[0]])
        for g in (1, -1):
            x, y = p - c + e * g * (MALL_WIDE + .5) + d * (6 if g > 0 else -6); n = [6, 4][q]; s.turned([(.16, 0), (.13, .5), (.06, .7), (.05, 2.9), (.1, 3.0)], n, LAMPGREEN, x, y); s.turned([(.1, 3.0), (.24, 3.25), (.22, 3.55), (.05, 3.7)], n, GLASS_, x, y); s.turned([(.25, 3.55), (.03, 3.85)], n, LAMPGREEN, x, y, 'b')
    return s


def janes(q):
    """Jane's Carousel under the Brooklyn Bridge: a carousel of 1922 in a square house of clear panes with a flat white roof (2011). Outline and height from OpenStreetMap; the horses are plain shapes."""
    s = Solid(); w = 10.85; h = 7.; clear, frame, white = tone('b9cdd0', 'glass'), tone('d9dcda', 'metal'), tone('eceeed', 'matt'); n = [20, 10][q]
    s.box(-w, w, -w, w, h - .45, h, white); s.box(-w, w, -w, w, 0, .12, tone('8f8c84', 'stone'))
    for a, b in (((-w, -w), (w, -w)), ((w, -w), (w, w)), ((w, w), (-w, w)), ((-w, w), (-w, -w))):
        a, b = np.array(a, float), np.array(b, float); m = [6, 2][q]
        for i in range(m):
            u, v = a + (b - a) * i / m, a + (b - a) * (i + 1) / m
            if q == 0: s.beam((*u, .12), (*u, h - .45), .14, frame)
            if not (q == 0 and i in (2, 3) and a[1] == -w and b[1] == -w): s.sheet([(*u, .12), (*v, .12), (*v, h - .45), (*u, h - .45)], clear)   # two panes stand open to the river walk
    # the carousel: a round floor, a tent roof on a middle drum, horses in two rings
    s.turned([(7.6, .12), (7.6, .4)], n, tone('7a5a3c', 'wood'), 0, 0, 'b'); s.turned([(1.5, .4), (1.5, 4.3)], 8, tone('c9b98f', 'matt')); s.turned([(7.9, 4.2), (7.9, 4.7)], n, tone('b5402f', 'matt')); s.turned([(7.9, 4.7), (.3, 6.1)], n, tone('d8c9a1', 'matt'), 0, 0, 'b')
    horse = [tone(c_, 'matt') for c_ in ('e8e2d2', '6b4a33', '2f2c2a', 'b98a52')]
    for r, k, off in ((6.6, [16, 8][q], 0.), (4.9, [12, 0][q], .25)):
        for i in range(k):
            v = (i + off) / k * 2 * np.pi; x, y = r * np.cos(v), r * np.sin(v); t = np.array([-np.sin(v), np.cos(v)]); z = 1.0 + .35 * (i % 2); s.beam((x, y, .4), (x, y, 4.3), .05, frame); s.beam((*(np.array([x, y]) - t * .75), z + .45), (*(np.array([x, y]) + t * .75), z + .45), .34, horse[i % 4], .5, True); s.beam((*(np.array([x, y]) + t * .7), z + .6), (*(np.array([x, y]) + t * 1.05), z + 1.15), .2, horse[i % 4], .26, True)
    return s


_second = build
def build():
    _second(); c = np.mean(MALL, 0); part('the mall', (mall(0), 260), (mall(1), 700), shade=False, step=.02); put('the mall', round(c[0], 1), round(c[1], 1))
    two("jane's carousel", janes, 400, 4000, -3580.5, -2839.1, level=False); GONE.append([[-3591.4, -2828.2], [-3591.4, -2849.9], [-3569.7, -2850.0], [-3569.7, -2828.2]])


# ---- third part: the gate of Green-Wood Cemetery, the five temple fronts of Snug Harbor ----
BROWNSTONE, BROWNCAP, SLATE2, SLATERED, TEMPLE, TEMPLEROOF = tone('7d5f4c', 'blocks'), tone('8d6f5a', 'stone'), tone('56595c', 'matt'), tone('7a4a42', 'matt'), tone('d9d3c3', 'stone'), tone('7f8683', 'matt')
HALLS = [([(-12781.6, -9508.1), (-12791.9, -9544.0), (-12807.7, -9539.5), (-12797.3, -9503.5)], 14.2, 6), ([(-12808.4, -9503.2), (-12817.9, -9535.9), (-12833.8, -9531.3), (-12824.4, -9498.6)], 14.6, 6), ([(-12833.8, -9492.6), (-12843.5, -9526.1), (-12865.4, -9519.8), (-12855.7, -9486.2)], 18.7, 8),
         ([(-12889.7, -9512.7), (-12880.8, -9482.0), (-12865.1, -9486.6), (-12874.0, -9517.3)], 14.3, 6), ([(-12890.3, -9475.9), (-12900.9, -9512.7), (-12916.6, -9508.2), (-12906.0, -9471.3)], 15.2, 6)]   # the box round each hall and its height (OpenStreetMap), and how many columns stand before it (8 before the middle one is real, 6 before the others by memory)
GATE = (-3767., -7982.3, 10.63)   # the middle of Green-Wood's gate, and how far its length is turned from east (degrees against the clock)


def spire(s, x, y, w, z, Z, top, t, cap):
    """A square pier that ends in a pointed stone roof with a finial."""
    s.block(w, w, z, Z, t, x, y); s.moulded(w, w, [(0, Z), (.12, Z + .1), (.12, Z + .3)], cap, x, y); a = np.radians(45 + np.arange(4) * 90); r = w * .72; s.loft([np.c_[x + r * np.cos(a), y + r * np.sin(a), np.full(4, Z + .3)], np.c_[x + .08 * np.cos(a), y + .08 * np.sin(a), np.full(4, top)]], cap, 'b')


def greenwood(q):
    """The gate of Green-Wood Cemetery (Richard Upjohn, 1861 to 1865): two pointed arches of brownstone under gables, three spires, the middle one the highest, and a cottage with a steep slate roof at each end.
    The outline is OpenStreetMap's. Heights are by memory (the middle spire about 32 m); the carvings over the arches are left out."""
    s = Solid(); D = 2.2   # half the depth of the gate itself
    for y, sgn in ((D, 1), (-D, -1)):
        a, b = (-6.9, y), (6.9, y); wall(s, *((a, b) if sgn > 0 else (b, a)), 0, 9.2, BROWNSTONE, [(3.45, 4.9, 4.4, 3.6), (10.35, 4.9, 4.4, 3.6)], [8, 4][q], 2 * D if sgn > 0 and q == 0 else 0., pointed=True)
        for x in (-3.45, 3.45): g = [(x - 3.3, y, 9.2), (x + 3.3, y, 9.2), (x, y, 14.6)]; s.face(g if sgn < 0 else g[::-1], BROWNSTONE)
    for x in (-3.45, 3.45):
        for g in (1, -1): r = [(x, D, 14.6), (x, -D, 14.6), (x + g * 3.3, -D, 9.2), (x + g * 3.3, D, 9.2)]; s.face(r if g > 0 else r[::-1], SLATE2)
    spire(s, 0, 0, 2.6, 0, 17.5, 32., BROWNSTONE, BROWNCAP); [spire(s, x, 0, 2.2, 0, 13., 23.5, BROWNSTONE, BROWNCAP) for x in (-7.6, 7.6)]
    if q == 0: [spire(s, x, y, .7, 9., 15.5, 18.2, BROWNSTONE, BROWNCAP) for x in (-1.6, 1.6) for y in (-1.6, 1.6)]
    for x0, x1, y0, y1 in ((8.7, 21.4, -2.2, 3.4), (-34., -8.7, -8.6, 2.2)):   # the two cottages
        p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; prism(s, p, 0, 5., BROWNSTONE, lid=False); ridge_roof(s, p, 5., 10.2, SLATE2, .5, .3)
        if q == 0:
            for u in np.arange(x0 + 2, x1 - 1, 3.2):
                for y, sgn in ((y1 + .04, 1), (y0 - .04, -1)): g = [(u - .5, y, 1.2), (u + .5, y, 1.2), (u + .5, y, 3.2), (u, y, 3.9), (u - .5, y, 3.2)]; s.face(g[::-1] if sgn > 0 else g, HOLE)
    return s


def temple(box, h, cols, q):
    """One of Sailors' Snug Harbor's Greek Revival halls (1833 to 1880): a long house whose narrow end looks to the water, with a porch of columns under a gable. Columns are plain shafts with a block for a capital."""
    b = ccw(box); l = [np.hypot(*(b[(i + 1) % 4] - b[i])) for i in range(4)]; north = np.array([.284, .959]); i = max((i for i in range(4) if l[i] < l[(i + 1) % 4] + 1e-6 or True), key=lambda i: (b[i] + b[(i + 1) % 4]) @ north - 1e6 * (l[i] > min(l) + .5)); A, B = b[i], b[(i + 1) % 4]; m = (A + B) / 2; e = unit(B - A); f = unit(m - b.mean(0)); c = b.mean(0); W, L = np.hypot(*(B - A)), max(l)
    s = Solid(); P = lambda x, y: c + e * x + f * y - c; z = h * .7; porch = 3.4; body = ccw([P(-W / 2, -L / 2), P(W / 2, -L / 2), P(W / 2, L / 2 - porch), P(-W / 2, L / 2 - porch)]); prism(s, body, 0, z, TEMPLE, lid=False)
    R = lambda x, y, zz: (*P(x, y), zz); o = .5; s.face([R(-W / 2 - o, -L / 2 - o, z), R(0, -L / 2 - o, h), R(0, L / 2 + o, h), R(-W / 2 - o, L / 2 + o, z)][::-1], TEMPLEROOF); s.face([R(W / 2 + o, -L / 2 - o, z), R(0, -L / 2 - o, h), R(0, L / 2 + o, h), R(W / 2 + o, L / 2 + o, z)], TEMPLEROOF)
    for y, sgn in ((L / 2, 1), (-L / 2, -1)): g = [R(-W / 2 - o, y, z), R(W / 2 + o, y, z), R(0, y, h)]; s.face(g[::-1] if sgn > 0 else g, TEMPLE)
    s.face([R(-W / 2 - o, -L / 2 - o, z - .02), R(W / 2 + o, -L / 2 - o, z - .02), R(W / 2 + o, L / 2 + o, z - .02), R(-W / 2 - o, L / 2 + o, z - .02)][::-1], TEMPLE); band = [P(-W / 2, L / 2 - .5), P(W / 2, L / 2 - .5), P(W / 2, L / 2), P(-W / 2, L / 2)]; prism(s, ccw(band), z - 1.5, z, TEMPLE, lid=False); prism(s, ccw([P(-W / 2 - .6, L / 2 - porch), P(W / 2 + .6, L / 2 - porch), P(W / 2 + .6, L / 2 + 1.6), P(-W / 2 - .6, L / 2 + 1.6)]), 0, .9, TEMPLE)
    for k in range(cols): x = -W / 2 + .9 + k * (W - 1.8) / (cols - 1); xy = P(x, L / 2 - .7); s.turned([(.52, .9), (.44, z - 2.1), (.6, z - 1.9), (.6, z - 1.5)], [10, 6][q], TEMPLE, *xy)
    if q == 0:
        for k in range(cols - 1): x = -W / 2 + .9 + (k + .5) * (W - 1.8) / (cols - 1); a_ = P(x - .55, L / 2 - porch + .04); b_ = P(x + .55, L / 2 - porch + .04); s.face([(*b_, 1.4), (*a_, 1.4), (*a_, 4.0), (*b_, 4.0)], HOLE); s.face([(*b_, 5.4), (*a_, 5.4), (*a_, min(z - 2.2, 7.6)), (*b_, min(z - 2.2, 7.6))], HOLE)
    return s, c


_third = build
def build():
    _third(); x, y, t = GATE; two('green-wood gate', greenwood, 500, 5000, x, y, t)
    for i, (box, h, cols) in enumerate(HALLS): v = [temple(box, h, cols, q) for q in (0, 1)]; part(f'snug harbor {i}', (v[0][0], 450), (v[1][0], 4000)); put(f'snug harbor {i}', *np.round(v[0][1], 1), seed=LEVEL); GONE.append([[round(a, 1), round(b, 1)] for a, b in box])
    GONE.append([[-3800.4, -7984.2], [-3747.1, -7974.2], [-3745.0, -7985.8], [-3798.3, -7995.8]])


# ---- fourth part (job 209): the great stair of Fort Greene Park
STAIR = (-2212.1, -4191.0, -43.25)   # the foot of the stair below the Prison Ship Martyrs' Monument, in the middle, and the way up (degrees from east); both from OpenStreetMap


def martyrs_stair(q):
    """The granite stair of 1908 up to the monument: 28 m wide, two flights of 34 and 33 steps (counts from OpenStreetMap) with a landing between, low walls at the sides and the door of the crypt at the foot.
    It lies on the ground and leans with it: with hills the hill carries it up, so each step is only a low wedge here. Own axes: x across, y up the hill."""
    s = Solid(); g, dark, wall_ = tone('aaa79f', 'blocks'), tone('8d8a83', 'stone'), tone('b5b2a9', 'stone'); half, run = 14., 13.5; flights = ((0., 34), (29.7, 33))
    for y0, n in flights:
        m = n if q < 1 else n // 3; d = run / m
        for i in range(m): y = y0 + i * d; s.face([(-half, y, 0), (half, y, 0), (half, y, .13), (-half, y, .13)], dark); s.face([(-half, y, .13), (half, y, .13), (half, y + d, .02), (-half, y + d, .02)], g)
    s.face([(-half, run, .03), (half, run, .03), (half, 29.7, .03), (-half, 29.7, .03)], g); s.face([(-half, 43.2, .03), (half, 43.2, .03), (half, 49., .03), (-half, 49., .03)], g)
    for e in (-1, 1): s.box(*sorted((e * half, e * (half + 1.1))), -1., 49., 0, .75, wall_, 'd'); s.box(*sorted((e * (half - .2), e * (half + 1.6))), -2.4, -.6, 0, 1.5, wall_, 'd')
    s.box(-2.3, 2.3, -5.6, -3.4, 0, 2.1, wall_, 'd'); s.sheet([(-.7, -5.62, 0), (.7, -5.62, 0), (.7, -5.62, 1.7), (-.7, -5.62, 1.7)], tone('3b4a3f', 'bronze'))   # the crypt's door (its place is real, its look is not)
    out = Solid(); out.put(s, turn=STAIR[2] - 90); return out


_fourth = build
def build():
    _fourth(); x, y, t = STAIR; two('martyrs stair', martyrs_stair, 300, 2500, x, y, 0., level=False); a = np.radians(t); TREES.append([round(x + 24 * np.cos(a), 1), round(y + 24 * np.sin(a), 1), 16., 27., round(t - 90, 1)])


# ---- Van Cortlandt House (1748), the oldest house in the Bronx
MANOR = (4659., 17893.); MANOR_RING = [[4667.2, 17900.0], [4665.8, 17900.2], [4664.5, 17893.0], [4666.8, 17892.6], [4663.8, 17876.8], [4654.9, 17878.5], [4646.7, 17880.0], [4648.2, 17887.9], [4658.2, 17886.0], [4659.7, 17893.9], [4658.0, 17894.2], [4659.0, 17899.9], [4651.7, 17901.2], [4653.4, 17910.1], [4668.6, 17907.3]]   # OpenStreetMap


def manor(q):
    """Rough grey fieldstone with brick round the windows, white frames, hipped roofs with dormers and tall chimneys: a main house looking south and a wing to the north.
    The outline and the height of 12 m are real; the split into three blocks, the windows, dormers and chimneys are by memory of the house."""
    s = Solid(); stone, brick, white, glass, roof, dark = tone('857c6f', 'blocks'), tone('8a5546', 'blocks'), tone('e4e1d8', 'matt'), tone('232a2e', 'glass'), tone('4d4a47', 'blocks'), tone('5a3a30', 'blocks'); o = np.array(MANOR)
    blocks = (([(4646.7, 17880.0), (4663.8, 17876.8), (4665.3, 17884.7), (4648.2, 17887.9)], 6.6, 10.4, 5), ([(4658.2, 17886.0), (4665.3, 17884.7), (4667.6, 17899.2), (4659.4, 17900.6)], 6.0, 9.2, 4), ([(4651.7, 17901.2), (4667.0, 17898.4), (4668.6, 17907.3), (4653.4, 17910.1)], 5.6, 8.6, 4))
    for ring, z, Z, bays in blocks:
        p = ccw(np.array(ring) - o); prism(s, p, 0, z, stone, lid=False); ridge_roof(s, p, z, Z, roof, .45, .5); s.loft([at(grown(p, .12), z - .28), at(grown(p, .3), z)], white)
        if q: continue
        for i in range(4):
            a, b = p[i], p[(i + 1) % 4]; l = np.hypot(*(b - a)); d = (b - a) / l; out = np.array([d[1], -d[0]]); n = bays if l > 12 else 2
            for k in range(n):
                for z0, h in ((1.0, 1.9), (4.0, 1.6)):
                    if z0 + h > z - .3: continue
                    c = a + d * l * (k + .5) / n
                    for w, hh, off, t in ((.78, h + .5, .03, brick), (.6, h + .12, .05, white), (.48, h - .1, .07, glass)): u, v = c - d * w + out * off, c + d * w + out * off; s.face([(*u, z0 + (h - hh) / 2), (*v, z0 + (h - hh) / 2), (*v, z0 + (h + hh) / 2), (*u, z0 + (h + hh) / 2)], t)
            if l > 12 and bays == 5:   # dormers on the long sides of the main house, ; every block has a chimney at each end of the ridge
                for k in range(n - 2): c = a + d * l * (k + 1.5) / n - out * 1.3; s.put(solid_box(1.3, 1.5, 1.5, white, glass), *c, z + .5, turn=np.degrees(np.arctan2(out[1], out[0])) + 90)
        m = p.mean(0); long_ = unit(p[1] - p[0]) if np.hypot(*(p[1] - p[0])) > np.hypot(*(p[2] - p[1])) else unit(p[2] - p[1]); L = max(np.hypot(*(p[1] - p[0])), np.hypot(*(p[2] - p[1])))
        for e in (-1, 1): c = m + long_ * e * (L / 2 - 2.6); s.block(1.2, 1.2, Z - 1.6, Z + 1.7, dark, *c)
    a, b = np.array(blocks[0][0][0]) - o, np.array(blocks[0][0][1]) - o; d = unit(b - a); out = np.array([d[1], -d[0]]); c = (a + b) / 2   # the door in the middle of the south front, under a small porch
    for w, h, off, t in ((1.0, 3.0, .09, white), (.55, 2.2, .12, tone('2e3d33', 'matt'))): u, v = c - d * w + out * off, c + d * w + out * off; s.face([(*u, .3), (*v, .3), (*v, .3 + h), (*u, .3 + h)], t)
    s.put(solid_box(3.2, 1.6, .3, tone('9a968c', 'stone'), tone('9a968c', 'stone')), *(c + out * .8), 0, turn=np.degrees(np.arctan2(d[1], d[0]))); return s


def solid_box(w, d, h, t, front):
    """A small box round its middle, standing on z = 0, its front (towards -y) in another tone: a dormer or a step."""
    s = Solid(); s.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, t, 'd'); s.face([(-w / 2 + .15, -d / 2 - .02, .2), (w / 2 - .15, -d / 2 - .02, .2), (w / 2 - .15, -d / 2 - .02, h - .15), (-w / 2 + .15, -d / 2 - .02, h - .15)], front); return s


_fifth = build
def build():
    _fifth(); two('van cortlandt house', manor, 450, 4000, *MANOR); GONE.append(MANOR_RING); TREES.append([MANOR[0], MANOR[1], 13., 19., 0])


# ---- the East Coast Memorial in the Battery (1963): eight granite pylons, 5.8 m high, with the names of those lost in the Atlantic
PYLONS = [[[-5594.8, -3101.9], [-5597.1, -3097.3], [-5596.4, -3096.9], [-5594.1, -3101.5]], [[-5588.9, -3093.5], [-5586.6, -3098.0], [-5587.3, -3098.4], [-5589.7, -3093.8]], [[-5581.9, -3089.7], [-5579.6, -3094.3], [-5580.3, -3094.7], [-5582.7, -3090.1]], [[-5575.5, -3086.4], [-5574.7, -3086.0], [-5572.4, -3090.6], [-5573.1, -3090.9]], [[-5563.0, -3107.8], [-5565.9, -3103.6], [-5565.2, -3103.1], [-5562.3, -3107.3]], [[-5569.6, -3112.4], [-5572.5, -3108.2], [-5571.8, -3107.7], [-5568.9, -3111.9]], [[-5576.1, -3116.8], [-5579.0, -3112.6], [-5578.3, -3112.2], [-5575.4, -3116.3]], [[-5585.0, -3116.7], [-5582.1, -3120.9], [-5582.8, -3121.4], [-5585.7, -3117.2]]]   # OpenStreetMap, with their height


def pylons(q):
    """Outlines and height are real. The lines of names are only hinted at, as fine dark rows."""
    s = Solid(); o = np.array(PYLONS[0]).mean(0) * 0 + np.array([-5580., -3103.]); g, rows = tone('b9b6ae', 'stone'), tone('8f8c85', 'stone')
    for r in PYLONS:
        p = ccw(np.array(r) - o); prism(s, grown(p, .12), 0, .25, g); prism(s, p, .25, 5.8, g)
        if q: continue
        for i in range(4):
            a, b = p[i], p[(i + 1) % 4]; l = np.hypot(*(b - a))
            if l < 2: continue
            d = (b - a) / l; out = np.array([d[1], -d[0]]) * .02
            for z in np.arange(.9, 5.3, .22): u, v = a + d * .3 + out, b - d * .3 + out; s.face([(*u, z), (*v, z), (*v, z + .09), (*u, z + .09)], rows)
    return s


_sixth = build
def build():
    _sixth(); two('east coast memorial', pylons, 300, 2500, -5580., -3103.)


# ---- seventh part: family tombs in Green-Wood and Woodlawn ----
TOMBS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tombs.json')))   # [x, y, turn, width, depth] of the mapped tombs (OpenStreetMap), see the README
TOMB = [(2.8, 3.4, 2.7), (4.2, 5.2, 3.3), (6.6, 8.4, 4.3)]   # three sizes: width, depth, height of the walls


def tomb(q, k):
    """A family tomb: a little temple of grey granite on a step, a gable to the front (-y) with a bronze door below it; the largest has a porch of four columns. All by eye; no tomb is drawn after its own."""
    w, d, h = TOMB[k]; s = Solid(); g, g2, roof, door = tone(['a9a69f', 'b4b0a6', '9d9b97'][k], 'stone'), tone('8e8b85', 'stone'), tone('7d7b76', 'stone'), tone('3c4a3f', 'bronze'); porch = 1.5 if k == 2 else 0.; y0, y1 = -d / 2 + porch, d / 2; e = .18
    s.box(-w / 2 - .25, w / 2 + .25, -d / 2 - .25, d / 2 + .25, -.4, .22, g2, 'd'); s.box(-w / 2, w / 2, y0, y1, .22, h, g, 'du')
    s.box(-w / 2 - e, w / 2 + e, -d / 2 - e, d / 2 + e, h, h + .28, g2, '' if porch else 'd'); z, r = h + .28, h + .28 + w * .27
    A, B, C, D = (-w / 2 - e, -d / 2 - e, z), (w / 2 + e, -d / 2 - e, z), (w / 2 + e, d / 2 + e, z), (-w / 2 - e, d / 2 + e, z); U, V = (0, -d / 2 - e, r), (0, d / 2 + e, r); s.face([B, C, V, U], roof); s.face([D, A, U, V], roof); s.face([A, B, U], g); s.face([C, D, V], g)
    dw, dh = min(.55, w * .2), min(2.1, h - .75); s.face([(-dw, y0 - .03, .22), (dw, y0 - .03, .22), (dw, y0 - .03, .22 + dh), (-dw, y0 - .03, .22 + dh)], door)
    if q: return s
    f = y0 - .05; s.face([(-dw - .14, f + .03, .22), (-dw, f + .03, .22), (-dw, f + .03, .36 + dh), (-dw - .14, f + .03, .36 + dh)], g2); s.face([(dw, f + .03, .22), (dw + .14, f + .03, .22), (dw + .14, f + .03, .36 + dh), (dw, f + .03, .36 + dh)], g2); s.face([(-dw - .14, f + .03, .22 + dh), (dw + .14, f + .03, .22 + dh), (dw + .14, f + .03, .36 + dh), (-dw - .14, f + .03, .36 + dh)], g2)
    if porch:
        for x in (-w / 2 + .45, -w / 6, w / 6, w / 2 - .45): s.turned([(.3, .22), (.3, .4), (.23, .44), (.2, h - .2), (.29, h - .12), (.29, h)], 8, g, x, -d / 2 + .4)
        s.box(-w / 2 - .25, w / 2 + .25, -d / 2 - .9, -d / 2 - .25, -.4, .1, g2, 'd')
    else:
        for x in (-w / 2, w / 2 - .3): s.box(x, x + .3, y0 - .06, y0, .22, h, g2, 'df')   # corner piers beside the door
        s.box(-w / 2 - .1, w / 2 + .1, -d / 2 - .8, -d / 2 - .25, -.4, .1, g2, 'd')
    for side in (-1, 1):   # a small window of coloured glass in each long wall of the larger ones
        if k: x = side * (w / 2 + .02); s.face([(x, -.3 * side, h * .5), (x, .3 * side, h * .5), (x, .3 * side, h * .5 + .9), (x, -.3 * side, h * .5 + .9)], tone('2b3540', 'glass'))
    return s


_seventh = build
def build():
    _seventh()
    for k in range(3): part(f'tomb {k}', (tomb(0, k), 160), (tomb(1, k), 1500))
    for x, y, t, w, d in TOMBS:
        k = 0 if w < 3.4 else 1 if w < 5.6 else 2; put(f'tomb {k}', x, y, t, seed=LEVEL); W, D = TOMB[k][:2]; GONE.append([[round(float(v), 1) for v in p] for p in turned([(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)], t, x, y)])


# ---- eighth part: Saint Calixtus Chapel in First Calvary Cemetery ----
CALIXTUS = (1506.5, 230.8, 19.3)   # the middle of its mapped outline, and how far its long axis is turned; the front looks to +x here
CALIXTUS_RING = [[-16.0, -6.0], [-16.3, -3.7], [-15.0, -1.4], [-5.5, 2.4], [-8.3, 3.7], [-6.8, 7.2], [-4.0, 5.9], [-4.9, 8.7], [2.7, 11.3], [3.7, 8.6], [7.3, 6.8], [11.0, 8.1], [11.7, 9.9], [12.9, 9.3], [12.4, 7.9], [14.5, 1.9], [15.9, 0.8], [15.0, -0.5], [13.4, 0.4], [9.9, -0.8], [8.2, -4.4], [9.1, -7.2], [1.7, -9.8], [0.7, -6.9], [-0.7, -9.9], [-4.1, -8.4], [-2.8, -5.4], [-11.9, -8.4], [-14.0, -8.0], [-15.7, -6.5]]


def chapel(q):
    """Saint Calixtus Chapel of 1908: a chapel on the plan of a cross with a round apse, and over the crossing a tall dome drawn out to a point, after the Sacre-Coeur in Paris, with a figure on top.
    The plan and the height are mapped; walls, roofs, windows, the four small domes and all colours are by memory and eye."""
    s = Solid(); g, g2, tile, glass, door = tone('c6c1b2', 'stone'), tone('aeaa9c', 'stone'), tone('8c5a45', 'matt'), tone('232a33', 'glass'), tone('4a3526', 'wood'); W, H, R = 4.3, 8., 11.2; cx = 2.3   # half width of the nave, eaves, ridge; the crossing

    def gable(x0, x1, y0, y1, along):
        """A gabled roof over a box, the ridge along x or y, with its end walls."""
        if along == 'x': m = (y0 + y1) / 2; A, B, C, D, U, V = (x0, y0, H), (x1, y0, H), (x1, y1, H), (x0, y1, H), (x0, m, R), (x1, m, R); s.face([A, B, V, U], tile); s.face([C, D, U, V], tile); s.face([B, C, V], g); s.face([D, A, U], g)
        else: m = (x0 + x1) / 2; A, B, C, D, U, V = (x0, y0, H), (x1, y0, H), (x1, y1, H), (x0, y1, H), (m, y0, R), (m, y1, R); s.face([B, C, V, U], tile); s.face([D, A, U, V], tile); s.face([A, B, U], g); s.face([C, D, V], g)

    def window(x, y, nx, ny, w, z0, z1):
        """A round-headed window on a wall whose outward side is (nx, ny)."""
        if q: return
        tx, ty = -ny, nx; o = .04; p = [(-w, z0), (w, z0), (w, z1 - w)] + [(w * np.cos(a), z1 - w + w * np.sin(a)) for a in np.linspace(0, np.pi, 7)[1:-1]] + [(-w, z1 - w)]; s.face([(x + nx * o + tx * u, y + ny * o + ty * u, z) for u, z in p], glass)

    s.box(-12.8, 13.5, -W, W, 0, H, g, 'du'); gable(-12.8, 13.5, -W, W, 'x')   # the nave
    s.box(cx - 4., cx + 4., -9.8, 9.8, 0, H, g, 'du'); gable(cx - 4., cx + 4., -9.8, 9.8, 'y')   # the transept
    s.turned([(W, 0), (W, H)], 12, g, -12.8, 0, start=90, arc=180); s.turned([(W + .25, H), (0, R - .6)], 12, tile, -12.8, 0, start=90, arc=180)   # the apse
    for i in (-1, 1):
        for j in (-1, 1):   # chapels in the four corners of the cross, each under a small dome
            x, y = cx + i * 6.1, j * 6.2; s.box(x - 2.1, x + 2.1, y - 2., y + 2., 0, 6.4, g, 'd'); s.turned([(1.5, 6.4), (1.5, 7.3), (1.35, 8.1), (.9, 8.9), (.3, 9.4), (0, 9.9)], 8, g2, x, y); window(x + i * 2.1, y, i, 0, .45, 2.2, 4.8)
    for x in (-10., -6.4) + (() if q else (9.2, 11.4)):
        for j in (-1, 1): window(x, j * W, 0, j, .5, 3., 6.6)
    for j in (-1, 1): window(cx, j * 9.8, 0, j, 1.1, 2.6, 7.2)
    # the front: a doorway in a deep arch, a round window over it, and two round turrets at the corners
    window(13.5, 0, 1, 0, 1.15, 0, 4.4); s.face([(13.56, -.85, 0), (13.56, .85, 0), (13.56, .85, 3.), (13.56, -.85, 3.)], door)
    if not q: s.face([(13.55, 1.0 * np.cos(a), 7.2 + 1.0 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 13)[:-1]], glass); s.box(13.5, 14.6, -2.6, 2.6, -.3, .2, g2, 'd'); s.box(14.6, 15.4, -2.6, 2.6, -.3, .0, g2, 'd')
    for j in (-1, 1): s.turned([(.95, 0), (.95, 9.6), (1.1, 9.7), (1.1, 10.), (0, 12.4)], 8, g2, 13.3, j * 4.2)
    # the dome: an eight-sided drum with a window in each side, a cornice, the dome drawn out upward, a lantern and the figure
    s.turned([(4.6, R - 1.6), (4.6, 15.2), (4.9, 15.4), (4.9, 15.8), (4.45, 15.9)], 8, g, cx, 0, start=22.5); s.turned([(4.45, 15.9), (4.3, 17.2), (3.8, 18.8), (3.0, 20.2), (2.0, 21.2), (1.0, 21.8)], 8 if q else 16, g2, cx, 0, start=22.5)
    s.turned([(1.0, 21.8), (1.0, 22.9), (1.2, 23.), (0, 24.)], 8, g, cx, 0, 'b'); s.turned([(.22, 24.), (.3, 24.9), (.16, 25.5), (.2, 25.8), (0, 26.)], 6, tone('6f7a6a', 'bronze'), cx, 0)
    if not q:
        for k in range(8): a = np.radians(45 * k); window(cx + 4.25 * np.cos(a), 4.25 * np.sin(a), np.cos(a), np.sin(a), .5, 12., 14.6)
    return s


_eighth = build
def build():
    _eighth(); x, y, t = CALIXTUS; two('saint calixtus chapel', chapel, 500, 5000, x, y, t); GONE.append([[round(x + a, 1), round(y + b, 1)] for a, b in CALIXTUS_RING])


# ---- ninth part: the great domed tomb and the old gatehouse of First Calvary ----
DOMED = (1857., 366.9, -62.3); GATEHOUSE = (1470.1, 667.8, 34.8)
DOMED_RING = [[1.1, 4.5], [2.3, 5.1], [5.2, -0.4], [4.3, -0.9], [5.1, -2.5], [3.8, -3.1], [3.5, -4.9], [2.0, -5.8], [0.3, -5.4], [-0.7, -5.5], [-2.3, -4.9], [-5.3, 0.9], [-4.6, 1.3], [-5.2, 2.5], [-4.2, 3.0], [-3.4, 5.0], [-1.8, 5.5], [-0.6, 4.9], [0.6, 5.5]]
GATEHOUSE_RING = [[5.3, 7.1], [8.0, 1.0], [8.5, -0.6], [5.0, -3.1], [6.0, -4.6], [-1.1, -9.5], [-4.7, -4.3], [-5.7, -5.1], [-8.6, -0.9], [-9.0, 1.7], [-3.2, 5.7], [2.5, 9.0], [4.1, 8.8]]


def domed_tomb(q):
    """The largest tomb of Calvary: a granite chapel with a round end on two sides and a dome on a drum. Outline and height (13 m) are mapped, all else is by eye."""
    s = Solid(); g, g2, door = tone('a5a39d', 'stone'), tone('8d8b86', 'stone'), tone('3c4a3f', 'bronze')
    s.box(-4.2, 4.2, -3.4, 3.4, -.4, .35, g2, 'd'); s.box(-3.9, 3.9, -3.1, 3.1, .35, 6.2, g, 'du'); s.box(-4.1, 4.1, -3.3, 3.3, 6.2, 6.7, g2, 'd')
    for i in (-1, 1): s.turned([(2.6, .35), (2.6, 5.2), (2.8, 5.3), (2.8, 5.6), (0, 6.6)], 10, g, i * 3.9, 0, start=-90 if i > 0 else 90, arc=180)
    s.turned([(3., 6.7), (3., 8.6), (3.25, 8.7), (3.25, 9.), (2.9, 9.1), (2.6, 10.3), (1.9, 11.3), (1., 12.), (.35, 12.3), (.35, 12.8), (0, 13.1)], 8 if q else 14, g, 0, 0)
    s.face([(-.7, -3.14, .35), (.7, -3.14, .35), (.7, -3.14, 3.2), (-.7, -3.14, 3.2)], door)
    if not q:
        for x in (-2.6, -1.3, 1.3, 2.6): s.turned([(.3, .35), (.24, .5), (.21, 5.), (.3, 5.1), (.3, 5.3)], 8, g, x, -4.)
        s.box(-3.3, 3.3, -4.5, -3.1, 5.3, 6.2, g2, 'f'); s.face([(-3.3, -4.5, 6.2), (3.3, -4.5, 6.2), (0, -4.5, 7.4)], g); s.face([(3.3, -4.5, 6.2), (3.3, -3.1, 6.2), (0, -3.1, 7.4), (0, -4.5, 7.4)], g2); s.face([(-3.3, -3.1, 6.2), (-3.3, -4.5, 6.2), (0, -4.5, 7.4), (0, -3.1, 7.4)], g2); s.box(-3.5, 3.5, -4.7, -3.4, -.4, .35, g2, 'd')
    return s


def gatehouse(q):
    """Calvary's gatehouse of 1892 on Greenpoint Avenue: red brick with steep slate roofs and a round corner tower. Outline and height are mapped; the shape of the roofs, the tower and the windows are by memory and eye."""
    s = Solid(); brick, trim, slate, glass = tone('5c3932', 'matt'), tone('b9a58c', 'stone'), tone('4b4e55', 'matt'), tone('232a33', 'glass'); w, d, h = 7.6, 6.2, 6.4
    s.box(-w, w, -d, d, 0, h, brick, 'du'); s.box(-w - .1, w + .1, -d - .1, d + .1, -.2, .7, trim, 'd'); s.box(-w - .15, w + .15, -d - .15, d + .15, h, h + .3, trim, 'd')
    z, r = h + .3, 11.; A, B, C, D, U, V = (-w - .4, -d - .4, z), (w + .4, -d - .4, z), (w + .4, d + .4, z), (-w - .4, d + .4, z), (-w + 4.4, 0, r), (w - 4.4, 0, r); s.face([A, B, V, U], slate); s.face([C, D, U, V], slate); s.face([B, C, V], slate); s.face([D, A, U], slate)
    s.turned([(2.1, 0), (2.1, 9.2), (2.35, 9.3), (2.35, 9.6), (0, 12.5)], 10, brick, w - .3, -d + .3); s.turned([(2.36, 9.3), (2.36, 9.6)], 10, trim, w - .3, -d + .3); s.turned([(2.4, 9.6), (0, 12.5)], 10, slate, w - .3, -d + .3)
    if q: return s
    for x in np.arange(-w + 1.6, w - 2.5, 2.4):
        for z0 in (1.4, 4.): s.face([(x - .45, -d - .03, z0), (x + .45, -d - .03, z0), (x + .45, -d - .03, z0 + 1.6), (x - .45, -d - .03, z0 + 1.6)], glass); s.face([(x + .45, d + .03, z0), (x - .45, d + .03, z0), (x - .45, d + .03, z0 + 1.6), (x + .45, d + .03, z0 + 1.6)], glass)
    for x in (-3., 2.): s.put(solid_box(1.5, 1.1, 1.7, slate, glass), x, -d + 1.6, z + 1.4)   # dormers
    s.box(-w + 3.6, -w + 4.3, -.35, .35, r - 1., r + 1.6, brick, 'd'); s.box(w - 5.2, w - 4.5, -.35, .35, r - 1., r + 1.6, brick, 'd')
    return s


_ninth = build
def build():
    _ninth()
    for name, make, (x, y, t), ring in (('calvary domed tomb', domed_tomb, DOMED, DOMED_RING), ('calvary gatehouse', gatehouse, GATEHOUSE, GATEHOUSE_RING)): two(name, make, 350, 3500, x, y, t); GONE.append([[round(x + a, 1), round(y + b, 1)] for a, b in ring])


# ---- tenth part: the deck over the FDR Drive at Carl Schurz Park ----
FINLEY = [(347, 4645), (434, 4738), (573, 4938), (600, 4984), (622, 5039), (636, 5102), (637, 5159), (631, 5212)]   # the highway's line under John Finley Walk (OpenStreetMap, tunnel=yes)


def finley(q, line=None, half=11., high=5.5):
    """John Finley Walk: the promenade that covers the FDR Drive along Carl Schurz Park, so that the highway doesn't lie open beside the park. The line is mapped; the width (22 m), the height (5.5 m),
    the openings to the river and the paving are by eye. On the flat map the park doesn't climb to it: its side to the park is a plain wall."""
    line = FINLEY if line is None else line; s = Solid(); o = np.array(line, float).mean(0); l = shapely.LineString(np.array(line, float) - o); wall, top, dark, rail = tone('7b7872', 'stone'), tone('605f5b', 'stone'), tone('1c1d1f', 'matt'), tone('3a3d40', 'metal')
    ring = shapely.get_coordinates(l.buffer(half, cap_style='flat', join_style='mitre').simplify(.3).exterior)[:-1]; prism(s, ring, 0, high, wall, top)
    for side, h in ((-half - .02, .0), (half + .02, 0.)):   # a railing along both edges, and on the river's side (the right, going north) the openings through which the cars see the river
        e = l.offset_curve(side * (1 - .03)); n = int(e.length / (4. if q else 2.))
        for i in range(n): a, b = e.interpolate(i / n, True).coords[0], e.interpolate((i + .35 if q else i + .08) / n, True).coords[0]; q or s.sheet([(*a, high), (*b, high), (*b, high + 1.1), (*a, high + 1.1)], rail)
        a = [e.interpolate(i / n, True).coords[0] for i in range(n + 1)]; [s.sheet([(*a[i], high + 1.), (*a[i + 1], high + 1.), (*a[i + 1], high + 1.12), (*a[i], high + 1.12)], rail) for i in range(n)]
    e = l.offset_curve(-half - .06); n = int(e.length / 9.)
    for i in range(n): a, b = e.interpolate((i + .2) / n, True).coords[0], e.interpolate((i + .8) / n, True).coords[0]; s.sheet([(*a, .6), (*b, .6), (*b, high - 1.3), (*a, high - 1.3)], dark)
    return s


_tenth = build
def build():
    _tenth(); o = np.array(FINLEY, float).mean(0); two('john finley walk', finley, 400, 4000, float(o[0]), float(o[1]), level=False)


# ---- eleventh part: the same deck at the United Nations, whose grounds reach over the FDR Drive to the river ----
NATIONS = [(-1530.2, 2007.1), (-1280.2, 2402.6)]   # moved 5 m inland and 32 m wide, so that the service road beside the highway is covered too;   # the highway's line under the grounds (OpenStreetMap, tunnel=yes), between about 42nd and 48th Street


_eleventh = build
def build():
    _eleventh(); o = np.array(NATIONS, float).mean(0); two('united nations deck', lambda q: finley(q, NATIONS, 16., 11.5), 400, 4000, float(o[0]), float(o[1]), level=False)   # higher: buses and lamps of the highway stood through a deck of 5.5 m, because the map carries parts of the highway 6 to 7 m up here


# ---- twelfth part: the Brooklyn Heights Promenade over the Brooklyn-Queens Expressway ----
HEIGHTS = [(-3891., -3335.), (-3925., -3400.), (-4087., -3846.)]   # the covered highway's line (OpenStreetMap, covered=yes), going south, so that the openings look west to the harbour


_twelfth = build
def build():
    _twelfth(); o = np.array(HEIGHTS, float).mean(0); two('brooklyn heights promenade', lambda q: finley(q, HEIGHTS, 10.), 400, 4000, float(o[0]), float(o[1]), level=False)   # really two roadways one above the other under the walk; here one deck over the road as the map has it


# ---- thirteenth part: the two entrance houses of the 72nd Street subway station on Broadway ----
SEVENTY = {'old': ((-2698.2, 5388.4, -5.4), 11.8, 15.9), 'new': ((-2690.9, 5442.9, -8.), 13.3, 27.8)}   # middle and turn, width, length: read off the city's aerial photo of 2024
SEVENTY_GONE = [[(-2704.6, 5381.3), (-2693.3, 5380.0), (-2691.6, 5395.2), (-2702.9, 5396.5)], [(-2691.5, 5457.3), (-2695.6, 5429.9), (-2690.5, 5429.2), (-2686.4, 5456.6)], [(-2690., 5429.4), (-2686.6, 5429.), (-2682.6, 5455.4), (-2686., 5456.4)]]


def gabled(s, w, d, z, Z, eave, over, roof, under, strip, lift, glass, bar, bars):
    """A gabled roof with its ridge along y over a house w by d, and a raised strip of glass `strip` wide along the ridge."""
    W, D, r = w / 2 + eave, d / 2 + over, strip / 2; at_ = lambda x: z + (Z - z) * (1 - abs(x) / (w / 2))
    for i in (-1, 1):
        a, b = (i * W, -D, at_(W)), (i * W, D, at_(W)); c, e = (i * r, D, at_(r)), (i * r, -D, at_(r)); f = [a, b, c, e]; s.face(f if i > 0 else f[::-1], roof); f = [(x, y, h - .14) for x, y, h in f]; s.face(f[::-1] if i > 0 else f, under)
        s.face([a, b, (*b[:2], b[2] - .2), (*a[:2], a[2] - .2)][::1 if i < 0 else -1], roof)   # the gutter
        k = at_(r); g = [(i * r, -D + .3, k), (i * r, D - .3, k), (i * r, D - .3, k + lift), (i * r, -D + .3, k + lift)]; s.face(g if i > 0 else g[::-1], bar); g = [(i * (r + .12), -D + .3, k + lift), (i * (r + .12), D - .3, k + lift), (0, D - .3, Z + lift + .15), (0, -D + .3, Z + lift + .15)]; s.face(g if i > 0 else g[::-1], glass)
        for y in np.linspace(-D + .3, D - .3, bars): s.beam((i * (r + .12), y, k + lift + .03), (0, y, Z + lift + .18), .1, bar)
    for y, o in ((-D + .3, 1), (D - .3, -1)): s.face([(-r, y, at_(r)), (r, y, at_(r)), (r, y, at_(r) + lift), (0, y, Z + lift + .15), (-r, y, at_(r) + lift)][::o], bar)
    s.beam((0, -D + .3, Z + lift + .2), (0, D - .3, Z + lift + .2), .16, bar)


def seventy_old(q):
    """The control house of 1904 south of 72nd Street: one floor of buff brick on a granite foot, limestone corners, a gable at each end and a metal roof with a strip of glass. Outline and roof: the aerial photo. Heights by eye. Walls, doors, windows: by memory."""
    s = Solid(); brick, lime, granite, copper, under, pane, door, frame = tone('9d8a6b', 'stone'), tone('c4bdac', 'stone'), tone('8f8c86', 'stone'), tone('6f8069', 'metal'), tone('4a4a42', 'matt'), tone('2b3438', 'glass'), tone('333d34', 'matt'), tone('4a5548', 'matt'); w, d, z, Z = 10.6, 14.6, 4.7, 8.6; W, D = w / 2, d / 2
    s.box(-W, W, -D, D, .9, z, brick, 'du'); s.box(-W - .12, W + .12, -D - .12, D + .12, -.3, .9, granite, 'd'); s.box(-W - .2, W + .2, -D - .06, D + .06, z - .45, z - .1, lime, '')
    for o in (-1, 1):   # the gables, their stone edge and what is in them
        y = o * D; way = 1 if o < 0 else -1; s.face([(-W, y, z), (W, y, z), (0, y, Z)][::way], brick); e = o * .1
        for i in (-1, 1): s.beam((i * (W + .35), y + e, z - .05), (0, y + e, Z + .32), .42, lime, .5)
        s.box(-.45, .45, y + e - .3, y + e + .3, Z + .1, Z + 1.05, lime, 'd'); s.turned([(.3, Z + 1.05), (.36, Z + 1.3), (.2, Z + 1.55), (0, Z + 1.65)], 6 if q else 8, lime, 0, y + e)
        rect = lambda x, X, a, b, t, out=.03: s.face([(x, y + o * out, a), (X, y + o * out, a), (X, y + o * out, b), (x, y + o * out, b)][::way], t)
        rect(-2.9, 2.9, -.1, 3.75, lime, .13); rect(-2.6, 2.6, -.1, 3.45, frame, .15)
        for x in (-1.72, 0., 1.72): rect(x - .74, x + .74, .1, 2.35, pane if q else door, .17); rect(x - .74, x + .74, 2.5, 3.3, pane, .17); q or [rect(x + k - .27, x + k + .27, .95, 2.2, pane, .19) for k in (-.35, .35)]
        c = [(1.0 * np.cos(a), y + o * .04, 5.75 + 1.0 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 9 if q else 17)[:-1]]; s.face(c[::way], lime); s.face([(.76 * x, y + o * .06, 5.75 + .76 * (h - 5.75)) for x, _, h in c][::way], pane)
        for i in (-1, 1):   # limestone corners, course by course
            for k in range(1 if q else 6): h = .9 + k * .56; l = .62 if k % 2 else .95; x0, x1 = sorted((i * (W + .05), i * (W - l))); rect(x0, x1, h, 4.25 if q else h + .5, lime, .05); y0 = y - o * (.95 if not k % 2 else .62); f = [(i * (W + .05), y0, h), (i * (W + .05), y + o * .05, h), (i * (W + .05), y + o * .05, 4.25 if q else h + .5), (i * (W + .05), y0, 4.25 if q else h + .5)]; s.face(f if i * o > 0 else f[::-1], lime)
    for i in (-1, 1):   # a row of high windows along each side
        for y in np.linspace(-D + 2.1, D - 2.1, 5):
            for a, b, h, k, t, out in ((1.05, 2.05, 3.95, 0, lime, .05), (.85, 2.25, 3.75, 0, pane, .08)): f = [(i * (W + out), y - a, b), (i * (W + out), y + a, b), (i * (W + out), y + a, h), (i * (W + out), y - a, h)]; s.face(f if i > 0 else f[::-1], t)
            q or s.box(*sorted((i * W, i * (W + .12))), y - .04, y + .04, 2.25, 3.75, frame, 'du')
    gabled(s, w, d, z, Z, .55, -.15, copper, under, 2.6, .45, tone('8fa0a0', 'glass'), frame, 5 if q else 11); return s


def seventy_new(q):
    """The larger house of 2002 north of 72nd Street: green steel and glass under the same kind of roof, with a wide glass ridge and an arched glass end. Outline, ridge and arch: the aerial photo. Heights by eye. Walls: by memory."""
    s = Solid(); steel, copper, under, pane, granite, floor = tone('3f5145', 'metal'), tone('6f8069', 'metal'), tone('4a4a42', 'matt'), tone('35464c', 'glass'), tone('8f8c86', 'stone'), tone('9a968c', 'stone'); w, d, z, Z = 12., 26.4, 5., 9.4; W, D = w / 2, d / 2
    s.box(-W - .1, W + .1, -D - .1, D + .1, -.3, .7, granite, 'd'); s.box(-W, W, -D, D, .7, z, pane, 'du'); n = 5 if q else 9
    for i in (-1, 1):
        for y in np.linspace(-D, D, n): s.box(*sorted((i * (W - .1), i * (W + .16))), y - .13, y + .13, .7, z, steel, 'du')
        for h in ((z - .25,) if q else (2.9, 3.9, z - .25)): s.box(*sorted((i * W, i * (W + .1))), -D, D, h - (.2 if h > 4.5 else .05), h + (.2 if h > 4.5 else .05), steel, 'l' if i > 0 else 'r')
    for o in (-1, 1):
        y = o * D; way = 1 if o < 0 else -1; s.face([(-W, y, z), (W, y, z), (0, y, Z)][::way], pane)
        for i in (-1, 1): s.beam((i * (W + .3), y, z - .1), (0, y, Z + .1), .3, steel, .34)
        for x in np.linspace(-W, W, 3 if q else 7): s.box(x - .1, x + .1, *sorted((y - o * .05, y + o * .14)), .1, z + (Z - z) * (1 - abs(x) / W), steel, 'du')
        s.box(-W, W, *sorted((y, y + o * .16)), z - .45, z - .05, steel, ''); s.box(-W, W, *sorted((y, y + o * .1)), 2.7, 2.95, steel, '')
        s.face([(-3.9, y + o * .12, 0), (3.9, y + o * .12, 0), (3.9, y + o * .12, 2.7), (-3.9, y + o * .12, 2.7)][::way], tone('20282a', 'glass'))   # the doors
    a = np.linspace(0, np.pi, 7 if q else 13); arch = lambda y, r: [(r * np.cos(v), y, 5.2 + r * 1.02 * np.sin(v)) for v in a]; Y = D + .9   # the arched end to the north
    s.loft([arch(Y, 4.6), arch(D - 4., 4.6)], pane, open_=True); s.loft([arch(D - 4., 4.6), arch(Y, 4.6)], pane, open_=True); s.face(arch(Y, 4.6)[::1], pane); s.face(arch(Y, 4.6)[::-1], pane)
    for u, v in zip(arch(Y, 4.65), arch(Y, 4.65)[1:]): s.beam(u, v, .28, steel)
    for v in a[1:-1:1 if q else 2]: s.beam((0, Y + .04, 5.2), (4.6 * np.cos(v), Y + .04, 5.2 + 4.69 * np.sin(v)), .1, steel)
    gabled(s, w, d, z, Z, .7, .1, copper, under, 4.4, .5, tone('9fb0b2', 'glass'), steel, 7 if q else 15); return s


_thirteenth = build
def build():
    _thirteenth()
    for k, make in (('old', seventy_old), ('new', seventy_new)): (x, y, t), w, d = SEVENTY[k]; two(f'72nd street station {k}', make, 260, 2600, x, y, t); TREES.append([x, y, w / 2 + 1.5, d / 2 + 1.5, t])
    GONE.extend([[list(p) for p in ring] for ring in SEVENTY_GONE])
