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


def wall(s, a, b, z0, z1, t, arches=(), n=8, deep=0., inside=None):
    """An upright wall from a to b, seen from the left of that way. `arches`: (middle along the wall, width, height of the spring, rise) for each opening; `deep`: how far the openings reach back, `inside` their tone."""
    a, b = np.asarray(a, float), np.asarray(b, float); l = np.hypot(*(b - a)); d = (b - a) / l; back = np.array([d[1], -d[0]]) * deep; P = lambda u, z, o=0.: (*(a + d * u + back * o), z); u = 0.
    for m, w, spring, rise in sorted(arches):
        u0, u1 = m - w / 2, m + w / 2
        if u0 > u + 1e-6: s.face([P(u, z0), P(u0, z0), P(u0, z1), P(u, z1)][::-1], t)
        curve = [(u0 + w * (1 - np.cos(v)) / 2, spring + rise * np.sin(v)) for v in np.linspace(0, np.pi, n + 1)]; line = [(u0, z0)] + curve + [(u1, z0)] if spring > z0 else curve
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
