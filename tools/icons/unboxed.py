"""Towers that are one plain box get what towers of their time have (jobs 166 and 167): a foot of another material, cut or notched corners, stacks of balconies, a machine floor with louvres, a screen round the roof,
a step under the top. Outline on the ground and full height stay as measured. EVERYTHING this file adds is made up by rule from the year and the use; nothing is looked up. Known buildings belong in a table of their own
(shapes_east.py), not here.

For a table file:    words = unboxed.unboxed(all_, {name: (year or None, use or '')})    after single(), before the fronts. `use` is the city's building class ('O4', 'D6', 'RM', 'H1' ...) or 'homes' / 'office'.
One building:        words = unboxed.unbox(b, year, use, taken)      taken: a list this call adds (x, y, key) to, so that towers within 250 m of each other do not get the same set.
Is it a plain box:   unboxed.plain(b, least=70)
At most about 120 triangles more for each building.
"""
import zlib

import numpy as np
import shapely
import shapely.affinity

from kit import NAMES, STYLES
from fronts_east import S
from fronts_east import top_of, sliced
from shapes_east import outline, upright, wall_of, inset


def at(b, z):
    try: return outline(b, z)
    except Exception: return None


def plain(b, least=70.):
    """One box: the same simple outline low, in the middle and under the roof (a low wider foot and small things on the roof do not count)."""
    top = top_of(b)
    if top < least: return False
    g = [at(b, top * t) for t in (.3, .55, .86)]
    if any(q is None for q in g) or g[0].symmetric_difference(g[1]).area > .05 * g[1].area or g[2].symmetric_difference(g[1]).area > .05 * g[1].area: return False
    if sum(p[:, 2].max() > .3 * top for _, p in b.faces) > 40: return False   # drawn with care already
    return len(shapely.simplify(g[1], .8).exterior.coords) <= 9 and g[1].area > .96 * g[1].convex_hull.area


def foot_of(b, g, top):
    """How high a wider foot reaches that the building already has (0 if none)."""
    z = 0.
    for h in np.arange(3., .28 * top, 3.):
        q = at(b, h)
        if q is not None and q.area > 1.08 * g.area: z = h + 3.
    if z:   # its true top: the highest roof below
        z = max([p[:, 2].max() for _, p in b.faces if not upright(p) and p[:, 2].max() <= z + .1] or [z])
    return z


def corners(g, size, kind):
    """The outline with its outer corners cut ('cut') or notched ('notch') by `size` metres, where the sides are long enough."""
    p = np.array(shapely.orient_polygons(g).exterior.coords[:-1]); out = []
    for a, c, d in zip(np.roll(p, 1, 0), p, np.roll(p, -1, 0)):
        u, v = a - c, d - c; lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if min(lu, lv) < 4 * size or u[0] * v[1] - u[1] * v[0] > 0 or abs(u @ v) > .5 * lu * lv: out.append(c); continue   # short sides, an inner corner, or far from square
        q, r = c + u / lu * size, c + v / lv * size; out += [q, q + v / lv * size, r] if kind == 'notch' else [q, r]
    h = shapely.Polygon(out); return h if h.is_valid and h.area > .6 * g.area else g


def looks(s):
    """The styles this file needs beside the tower's own wall `s`."""
    w = STYLES[s]; floor = round(float(w[1]), 2) if 2.6 <= w[1] <= 5 else 3.4; glassy = w[2] != 3 and (w[5] - w[4]) * (w[7] - w[6]) > .55
    return dict(floor=floor, glassy=glassy, stone=NAMES[S('8f887a', '23272a', bay=5.4, floor=5.2, x=(.1, .9), y=(.06, .86), deep=.6)], dark=NAMES[S('3b3f42', '1f2427', bay=3., floor=5.2, x=(.04, .96), y=(.04, .94), deep=.4, gloss=.85)],
                brick=NAMES[S('6f5a4b', '23272a', bay=4.8, floor=4.8, x=(.12, .88), y=(.08, .84), deep=.5)], louvre=NAMES[S('63666a', kind='solid')], screen=NAMES[S('a3a5a4', kind='solid')], plain_=NAMES[S('8e8b84', kind='solid')],
                balcony=NAMES[S('b4b0a4', '22272a', 'c4c1b7', bay=3.6, floor=floor, kind='bands', x=(.0, 1.), y=(.34, .98), deep=.9)])


def prism(faces, g, low, high, s, strips=None):
    """Walls and roof of one part; strips (style, width): a stack of balconies at a quarter and three quarters of every long side."""
    if g.is_empty or g.geom_type != 'Polygon' or high - low < .5: return
    q = np.array(shapely.orient_polygons(g).exterior.coords[:-1])
    for a, c in zip(q, np.roll(q, -1, 0)):
        l = np.linalg.norm(c - a); cut = [0., 1.]; kinds = [s]
        if strips and l > 5.5 * strips[1]: w = strips[1] / l; cut = [0., .25 - w / 2, .25 + w / 2, .75 - w / 2, .75 + w / 2, 1.]; kinds = [s, strips[0], s, strips[0], s]
        elif strips and l > 2.6 * strips[1]: w = strips[1] / l; cut = [0., .5 - w / 2, .5 + w / 2, 1.]; kinds = [s, strips[0], s]
        for t0, t1, k in zip(cut, cut[1:], kinds): u, v = a + (c - a) * t0, a + (c - a) * t1; faces.append((k, np.array([(*u, low), (*v, low), (*v, high), (*u, high)])))
    faces.append((0, np.c_[q, np.full(len(q), high)]))


SETS = {   # by time: what may be chosen. Each entry: (foot, corners, stacks for homes, top)
    'old': [('stone', None, True, 'house'), ('brick', None, True, 'house2'), (None, None, True, 'house'), ('stone', None, False, 'step')],                                          # before 1975: slabs with a machine house
    'mid': [('stone', 'cut', False, 'machine'), ('dark', 'notch', True, 'machine'), ('stone', 'notch', False, 'step'), ('brick', 'cut', True, 'machine'), ('dark', None, True, 'step')],   # 1975 to 1999
    'new': [('dark', 'notch', True, 'screen'), ('stone', None, True, 'screen'), ('dark', 'cut', False, 'step'), ('dark', None, True, 'machine'), ('brick', 'notch', False, 'screen'), ('stone', 'cut', True, 'step2')],   # since 2000
}
WORDS = dict(stone='a foot of pale stone', brick='a foot of brick', dark='a foot of dark glass', cut='cut corners', notch='notched corners', house='a machine house on the roof', house2='two machine houses on the roof',
             machine='a machine floor with louvres, set in', screen='a screen round the roof', step='a step in under the top', step2='two steps in under the top')


def unbox(b, year=None, use='', taken=None):
    """Gives one plain box its set and tells in words what was made up. Returns '' and leaves the building alone if it is no plain box."""
    if not plain(b, 0): return ''
    top = top_of(b); g = outline(b, top * .55); r = np.array(g.minimum_rotated_rectangle.exterior.coords)
    if min(np.linalg.norm(r[1] - r[0]), np.linalg.norm(r[2] - r[1])) < 12: return ''   # a blade, not a tower
    s = wall_of(b, top * .55); own = foot_of(b, g, top); L = looks(s); homes = use[:1] in ('D', 'R', 'C', 'S', 'h') or (not use and not L['glassy'])
    age = 'new' if (year or (2012 if L['glassy'] else 1965)) >= 2000 else 'mid' if (year or 0) >= 1975 else 'old'; sets = SETS[age]; i = zlib.crc32(b.name.encode()) % len(sets)
    for _ in sets:   # no two neighbours alike
        if not any(k == (age, i) and np.hypot(x - b.x, y - b.y) < 250 for x, y, k in taken or ()): break
        i = (i + 1) % len(sets)
    if taken is not None: taken.append((b.x, b.y, (age, i)))
    foot, corner, stacks, crown = sets[i]; stacks = stacks and homes; foot = None if own else foot
    faces = [(k, p) if p[:, 2].max() <= own + .05 or not upright(p) else (k, sliced(p, own)[0]) for k, p in b.faces if own and (p[:, 2].max() <= own + .05 or not upright(p) and p[:, 2].max() < .3 * top or p[:, 2].min() < own - .05 and upright(p))]; r = np.array(g.minimum_rotated_rectangle.exterior.coords); w = min(np.linalg.norm(r[1] - r[0]), np.linalg.norm(r[2] - r[1]))
    hf = own or ((2 * 5.2 if top > 110 else 5.2) if foot else 0.); size = min(max(.09 * w, 1.6), 3.4); shaft = corners(g, size, corner) if corner else g; strips = (L['balcony'], 3.6) if stacks else None; f = L['floor']
    if foot: prism(faces, g, 0, hf, L[foot])
    if crown in ('house', 'house2'):
        prism(faces, shaft, hf, top - 4.5, s, strips); c = shaft.centroid; e = (r[1] - r[0]) / np.linalg.norm(r[1] - r[0]); k = inset(shaft, .28 * w)
        for d in ((-.22, .22) if crown == 'house2' else (0,)): prism(faces, shapely.affinity.translate(shapely.affinity.scale(k, .6, .6), *(e * d * w)) if crown == 'house2' else k, top - 4.5, top, L['plain_'])
    elif crown == 'machine': prism(faces, shaft, hf, top - 6.5, s, strips); prism(faces, inset(shaft, min(2.2, .08 * w)), top - 6.5, top, L['louvre'])
    elif crown == 'screen': prism(faces, shaft, hf, top - 4., s, strips); prism(faces, inset(shaft, 1.), top - 4., top, L['screen'])
    else:
        n = 2 if crown == 'step2' else 1; d = min(2.6, .1 * w); z = top - (3 * n + 1) * f
        prism(faces, shaft, hf, z, s, strips)
        for j in range(n): prism(faces, inset(shaft, d * (j + 1)), z + 3 * f * j, z + 3 * f * (j + 1) if j < n - 1 else top - f, s)
        prism(faces, inset(shaft, d * n + 1.2), top - f, top, L['louvre'])
    b.faces = [(k, p) for k, p in faces if len(p) > 2]; b.thrifty = False
    return ', '.join(WORDS[k] for k in (foot, corner, crown) if k) + (', stacks of balconies' if stacks else '')


def unboxed(all_, facts, least=70.):
    """facts {name: (year, use)}: every named building that is a plain box of at least `least` metres gets its set. Returns {name: what was made up}."""
    taken = []; out = {}
    for b in sorted(all_, key=lambda b: b.name):
        if b.name in facts and plain(b, least):
            w = unbox(b, *facts[b.name], taken=taken)
            if w: out[b.name] = w
    print(len(out), 'plain towers got an outline by rule (made up)'); return out


def buildings(): return []
