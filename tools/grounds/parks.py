"""The things in big parks that show from the air: Belvedere Castle, the Delacorte Theater, the bandshell, carousels, bridges over the lakes, boathouses, rinks, pools, fountains, benches in rows, and the light masts of ball fields and courts.

Measured: outlines and places (OpenStreetMap, and the city's list of fields for which ones have lights), heights of the carousels, the bandshell, the castle and the boathouse (OpenStreetMap).
By eye, from the city's photo of 2022 from above and from general knowledge: roof shapes, colours, towers, arches, steps, water jets. Made up: where masts stand round a lighted field if OpenStreetMap has none there, and how high they are.
"""
import json
import os

import numpy as np
import shapely

from stands import APRON, CLOTH, COURT, CONCRETE, DARK, GREY, LAMP, LINE, PALE, ROWS, STEEL, WHITE, Bowl, Solid, at, bleacher, ccw, circle, mast, part, put, rounded, strip, tone, turned, unit

OUT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'outlines.json')))
SCHIST, SLATE, LEAD, BRICK, LIME, BUFF, TILE, WOOD, PLANKS = tone('86847c', 'blocks'), tone('5d625f', 'matt'), tone('a3a8a6', 'matt'), tone('8a4d3d', 'blocks'), tone('d5cfbf', 'stone'), tone('c9b48c', 'stone'), tone('a4513a', 'matt'), tone('716455', 'wood'), tone('9a7f60', 'wood')
IRON, CREAM, WATER, POOL, JET, BASIN, SEDUM, GRASS, BLUE, GREEN, HOLE = tone('b7ad98', 'matt'), tone('ddd8ca', 'stone'), tone('4c6a68', 'water'), tone('4fa3b8', 'water'), tone('ffffff', 'spray'), tone('aaa59a', 'stone'), tone('5d5a42', 'lawn'), tone('47552f', 'lawn'), tone('3f6c9c', 'matt'), tone('4f7f5c', 'matt'), tone('2a2c2c', 'matt')
SEAM, HEDGE = tone('dfe3e2', 'matt'), tone('33492a', 'leaf')
FLOWERS = [(tone('4b6a35', 'leaf'), tone(c, 'leaf')) for c in ('86564f', '58743a', '94823c', '4f6d38', '6a5f68', '9a9a80', '5d783e', '8c6239')]
SPORT = [[(2640, 7013.8), (2627, 6987.8), (2731, 6925), (2746.6, 6954)], [(2616.6, 6972), (2599.4, 6943.6), (2707.6, 6881), (2722, 6909.8)]]
E_ = unit(np.array([.8726, -.4885])); N_ = np.array([-E_[1], E_[0]])   # Manhattan's grid
ring_of = lambda k: ccw(OUT[k]['ring'])
centre = lambda k: (OUT[k]['x'], OUT[k]['y'])
grown = lambda p, d: ccw(shapely.get_coordinates(shapely.buffer(shapely.Polygon(p), d, join_style='mitre', mitre_limit=2)))


def prism(s, p, z, Z, t, top=None, lid=True):
    p = ccw(p); s.loft([at(p, z), at(p, Z)], t); lid and s.face(at(p, Z), t if top is None else top)


def parapet(s, p, z, Z, w, t, merlons=0.):
    """A low wall round a roof; with `merlons`, teeth of that length."""
    p = ccw(p); q = grown(p, -w)
    if len(q) != len(p): q = p + (p.mean(0) - p) * w / np.hypot(*(p - p.mean(0)).T)[:, None]
    s.loft([at(p, z), at(p, Z)], t); s.loft([at(q, Z), at(q, z)], t); n = len(p)
    for i in range(n): j = (i + 1) % n; s.face([(*p[i], Z), (*p[j], Z), (*q[j], Z), (*q[i], Z)], t)
    if merlons:
        for i in range(n):
            a, b = p[i], p[(i + 1) % n]; l = np.hypot(*(b - a)); m = int(l / merlons / 2)
            for k in range(m): u = a + (b - a) * (k * 2 + 1) / (m * 2); d = (b - a) / l; e = np.array([-d[1], d[0]]) * w; h = d * merlons / 2; prism(s, [u - h, u + h, u + h + e, u - h + e], Z, Z + merlons * .8, t)


def hipped(s, p, z, Z, t, in_, eave=.5):
    """A roof over an outline, its upper edge pulled in to the outline shrunk by `in_`, 0 to 1."""
    p = ccw(p); c = shapely.get_coordinates(shapely.Polygon(p).centroid)[0]; o = c + (p - c) * (1 + eave / np.hypot(*(p - c).T))[:, None]; q = c + (p - c) * in_; s.loft([at(o, z), at(q, Z)], t, 'b' if in_ > .02 else ''); s.face(at(o, z - .02)[::-1], DARK)


def ridge_roof(s, p, z, Z, t, eave=.6, hip=.5):
    """A hipped roof with a ridge over the box round an outline."""
    b = ccw(shapely.get_coordinates(shapely.oriented_envelope(shapely.Polygon(p)))); b = np.roll(b, -1, 0) if np.hypot(*(b[1] - b[0])) < np.hypot(*(b[2] - b[1])) else b; b = grown(b, eave); b = np.roll(b, -1, 0) if np.hypot(*(b[1] - b[0])) < np.hypot(*(b[2] - b[1])) else b
    w = np.hypot(*(b[2] - b[1])); d = unit(b[1] - b[0]); u, v = (b[0] + b[3]) / 2 + d * w * hip, (b[1] + b[2]) / 2 - d * w * hip; A, B, C, D = at(b, z); U, V = (*u, Z), (*v, Z); s.face([A, B, V, U], t); s.face([C, D, U, V], t); s.face([B, C, V], t); s.face([D, A, U], t); s.face([D, C, B, A], DARK)


def posts(s, p, z, Z, r, t, every=0., n=6):
    p = ccw(p); l = shapely.LinearRing(p); m = int(l.length / every) if every else 0
    for q in ([l.interpolate(i / m, normalized=True).coords[0] for i in range(m)] if m else p): s.turned([(r, z), (r, Z)], n, t, *q)


def arched(s, a, b, w, rise, thick, deck, side, rail=1.1, op=.7, n=14, z0=.18, open_=False, ribs=None):
    """A bridge from a to b that rises in a bow, with one arch over `op` of its length. Rails are walls, or, `open_`, bars."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; e = np.array([-d[1], d[0]]) / np.hypot(*d) * w / 2; u = np.linspace(0, 1, n + 1); top = z0 + rise * (1 - (2 * u - 1) ** 2); k = np.clip(1 - ((u - .5) / (op / 2)) ** 2, 0, None); low = np.where(k > 0, np.sqrt(k) * (rise + z0 - thick), 0.); P = lambda i, f, z: (*(a + d * u[i] + e * f), z)
    for i in range(n):
        j = i + 1; s.face([P(i, 1, top[i]), P(i, -1, top[i]), P(j, -1, top[j]), P(j, 1, top[j])], deck); s.face([P(i, -1, low[i]), P(i, 1, low[i]), P(j, 1, low[j]), P(j, -1, low[j])], side)
        for f in (1, -1):
            hi = lambda q: top[q] + (.12 if open_ else rail); g = [P(i, f, low[i]), P(j, f, low[j]), P(j, f, hi(j)), P(i, f, hi(i))]; s.face(g[::-1] if f > 0 else g, side)
            if open_:
                s.beam(P(i, f * .97, top[i] + rail), P(j, f * .97, top[j] + rail), .14, side); s.beam(P(i, f * .97, top[i]), P(i, f * .97, top[i] + rail), .12, side)
                for g0, g1 in ((.1, rail - .06), (rail - .06, .1)): s.beam(P(i, f * .97, top[i] + g0), P(j, f * .97, top[j] + g1), .05, side)
            else:
                g = .32 / w * 2; s.face([P(i, f, hi(i)), P(i, f * (1 - g), hi(i)), P(j, f * (1 - g), hi(j)), P(j, f, hi(j))][::int(f)], side); h = [P(i, f * (1 - g), top[i]), P(j, f * (1 - g), top[j]), P(j, f * (1 - g), hi(j)), P(i, f * (1 - g), hi(i))]; s.face(h if f > 0 else h[::-1], side)


def ends(k):
    """The two ends of a bridge's outline and its width."""
    p = ccw(shapely.get_coordinates(shapely.oriented_envelope(shapely.Polygon(ring_of(k))))); l = [np.hypot(*(p[(i + 1) % 4] - p[i])) for i in range(4)]; i = int(np.argmin(l)); return (p[i] + p[(i + 1) % 4]) / 2, (p[(i + 2) % 4] + p[(i + 3) % 4]) / 2, l[i]


def castle(q):
    """Belvedere Castle on its rock: a terrace with two pavilions, a stone keep, a square tower and a round turret with a pointed roof."""
    s = Solid(); o = OUT['belvedere']; c = np.array([o['x'], o['y']]); main = ring_of('belvedere'); pav, hut = (ccw(np.array(OUT[k]['ring']) + (OUT[k]['x'], OUT[k]['y']) - c) for k in ('belvedere pavilion', 'belvedere hut'))
    base = ccw(shapely.get_coordinates(shapely.simplify(shapely.buffer(shapely.convex_hull(shapely.MultiPoint(np.concatenate([main, pav, hut]))), .8, join_style='mitre'), .5))); prism(s, base, 0, 1.6, SCHIST, PALE); parapet(s, base, 1.6, 2.5, .4, SCHIST)
    prism(s, main, 1.6, 8.4, SCHIST, PALE); parapet(s, main, 8.4, 9.3, .35, SCHIST, 0 if q else .7); box = shapely.get_coordinates(shapely.oriented_envelope(shapely.Polygon(main)))[:-1]; d = unit(max((box[1] - box[0], box[2] - box[1]), key=lambda v: np.hypot(*v))); e = np.array([-d[1], d[0]]); T = lambda x, y, w, v: [np.array((x, y)) + d * a * w / 2 + e * b * v / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    t = T(1.4, -3.2, 4.4, 4.4); prism(s, t, 8.4, 13.6, SCHIST, PALE); t2 = T(1.4, -3.2, 5., 5.); prism(s, t2, 13.2, 13.7, LIME); parapet(s, t2, 13.7, 14.6, .35, SCHIST, 0 if q else .7)
    n = [14, 8][q]; x, y = 3.6, -6.8; s.turned([(1.75, 1.6), (1.75, 14.6), (2.1, 14.9), (2.1, 15.7)], n, SCHIST, x, y); s.turned([(2.25, 15.7), (.05, 20.2)], n, SLATE, x, y)
    if q == 0:
        s.beam((*np.mean(t, 0), 14.), (*np.mean(t, 0), 21.), .09, STEEL); m = np.mean(t, 0); s.sheet([(*m, 19.4), (*(m + (1.8, .5)), 19.3), (*(m + (1.8, .5)), 20.6), (*m, 20.8)], tone('8f3a3c', 'flag'))
        for v in (d, -d, e, -e):   # dark window slits
            w = np.array([-v[1], v[0]])
            for z0, z1, off in ((10.0, 12.2, 0.),): f = m + v * 2.23; s.sheet([(*(f - w * .45), z0), (*(f + w * .45), z0), (*(f + w * .45), z1), (*(f - w * .45), z1)], HOLE)
        p = main; l = np.hypot(*(np.roll(p, -1, 0) - p).T)
        for i in np.argsort(-l)[:5]:
            a, b = p[i], p[(i + 1) % len(p)]; v = (b - a) / l[i]; f = np.array([v[1], -v[0]]) * .04
            for k in range(int(l[i] / 2.6)): u = a + v * (1.3 + k * 2.6) + f; s.face([(*(u - v * .5), 3.2), (*(u + v * .5), 3.2), (*(u + v * .5), 5.6), (*(u - v * .5), 5.6)], HOLE)
    posts(s, pav, 1.6, 4.6, .2, WOOD, 2.4, 4); hipped(s, shapely.get_coordinates(shapely.convex_hull(shapely.Polygon(pav))), 4.6, 7.4, SLATE, .22); posts(s, hut, 1.6, 4.4, .2, WOOD, 0, 4); hipped(s, hut, 4.4, 7.2, SLATE, .02); return s


def bent(p, n): l = shapely.LineString(p); return np.array([l.interpolate(i / (n - 1), normalized=True).coords[0] for i in range(n)])


def delacorte(q):
    """The open-air theater: rows of seats round a round stage, wood outside since 2025, light towers behind the rows."""
    s = Solid(); p = OUT['delacorte']['ring']; find = lambda v: min(range(len(p)), key=lambda i: np.hypot(*np.subtract(p[i], v))); i0, i1, i2 = find((-31.9, -15.5)), find((35.1, -.6)), find((-9.4, -19.1)); out = bent(p[i0:i1 + 1], n := [29, 15][q]); inn = bent(np.array(p[:i2 + 1])[::-1], n); inn = bent(np.r_[inn, [(16.7, -14.3)]], n)
    R = lambda u: inn + (out - inn) * u; tiers = [(0, .6, .46, 3.2), (.5, 3.4, 1., 6.8)]
    for u, z, U, Z in tiers:
        A, B = R(u), R(U)
        for i in range(n - 1): s.face([(*A[i], z), (*B[i], Z), (*B[i + 1], Z), (*A[i + 1], z)][::-1], PALE if q == 0 and i % 5 == 4 else ROWS)
    A, B = R(.46), R(.5)
    for i in range(n - 1): s.face([(*A[i], 3.2), (*B[i], 3.4), (*B[i + 1], 3.4), (*A[i + 1], 3.2)][::-1], PALE); a, b = out[i], out[i + 1]; s.face([(*b, 0), (*a, 0), (*a, 7.8), (*b, 7.8)], PLANKS); s.face([(*a, 6.8), (*b, 6.8), (*b, 7.8), (*a, 7.8)], PLANKS)
    for k in (0, -1): f = [(*inn[k], 0), (*out[k], 0), (*out[k], 7.8), (*out[k], 6.8), (*inn[k], .6)]; s.sheet(f, PLANKS)
    a = np.radians(np.linspace(0, 360, [28, 14][q], endpoint=False)); c = (3.4, -19.); s.loft([np.c_[c[0] + 9.6 * np.cos(a), c[1] + 9.6 * np.sin(a), np.full(len(a), z)] for z in (0, .9)], PLANKS, 'b'); w = turned([(-11, -1.2), (11, -1.2), (11, 1.2), (-11, 1.2)], -12, 1.6, -28.6); prism(s, w, 0, 5.6, PLANKS, DARK); prism(s, turned([(-14, -4), (14, -4), (14, 4), (-14, 4)], -12, .4, -33.), 0, 3.4, DARK, SLATE)
    for k in (.12, .37, .63, .88): v = out[int(k * (n - 1))]; mast(s, *(v * 1.02), 15.5, (3, -18), lamps=(4, 3), r=.35, plain=q > 0)
    return s


def bandshell(q):
    """The Naumburg Bandshell: a half dome of limestone, open to the front, and a stage before it. Its front is +y here."""
    s = Solid(); n = [16, 10][q]; a = np.linspace(0, np.pi, n + 1); R, r, H = 8.3, 6.7, 4.6; half = lambda k, z, y=0.: [(k * np.cos(v), y - k * np.sin(v), z) for v in a[::-1]]; e = np.linspace(0, np.pi / 2, [7, 5][q])
    s.loft([half(R, 0), half(R, H)] + [half(R * np.cos(v), H + (12.4 - H) * np.sin(v)) for v in e[1:-1]] + [half(.02, 12.4)], LIME, open_=True)
    inner = [half(r, 1.2), half(r, H)] + [half(max(r * np.cos(v), .02), H + (11. - H) * np.sin(v)) for v in e[1:]]; s.loft([x[::-1] for x in inner], tone('b3ab99', 'stone'), open_=True)
    f = lambda k, h: [(k * np.cos(v), 0, H + h * np.sin(v)) for v in a]; O, I = [(R, 0, 0)] + f(R, 12.4 - H) + [(-R, 0, 0)], [(r, 0, 0)] + f(r, 11. - H) + [(-r, 0, 0)]
    for i in range(len(O) - 1): s.face([I[i], I[i + 1], O[i + 1], O[i]], LIME)
    s.box(-R - 1.6, R + 1.6, -.2, 7.5, 0, 1.2, LIME); s.box(-R - 2.6, R + 2.6, 7.5, 8.3, 0, .6, PALE); s.box(-r, r, -r, 0, 0, 1.2, PALE)
    return s


def merry(k, wall, roof, z, Z, lift, q, open_=False):
    """An eight-sided carousel house with a raised lantern in the middle of its roof."""
    s = Solid(); p = ring_of(k); c = p.mean(0); small = c + (p - c) * .34
    if open_: posts(s, c + (p - c) * .93, 0, z, .3, wall, 0, 6); prism(s, c + (p - c) * .5, 0, z, wall)
    else:
        prism(s, c + (p - c) * .96, 0, z, wall, lid=False)
        if q == 0:
            for i in range(8): a, b = (c + (p[j % 8] - c) * .965 for j in (i, i + 1)); s.face([(*(a + (b - a) * .14), .3), (*(a + (b - a) * .86), .3), (*(a + (b - a) * .86), z - 1.3), (*(a + (b - a) * .5), z - .6), (*(a + (b - a) * .14), z - 1.3)], HOLE)
    hipped(s, p, z, Z, roof, .34, .8); prism(s, small, Z - .1, Z + lift, wall if not open_ else CREAM); hipped(s, small, Z + lift, Z + lift + 1.6, roof, .05, .5); s.turned([(.25, Z + lift + 1.3), (.05, Z + lift + 3.)], 5, STEEL, *c); return s


def davis(q):
    """The Davis Center at the Harlem Meer, open since 2025: a lawn on its roof, a long front of glass, and the oval pool that is a rink in winter."""
    s = Solid(); p = ring_of('davis center'); o = np.array(centre('gottesman pool')) - centre('davis center'); pool = ring_of('gottesman pool') + o; ground = ccw(shapely.get_coordinates(shapely.simplify(shapely.buffer(shapely.convex_hull(shapely.MultiPoint(np.r_[p, pool])), 13).buffer(-4), .8))); s.face(at(ground, .1), GRASS)
    deck = ccw(shapely.get_coordinates(shapely.simplify(shapely.buffer(shapely.Polygon(pool), 7), .5))); s.face(at(deck, .16), PALE); prism(s, grown(pool, .5), .16, .34, CREAM); s.face(at(pool, .38), POOL)
    prism(s, p, 0, 5.2, tone('6d7a80', 'glass'), PALE); inner = ccw(shapely.get_coordinates(shapely.simplify(shapely.buffer(shapely.Polygon(p), -1.6), .3))); prism(s, inner, 5.2, 5.5, PALE, GRASS); parapet(s, p, 5.2, 5.7, .4, CONCRETE); return s


def wollman(q):
    """Wollman Rink without its ice: a floor with fourteen pickleball courts, as every summer since 2023. Their number is real, their places are by eye."""
    s = Solid(); p = ring_of('wollman'); prism(s, grown(p, .8), 0, .5, CONCRETE, CONCRETE); s.face(at(p, .56), GREEN); a = -72.; w, l = 3.05, 6.7; floor = shapely.buffer(shapely.Polygon(p), -1.2); best = []
    for u in np.arange(0, 9, 1.5):
        for v in np.arange(0, 17, 1.7):
            l_ = [c for i in range(-5, 6) for j in range(-3, 4) for c in [turned([(u + i * 9., v + j * 16.4)], a)[0]] if floor.contains(shapely.Polygon(turned([(-w, -l), (w, -l), (w, l), (-w, l)], a, *c)))]; best = max(best, l_, key=len)
    for x, y in sorted(best, key=lambda c: np.hypot(*(c - p.mean(0))))[:14]:
        T = lambda q: turned(q, a, x, y); s.face(at(T([(-w, -l), (w, -l), (w, l), (-w, l)]), .6), BLUE)
        if q == 0:
            for e in (((-w, -l), (w, -l)), ((-w, l), (w, l)), ((-w, -l), (-w, l)), ((w, -l), (w, l)), ((-w, 2.13), (w, 2.13)), ((-w, -2.13), (w, -2.13)), ((0, 2.13), (0, l)), ((0, -2.13), (0, -l))): strip(s, *T(e), .14, .64)
            b = T([(-w, 0), (w, 0)]); s.sheet([(*b[0], .6), (*b[1], .6), (*b[1], 1.5), (*b[0], 1.5)], DARK)
    return s


def boathouse(q):
    """The Prospect Park Boathouse of 1905 on the Lullwater: white terracotta, an arcade of nine round arches between half columns towards the water, a balustrade above it, a lower upper storey
    set back under a hipped roof of red tile, and steps with lamps down to the water along the whole front. Outline and height are real; arches, columns, steps and lamps by memory."""
    from central import flight, low_wall, wall   # central.py reads this file first
    b = ccw(shapely.get_coordinates(shapely.oriented_envelope(shapely.Polygon(ring_of('boathouse'))))); i = int(np.argmax([np.hypot(*(b[(j + 1) % 4] - b[j])) for j in range(4)])); d = unit(b[(i + 1) % 4] - b[i]); m = b.mean(0); e = np.array([-d[1], d[0]]); e = e if e[0] > 0 else -e; d = np.array([e[1], -e[0]])   # e points away from the water, east
    s = Solid(); L, W, H, E = 15.7, 6.2, 5.9, 6.5; white, shade, glass, tile, bronze = CREAM, tone('b9b4a6', 'stone'), tone('2b3438', 'glass'), tone('8e4a32', 'blocks'), tone('2c3a33', 'bronze'); arches = [((k - 4) * 3.3 + L, 2.3, 3.0, 1.15) for k in range(9)]
    # the lower storey: plinth, arcade to the water, plain arched windows behind and at the ends
    s.box(-L - .25, L + .25, -W - .25, W + .25, 0, .45, shade, 'd')
    wall(s, (L, -W), (-L, -W), .45, H, white, arches if q < 1 else [(a[0], a[1], a[2], a[3]) for a in arches], 8 if q < 1 else 4, .55, shade); s.face([(-L, -W + .55, .45), (L, -W + .55, .45), (L, -W + .55, 4.2), (-L, -W + .55, 4.2)], glass)
    back = [((k - 3) * 3.9 + L, 1.6, 3.0, .8) for k in range(7)]; side = [(W * .5, 1.6, 3.0, .8), (W * 1.5, 1.6, 3.0, .8)]
    wall(s, (-L, W), (L, W), .45, H, white, back if q < 1 else (), 6, .3, glass); wall(s, (L, W), (L, -W), .45, H, white, side if q < 1 else (), 6, .3, glass); wall(s, (-L, -W), (-L, W), .45, H, white, side if q < 1 else (), 6, .3, glass)
    if q < 1:   # panes behind the openings
        for (x0, y0), (x1, y1) in (((-L, W - .3), (L, W - .3)), ((L - .3, -W), (L - .3, W)), ((-L + .3, -W), (-L + .3, W))): s.sheet([(x0, y0, .45), (x1, y1, .45), (x1, y1, 4.2), (x0, y0, 4.2)], glass)
        for y in (-.2 + .25, W - .1 - .25): s.sheet([(-L + 3., y, H), (L - 3., y, H), (L - 3., y, H + 2.6), (-L + 3., y, H + 2.6)], glass)
    if q < 1:
        for k in range(10): x = (k - 4.5) * 3.3; s.turned([(.3, .45), (.3, .7), (.24, .78), (.21, 4.55), (.3, 4.7), (.3, 4.85)], 8, white, x, -W - .12, 'b')   # half columns between the arches
        for k in range(9): x = (k - 4) * 3.3; [s.beam((x + u, -W + .5, .5), (x + u, -W + .5, 3.0 + 1.1 * np.sqrt(max(1 - (u / 1.15) ** 2, 0))), .07, white) for u in (-.55, 0, .55)]; s.beam((x - 1.15, -W + .5, 3.0), (x + 1.15, -W + .5, 3.0), .09, white)   # the doors' bars
    # entablature, cornice and balustrade
    s.box(-L - .12, L + .12, -W - .32, W + .12, 4.85, 5.5, white, 'd'); s.moulded(2 * L + .2, 2 * W + .44, [(0, 5.5), (.12, 5.56), (.42, 5.78), (.42, H)], white, 0, -.1); s.face([(-L, -W, H), (L, -W, H), (L, W, H), (-L, W, H)], tone('6b6a66', 'matt'))
    rail = [(-L, 0), (-L, -W - .15), (L, -W - .15), (L, 0)]
    if q < 1:
        low_wall(s, rail, H, .16, .34, white); low_wall(s, rail, H + .8, .14, .34, white)
        for a, c in zip(rail, rail[1:]):
            a, c = np.array(a), np.array(c); n = max(int(np.hypot(*(c - a)) / .42), 1)
            for k in range(n + 1): u = a + (c - a) * k / n; (s.block(.36, .36, H, H + 1.05, white, *u) if k % 8 == 0 else s.turned([(.05, H + .16), (.1, H + .36), (.05, H + .8)], 4, white, *u))
    else: low_wall(s, rail, H, .94, .3, white)
    # the upper storey, set back from the water, and its roof
    u0, u1, v0, v1 = -L + 3., L - 3., -.2, W - .1; top = [((k - 3) * 3.3 + (u1 - u0) / 2, 1.5, H + 1.5, .75) for k in range(7)]
    wall(s, (u1, v0), (u0, v0), H, H + 3.4, white, top if q < 1 else (), 6, .25, glass); wall(s, (u1, v1), (u1, v0), H, H + 3.4, white); wall(s, (u0, v1), (u1, v1), H, H + 3.4, white, top if q < 1 else (), 6, .25, glass); wall(s, (u0, v0), (u0, v1), H, H + 3.4, white)
    s.box(u0 - .3, u1 + .3, v0 - .3, v1 + .3, H + 3.4, H + 3.75, white, 'd'); o = .75; s.loft([[(u0 - o, v0 - o, H + 3.75), (u1 + o, v0 - o, H + 3.75), (u1 + o, v1 + o, H + 3.75), (u0 - o, v1 + o, H + 3.75)], [(u0 + 3.2, (v0 + v1) / 2 - .1, H + 5.9), (u1 - 3.2, (v0 + v1) / 2 - .1, H + 5.9), (u1 - 3.2, (v0 + v1) / 2 + .1, H + 5.9), (u0 + 3.2, (v0 + v1) / 2 + .1, H + 5.9)]], tile, 'b'); s.face([(u0 - o, v0 - o, H + 3.74), (u0 - o, v1 + o, H + 3.74), (u1 + o, v1 + o, H + 3.74), (u1 + o, v0 - o, H + 3.74)], shade)
    for x in (u0 + 2.6, u1 - 2.6): s.block(1.1, 1.1, H + 3.4, H + 6.6, white, x, v1 - 1.2); s.block(1.3, 1.3, H + 6.6, H + 6.8, shade, x, v1 - 1.2)   # chimneys
    # the terrace before the arcade and the steps into the water, with four lamps
    s.box(-L - 2.5, L + 2.5, -W - 3.2, -W - .25, 0, .45, shade, 'd'); flight(s, L + 2.5, -L - 2.5, -W - 3.2, -W - 5.6, .45, -.35, 5, shade)
    for x in ((-L - 2.2, L + 2.2) if q else (-L - 2.2, -5.2, 5.2, L + 2.2)): s.block(.7, .7, .45, 1.2, shade, x, -W - 2.8); s.turned([(.16, 1.2), (.07, 1.5), (.06, 3.6), (.16, 3.7)], 6, bronze, x, -W - 2.8); s.turned([(.05, 3.7), (.24, 3.9), (.2, 4.3), (.03, 4.5)], 6, tone('f3e7c4', 'lamp'), x, -W - 2.8, 'b')
    out = Solid(); out.put(s, *m, turn=np.degrees(np.arctan2(d[1], d[0]))); return out


def grove(q):
    """The Concert Grove Pavilion: eight iron columns under a metal roof."""
    s = Solid(); p = ring_of('concert pavilion'); posts(s, .9 * p, 0, 4.4, .22, tone('7c4a3a', 'matt'), 0, 6); c = p.mean(0); d = unit(p[np.argmax(np.hypot(*(p - c).T))] - c)
    ridge = lambda f: np.array([c + (np.dot(v - c, u := unit(np.array([.846, -.533]))) * f) * u for v in p]); o = c + (p - c) * 1.06; r = ridge(.42); s.loft([at(o, 4.4), at(c + (p - c) * .55, 6.6), at(c * 0 + r, 8.)], LEAD, ''); s.face(at(o, 4.38)[::-1], DARK); return s


def peristyle(q):
    s = Solid(); p = ccw(ring_of('peristyle')); prism(s, grown(p, .6), 0, .6, PALE); inner = grown(p, -.6); posts(s, inner, .6, 5.6, .42, CREAM, 2.75, [8, 5][q]); prism(s, p, 5.6, 7.2, CREAM, tone('4f4a47', 'matt')); parapet(s, p, 7.2, 7.7, .5, CREAM); s.face(at(p, 5.58)[::-1], CREAM); return s


def seaglass(q):
    """The SeaGlass Carousel at the Battery: a spiral shell of steel and glass."""
    s = Solid(); n = [40, 22][q]; a = np.linspace(0, 2 * np.pi, n + 1); R = 9.3 + 1.6 * (a / (2 * np.pi)); L = lambda k, z: np.c_[R * k * np.cos(a + .6), R * k * np.sin(a + .6), z]; lift = 4.6 + 3.8 * (a / (2 * np.pi)); g, m = tone('8f9ea2', 'glass'), tone('b4babb', 'metal'); W = [L(.97, 0 * a), L(1., lift * .55), L(.93, lift), L(.55, lift + 1.7), L(.02, 0 * a + 8.8)]
    for k in range(4):
        for i in range(n): s.face([W[k][i], W[k][i + 1], W[k + 1][i + 1], W[k + 1][i]], (g if i % 2 else m) if k < 2 else m if i % 4 else g)
    s.sheet([W[0][0], W[0][-1], W[1][-1], W[2][-1], W[3][-1], W[3][0], W[2][0], W[1][0]], g); return s


def lakeside(q):
    """The rinks at Prospect Park's lake: one under a planted roof on thin posts, one round and open."""
    s = Solid(); c = np.array(centre('lakeside roof')); p = ring_of('lakeside roof'); o = ring_of('lakeside round rink') + centre('lakeside round rink') - c; prism(s, grown(o, 1.), 0, .5, CONCRETE, CONCRETE); s.face(at(o, .56), tone('c9ccca', 'matt')); s.face(at(grown(p, -3.), .3), tone('b9c4c8', 'matt'))
    if q == 0: posts(s, grown(o, .8), .5, 1.6, .05, STEEL, 2.2, 3)
    prism(s, p, 7.2, 9., tone('9a9c9a', 'stone'), tone('9a9c9a', 'stone')); s.face(at(p, 7.2)[::-1], tone('41556b', 'matt')); s.face(at(grown(p, -.7), 9.05), SEDUM); posts(s, grown(p, -2.), 0, 7.2, .35, STEEL, 12., [8, 4][q]); return s


def icahn(q):
    """Icahn Stadium's stand on Randall's Island: benches toward the track under one long white roof."""
    s = Solid(); b = ccw(shapely.get_coordinates(shapely.oriented_envelope(shapely.Polygon(ring_of('icahn stand'))))); l = [np.hypot(*(b[(i + 1) % 4] - b[i])) for i in range(4)]; e = lambda i: (b[i] + b[(i + 1) % 4]) / 2; i = max((i for i in range(4) if l[i] > 60), key=lambda i: -e(i)[0]); a, c, d, f = (b[(i + k) % 4] for k in range(4)); u, v = unit(c - a), unit(f - a); L, W = np.hypot(*(c - a)), np.hypot(*(f - a)); P = lambda x, y: a + u * x + v * y   # a to c is the side at the track
    n = [16, 6][q]; X = np.linspace(4, L - 4, n + 1)
    for x, y in zip(X, X[1:]): s.face([(*P(x, 2), 2.2), (*P(y, 2), 2.2), (*P(y, W * .62), 11.), (*P(x, W * .62), 11.)], ROWS); s.face([(*P(x, 2), 0), (*P(y, 2), 0), (*P(y, 2), 2.2), (*P(x, 2), 2.2)], CONCRETE)
    if q == 0:
        for x in X[1:-1:3]: s.face([(*P(x - .7, 2), 2.24), (*P(x + .7, 2), 2.24), (*P(x + .7, W * .62), 11.04), (*P(x - .7, W * .62), 11.04)], PALE)
    prism(s, [P(4, W * .62), P(L - 4, W * .62), P(L - 4, W - 3), P(4, W - 3)], 0, 12.5, tone('a9a69d', 'blocks'), PALE)
    for x in (4, L - 4): s.sheet([(*P(x, 2), 0), (*P(x, W * .62), 0), (*P(x, W * .62), 11), (*P(x, 2), 2.2)], CONCRETE)
    roof = [(0, 17.), (W * .5, 17.6), (W, 16.4)]
    for (y, z), (Y, Z) in zip(roof, roof[1:]): s.face([(*P(0, y), z + .5), (*P(L, y), z + .5), (*P(L, Y), Z + .5), (*P(0, Y), Z + .5)], WHITE); s.face([(*P(0, y), z), (*P(0, Y), Z), (*P(L, Y), Z), (*P(L, y), z)], tone('b9bdbd', 'matt'))
    for y, z in (roof[0], roof[-1]): s.sheet([(*P(0, y), z), (*P(L, y), z), (*P(L, y), z + .5), (*P(0, y), z + .5)], WHITE)
    for x in np.linspace(5, L - 5, [9, 5][q]): s.beam((*P(x, W * .66), 12.4), (*P(x, W * .5), 17.5), .35, WHITE); s.beam((*P(x, W * .66), 12.4), (*P(x, W * .08), 17.), .2, WHITE)
    return s


def tent(s, ring, z, rise, t, n=16, m=9, dips=0, dip=.12, power=.5, seams=None):
    """A skin of cloth over a long outline: half ovals across it, one after another; with `dips`, it sags between so many arches."""
    b = ccw(shapely.get_coordinates(shapely.oriented_envelope(shapely.Polygon(ring)))); b = b if np.hypot(*(b[1] - b[0])) > np.hypot(*(b[2] - b[1])) else np.roll(b, -1, 0); o, u, v = b[0], b[1] - b[0], b[3] - b[0]; area = shapely.Polygon(ring); rows = []; F = 1.12
    for i in range(n + 1):
        f = .004 + .992 * i / n; cut = shapely.get_coordinates(shapely.intersection(area, shapely.LineString([o + u * f - v, o + u * f + v * 2]))); k = (cut - o) @ v / (v @ v); a, c = (k.min(), k.max()) if len(k) else (.5, .5); w = (c - a); h = rise * min(1., (4 * f * (1 - f)) ** power * F) * (1 if not dips else 1 - dip * abs(np.sin(np.pi * f * dips))) * min(1, w * 1.3) ** .5
        rows.append([(*(o + u * f + v * ((a + c) / 2 + w / 2 * np.cos(x))), z + h * np.sin(x) ** .7) for x in np.linspace(np.pi, 0, m)])
    for i in range(n):
        for j in range(m - 1): f = [rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]]; c = np.cross(np.subtract(f[1], f[0]), np.subtract(f[3], f[0]))[2]; s.face(f if c > 0 else f[::-1], seams if seams is not None and i % 2 else t)
    return rows


def bubble(k):
    """A tennis hall held up by air."""
    def make(q): s = Solid(); p = ring_of(k); p = ccw(shapely.get_coordinates(shapely.oriented_envelope(shapely.Polygon(p)))); prism(s, p, 0, .8, CONCRETE, CONCRETE); tent(s, grown(p, -.4), .8, 10.5, CLOTH, [18, 8][q], [11, 7][q], [9, 4][q], .03, .28, SEAM); return s
    return make


def amphitheater(q):
    """Coney Island's open-air theater: white cloth over four steel arches."""
    s = Solid(); rows = tent(s, ring_of('amphitheater'), 1.5, 17., CLOTH, [20, 8][q], [13, 7][q], 5 if q == 0 else 0, .14, .8, SEAM if q == 0 else None)
    if q == 0: [s.pipe(np.array(rows[i]) + (0, 0, .5), .35, 5, WHITE) for i in (4, 8, 12, 16)]
    return s


def aviary(q):
    """The Queens Zoo's aviary: the round lattice of the World's Fair of 1964, with a net over it."""
    s = Solid(); p = ring_of('aviary'); R = np.sqrt(shapely.Polygon(p).area / np.pi); H = 17.4; r = (R * R + H * H) / (2 * H); m, n = [(30, 11), (16, 6), (10, 4)][q]; w = [.22, .45, .7][q]; low = np.arcsin(min(1, R / r)); t = tone('c3c7c4', 'metal'); base = H - r
    P = lambda i, j: (r * np.sin(low * (1 - j / n)) * np.cos((i + j / 2) / m * 2 * np.pi), r * np.sin(low * (1 - j / n)) * np.sin((i + j / 2) / m * 2 * np.pi), base + r * np.cos(low * (1 - j / n)))
    def bar(a, b):
        a, b = np.array(a), np.array(b); mid = (a + b) / 2 - (0, 0, base); e = unit(np.cross(b - a, mid)) * w / 2; s.sheet([a - e, b - e, b + e, a + e], t)
    for j in range(n):
        for i in range(m):
            if j > n * .7 and i % 2: continue
            bar(P(i, j), P(i + 1, j)) if j else None; bar(P(i, j), P(i, j + 1)); bar(P(i + 1, j), P(i, j + 1))
    s.turned([(R + .3, 0), (R + .3, 1.2)], [40, 20, 12][q], CONCRETE); return s


def forest_hills(q):
    """Forest Hills Stadium, the old home of the tennis championships: a horseshoe of benches, open to the east."""
    s = Solid(); o = OUT['forest hills']; c = np.array([8471., -1148.5]) - (o['x'], o['y']); out = ccw(shapely.get_coordinates(shapely.convex_hull(shapely.Polygon(o['ring'])))); field = turned(rounded(47, 39, 7), -6, c[0] + 9.5, c[1]); shut = lambda a: -52 < (a + 180) % 360 - 180 < 36
    b = Bowl(s, field, out, [44, 20][q], c, aisle=1.3 if q == 0 else 0, open_=shut); seat = tone('a9adab', 'seats'); green = tone('5f7f78', 'seats'); step = tone('b7a06a', 'matt') if q == 0 else None; b.tier(0, 1.2, .34, 5., green, step, 0); b.flat(.34, .38, 5., CONCRETE); b.tier(.38, 6., 1., 16., seat, step); b.wall(.38, 5., 6., CONCRETE, inside=True); b.wall(1., 0, 17., tone('b7ad9c', 'blocks')); b.wall(1., 16., 17., CONCRETE, inside=True); b.wall(0, 0, 1.2, tone('35523f', 'matt'), inside=True)
    A, C = b.ring(0), b.ring(1.); n = len(b.a)
    for i in range(n):
        if b.open[i] != b.open[i - 1]: s.sheet([(*A[i], 0), (*C[i], 0), (*C[i], 16.), (*A[i], 1.2)], CONCRETE)
    s.face(at(field, .1), APRON); T = lambda p: turned(p, 84, *c); s.face(at(T([(-11.9, -5.5), (11.9, -5.5), (11.9, 5.5), (-11.9, 5.5)]), .16), COURT)
    if q == 0: [strip(s, *T(e), .15, .2) for e in (((-11.9, -5.5), (11.9, -5.5)), ((-11.9, 5.5), (11.9, 5.5)), ((-11.9, -5.5), (-11.9, 5.5)), ((11.9, -5.5), (11.9, 5.5)), ((-6.4, -4.1), (-6.4, 4.1)), ((6.4, -4.1), (6.4, 4.1)), ((0, -6), (0, 6)))]
    return s


def sportime(q):
    """The two long halls of cloth and the house of blue metal in the middle of Randall's Island's tennis center. The halls are read off the city's photo of 2024."""
    s = Solid(); c = np.array(centre('sportime')); p = ring_of('sportime'); prism(s, p, 0, 7., tone('8fa3b2', 'matt'), lid=False); ridge_roof(s, p, 7., 10.5, tone('7690a6', 'ribs'), .5, .02)
    for r in SPORT: r = ccw(np.array(r) - c); prism(s, r, 0, .8, CONCRETE, CONCRETE); tent(s, grown(r, -.4), .8, 10.5, CLOTH, [22, 8][q], [11, 7][q], [11, 4][q], .03, .28, SEAM)
    return s


def zoo(q):
    """Central Park Zoo: the pool of the sea lions with its rock, the white trellis beside it, and the glass roof of the rain forest."""
    s = Solid(); c = np.array(centre('sea lions')); p = ring_of('sea lions'); prism(s, grown(p, 1.1), 0, .6, PALE, PALE); s.face(at(p, .64), tone('26403c', 'water')); rock = tone('9a907c', 'rock'); G = np.random.default_rng(4)
    for x, y, r, h in ((0, 0, 3.0, 3.2), (.5, 3.2, 2.0, 2.2), (-.4, -3.3, 2.2, 1.9), (.9, -6, 1.3, 1.1)): n = 7; a = np.arange(n) / n * 2 * np.pi; k = G.uniform(.75, 1.2, n); s.loft([np.c_[x + r * f * k * np.cos(a), y + r * f * k * np.sin(a), np.full(n, .6 + h * z)] for f, z in ((1, 0), (.85, .5), (.45, 1))], rock, 'b')
    a, b = np.array([-1855.6, 4239.4]) - c, np.array([-1875.6, 4193.9]) - c; d = unit(b - a); e = np.array([-d[1], d[0]]); L = np.hypot(*(b - a)); m = [15, 7][q]
    for f in (-5, -1.7, 1.7, 5): s.beam((*(a + e * f), 4.6), (*(b + e * f), 4.6), .28, WHITE)
    for i in range(m + 1):
        x = a + d * L * i / m; s.beam((*(x - e * 5.4), 4.85), (*(x + e * 5.4), 4.85), .22, WHITE)
        if i % 2 == 0: [s.turned([(.28, 0), (.24, 4.5)], 5, tone('8c5a49', 'blocks'), *(x + e * f)) for f in (-5, 5)]
    o = np.array([-1903.3, 4179.4]) - c; ring = lambda r: turned(circle(r / np.cos(np.pi / 8), 8, a=np.pi / 8), 24, *o); g, h = tone('7d929a', 'glass'), tone('b9c0c0', 'metal'); s.loft([at(ring(14.4), 5.), at(ring(14.4), 9.7)], CONCRETE); A, B = ring(14.4), ring(9.); k = [6, 2][q]
    for i in range(8):
        for j in range(k):
            P = lambda R, u: R[i] + (R[(i + 1) % 8] - R[i]) * u; u, v = j / k, (j + 1) / k; s.face([(*P(A, u), 9.7), (*P(A, v), 9.7), (*P(B, v), 12.8), (*P(B, u), 12.8)], g)
            if q == 0: s.beam((*P(A, u), 9.75), (*P(B, u), 12.85), .16, h)
    s.loft([at(ring(9.), 12.8), at(ring(9.), 13.3)], h); s.face(at(ring(9.), 13.3), tone('77797a', 'matt'))
    if q == 0: [s.turned([(.9, 13.3), (.9, 14.2)], 8, h, o[0] + x, o[1] + y, 'b') for x in (-2.4, 2.4) for y in (-3, 0, 3)]
    return s


def bed(s, kind, p, q, seed):
    """A flower bed, a hedge or shrubs. Which flowers grow where is made up."""
    p = ccw(p); i = seed % len(FLOWERS)
    if kind: prism(s, p, 0, 1.1 if kind == 1 else 1.5, HEDGE); return
    prism(s, p, 0, .4, FLOWERS[i][0]); r = shapely.simplify(shapely.buffer(shapely.Polygon(p), -.55), .15)
    for g in shapely.get_parts(r):
        if g.geom_type == 'Polygon' and g.area > 2 and not len(g.interiors): prism(s, shapely.get_coordinates(g), .4, .62, FLOWERS[i][1])


HILLS = [(-6293, -4788, -6309, -4801, 18.3), (-6359, -4865, -6352, -4862, 9.2), (-6167, -4870, -6202, -4858, 9.2), (-6166, -4800, -6191, -4782, 6.5), (-6100, -4798, -6086, -4794, 4.6), (-6034, -4692, -6034, -4692, 1.6), (-6077, -4752, -6077, -4752, 2.)]   # middle, summit, height above the ground round it


def hills(q):
    """The Hills of Governors Island, opened in 2016: grass and brush over heaps of old barracks. Heights are the published ones and, for the lower ones, those of the federal elevation model; the slopes are made up."""
    s = Solid(); c = np.array(HILLS[0][:2], float); step = [5., 10.][q]; brush, lawn, path = tone('4c5a34', 'leaf'), tone('5a6a3a', 'lawn'), tone('b0a894', 'matt')
    for o in OUT['hills']:
        p = ccw(o['ring']); P = shapely.Polygon(p); m = np.array(P.centroid.coords[0]); H = min(HILLS, key=lambda h: np.hypot(h[0] - m[0], h[1] - m[1])); top = np.array(H[2:4], float); edge = shapely.LinearRing(p); wood = shapely.union_all([shapely.make_valid(shapely.Polygon(b)) for b in o['brush']]) if o['brush'] else shapely.Point(0, 0)
        def high(v): v = np.atleast_2d(v); d = shapely.distance(edge, shapely.points(v)); r = np.hypot(*(v - top).T); f = np.where(d > .05, d / (d + r + 1e-6), 0.); return .06 + H[4] * (1 - (1 - f) ** 1.5) * np.clip(d / 3, 0, 1) ** .5
        a, b = p.min(0), p.max(0); g = np.stack(np.meshgrid(np.arange(a[0], b[0], step), np.arange(a[1], b[1], step)), -1).reshape(-1, 2); g = g + (g[:, 1:] // step % 2) * (step / 2, 0); g = g[shapely.contains(shapely.buffer(P, -step * .45), shapely.points(g))]; rim = np.array([edge.interpolate(i / k, normalized=True).coords[0] for k in [int(edge.length / step)] for i in range(k)]); pts = np.round(np.r_[g, rim, [top]], 2)
        for t in shapely.get_parts(shapely.delaunay_triangles(shapely.MultiPoint(pts))):
            if not shapely.contains(P.buffer(.8), t.centroid): continue
            v = ccw(shapely.get_coordinates(t)[:3]); z = high(v); s.face([(*v[i], z[i]) for i in range(3)], brush if shapely.contains(wood, t.centroid) else lawn)
        if q == 0:
            for l in o['paths']:
                l = shapely.LineString(l); n = max(2, int(l.length / 3)); r = np.array([l.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)]); d = unit(np.gradient(r, axis=0)); e = np.c_[-d[:, 1], d[:, 0]] * .9; A, B = r - e, r + e; za = zb = high(r) + .28
                for i in range(n): s.face([(*A[i], za[i]), (*A[i + 1], za[i + 1]), (*B[i + 1], zb[i + 1]), (*B[i], zb[i])], path)
    s.l = [(f - (*c, 0), t) for f, t in s.l]; return s


def baker(q):
    """The two stands of Columbia's football field at the top of Manhattan, the higher one with a press box."""
    s = Solid(); c = np.array(centre('baker west')); mid = np.array([2834., 15907.]) - c
    for k, low, high, seat in (('baker west', 2.2, 17., tone('979a98', 'seats')), ('baker east', 1.2, 7., ROWS)):
        b = ccw(shapely.get_coordinates(shapely.oriented_envelope(shapely.Polygon(ring_of(k))))) + centre(k) - c; bleacher(s, b, mid, low, seat, high, CONCRETE); n0 = min(range(4), key=lambda i: np.hypot(*((b[i] + b[(i + 1) % 4]) / 2 - mid))); a, d, e_, f = (b[(n0 + i) % 4] for i in range(4))
        for u in np.linspace(.08, .92, 9 if q == 0 else 0): p0, p1 = a + (d - a) * u, f + (e_ - f) * u; w = unit(d - a) * .7; s.face([(*(p0 - w), low + .05), (*(p0 + w), low + .05), (*(p1 + w), high + .05), (*(p1 - w), high + .05)], PALE)
        if k == 'baker west':
            m = b.mean(0); away = unit(m - mid); e = np.array([-away[1], away[0]]); w = [m + away * y + e * x for x, y in ((-26, 14), (26, 14), (26, 21), (-26, 21))]; prism(s, w, 8., 22., tone('5e7f9e', 'matt'), LEAD)
    return s


def fountain(o, q):
    s = Solid(); p = ccw(o['ring']); c = p.mean(0); p = p - c; area = shapely.Polygon(p).area; box = ccw(shapely.get_coordinates(shapely.oriented_envelope(shapely.Polygon(p)))); u, v = box[1] - box[0], box[2] - box[1]; u, v = (u, v) if np.hypot(*u) > np.hypot(*v) else (v, u); long_ = np.hypot(*u) / max(np.hypot(*v), .1); H = o['high']; n = o['jets'] if q == 0 else max(4, o['jets'] // 3)
    prism(s, p, 0, .5, BASIN, BASIN); w = p + (0 - p) * min(.5, .45 / np.sqrt(area / np.pi)); s.face(at(w, .52), WATER)
    if long_ < 1.6:
        r = np.sqrt(area / np.pi) * .55; J = [(r * np.cos(k), r * np.sin(k), H * .5) for k in np.arange(n) / n * 2 * np.pi] + [(0, 0, H)]
    else: J = [(*(u * (k / n - .5 + .5 / n) * .92 + v * f), H * .7) for k in range(n) for f in ((-.22, .22) if np.hypot(*v) > 7 else (0,))]
    for x, y, h in J: s.turned([(.10, .5), (.16, .5 + h * .8), (.22, .5 + h * .93), (.05, .5 + h)], [5, 3][q], JET, x, y)
    return s, c


def met(q):
    """One of the two round fountains before the Metropolitan Museum: a dark disc of granite with a ring of jets."""
    s = Solid(); n = [32, 16][q]; g = tone('6a6a68', 'stone'); prism(s, circle(6.9, n), 0, .45, g, g); s.face(at(circle(6.1, n), .48), WATER)
    for v in np.arange(k := [24, 8][q]) / k * 2 * np.pi: s.turned([(.09, .45), (.14, 2.6), (.05, 3.2)], 4, JET, 4.2 * np.cos(v), 4.2 * np.sin(v))
    s.turned([(.3, .45), (.42, 3.2), (.1, 4.4)], 6, JET); return s


def light(h, q):
    s = Solid(); mast(s, 0, 0, h, (0, 1), lamps=(5, 2) if h > 15 else (3, 1), r=.2 if h > 15 else .13, plain=q > 0); return s


def two(name, make, near, far, x, y, turn=0., **k): part(name, (make(0), near), (make(1), far), **k); put(name, round(x, 1), round(y, 1), turn)


def build():
    o = OUT; far = 6000; soft = dict(step=(.01, .03))
    two('belvedere castle', castle, 700, far, *centre('belvedere')); two('delacorte theater', delacorte, 800, far, *centre('delacorte'), reach=2., **soft); two('naumburg bandshell', bandshell, 600, 4000, *(np.array(centre('bandshell')) + turned([(0, 3.5)], 73.1)[0]), 73.1, shade=False); two('central park carousel', lambda q: merry('carousel', BRICK, LEAD, 5., 7.4, 1.1, q), 600, 4000, *centre('carousel'))
    two('davis center', davis, 900, 9000, *centre('davis center'), shade=False, step=.02); two('wollman rink', wollman, 900, 9000, *centre('wollman'), shade=False, step=.01)
    two('prospect boathouse', boathouse, 600, 4000, *centre('boathouse')); two('prospect carousel', lambda q: merry('prospect carousel', CREAM, LEAD, 4.8, 7.6, 1.2, q, True), 600, 4000, *centre('prospect carousel')); two('concert grove pavilion', grove, 600, 4000, *centre('concert pavilion')); two('peristyle', peristyle, 500, 4000, *centre('peristyle')); two('seaglass', seaglass, 600, 4000, -5491., -3092.)
    two('lakeside', lakeside, 600, 5000, *centre('lakeside roof')); two('icahn stand', icahn, 700, 6000, *centre('icahn stand'))
    for k, rise, thick, deck, side, op, open_ in (('bow bridge', 3.1, .8, WOOD, IRON, .62, True), ('gapstow', 3.6, 1., PALE, SCHIST, .5, False), ('oak bridge', 1.3, .7, WOOD, PLANKS, .8, True), ('lullwater', 1.6, .7, PALE, PLANKS, .75, True), ('terrace bridge', 4.4, 1.3, GREY, BRICK, .55, False)):
        a, b, w = ends(k); mk = lambda q: (s := Solid(), arched(s, a, b, w, rise, thick, deck, side, op=op, n=[18, 8][q], open_=open_ and q == 0))[0]; two(k, mk, 500, 5000, *centre(k))
    for i, f in enumerate(o['fountains'][3:]): v = [fountain(f, q) for q in (0, 1)]; name = f'fountain {i}'; part(name, (v[0][0], 500), (v[1][0], 2500), shade=False); put(name, *np.round(v[0][1], 1))
    v = [fountain(o['fountains'][0], q) for q in (0, 1)]; part('bosque fountain', (v[0][0], 500), (v[1][0], 2500), shade=False); put('bosque fountain', *np.round(v[0][1], 1)); part('met fountain', (met(0), 600), (met(1), 3000)); [put('met fountain', x, y) for x, y in ((-1077.7, 5413.4), (-1040.2, 5480.8))]
    for k in ('bubble 1', 'bubble 2', 'bubble 3'): two('tennis hall ' + k[-1], bubble(k), 600, 8000, *centre(k), shade=False)
    two('sportime', sportime, 700, 8000, *centre('sportime'), shade=False); two('amphitheater', amphitheater, 700, 8000, *centre('amphitheater')); two('forest hills stadium', forest_hills, 700, 8000, *centre('forest hills'), reach=8.); two('central park zoo', zoo, 600, 3000, *centre('sea lions'), shade=False)
    part('governors hills', (hills(0), 900), (hills(1), 9000), shade=False, soft=60., step=(.02, .05)); put('governors hills', *HILLS[0][:2]); two('baker field', baker, 900, 8000, *centre('baker west'), shade=False)
    part('aviary', (aviary(0), 350), (aviary(1), 1000), (aviary(2), 4000), shade=False); put('aviary', *centre('aviary'))
    left = list(o['beds']); i = 0
    while left:
        c = np.mean(left[0][1], 0); near = [r for r in left if np.hypot(*(np.mean(r[1], 0) - c)) < 160]; left = [r for r in left if r not in near]; s = Solid(); [bed(s, r[0], np.subtract(r[1], c), 0, int(abs(r[1][0][0] * 10))) for r in near]; part(f'beds {i}', (s, 1800), shade=False, step=.02); put(f'beds {i}', *np.round(c, 1)); i += 1
    left = list(o['pools']); i = 0
    while left:
        c = np.round(np.mean(left[0], 0)); near = [r for r in left if np.hypot(*(np.mean(r, 0) - c)) < 4000]; left = [r for r in left if r not in near]; s = Solid()
        for r in near: r = ccw(np.subtract(r, c)); g = grown(r, .9); s.face(at(g, .2), PALE); s.face(at(r, .5), POOL)   # heights in a part this wide are rounded to a quarter of a metre
        part(f'pools {i}', (s, 6000), shade=False); put(f'pools {i}', *c); i += 1
    # rows of benches, those near each other in one part
    left = list(o['rows']); i = 0
    while left:
        c = np.mean(left[0][0], 0); near = [r for r in left if np.hypot(*(np.mean(r[0], 0) - c)) < 300]; left = [r for r in left if r not in near]; s = Solid(); [bleacher(s, np.subtract(r[0], c), np.subtract(r[1], c), .5) for r in near]; part(f'benches {i}', (s, 2500), shade=False); put(f'benches {i}', *np.round(c, 1)); i += 1
    for h in (20, 11, 9): part(f'field light {h}', (light(h, 0), 260), (light(h, 1), 1500 if h > 15 else 800), shade=False)
    for x, y, u, v, h in o['masts']: put(f'field light {h}', x, y, round(np.degrees(np.arctan2(-(u - x), v - y)) % 360))


def outline(k): return [[round(OUT[k]['x'] + x, 1), round(OUT[k]['y'] + y, 1)] for x, y in OUT[k]['ring']]
GONE = [outline(k) for k in ('belvedere', 'belvedere pavilion', 'belvedere hut', 'delacorte', 'bandshell', 'carousel', 'davis center', 'gottesman pool', 'boathouse', 'prospect carousel', 'concert pavilion', 'peristyle', 'icahn stand', 'lakeside roof', 'lakeside round rink', 'aviary', 'amphitheater', 'forest hills', 'baker west', 'baker east', 'bubble 1', 'bubble 2')] + [[[2543, 7010], [2560, 7092], [2645, 7050], [2752, 6955], [2712, 6876], [2590, 6930], [2522, 6990]]] + [np.round(circle(10.5, 12, -5491., -3092.), 1).tolist()]
