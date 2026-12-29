"""Job 167: towers over 70 m in Manhattan that were still one plain box get the parts that towers of their time have.

Almost all of them are hotels and apartment towers of 2012 to 2024 on a narrow lot in the middle of a block. Such a tower has, as a rule: a foot of two to six floors in another material that fills the lot,
the tower above it set back from the street, walls of concrete along the lot lines at its sides with few windows (in a strip or a field, made up), a slot or a cut corner, floors stepped back near the top, a machine floor with louvres or a glazed room under the roof. Each tower of the table gets a choice of these.

What is real: the outline on the ground and the height (the highest part reaches the height that was measured, nothing leaves the outline), the year and the use (the city's lot records), the walls' colours and windows as drawn before.
What is made up: every size and place of the parts, except where an entry says `memory`: there the parts follow what is commonly known of the building, still without a photograph or a measure. Take all of it as a likeness.
The parts are chosen by a number drawn from the name, and a tower never gets the choice of a neighbour within 250 m.

`shaped(all_)` is called by build.py right after single(), before the fronts. `python3 tools/icons/boxes_north.py` prints the list.
"""
import zlib

import numpy as np
import shapely

from fronts_east import S, solid
from kit import NAMES, STYLES

NORTH = np.array([np.sin(np.radians(29.24)), np.cos(np.radians(29.24))])   # across Manhattan's numbered streets, towards uptown
FOOT = [dict(wall='a8a294', glass='22282c', bay=5.2, x=(.1, .9), y=(.06, .9), deep=.7), dict(wall='3c3d3e', glass='27313a', bay=4.2, x=(.06, .94), y=(.05, .95), deep=.4, gloss=.8), dict(wall='7a5546', glass='20262a', bay=3.6, x=(.14, .86), y=(.1, .88), deep=.6),
        dict(wall='5a4a3a', glass='2a2f33', bay=4.6, x=(.08, .92), y=(.06, .92), deep=.5, gloss=.75), dict(wall='c3c1b9', glass='26303a', bay=6., x=(.07, .93), y=(.05, .92), deep=.6), dict(wall='6f7274', glass='1f2428', bay=3., x=(.1, .9), y=(.08, .9), deep=.5)]
BLANK = ['8f8d87', '7f8182', '9a968d', '6c6e6f', '878279', '5d5f61']   # concrete and painted block along a lot line: never brighter than the fronts beside it (job 186)
DECK = '77756f'


def louvres(colour='6b6f71'): return S(colour, '34383b', bay=.5, floor=2.2, x=(.12, .88), y=(.1, .9), deep=.15, gloss=.2, vary=.1)


def glassy(frame='8f9496', glass='3c4f5c'): return S(frame, glass, bay=2.4, floor=4.2, x=(.03, .97), y=(.04, .96), deep=.1, shine=.3, gloss=.9, vary=.3)


def strip(g, axis, low=None, high=None):
    """The part of an outline between two lines across `axis` (distances along it)."""
    t = np.array([-axis[1], axis[0]]); lo = -1e4 if low is None else low; hi = 1e4 if high is None else high
    return shapely.intersection(g, shapely.Polygon([axis * lo - t * 1e4, axis * lo + t * 1e4, axis * hi + t * 1e4, axis * hi - t * 1e4]))


def span(g, axis): d = np.array(g.exterior.coords) @ axis; return d.min(), d.max()


def rings(g): return [np.array(q.exterior.coords)[:-1] for q in shapely.get_parts(g) if q.geom_type == 'Polygon' and q.area > 1.]


def block(faces, g, low, high, look, roof, above=None, bare=0):
    """Upright walls round an outline and its roof, less what the block above covers. look: a style number, or a function of the wall's outward direction and its two ends."""
    if g.is_empty or high - low < .3: return
    for p in rings(g):
        if shapely.Polygon(p).exterior.is_ccw is False: p = p[::-1]
        for a, b in zip(p, np.roll(p, -1, 0)):
            if np.hypot(*(b - a)) < .05: continue
            n = np.array([b[1] - a[1], a[0] - b[0]]); n = n / np.hypot(*n); k = look(n, a, b) if callable(look) else look
            if not isinstance(k, list): faces.append((k, np.array([(*a, low), (*b, low), (*b, high), (*a, high)]))); continue
            cuts = [0.] + [v for q, _ in k for v in q] + [1.]   # a wall in strips: bare, with windows, bare
            for i, (u, v) in enumerate(zip(cuts, cuts[1:])): p0, p1 = a + (b - a) * u, a + (b - a) * v; faces.append((k[i // 2][1] if i % 2 else bare, np.array([(*p0, low), (*p1, low), (*p1, high), (*p0, high)])))
    top = g if above is None or above.is_empty else shapely.difference(g, shapely.buffer(above, -.01))
    for q in shapely.get_parts(top):
        if q.geom_type != 'Polygon' or q.area < .5: continue
        if len(q.interiors) == 0 and len(q.exterior.coords) <= 9 and shapely.equals(q, q.convex_hull): p = np.array(q.exterior.coords)[:-1]; faces.append((roof, np.c_[p if q.exterior.is_ccw else p[::-1], np.full(len(p), high)]))
        else:
            for t in shapely.get_parts(shapely.constrained_delaunay_triangles(q)): p = np.array(t.exterior.coords)[:3]; faces.append((roof, np.c_[p if t.exterior.is_ccw else p[::-1], [high] * 3]))


def tower(foot=3, front=3., back=0., blank=True, slot=None, step=None, crown='house', house=.5, faces_north=True, look=0, corners=None):
    """foot: floors of the foot (0 none); front, back: how far the tower stands back from the street and from the yard above the foot; blank: walls along the lot lines without windows;
    slot: ('middle' | 'left' | 'right', width, depth) a recess up the street front; step: [(share of the height, metres more on the street side, metres more on the yard side), ...] steps near the top;
    crown: 'house' or 'posts' (a machine floor with louvres under the roof, lower or higher), 'screen' (the same in a copper tone), 'glass' (a glazed top floor); look: which foot and which blank wall of the lists."""
    def make(b, blank=blank):
        wall = {}; H = max(p[:, 2].max() for _, p in b.faces)
        for s, p in b.faces:
            n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); l = np.linalg.norm(n)
            if s and l and abs(n[2]) < .3 * l: wall[s] = wall.get(s, 0) + l
        tops = [shapely.Polygon(p[:, :2]) for s, p in b.faces if np.ptp(p[:, 2]) < .05 and p[0, 2] > H - .6]
        if not wall or not tops: return False
        main = max(wall, key=wall.get); F = shapely.union_all([t.buffer(.02) for t in tops]).buffer(-.02)
        if F.geom_type != 'Polygon': return False
        r = np.array(shapely.minimum_rotated_rectangle(F).exterior.coords); e = [r[1] - r[0], r[2] - r[1]]; e = [v / np.hypot(*v) for v in e]; d = max(e, key=lambda v: abs(v @ NORTH)); d = d if (d @ NORTH > 0) == faces_north else -d   # d points at the street
        t = np.array([-d[1], d[0]]); lo, hi = span(F, d); l0, l1 = span(F, t); deep, wide = hi - lo, l1 - l0; blank = blank and wide <= 26;   # a wide tower has windows all along its sides (job 186)
        floor = STYLES[main][1] if 2.6 <= STYLES[main][1] <= 5 else 3.2
        fr, bk = (min(front, .12 * deep), min(back, .12 * deep)) if deep > 14 else (0., 0.); side = solid(BLANK[look % len(BLANK)]) if blank else None; side = NAMES[side] if side else main; deck = NAMES[solid(DECK)]
        few = NAMES[S(BLANK[look % len(BLANK)], '2c353b', floor=floor, bay=3., x=(.27, .73), y=(.24, .8), deep=.18, gloss=.6, vary=.5)] if blank else main   # a lot line wall is never bare on its whole width: windows of corridors and side rooms in one strip, two strips or a wide field
        FIELDS = ([(.3, .7)], [(.12, .36), (.64, .88)], [(.18, .82)])[look // 6 % 3]
        def walls(n, a, c, glass=main): return glass if abs(n @ d) > .5 or not blank else [(q, few) for q in FIELDS] if np.hypot(*(c - a)) > 9 else side
        top = 4.4 if crown == 'glass' else 6.6 if crown == 'posts' else 5.; roof = H; zf = min(foot * 4.4, .25 * H) if foot else 0; out = []
        T = strip(F, d, lo + bk, hi - fr) if zf else F
        if slot:
            where, w, dp = slot; w, dp = min(w, .3 * wide), min(dp, .1 * deep); m = {'middle': (l0 + l1) / 2, 'left': l0 + w / 2 - .01, 'right': l1 - w / 2 + .01}[where]; x0 = hi - fr - dp
            T = shapely.difference(T, shapely.Polygon([d * x0 + t * (m - w / 2), d * x0 + t * (m + w / 2), d * (hi + 1) + t * (m + w / 2), d * (hi + 1) + t * (m - w / 2)]))
        if corners: T = shapely.difference(T, shapely.union_all([shapely.Point(*c).buffer(corners, cap_style='square') for c in np.array(shapely.minimum_rotated_rectangle(T).exterior.coords)[:-1]]))
        if T.is_empty or T.area < .5 * F.area: T = F
        tiers = [(zf, roof - top, T)]; f0, b0 = 0., 0.
        for share, f, k in step or ():
            z = round(share * H / floor) * floor; f0, b0 = f0 + min(f, .1 * deep), b0 + min(k, .1 * deep); g = strip(T, d, lo + bk + b0, hi - fr - f0)
            if zf + 2 * floor < z < roof - top - floor and g.area > .45 * F.area: tiers[-1] = (tiers[-1][0], z, tiers[-1][2]); tiers.append((z, roof - top, g))
        if zf: g = FOOT[look % len(FOOT)]; n = max(1, round(zf / 4.4)); base = NAMES[S(g['wall'], g['glass'], floor=round(zf / n, 2), **{k: v for k, v in g.items() if k not in ('wall', 'glass')})]; block(out, F, 0, zf, lambda n, a, c: base if abs(n @ d) > .5 or not blank else side, deck, tiers[0][2])
        last = tiers[-1][2]; crownish = last
        for i, (z0, z1, g) in enumerate(tiers): block(out, g, z0, z1, walls, deck if (i + 1 < len(tiers) or top) else 0, tiers[i + 1][2] if i + 1 < len(tiers) else None, side)
        band = NAMES[glassy()] if crown == 'glass' else NAMES[louvres(('6b6f71', '7d8184', '55595c', '8a6f55')[look % 4 if crown != 'screen' else 3])]; block(out, last, roof - top, roof, lambda n, a, c: band if abs(n @ d) > .5 or not blank or crown == 'glass' else side, 0)
        if not out: return False
        b.faces = out; return True
    return make


M = 'memory'
KNOWN = {   # what is commonly known of the building, written from memory: no photograph, no measure
    '611 West 56th Street': (M, 'a slim tower of pale stone on a wider foot, a tall open storey under the roof (its raised corners are not drawn)', tower(foot=6, front=3., back=4., blank=False, crown='posts', look=4)),
    'Moxy Chelsea': (M, 'a glass tower over a foot of three tall floors with large workshop windows, a glazed room for a bar on top', tower(foot=3, front=2.5, blank=True, crown='glass', house=.2, look=2)),
    'Margaritaville Resort Times Square': (M, 'a glass tower set back over a foot of several floors with a pool terrace on its roof, a bar on top', tower(foot=6, front=5., back=0., blank=False, crown='glass', house=.3, look=4)),
    'Hard Rock Hotel New York': (M, 'a glass tower over a foot with a tall entrance, the upper floors step back to terraces, a roof bar', tower(foot=4, front=3., blank=False, step=[(.8, 3., 0.), (.9, 3., 0.)], crown='glass', house=.4, look=1)),
    'The Eugene': (M, 'a tall glass slab of flats at Manhattan West that steps down in terraces near its top', tower(foot=2, front=0., blank=False, step=[(.84, 0., 5.), (.92, 0., 5.)], crown='house', house=.6, look=1)),
    '33 Park Row': (M, 'a dark frame with flats behind glass and terraces, louvres of a copper tone round the machines', tower(foot=2, front=0., blank=False, slot=('left', 5., 2.5), crown='screen', look=3)),
    'Zero Irving': (M, 'an office building of glass on 14th Street, the upper part set back above a wider foot', tower(foot=6, front=4., back=3., blank=False, crown='house', house=.3, look=1)),
    'Arlo NoMad (11 East 31st Street)': (M, 'a very slim hotel of glass between its neighbours, a bar on the roof', tower(foot=2, front=0., blank=True, slot=('right', 2.4, 1.5), crown='glass', house=.2, look=2)),
    '172 Madison Avenue': (M, 'a slim dark glass tower of flats with taller floors at its top', tower(foot=3, front=2., blank=False, step=[(.88, 2., 2.)], crown='house', house=.5, look=3)),
}

# by rule: (name, year and use in the city's lot records)
RULED = [('219 East 44th Street (EVEN Hotel)', '2015, flats and hotel'), ('VU New York (368 Third Avenue)', '2019, flats'), ('23 East 39th Street', '2017, hotel'), ('145 East 47th Street', '2014, hotel'), ('Hotel Riu Plaza Manhattan Times Square', '2018, hotel'),
         ('140 West 28th Street', '2018, hotel'), ('Hilton Garden Inn (150 West 48th Street)', '2020, hotel'), ('Hyatt Place Chelsea', '2019, hotel'), ('Aliz Hotel Times Square', '2015, hotel'), ('Embassy Suites Midtown', '2015, hotel'),
         ('1245 Broadway', '2020, offices'), ('338 West 36th Street', '2016, hotel'), ('241 West 28th Street', '2021, flats'), ('461 West 34th Street', '2015, hotel'), ('50 West 30th Street', '2016, flats'), ('320 West 36th Street', '2015, hotel'),
         ('106 West 56th Street', '2018, offices'), ('305 West 48th Street', '2018, hotel'), ('132 West 28th Street', '2019, hotel'), ('120 West 57th Street', '2012, hotel'), ('815 Avenue of the Americas', '2004, hotel'), ('120 West 41st Street', '2014, hotel'),
         ('303 West 46th Street', '2014, hotel'), ('1050 Avenue of the Americas', '2017, flats'), ('321 West 35th Street', '2014, hotel'), ('317 West 35th Street', 'hotel'), ('25 West 38th Street', '2017, hotel'), ('4 West 37th Street', '2017, hotel'),
         ('210 West 35th Street', 'hotel'), ('333 West 38th Street', '2017, hotel'), ('252 West 40th Street', '2016, hotel'), ('338 West 39th Street', '2017, hotel'), ('360 Bowery', '2023, offices'), ('7 East 30th Street', '2020, flats'),
         ('656 Lexington Avenue', '2024, flats'), ('Tower on Second Avenue near 34th Street', '2021, flats'), ('570 Washington Street', '2024, flats'), ('644 East 14th Street', '2017, flats'), ('543 Madison Avenue', 'offices'),
         ('435 East 30th Street', 'a hospital laboratory'), ('Cooper Gramercy (225 East 23rd Street)', 'flats')]
CHOICES = [dict(foot=3, front=3., crown='house', house=.2), dict(foot=2, front=0., slot=('middle', 3., 1.5), crown='screen'), dict(foot=4, front=4., back=3., step=[(.86, 2.5, 0.)], crown='house', house=.7), dict(foot=2, front=2.5, slot=('left', 2.6, 1.5), crown='glass', house=.3),
           dict(foot=5, front=3.5, step=[(.8, 2., 2.), (.9, 2., 2.)], crown='house', house=.5), dict(foot=3, front=0., slot=('right', 3., 2.), crown='house', house=.8), dict(foot=2, front=4.5, back=2., crown='screen'), dict(foot=6, front=3., step=[(.9, 3., 0.)], crown='glass', house=.6),
           dict(foot=3, front=2., back=4., slot=('middle', 2.4, 1.2), crown='house', house=.4), dict(foot=4, front=0., step=[(.85, 3., 3.)], crown='screen'), dict(foot=2, front=3., slot=('right', 2.2, 1.2), step=[(.92, 2., 0.)], crown='house', house=.3), dict(foot=5, front=5., crown='glass', house=.7)]


def even(name):
    """Even house numbers stand on the south side of Manhattan's numbered streets, so their street front looks north."""
    import re
    m = re.search(r'(\d+) (?:East|West) \d+', name); return int(m.group(1)) % 2 == 0 if m else zlib.crc32(name.encode()) % 2 == 0


def shaped(all_):
    by = {b.name: b for b in all_}; n = 0; chosen = {}
    for name, (_, _, make) in KNOWN.items():
        if name not in by: print('boxes_north: not found:', name); continue
        n += bool(make(by[name]))
    for name, _ in RULED:
        if name not in by: print('boxes_north: not found:', name); continue
        b = by[name]; k = zlib.crc32(name.encode()); near = {c for (x, y), c in chosen.items() if np.hypot(x - b.x, y - b.y) < 250}; c = k % len(CHOICES)
        while c in near and len(near) < len(CHOICES): c = (c + 1) % len(CHOICES)
        chosen[b.x, b.y] = c; mid = ' Avenue' not in name and 'Broadway' not in name and 'Bowery' not in name
        n += bool(tower(**CHOICES[c], blank=mid, faces_north=even(name), look=k // 7)(b))
    print(n, 'plain towers shaped in Manhattan')


def notes(): return '\n'.join([f'- **{n}**. From memory: {what}. Sizes made up.' for n, (_, what, _) in KNOWN.items()] + [f'- **{n}** ({u}). Made up by rule.' for n, u in RULED])


def buildings(): return []


if __name__ == '__main__': print(notes())
