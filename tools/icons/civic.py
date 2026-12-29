"""Museums, stadiums, stations and other buildings outside Manhattan that people know by their shape.

Outlines are the city's, volunteers' (parts-boroughs.json) or traced on the aerial photo of 2024 (half a metre off at worst); heights are the city's where it has them.
Domes, porches, vaults, roofs and clocks were built by hand from photographs and descriptions: a comment says where a size is a guess.
"""
import numpy as np
import shapely

import kit
from boroughs import W, bare, block, brick, panes, ribs, tower
from kit import Building, circle, rect
from parts import blocks_of, stacked

STONE = 'ddd3bd'


def turned(b, p): return np.asarray(p, float) @ b.R.T   # map directions to the building's own


def lathe(b, x, y, profile, look, n=16, roof=False, start=0.):
    """A round body from [(height, radius), ...], from the bottom up."""
    b.loft([(z, circle(x, y, max(r, .01), n, start)) for z, r in profile], look, roof)


def posts(b, a, c, n, r, low, high, look, sides=6):
    for t in np.linspace(0, 1, n): m = np.asarray(a, float) + (np.asarray(c, float) - a) * t; b.prism(circle(*m, r, sides), low, high, look, False)


def gable(b, a, c, deep, low, high, look, roof=None):
    """A pediment from a to c (seen from outside, a is on the left), and the roof that runs back from it."""
    a, c = np.asarray(a, float), np.asarray(c, float); d = (c - a) / np.hypot(*(c - a)); n = np.array([d[1], -d[0]]); m = (a + c) / 2; e = -n * deep
    b.face([(*a, low), (*c, low), (*m, high)], look); b.face([(*c, low), (*(c + e), low), (*(m + e), high), (*m, high)], roof or look); b.face([(*(a + e), low), (*a, low), (*m, high), (*(m + e), high)], roof or look); b.face([(*(c + e), low), (*(a + e), low), (*(m + e), high)], look)


def clock(b, m, way, z, r, face, dark, n=16, out=.25):
    """A clock on a wall that faces `way` (degrees, 0 east); it stands at ten past ten."""
    a = np.radians(way); o = np.array([np.cos(a), np.sin(a)]); s = np.array([-o[1], o[0]]); m = np.asarray(m, float) + o * out; at = lambda u, v, f=0.: (*(m + s * u + o * f), z + v)
    b.face([at(r * 1.1 * np.cos(t), r * 1.1 * np.sin(t)) for t in np.arange(n) / n * 2 * np.pi], dark); b.face([at(r * np.cos(t), r * np.sin(t), .08) for t in np.arange(n) / n * 2 * np.pi], face)
    for t, l, w in ((150, .55, .09), (30, .85, .06)): t = np.radians(t); u, v = np.cos(t), np.sin(t); p, q = np.array([u, v]) * r * l, np.array([-v, u]) * r * w; b.face([at(*(-q), .16), at(*(p - q), .16), at(*(p + q), .16), at(*q, .16)], dark)


def refinery():
    """Domino's refinery of 1884: a shell of brick with arched windows around a new glass house with a round roof. The chimney stands where volunteers mapped it."""
    b = Building('Domino Sugar Refinery', -1462, -1730, -19.7); red = W('8f4d3b', '3b464c', bay=3.35, floor=4.5, x=(.32, .7), y=(.2, .8), gloss=.7, vary=.7, deep=.5); plain = bare('8a4a39'); glass = W('9db4b6', '6f9aa3', '8aa7ab', bay=2.2, floor=3.4, x=(.05, .95), y=(.06, .94), gloss=1, shine=.4, vary=.3, night=.05)
    low = turned(b, [(-33.5, -28.9), (8.3, -43.9), (34.1, 28.1), (-7.7, 43.0)]); b.prism(low, 0, 5.5, W('a89c90', '55646c', bay=4, floor=5.5, x=(.12, .88), y=(.08, .82), gloss=.9)); T = 46.5
    b.prism([(1, -33.8), (17.9, -33.8), (17.9, 33.8), (1, 33.8)], 0, 40, red); b.prism([(-18.1, -33.8), (1, -33.8), (1, 33.8), (-18.1, 33.8)], 0, T, red)
    ribs(b, plain, 6.7, .55, 1.5, high=T - 2); b.prism(rect(-8.6, 0, 19.6, 68.2), T - 2.6, T + .5, plain, plain); a = np.linspace(np.pi, 0, 9); v = np.c_[np.cos(a) * 14.2, T + 3 + np.sin(a) * 9.1]   # the vault is 30 feet high (Architectural Record, 2023); where it starts is read from pictures
    for (x0, z0), (x1, z1) in zip(v, v[1:]): b.face([(x0, -30, z0), (x0, 30, z0), (x1, 30, z1), (x1, -30, z1)][::-1], glass)
    for s in (-1, 1): b.face([(x, s * 30, z) for x, z in v][::-s], glass)
    b.prism(rect(0, 0, 28.4, 60), 39, v[0, 1] + .1, glass, False); x, y = turned(b, (-22.6, 7.4)); b.prism(rect(x, y, 7.2, 8.2), 0, 47, plain); b.prism(rect(x, y, 8.2, 9.2), 47, 49, plain, plain); lathe(b, x, y, [(49, 3.6), (70, 2.9), (72.5, 3.5), (75, 3.5)], plain, 8, plain, 22.5); return b


def levels(l):
    """The museum's seventy blocks in the city's model, joined into five heights."""
    out, kept = [], [(8.9, 0, 10), (29.9, 25, 31), (33.3, 31, 35), (37.4, 35, 39), (40, 39, 45)]
    for h, a, z in kept:
        g = shapely.union_all([shapely.buffer(b[0], .3, join_style='mitre') for b in l if a <= b[3] < z and b[0].area > 40]); g = shapely.simplify(shapely.buffer(shapely.buffer(g, .8, join_style='mitre'), -1.1, join_style='mitre'), .7); out += [block(q, 0, h) for q in shapely.get_parts(g) if q.area > 30]
    return out


def museum():
    """McKim, Mead and White's museum of 1897: limestone, a porch of six columns under a pediment, a low stepped dome, and the glass fan of 2004 in front. Wings and dome are the city's, the porch and the fan are by eye."""
    wall = W(STONE, '4d5350', 'd2c7b0', bay=6.6, floor=17, x=(.4, .6), y=(.2, .62), gloss=.5, vary=.3, deep=.5); stone = bare(STONE); base = W('d3c8b1', '4a504e', bay=6.6, floor=9, x=(.4, .6), y=(.25, .7), gloss=.4, deep=.4)
    b = tower('Brooklyn Museum', (9, base), wall, change=levels, roof=None); m = np.array([-1.5, 26.9]); ribs(b, stone, 6.6, .45, 1.3, low=9, high=34, least=40)
    lathe(b, *m, [(33, 11.4), (40.5, 11.4), (40.6, 10.6), (44, 10.4), (44.2, 9.3), (46.6, 8.4), (49, 6.4), (50.6, 3.8), (51.1, .4)], stone, 20, stone); l, r = np.array([17.6, 44.6]), np.array([-9.2, 51.9]); d = (r - l) / np.hypot(*(r - l)); n = np.array([d[1], -d[0]])   # the porch faces Eastern Parkway
    p, q = l + n * 3.2, r + n * 3.2; b.prism([p + n * .9 - d * .6, q + n * .9 + d * .6, r, l], 6, 9, stone, stone); posts(b, p, q, 6, .95, 9, 25.5, stone, 8); b.prism([p + n * 1.2 - d, q + n * 1.2 + d, r + d - n, l - d - n], 25.5, 29, stone, stone, stone); gable(b, p + n * 1.2 - d, q + n * 1.2 + d, 6.5, 29, 35, stone); c = (l + r) / 2 + n * 2; a = np.degrees(np.arctan2(*n[::-1])); g = W('dfe5e4', '9fb6ba', bay=2.4, floor=3, x=(.05, .95), y=(.05, .95), shine=.5, gloss=1, night=.08)
    for r0, z0, r1, z1 in ((27, 4.2, 21.5, 6.2), (20.5, 7, 14, 9.2)):
        t = np.radians(a + np.linspace(-90, 90, 13)); o, i = (np.c_[c[0] + np.cos(t) * k, c[1] + np.sin(t) * k] for k in (r0, r1))
        for k in range(12): b.face([(*o[k], z0), (*o[k + 1], z0), (*i[k + 1], z1), (*i[k], z1)], g); b.wall(o[k], o[k + 1], z0 - (4.2 if r0 > 25 else .8), z0, g)
    return b


def library():
    """The Central Library at Grand Army Plaza, an open book in limestone: a curved front with a tall bronze and gold door between two wings. The city's file has no building here; the outline is OpenStreetMap's, the heights of the parts are by eye."""
    p = [(39.1, 30.6), (48.9, 29.8), (50.3, 46.0), (-21.3, 51.9), (-21.3, 45.8), (-22.3, 39.6), (-24.3, 33.7), (-27.2, 28.2), (-31.0, 23.2), (-35.5, 18.9), (-40.7, 15.5), (-46.4, 12.9), (-1.0, -69.4), (3.3, -74.2), (11.1, -76.1), (16.3, -73.7), (20.1, -66.7), (27.8, -38.1), (4.8, -31.9), (3.5, -37.0), (.2, -38.8), (-10.8, -18.8), (-1.6, -13.7), (.6, -17.7), (6.5, -13.5), (11.8, -19.8), (25.2, -4.5), (32.0, 10.4), (23.9, 13.1), (25.9, 21.9), (21.7, 22.3), (22.5, 32.5)]
    g = shapely.Polygon(p); arc = np.array(p[4:12]); m = np.array([-62., 55.]); front = shapely.intersection(g, shapely.buffer(shapely.LineString(arc), 13, cap_style='flat')); wings = shapely.intersection(g, shapely.union(shapely.Polygon([(-25, 30.4), (60, 24), (60, 60), (-25, 60)]), shapely.Polygon([(-50, 14), (-32, 23), (25, -70), (5, -80)])))
    wall, tall, stone = W('e2d9c4', '4c5351', 'd6ccb6', bay=4.6, floor=5.2, x=(.36, .64), y=(.2, .86), gloss=.6, deep=.35), W('e6deca', '4a504e', 'dfd6c1', bay=5.2, floor=20, x=(.42, .58), y=(.3, .78), gloss=.6, deep=.5), bare('e2d9c4'); b = Building('Central Library at Grand Army Plaza', -1530, -6414)
    for f, tag, _ in stacked([block(g, 0, 13.5), block(largest_of(wings), 0, 16.5), block(largest_of(front), 0, 20.5, 'front')]): b.face(f, None if tag is None else tall if tag == 'front' else wall)
    e = (arc[3] + arc[4]) / 2; o = m - e; o /= np.hypot(*o); s = np.array([-o[1], o[0]]); q = lambda u, f: e + s * u + o * f; gold = W('2a221a', 'c79a4a', '2a221a', bay=1.5, floor=2.9, x=(.16, .84), y=(.1, .9), gloss=.35, vary=.9, night=.1); leaf = bare('c9a357', .25, .08)
    for x in (-1, 1): b.prism([q(x * 7.4, -2), q(x * 7.4, 1.6), q(x * 5.2, 1.6), q(x * 5.2, -2)][::-x], 0, 18.6, stone, stone); b.prism(circle(*q(x * 4.1, 1.1), .75, 8), 0, 15.6, leaf, leaf)
    b.prism([q(-7.4, 1.6), q(7.4, 1.6), q(7.4, -2), q(-7.4, -2)][::-1], 15.6, 18.6, stone, stone, stone); b.wall(q(5.2, .55)[:], q(-5.2, .55)[:], 0, 15.6, gold); b.wall(q(-5.2, .5), q(5.2, .5), 0, 15.6, gold); return b


def largest_of(g): return max(shapely.get_parts(g), key=lambda q: (q.area, q.length))


def clocktower():
    """The Clock Tower in Dumbo: concrete lofts of 1914 with a round window of glass, 4.3 m wide, as a clock in each side of the tower."""
    loft = W('d9d0bd', '4a545a', bay=4.4, floor=4., x=(.16, .84), y=(.24, .84), gloss=.75, deep=.35); high = W('ddd4c1', '4a545a', bay=4.4, floor=5.2, x=(.24, .76), y=(.2, .8), gloss=.75, deep=.35); stone = bare('d3cab6'); b = tower('Clock Tower (1 Main Street)', (12, W('cfc5b1', '434c51', bay=4.4, floor=5.6, x=(.14, .86), y=(.1, .8))), (56, loft), high, title='Clock Tower Building (1 Main Street)', key='Clock Tower')
    m = np.array([-13.5, -.1]); face, dark = bare('eef0e6', .1, .9), bare('23282a')
    for way, reach in ((-2, 9.6), (88, 9.), (178, 9.6), (268, 9.)): a = np.radians(way); clock(b, m + reach * np.array([np.cos(a), np.sin(a)]), way, 73.5, 2.6, face, dark)
    b.prism(rect(*m, 20, 19, -2), 80.6, 82.6, stone, stone); lathe(b, *m, [(84.7, 5.2), (88.5, .3)], bare('7f9a8d'), 8, None, 22.5); return b


def weylin():
    """The first Williamsburgh Savings Bank, on Broadway: a dome of cast iron on a drum, a lantern on top."""
    wall = W('d6ccb7', '3f4545', bay=4.2, floor=7.6, x=(.32, .68), y=(.18, .8), gloss=.5, deep=.6); b = tower('Weylin (Williamsburgh Savings Bank, 175 Broadway)', wall, change=lambda l: [q for q in l if q[3] < 30], key='Weylin'); m = np.array([7.7, -4.3]); iron, stone = bare('8d7466', .12), bare('cfc5b0')
    lathe(b, *m, [(22, 9.9), (27, 9.9), (27.2, 9.3), (30, 8.9), (32.6, 7.4), (34.6, 5.2), (35.6, 2.6), (35.7, 1.7), (38.2, 1.7), (39.6, .1)], lambda d: iron, 18); lathe(b, *m, [(22, 10.2), (26.8, 10.2), (27.2, 10.6), (27.6, 9.4)], W('cfc5b0', '41494a', bay=3.4, floor=5, x=(.3, .7), y=(.2, .86), deep=.4), 18); lathe(b, -9.5, 2.2, [(23, 5.), (24.6, 5.), (26.4, 3.2), (27, .2)], stone, 12); return b


def kings():
    """Kings Theatre on Flatbush Avenue: a front of glazed terra cotta with a curved top and a deep arch, a marquee and an upright sign."""
    side = brick('b39a7f', '3a3f41', bay=5.5, floor=6.5, x=(.42, .58), y=(.3, .7)); b = tower('Kings Theatre', side); clay = bare('e0d2b4'); s = np.array([-.05, -1.]); o = np.array([-1., .05]); e = np.array([-44.2, -8.2]) + o * .4; q = lambda u, f=0.: e + s * u + o * f; w = 7.6
    top = [(u, 17 + 4.2 * (1 - (u / w) ** 2)) for u in np.linspace(-w, w, 9)]; b.face([(*q(-w), 0), (*q(w), 0), *[(*q(u), z) for u, z in top[::-1]]], clay); b.face([(*q(w, -1), 0), (*q(-w, -1), 0), *[(*q(u, -1), z) for u, z in top]], clay)
    for (u, z), (v, y) in zip(top, top[1:]): b.face([(*q(u), z), (*q(v), y), (*q(v, -1), y), (*q(u, -1), z)], clay)
    t = np.linspace(0, np.pi, 9); b.face([(*q(-4.6, .15), 6), (*q(4.6, .15), 6), *[(*q(4.6 * np.cos(a), .15), 11.5 + 4.6 * np.sin(a)) for a in t]], W('3b4a55', '5b6d74', '6b5a3e', bay=1.6, floor=2.2, x=(.1, .9), y=(.08, .92), gloss=.9, night=.12))
    for x in (-1, 1): b.prism([q(x * 7.4, .7), q(x * 5.4, .7), q(x * 5.4), q(x * 7.4)][::x], 5, 17.4, clay, clay)
    doors = W('b98f55', '39404a', bay=1.8, floor=3.6, x=(.08, .92), y=(.04, .94), gloss=.9, night=.25); b.wall(q(-5.4, .12), q(5.4, .12), 0, 3.6, doors); lamp = bare('f2dfae', .1, 1.); red = bare('9c2b26', .1, .08); b.prism([q(-7, 4), q(7, 4), q(7, .2), q(-7, .2)], 4.2, 5.8, lamp, red, lamp); b.prism([q(-6.2, 2.9), q(-5.5, 2.9), q(-5.5, .6), q(-6.2, .6)], 7.5, 19.5, red, red, red); return b


def borough_hall():
    """Brooklyn Borough Hall: a Greek temple front of six columns above a broad flight of steps, a cupola with a small dome and Justice on top."""
    stone = bare('ddd8cb'); wall = W('ddd8cb', '4a5355', bay=4., floor=6.4, x=(.33, .67), y=(.22, .8), gloss=.5, deep=.4); b = tower('Brooklyn Borough Hall', wall, change=lambda l: [q for q in l if q[0].area > 500]); l, r = np.array([10.9, 17.4]), np.array([-7.3, 18.7]); d = (r - l) / np.hypot(*(r - l)); n = np.array([d[1], -d[0]]); p, q = l + n * 4 - d * -1.2, r + n * 4 - d * 1.2
    for k in range(4): b.prism([l + n * (10 - k * 1.5) - d, r + n * (10 - k * 1.5) + d, r + d, l - d], k * 1., 1. + k, stone, stone)
    posts(b, p, q, 6, .8, 4, 15.8, stone, 8); b.prism([p + n * 1.1 - d * 1.6, q + n * 1.1 + d * 1.6, r + d * .4, l - d * .4], 15.8, 18.4, stone, stone, stone); gable(b, p + n * 1.1 - d * 1.6, q + n * 1.1 + d * 1.6, 9, 18.4, 22.6, stone); m = np.array([.3, -1.3]); green = bare('8fa89a', .1)
    b.prism(rect(*m, 8.6, 8.2, -4), 21, 26, stone, stone); lathe(b, *m, [(26, 3.4), (27.4, 3.4)], stone, 12); posts_round(b, m, 3., 8, .32, 27.4, 32.4, stone); lathe(b, *m, [(27.4, 2.2), (32.4, 2.2)], W('cfc9ba', '3f484b', bay=1.7, floor=5, x=(.25, .75), y=(.1, .8)), 8); lathe(b, *m, [(32.4, 3.6), (33.4, 3.6), (33.6, 3.1), (36, 2.6), (37.8, 1.3), (38.4, .5), (39.4, .5), (40.8, .7), (42.5, .1)], green, 12, None); return b


def posts_round(b, m, r, n, w, low, high, look):
    for t in np.arange(n) / n * 2 * np.pi: b.prism(circle(m[0] + r * np.cos(t), m[1] + r * np.sin(t), w, 4), low, high, look, False)


def eggs():
    """The eight steel eggs that digest the city's sludge at Newtown Creek, with glass walks between their tops."""
    steel, walk = bare('b9c4cc', .55, .03), W('9fb0b8', '7f9aa6', bay=2.5, floor=3.4, x=(.06, .94), y=(.1, .9), shine=.4, night=.1); out = []
    for name, c in (('north', [(490, 424), (451, 419), (494, 395), (454, 390)]), ('south', [(504, 308), (466, 304), (463, 333), (500, 337)])):
        c = np.array(c, float); m = c.mean(0); b = Building(f'Newtown Creek digester eggs ({name})', *m); c = kit.ccw((c - m)[np.argsort(np.arctan2(*(c - m).T))])
        for p in c: lathe(b, *p, [(0, 7.2), (5, 10.2), (12, 12.3), (20, 11.7), (27, 9.1), (33, 5.6), (37.3, 2.8)], steel, 12, steel)
        for q, r in zip(c, np.roll(c, -1, 0)): b.beam((*q, 38.6), (*r, 38.6), (3.2, 3.2), walk)
        out.append(b)
    return out


def triangles(outer, inner, z0, z1, b, look):
    """The slope between two outlines, the inner one at z0 and the outer one at z1."""
    ring = shapely.difference(outer, inner); line = inner.exterior
    for t in shapely.get_parts(shapely.constrained_delaunay_triangles(ring)):
        p = np.array(t.exterior.coords)[:3]
        if t.area > .05: b.face([(*q, z0 if line.distance(shapely.Point(q)) < .05 else z1) for q in p], look)


def lift(b, outer, inner, low, high, look):
    """A low hipped roof between two outlines, whatever their number of corners."""
    triangles(shapely.Polygon(outer), shapely.Polygon(inner), high, low, b, look); b.flat(inner, high, look)


def citi_field():
    """Citi Field: brick arches like old Ebbets Field's, the round entrance hall toward the subway, two tiers of green seats, a pale roof over the upper one, and light towers. Outline and field are the city's; tiers and roof are by eye."""
    out = [(-93.6, 106.7), (-83.6, 110.5), (-79.3, 99.8), (-54.3, 109.7), (-46, 119.2), (28.3, 148.6), (29.3, 146.9), (41.6, 151.8), (36.4, 166.1), (67.3, 178.1), (64.3, 186.6), (88, 195.9), (91.1, 189.1), (108, 195.8), (172.7, 28.8), (145.9, 17.6), (156.1, 10.2), (17.7, -112), (9.8, -115.8), (-2.6, -115.9), (-13.5, -110.1), (-19.8, -100.8), (-74, 37.8), (-67.9, 40.8)]
    hole = [(-16.7, 93.7), (-30.2, 78.1), (-11.2, 46.6), (-10.7, 25.9), (1.5, -6.8), (5.9, -12.6), (18.2, -20.5), (29, -22.1), (35.3, -21.1), (44.4, -16.8), (70.1, 6.1), (80.6, 25.3), (110.7, 43.7), (98.6, 76.3), (101.8, 83.8), (91.1, 111.2), (79.8, 103.6), (75, 107.8), (44.6, 115.1)]
    b = Building('Citi Field', 8760, 2960); G, H = shapely.Polygon(out), shapely.Polygon(hole); arches = W('9a5a47', '4b423d', bay=9.2, floor=13.6, x=(.14, .86), y=(.03, .84), gloss=.3, deep=1.2); upper = W('9a5a47', '46525a', 'c9bda6', bay=4.6, floor=5.2, x=(.18, .82), y=(.22, .8), gloss=.8, deep=.4); seats, fence, steel, pale = W('2f5b46', '25493a', bay=9, floor=1.2, x=(.06, .97), y=(.3, .95), kind='bands', gloss=.1, vary=.2), W('27503d', '55707a', bay=4, floor=4, x=(.05, .95), y=(.35, .9), gloss=.9, night=.08), bare('454c50', .1), bare('c9cdcc', .1)
    stand = shapely.intersection(G, shapely.Polygon([(-60, 60), (-120, 60), (-60, -160), (220, 20), (120, 62), (95, 40), (60, 0), (30, -14), (6, -4), (-5, 30), (-20, 60)]))   # home plate's side, where the seats rise in two tiers
    ring = lambda d: shapely.simplify(shapely.intersection(shapely.buffer(H, d, join_style='round', quad_segs=3), shapely.buffer(G, -1)), .8); a, c, e = ring(15), ring(12), ring(38); triangles(a, H, 1.2, 9.5, b, seats)
    for p, q in zip(hole, hole[1:] + hole[:1]): b.wall(q, p, 0, 1.3, fence)
    o = kit.ccw(np.array(a.exterior.coords)[:-1])
    for p, q in zip(o, np.roll(o, -1, 0)): b.wall(q, p, 9.5, 14, fence)
    high = shapely.intersection(stand, shapely.difference(e, c)); front = c.exterior; low = lambda q: 13.5 + 17 * min(1, front.distance(shapely.Point(q)) / 26)
    for t in shapely.get_parts(shapely.constrained_delaunay_triangles(largest_of(high))): p = np.array(t.exterior.coords)[:3]; (b.face([(*q, low(q)) for q in p], seats) if t.area > .1 else None)
    flat = shapely.difference(shapely.difference(G, a), shapely.buffer(largest_of(high), .1)); [b.face([(*q, 14.) for q in np.array(t.exterior.coords)[:3]], None) for t in shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.simplify(flat, .5))) if t.area > .4]
    for p, q in zip(out, out[1:] + out[:1]): tall = stand.distance(shapely.Point((np.array(p) + q) / 2)) < 2; b.wall(p, q, 0, 14, arches); (b.wall(p, q, 14, 25, upper), b.wall(p, q, 25, 27, steel)) if tall else None
    lid = largest_of(shapely.intersection(shapely.intersection(stand, shapely.buffer(G, -3)), shapely.difference(shapely.buffer(H, 46), shapely.buffer(H, 27))))   # the roof over the upper rows
    line = largest_of(shapely.intersection(shapely.buffer(H, 43).exterior, shapely.buffer(lid, -1)))
    for t in np.arange(4, line.length, 15): m = np.array(line.interpolate(t).coords[0]); b.beam((*m, 14), (*m, 35.8), .9, steel)
    for t in shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.simplify(lid, 1.2))): p = np.array(t.exterior.coords)[:3]; b.face([(*q, 36.) for q in p], pale); b.face([(*q, 35.6) for q in p[::-1]], steel)
    return b


def ashe():
    """Arthur Ashe Stadium: eight sides, stands on a foot of red panels, and since 2016 a white roof of cloth on steel of its own, clear of the stands; its middle, two halves that slide apart, lies some metres higher. Outline and heights of the roof are from the laser scan of 2017; the stands and the struts are by eye."""
    p = np.array([(-5.1, -88.4), (67.4, -56.1), (87.2, -4), (55.3, 67.6), (3.6, 87.6), (-68.2, 55.8), (-87.9, 4.9), (-56.2, -68.2)]); b = Building('Arthur Ashe Stadium', 8698, 2209); cloth, steel = kit.style('white cloth', 'dedbd2', kind='solid', shine=.05), bare('dfe0dc', .1); red = W('b4654a', '4b4f52', 'cfc7ba', bay=8.6, floor=6.5, x=(.14, .86), y=(.16, .8), gloss=.5, deep=.8)
    b.prism(p * .86, 0, 13, red, False); b.loft([(13, p * .85), (28, p * .915), (31, p * .915)], bare('b9bab4'), bare('565d62')); edge = p * .985; b.prism(edge, 37.6, 40.2, W('e6e6e0', '9aa4a8', bay=7, floor=2.6, kind='net', every=3, thick=.1, shine=.1), False, bare('8f9698'))
    c = np.array([(20, 53), (-53, 23), (-19, -56), (52.5, -26)], float); m = (c + np.roll(c, -1, 0)) / 2; rim = np.array([c[0], m[0], c[1], m[1], c[2], m[2], c[3], m[3]]); low = [50.8, 51.6, 50.4, 52.7, 49.8, 50.6, 49.8, 52.7]; top = [54, 56.2, 54, 58.2, 53, 55.6, 53, 58.2]
    out = np.array([p[3], p[4], p[5], p[6], p[7], p[0], p[1], p[2]]) * .985   # the corner of the outer edge that belongs to each point of the inner one
    for i in range(8):
        j = (i + 1) % 8; b.face([(*out[i], 40.2), (*out[j], 40.2), (*rim[j], low[j])], cloth); b.face([(*out[i], 40.2), (*rim[j], low[j]), (*rim[i], low[i])], cloth); b.face([(*rim[i], low[i]), (*rim[j], low[j]), (*rim[j], top[j]), (*rim[i], top[i])], steel)
        a, e = out[i], out[j]; b.prism(rect(*a * .995, 2.4, 2.4, 22), 0, 38, steel, False)
        for t in (.12, .37, .63, .88): q = a + (e - a) * t; s = a + (e - a) * (.5 + (t - .5) * .55); b.beam((*s * .88, 13), (*q * .985, 38), .9, steel)
    along, across = (m[0] - m[2]) / 2, (m[1] - m[3]) / 2; mid = (m[0] + m[2]) / 2; z = lambda s, t: 62.8 - 6.9 * s * s - 4.6 * t * t + 2.2 * s * s * t * t; at = lambda s, t: (*(mid + along * s + across * t), z(s, t)); S_, T_ = np.linspace(-1, 1, 5), np.linspace(-1, 1, 7)
    for s0, s1 in zip(S_, S_[1:]):
        for t0, t1 in zip(T_, T_[1:]): q = [at(s0, t0), at(s1, t0), at(s1, t1), at(s0, t1)]; q = q if np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0]))[2] > 0 else q[::-1]; b.face(q[:3], cloth); b.face([q[0], q[2], q[3]], cloth)
    return b


def aquatics():
    """The swimming and skating hall of 2008 in Flushing Meadows: one long roof like a wave, hung with cables from two leaning masts. Roof, wings and terrace are measured in the laser scan of 2017 and the photo of 2024; the walls below the roof are by eye."""
    b = Building('Flushing Meadows Aquatics Center', 9510, 2420, -26); white, cream, steel = kit.style('hall roof', 'cfd1ce', kind='solid', shine=.1), W('e6dcc0', '6d7472', bay=9, floor=30, x=(.44, .56), y=(0, .97), gloss=.5, vary=.3, deep=.2), bare('ecebe6', .1)
    U = [-74, -60, -48, -36, -24, -12, 0, 12, 24, 33, 42, 54, 63, 71]; H = [10.2, 10.4, 11.1, 12.1, 13.3, 14.8, 16.7, 18.5, 19.5, 19.7, 19.4, 18.1, 16.8, 15.5]; north = lambda u: 19.2 - (u + 73.5) * .0428; south = lambda u: -19.8 - (u + 75) * .0469
    for k, ((u0, z0), (u1, z1)) in enumerate(zip(zip(U, H), list(zip(U, H))[1:])):
        b.face([(u0, south(u0), z0), (u1, south(u1), z1), (u1, north(u1), z1), (u0, north(u0), z0)], white)
        for f, way in ((south, 1), (north, -1)):
            e = way * 1.2; q = [(u0, f(u0), z0 - 1), (u1, f(u1), z1 - 1), (u1, f(u1), z1), (u0, f(u0), z0)]; w = [(max(u0, -72.5), f(u0) + e, 0), (min(u1, 69.5), f(u1) + e, 0), (min(u1, 69.5), f(u1) + e, z1 - .9), (max(u0, -72.5), f(u0) + e, z0 - .9)]
            b.face(q[::way], steel); b.face(w[::way], W('d9d3c2', '5f7076', bay=4, floor=5.5, x=(.06, .94), y=(.06, .94), gloss=.8, vary=.35) if way > 0 and 0 <= u0 < 54 else cream)
    for u, z, way in ((U[0], H[0], 1), (U[-1], H[-1], -1)): q = [(u, north(u), z - 1), (u, south(u), z - 1), (u, south(u), z), (u, north(u), z)]; b.face(q[::way], steel); u -= way * -1.5; q = [(u, north(u) - 1.2, 0), (u, south(u) + 1.2, 0), (u, south(u) + 1.2, z - .9), (u, north(u) - 1.2, z - .9)]; b.face(q[::way], cream)
    wing = W('b9ab92', '4c565b', bay=5.5, floor=6.9, x=(.2, .8), y=(.3, .7), gloss=.6, vary=.4, deep=.2); b.prism([(-5.6, 15), (64.4, 12.4), (64.4, 19.6), (4.6, 25), (4, 35.6), (-4.6, 36), (-5.6, 24)], 0, 13.8, wing)
    b.prism([(-22, 16.5), (-5.6, 15.8), (-5.6, 28.6), (-28.6, 28.2)], 8.6, 9.6, steel, None, bare('a3a49f')); posts(b, (-26, 27), (-8, 27.4), 4, .3, 0, 8.6, steel); b.box(26, 17.3, 17, 3.6, 13.8, 17.4, bare('a7a9a6')); b.box(43, 16.8, 13, 3.4, 13.8, 17.8, bare('a7a9a6'))
    b.prism([(-5, -23.5), (58, -26.4), (57, -31.4), (30, -31.6), (-5, -38)], 0, 4.6, W('a89a84', '4c565b', bay=5, floor=4.6, x=(.2, .8), y=(.2, .8), gloss=.5, vary=.4), bare('b7b2a6'))
    for v in (5.6, -13.4):
        foot, tip = (-5.5, v, 15.6), (-14.5, v, 39.6); b.beam(foot, tip, 1.1, steel)
        for u, z in ((-49, 11.2), (-29.5, 12.9), (16, 18.9), (39, 19.7)):
            for d in (-8.6, 0, 8.4): b.beam((tip[0], v, 38.8), (u, v + d - 1.6 * (u > 0), z), .16, steel)
    return b


def armstrong():
    """Louis Armstrong Stadium of 2018: walls of terra-cotta slats that let the wind through, two flat white roof panels."""
    b = Building('Louis Armstrong Stadium', 8836, 2330, 21); clay = W('b6785c', '6d5a50', 'b6785c', bay=30, floor=1.5, x=(0, 1), y=(.55, 1), kind='bands', gloss=.1, vary=.2); w, d = 103, 88; b.prism(rect(0, 0, w, d), 5, 22, clay, bare('b9bdbc'), bare('5a5f61')); b.prism(rect(0, 0, w - 8, d - 8), 0, 5, panes('9aa2a4', '53626a', floor=5, bay=3), False); white = bare('eff1f0', .1)
    for x in (-24, 24): b.prism(rect(x, 0, 47, d - 1), 25.5, 28, white, white, white)
    posts(b, (-46, -38), (46, -38), 6, 1., 22, 25.5, white, 4); posts(b, (-46, 38), (46, 38), 6, 1., 22, 25.5, white, 4); return b


def twa():
    """Eero Saarinen's terminal of 1962 for TWA, a bird about to fly: four thin shells of concrete that meet in the middle and stand on four posts. The outline and the seams are measured on the photo from above, how high the edges sweep up is by eye."""
    p = np.array([(30, 31), (25.4, 37.2), (23, 39.3), (7.8, 49.5), (-5.6, 63.1), (-10.1, 67), (-19.5, 73), (-30, 77.2), (-43.6, 78.6), (-50.1, 76.5), (-41.2, 65.8), (-34.7, 56.3), (-27.7, 43.7), (-21.5, 28), (-18, 21), (-20.5, 15.7), (-25.3, 7.7), (-27.5, 2.7), (-21.7, -4.8), (-15.1, -11.8), (-16.9, -20.5), (-20.2, -37.3), (-25, -51.6), (-31.5, -65.7), (-36.7, -72.8), (-28.5, -74.9), (-18.3, -71.6), (3.8, -66.9), (15.3, -62.2), (25.7, -53.9), (34.4, -43.9), (31, -30), (30, -20), (35.8, -11), (37.7, -5.1), (39.9, 6.3), (39.6, 10.4), (35.7, 21)])
    b = Building('TWA Flight Center', 14552, -9355); white, under, glass = bare('e9e7e1', .05), bare('cfcdc6'), W('5b6467', '4a5a62', bay=2.2, floor=3.2, x=(.05, .95), y=(.04, .96), gloss=1, shine=.2, night=.12); J = np.array([13.4, 6.4]); feet = {2: 5.6, 14: 5.6, 19: 5.6, 32: 5.6}; k = sorted(feet); rise = {(2, 14): 9.4, (14, 19): 5.2, (19, 32): 9.4, (32, 2): 7.2}; n = len(p); z = np.zeros(n)
    for i, j in zip(k, k[1:] + k[:1]):
        run = [(i + t) % n for t in range((j - i) % n + 1)]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[run], axis=0).T))]; s /= s[-1]
        for t, u in zip(run, s): z[t] = 5.6 + rise[(i, j)] * np.sin(np.pi * u) ** (.8 if rise[(i, j)] > 6 else 1)
    q = J + (p - J) * .5; zq = 9.6 + (z - 9.6) * .5 + np.where(np.isin(np.arange(n), k), 0, 2.2); i_ = J + (p - J) * .9; zi = z - .4
    for i in range(n):
        j = (i + 1) % n; b.face([(*J, 9.2), (*q[i], zq[i]), (*q[j], zq[j])], white)
        for f in ([(*q[i], zq[i]), (*p[i], z[i]), (*p[j], z[j])], [(*q[i], zq[i]), (*p[j], z[j]), (*q[j], zq[j])]): b.face(f, white)
        b.face([(*p[i], z[i] - .8), (*p[j], z[j] - .8), (*p[j], z[j]), (*p[i], z[i])], white); b.face([(*p[j], z[j] - .8), (*p[i], z[i] - .8), (*i_[i], zi[i] - .6), (*i_[j], zi[j] - .6)], under); b.face([(*i_[i], 0), (*i_[j], 0), (*i_[j], zi[j] - .5), (*i_[i], zi[i] - .5)], glass)
    for i in k: m = p[i] + (J - p[i]) * .06; b.loft([(0, rect(*m, 3.4, 3.4, 20)), (z[i] - .4, rect(*m, 1.8, 1.8, 20))], white)
    return b


def hotel(name, ring):
    """The TWA Hotel's two wings: black glass on a curve behind the old terminal. Outlines and height are the city's."""
    b = Building(name, 14552, -9355); b.prism(ring, 0, 23.8, W('3a4146', '2f3d47', '343b40', bay=1.6, floor=3.3, x=(.04, .96), y=(.05, .95), gloss=1, shine=.25, night=.02)); return b


def tower_queens_plaza():
    """The clock tower of the old Bank of Manhattan at Queens Plaza, 1927: brown brick, a tower with battlements and four clocks. Its outline is the city's, how far the tower steps back is by eye."""
    b = Building('Queens Plaza Clock Tower', 1150, 2222); g = np.array([(17.4, 12.6), (3.4, 17.7), (-8.5, -9.9), (4.5, -18.8)]); wall, stone, face, dark = brick('a58a72', '33383a', bay=2.9, floor=3.6, x=(.3, .7), y=(.24, .78)), bare('b7a58c'), bare('f0ede0', .1, .9), bare('26211e'); b.prism(g, 0, 7, W('c2b49c', '3b4144', bay=4, floor=7, x=(.2, .8), y=(.05, .8), deep=.4), False); b.prism(g, 7, 40, wall); b.prism(g + (g - g.mean(0)) * .03, 39, 40.6, stone, stone)
    m = np.array([3.6, .2]); b.prism(rect(*m, 13.4, 13.4, -23), 40, 54, wall, stone); b.prism(rect(*m, 14.6, 14.6, -23), 53, 55, stone, stone)
    for way in range(4): a = -23 + 90 * way; v = np.radians(a); clock(b, m + 6.75 * np.array([np.cos(v), np.sin(v)]), a, 48.4, 2.3, face, dark); c = m + 9.2 * np.array([np.cos(v + np.pi / 4), np.sin(v + np.pi / 4)]); b.prism(rect(*c, 3, 3, -23), 55, 59.4, stone, stone)
    b.prism(rect(*m, 8, 8, -23), 55, 58, wall, stone); return b


def hunters_library():
    """Steven Holl's library at Hunters Point: a slim box of silvery concrete with great carved windows. The place is traced from above; the cuts are by eye."""
    b = Building('Hunters Point Library', -678, 1704); wall, glass = bare('b9bdbd', .2), bare('6f8a96', .5, .4); w, d, h = 8., 24., 24.7; b.prism(rect(0, 0, 2 * w, 2 * d), 0, h, wall, None)
    west = [[(-20, 9), (-20, 17), (-6, 22), (4, 21), (4, 17), (-9, 15)], [(8, 4), (8, 12), (13, 19), (19, 21), (19, 14), (14, 9)], [(-14, 2), (-14, 6), (2, 11), (2, 5)]]; east = [[(-18, 5), (-18, 11), (-4, 20), (0, 18), (-8, 9)], [(5, 8), (5, 20), (15, 20), (18, 13)]]; south = [[(-5, 3), (-5, 12), (1, 19), (5, 20), (5, 9)]]
    for l, at in ((west, lambda u, z: (-w - .08, -u, z)), (east, lambda u, z: (w + .08, u, z)), (south, lambda u, z: (u, -d - .08, z)), (south, lambda u, z: (-u, d + .08, z))):
        for c in l: b.face([at(u, z) for u, z in c][::-1], glass)
    return b


def science():
    """The Hall of Science of 1964: the Great Hall is one wavy wall of concrete, 30 metres high, set with blue glass."""
    hall = shapely.buffer(max(blocks_of('Hall of Science', 'boroughs')[0], key=lambda q: q[3])[0], .8); wave = W('8d8f8c', '2f55a0', '8d8f8c', bay=1.5, floor=1.25, x=(.3, .7), y=(.2, .8), gloss=.8, vary=1.4, night=.06); white = W('d9dad6', '6b7d86', bay=4, floor=5, x=(.1, .9), y=(.3, .8), gloss=.9); return tower('New York Hall of Science', (15, white), wave, key='Hall of Science', side=lambda d, z, c: wave if hall.contains(shapely.Point(c[:2])) else None, change=lambda l: [(shapely.simplify(q[0], .9 if q[3] < 20 else .45), *q[1:]) for q in l if q[0].area > 100])



def terrace():
    """Terrace on the Park, the heliport of the 1964 World's Fair: a square hall high up on four legs, in the shape of a T from every side. Outline and height are the city's; legs and the hall's underside are by eye."""
    b = Building('Terrace on the Park', 8386, 1610.7, -22.4); pale, dark = bare('d5d3cb'), W('cfcdc4', '4d5a62', bay=3.2, floor=5, x=(.08, .92), y=(.16, .84), gloss=.95, shine=.1, night=.07); b.prism(rect(0, 0, 57, 57), 30.6, 32, pale, False, pale); b.prism(rect(0, 0, 56, 56), 32, 37.2, dark); b.prism(rect(0, 0, 57, 57), 36.6, 37.9, pale); b.loft([(23, rect(0, 0, 24, 24)), (30.6, rect(0, 0, 50, 50))], pale)
    for x in (-11, 11):
        for y in (-11, 11): b.prism(rect(x, y, 6, 6), 0, 26, pale, False)
    b.prism(rect(0, 0, 12, 12), 0, 26, W('b9b7ae', '5a676e', bay=3, floor=4), False); b.prism(rect(0, 0, 38, 38), 0, 5, panes('b3b5b1', '56656d', floor=5, bay=3)); b.prism(rect(-4, 0, 26, 18), 37.2, 42.5, bare('bdbbb2')); return b


def marine():
    """The Marine Air Terminal of 1940 at LaGuardia: a drum on a drum, with a frieze of golden flying fish."""
    wall = W('d9c4a4', '46505a', 'cdb795', bay=3.6, floor=7.4, x=(.3, .72), y=(.12, .78), gloss=.6, deep=.4); trim, fish, roof = bare('8a6a4a'), W('2f6f7e', 'd9a441', '2f6f7e', bay=2.4, floor=1.6, x=(.14, .8), y=(.25, .75), gloss=.2, vary=.4, night=.03), bare('a86f5f'); b = Building('Marine Air Terminal', 5424, 4838); g = [(18.8, 8.1), (27.2, 19.3), (14.2, 29.1), (5.8, 18), (-3, 18.6), (-11.2, 15.7), (-22.2, 24), (-32, 10.9), (-21.1, 2.6), (-21.6, -6.4), (-19, -14), (-12.8, -20.8), (-8.8, -23.1), (-4.3, -24.6), (-3.6, -29.4), (10.7, -27.4), (10, -22.6), (12.3, -21.4), (17.2, -16.7), (21.2, -8.5), (21.3, 1.9)]
    b.prism(g, 0, 7.4, wall, False); b.prism(g, 7.4, 9., fish, roof); lathe(b, 0, -3, [(9, 14.2), (13, 14.2)], W('d9c4a4', '46505a', bay=3, floor=4, x=(.2, .8), y=(.2, .8), gloss=.7), 20, roof); lathe(b, 0, -3, [(12.6, 14.7), (13.8, 14.7)], trim, 20, roof); lathe(b, 0, -3, [(13.8, 5), (15, 5)], trim, 12, bare('7f9aa0', .2)); return b


def dock72():
    """Dock 72 in the Navy Yard: offices on V legs along an old dry dock; the end by the river steps back floor by floor. Outline measured, steps by eye from pictures."""
    b = Building('Dock 72', -1904.2, -3245.5, -49.6); dark = W('6d6a67', '6f8792', '7b7672', bay=5.2, floor=4.3, x=(.05, .95), y=(.12, .92), gloss=1, shine=.2, vary=.6); steel = bare('7c7873'); w = 27.; L = 156.
    for low, high, cut in ((9, 27, 0), (27, 40, 13), (40, 53, 25), (53, 66, 38)): x0, x1 = -L / 2 + cut, L / 2; b.prism([(x0, -w / 2), (x1, -w / 2), (x1, w / 2), (x0, w / 2)], low, high, dark, None, steel if low < 10 else False)
    b.prism(rect(14, 0, 60, 13), 66, 73, steel); b.prism(rect(6, 0, 60, 14), 0, 9, panes('9aa0a2', '56656d', floor=9, bay=3), False)
    for x in np.arange(-L / 2 + 6, L / 2, 14.4):
        for s in (-1, 1):
            for t in (-4.4, 4.4): b.beam((x, s * (w / 2 - 1.4), 0), (x + t, s * (w / 2 - 1.4), 9.2), .9, steel)
    return b


def brooklyn_tech():
    """Brooklyn Technical High School with the radio mast on its roof, together 182 m (597 feet) high."""
    b = tower('Brooklyn Technical High School', brick('b89f84', '3a4043', bay=3.6, floor=4.2, x=(.18, .82), y=(.24, .8))); m = max((np.c_[p, np.full(len(p), i)] for i, (_, p) in enumerate(b.faces) if np.ptp(p[:, 2]) < .1), key=lambda p: p[0, 2]); m, z = m[:, :2].mean(0), m[0, 2]; paint, white = bare('a8463a'), bare('d9dad8'); r = lambda h: 4.2 - 3.6 * (h - z) / (182 - z); hs = np.linspace(z, 182, 8)
    for i, (h, k) in enumerate(zip(hs, hs[1:])):
        u, v = rect(*m, 2 * r(h), 2 * r(h)), rect(*m, 2 * r(k), 2 * r(k)); look = (paint, white)[i % 2]
        for j in range(4): b.beam((*u[j], h), (*v[j], k), .45, look); b.beam((*u[j], h), (*v[(j + 1) % 4], k), .28, look)
    return b


def lga_tower():
    """LaGuardia's control tower of 2010: a round shaft that opens into a wide deck with the glass cab on top. Outlines and heights are the city's, the shaft's curve is by eye."""
    b = Building('LaGuardia control tower', 6450, 4814.8); pale, dark, deck = W('cfd3d3', '7d8f98', bay=3, floor=5, x=(.36, .64), y=(.2, .8), gloss=.8), W('8d999d', '3e5562', bay=1.6, floor=4, x=(.05, .95), y=(.05, .95), gloss=1, night=.07), bare('c9cdcd'); lathe(b, 0, 0, [(0, 7.6), (34, 6.6), (46, 7.4), (52, 9.8), (57, 13), (59.9, 13)], pale, 18, bare('b9bfc0')); lathe(b, 0, 0, [(59.9, 6.2), (65.7, 7.4)], dark, 14, deck); lathe(b, 0, 0, [(65.7, 4.2), (68.2, 4)], deck, 10, deck); b.beam((0, 0, 68), (0, 0, 74), .5, bare('e2e4e4'))
    b.prism([(3.5, 9), (14.5, 5), (30, 20.7), (36.6, 27.4), (34.3, 29.8), (25.4, 39.4)], 0, 9.6, panes('b4babb', '5d6f78', floor=4.8, bay=2.4)); return b


def hoboken():
    """Hoboken Terminal, 1907: a ferry house clad in green copper with arches to the river, its clock tower (built again in 2007) and the low train shed. Outline from OpenStreetMap; arches and the tower's height are by eye."""
    b = Building('Hoboken Terminal', -6606, 558); shed = [(16.5, 40.6), (-164.1, 38.4), (-162.4, -65.6), (-2.8, -62.1), (73.6, -62.1), (63.2, 21.1), (37, 20.5), (36.1, 45)]; ferry = np.array([(73.6, -58), (93.7, -64), (107.1, -38.8), (114.5, -43.3), (138.4, 1.3), (157.5, 43.5), (173.4, 88.7), (114.1, 106.1), (63.2, 21.1)]); grey = W('9a9f98', '6b767a', bay=6, floor=6, x=(.1, .9), y=(.3, .8)); b.prism(shed, 0, 6.4, grey)
    copper, trim = W('8db3a0', '46585a', '7ea593', bay=6.4, floor=9, x=(.16, .84), y=(.08, .82), gloss=.7, deep=.6), bare('7fa894'); b.prism(ferry, 0, 9, copper, False); b.prism(ferry, 9, 16, W('8db3a0', '4a5c5e', '7ea593', bay=3.2, floor=6, x=(.24, .76), y=(.2, .8), gloss=.7, deep=.3)); g = shapely.Polygon(ferry); o = np.array(shapely.simplify(shapely.buffer(g, .8, join_style='mitre'), .1).exterior.coords)[:-1]; b.prism(o, 15.4, 16.8, trim)   # its roof is flat and black, with skylights and vents: from New Jersey's photo of 2020
    for q in (139.7, 83.8), (131.8, 71.3), (123.4, 58.3), (114.8, 44.9), (106.6, 32.1), (98.2, 18.8), (89.9, 6.1): b.loft([(16.8, rect(*q, 10.5, 7.5, -33)), (19, rect(*q, 4, .5, -33))], trim)
    for q in (157.2, 78.8), (146.5, 58.5), (138.6, 37.7), (127.9, 19.), (116.6, -2.2), (105.3, -22.1): b.box(*q, 13, 5.6, 16.8, 18.2, bare('c4bb9f'), bare('c4bb9f'), -30)
    for q in [(40., -27.), (69., -25.5), (68.4, 5.7), (40., 5.7)], [(80.6, -46), (99.2, -55), (106.5, -42.6), (90., -33.6)]: q = kit.ccw(np.array(q)); m = q.mean(0); b.loft([(19 if m[0] < 60 else 16.8, q), (23.5 if m[0] < 60 else 19.8, m + (q - m) * .42)], trim, None)
    main = np.array([(16, -58), (72, -58), (72, 18), (36, 18), (16, 36)]); b.prism(main, 0, 17, W('c9bfa9', '4c5a5c', bay=5, floor=8, x=(.22, .78), y=(.14, .8), gloss=.6, deep=.4)); b.prism(np.array([(17, -57), (71, -57), (71, 17), (36, 17), (17, 35)]), 17, 19, trim); m = np.array([82.5, -11.]); t = 57.; b.prism(rect(*m, 9, 9, t), 16, 48, W('8db3a0', '4a5c5e', bay=3, floor=6, x=(.3, .7), y=(.2, .8), deep=.4), False); b.prism(rect(*m, 10.4, 10.4, t), 48, 49.4, trim, trim); b.prism(rect(*m, 8, 8, t), 49.4, 57, copper, False); b.prism(rect(*m, 9.4, 9.4, t), 57, 58.2, trim, trim)
    for k in range(4): a = t + 90 * k; v = np.radians(a); clock(b, m + 4.55 * np.array([np.cos(v), np.sin(v)]), a, 43, 2.5, bare('f2efe2', .1, .9), bare('2c3533'))
    b.loft([(58.2, rect(*m, 8, 8, t)), (69, rect(*m, .3, .3, t))], trim); return b


def island_hall():
    """Staten Island Borough Hall, 1906, by the ferry: brick and limestone in the French manner, a steep roof and a clock tower. The outline is the city's; the roof and the tower's place and height are by eye."""
    red, stone, slate = W('a26450', '3f484c', 'd5cbb5', bay=3.8, floor=5.2, x=(.28, .72), y=(.18, .82), gloss=.6, deep=.35), bare('d8cfba'), bare('6b7674'); b = tower('Staten Island Borough Hall', (5, W('d5cbb5', '434c4f', bay=3.8, floor=5, x=(.3, .7), y=(.2, .8), deep=.4)), red, change=lambda l: [block(l[0][0], 0, 17.5)]); g = shapely.simplify(blocks_of('Staten Island Borough Hall', 'boroughs')[0][0][0], .3); o = np.array(g.exterior.coords)[:-1]
    i = np.array(shapely.buffer(g, -3.2, join_style='mitre').exterior.coords)[:-1]
    o, i = kit.ccw(o), kit.ccw(i); i = np.roll(i, -np.argmin(np.hypot(*(i - o[0]).T)), 0); b.loft([(17.5, o), (24, i)], slate, slate)
    m = np.array([3.2, -.6]); t = 31.; b.prism(rect(*m, 7.6, 7.6, t), 17, 37, W('a26450', '3f484c', 'd5cbb5', bay=2.6, floor=6, x=(.3, .7), y=(.2, .8), deep=.4), False); b.prism(rect(*m, 8.8, 8.8, t), 36, 37.6, stone, stone)
    for k in range(4): a = np.radians(t + 90 * k); clock(b, m + 3.85 * np.array([np.cos(a), np.sin(a)]), t + 90 * k, 33, 1.8, bare('f2efe2', .1, .9), bare('2b2e2f'))
    b.prism(circle(*m, 3, 8, t), 37.6, 42, stone, False); lathe(b, *m, [(42, 3.6), (45, 2.4), (47, 1), (51, .1)], bare('7f9f92'), 8, None, t); return b


def buildings():
    b77 = tower('Building 77 (Brooklyn Navy Yard)', W('d3ccbd', '4b5a63', bay=3.4, floor=3.9, x=(.14, .86), y=(.3, .82), gloss=.85, deep=.3), side=lambda d, z, c: None, key='Building 77'); hotel_n = hotel('TWA Hotel, north wing', [(-38.8, 88.5), (-30.5, 89.), (-13.8, 86.8), (3.2, 81.), (19.2, 71.2), (36.5, 54.2), (47, 61.5), (36, 78.5), (27, 85.8), (17.2, 92.2), (-3.2, 100.8), (-24.8, 104.8), (-39.8, 105.)])
    hotel_s = hotel('TWA Hotel, south wing', [(-4., -98.), (8., -94.8), (25., -87.6), (34., -81.6), (44.9, -72.1), (51.4, -65.4), (61.5, -51.8), (48.6, -42.6), (40.4, -53.9), (34.3, -60.6), (21.6, -70.9), (12.4, -76.3), (-7.9, -83.3)])
    return [refinery(), museum(), library(), clocktower(), weylin(), kings(), borough_hall(), *eggs(), citi_field(), ashe(), armstrong(), aquatics(), twa(), hotel_n, hotel_s, tower_queens_plaza(), hunters_library(), science(), terrace(), marine(), dock72(), brooklyn_tech(), b77, lga_tower(), hoboken(), island_hall()]
