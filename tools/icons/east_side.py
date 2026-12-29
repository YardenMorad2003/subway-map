"""The Upper East Side from 59th to 110th Street, from Central Park to the East River, and Roosevelt Island.

Most are apartment houses of 1905 to 1932 along the avenues (a stone foot, brick or limestone above, a cornice, common brick towards yards and neighbours) and brick slabs of 1950 to 1975. They are drawn from
east-side.json (see east_side_rows.py): shape and heights from the city's 3-D model, year, floors, material and style from the city's records, colours from aerial photographs. Made up by rule: which kind of window a
house has, how high its stone foot is, its cornice, and the brick of its back. Below them, by hand, those with a shape of their own.
"""
import json
import os
import re

import numpy as np
import shapely

from kit import NAMES, STYLES, Building, Model, circle, dressed, style
from ornament import Front, fronts, lean
from uptown_kit import simpler

HERE = os.path.dirname(os.path.abspath(__file__)); GRID = -29.24

# ---- a small set of walls that all share: colours are the true share of light, as everywhere in tools/icons ----

STONE = ['c4beb1', 'b0aa9f', '9b958b']   # limestone, clean to sooty
BRICK = ['cecbc5', 'b1ada5', '908c85', 'b5ada0', '9a9084', '82786b', '8c7c70', '816155', '6e5047', '5a4a43']   # white, grey, dark grey; buff, tan, brown; salmon, red, wine, dark
BACKS = ['a09a8f', '807970', '6a6057', '595149', 'b9b5ac']   # common brick of yards and lot lines
GLASS = ['3b4348', '2c3033']   # frames of glass fronts

KINDS = {   # bay (m), window across, window up, more
    'flats a': dict(bay=2.7, x=(.27, .73), y=(.24, .76), glass='23292d', gloss=.6, vary=.6, deep=.25),   # one sash after the other
    'flats b': dict(bay=3.3, x=(.18, .82), y=(.24, .76), every=2, thick=.2, glass='23292d', gloss=.6, vary=.6, deep=.25),   # in pairs between broader piers
    'flats c': dict(bay=2.3, x=(.24, .76), y=(.22, .78), every=3, thick=.16, glass='262c31', gloss=.6, vary=.55, deep=.28),   # in threes
    'slab a': dict(bay=3.7, x=(.17, .83), y=(.34, .8), glass='2a3238', gloss=.75, vary=.65, deep=.12),   # 1950s and 60s: wide windows in smooth brick
    'slab b': dict(bay=4.6, x=(.12, .88), y=(.36, .82), every=2, thick=.3, glass='2a3238', gloss=.75, vary=.65, deep=.12),
    'estate': dict(bay=3.0, x=(.24, .74), y=(.32, .78), glass='2b3236', gloss=.55, vary=.75, deep=.12),   # housing projects
    'late': dict(bay=3.2, x=(.18, .82), y=(.24, .82), glass='2c363d', gloss=.8, vary=.5, deep=.18),   # since 1976
    'glass': dict(bay=1.5, x=(.04, .96), y=(.14, .98), glass='33424b', gloss=1., vary=.3, shine=.35, floor=3.3),
    'foot': dict(bay=3.4, x=(.27, .73), y=(.2, .78), floor=4.3, glass='23292d', gloss=.6, vary=.5, deep=.35),   # the stone foot of a house before 1945
    'yard': dict(bay=3.6, x=(.32, .68), y=(.28, .74), glass='262b2e', gloss=.5, vary=.7, deep=.15),
    'lot line': dict(bay=6.8, x=(.42, .56), y=(.3, .7), floor=3.3, glass='262b2e', gloss=.5, vary=.7)}
FLOORS = {'flats a': (3.1, 3.4, 3.75), 'flats b': (3.1, 3.4, 3.75), 'flats c': (3.4, 3.75), 'slab a': (2.8, 3.05), 'slab b': (2.8, 3.05), 'estate': (2.7,), 'late': (2.95,), 'yard': (3.4,), 'glass': (3.3,)}


def lin(c): return (np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)]) / 255) ** 2.2


def nearest(c, table): c = lin(c) ** .42; return min(table, key=lambda t: np.abs((lin(t) ** .42 - c) * (1, 1.4, 1)).sum() + .8 * abs(np.ptp(lin(t) ** .42) - np.ptp(c)))


def wall(kind, colour, floor=None):
    q = dict(KINDS[kind]); f = q.pop('floor', floor); name = f'east {kind} {colour} {f}'
    if name not in NAMES: style(name, colour, floor=f, **q); s = STYLES[NAMES[name]]; s[12:15] = [round(v + .012, 4) for v in s[8:11]] if kind != 'glass' else s[8:11]   # between the windows a trace lighter: were it the same, styled() would take it for a darker panel
    return name


def solid(colour, shine=0.): name = f'east solid {colour} {shine}'; return name if name in NAMES else style(name, colour, kind='solid', shine=shine)


def under(colour): row = [*STYLES[NAMES[wall('foot' if colour not in GLASS else 'glass', colour)]]]; row[0], row[1], row[22] = 5., 4.3, 0.; return row   # what ground.py makes the ground floor from


def storey(kind, high, floors):
    """The height of a floor, out of the few that there are, with which whole floors come out best."""
    real = high / max(floors, 1); return min(FLOORS[kind], key=lambda f: abs(f - real) + 1.2 * abs(high / f - round(high / f)))


# ---- houses by rule ----

SHOPS = re.compile('Madison|Lexington|Third|Second|First Av')   # avenues where the ground floor is shops rather than a lobby

GLAZED = {'445250', '33414a', '2f3438', '404e58', '3f4e57', '455251', '384751', '48555c', '393938', '32383f', '43372b', '473b2e', '31393f', '4c5a62', '3f4f58'}   # colours that stand for glass in looks.json


def kind_of(year, floors, use, front, key):
    if front in GLAZED and year > 1955: return 'glass'
    if use in ('D3', 'D9') and 1946 < year < 1975: return 'estate'
    if year < 1946: return ('flats a', 'flats b', 'flats a', 'flats c')[key % 4]
    return 'late' if year > 1975 else ('slab a', 'slab b', 'slab a')[key % 3]


def roofs(faces, mid):
    """The level faces: height, outline, area."""
    out = []
    for p in faces:
        q = p[:, :2] - mid; r = np.roll(q, -1, 0); a = abs((q[:, 0] * r[:, 1] - q[:, 1] * r[:, 0]).sum() / 2)
        if a > 2 and p[:, 2].max() > 3 and np.ptp(p[:, 2]) < .8 * a ** .5: out.append((float(p[:, 2].max()), shapely.make_valid(shapely.Polygon(q)), a))
    return out


def shell(g, high):
    """Walls and a roof on an outline, for houses that the city's model has the ground of only."""
    out = []
    for q in shapely.get_parts(g):
        if q.geom_type != 'Polygon' or q.area < 20: continue
        p = np.array(shapely.simplify(shapely.geometry.polygon.orient(q), .3).exterior.coords)[:-1, :2]
        out += [np.array([(*a, 0), (*b, 0), (*b, high), (*a, high)]) for a, b in zip(p, np.roll(p, -1, 0))] + [np.c_[np.array(t.exterior.coords)[:3], np.full(3, high)] for t in shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.Polygon(p)))]
    return out


class House:
    """A row of east-side.json, and what is decided from it."""
    def __init__(self, row):
        self.bin, self.name, self.year, floors, use, mat, mat2, sort, front, side, ways, party, high = row; self.key = key = sum(map(ord, self.name)) * 7 + self.bin; faces, g, self.mid = Model.read(self.bin); faces = faces or shell(g, high); self.old = old = self.year < 1946
        self.faces = simpler(faces, .9, 14, 1.3) if len(faces) > 60 else faces; self.flat = roofs(self.faces, self.mid); area = sum(a for *_, a in self.flat); self.eaves = next((h for h in sorted({h for h, *_ in self.flat}) if sum(a for z, _, a in self.flat if z <= h + .3) > .55 * area), high)   # the main roof
        self.stone = stone = old and (any(w in mat for w in ('Limestone', 'Stone', 'Marble')) or front in ('9a907d', 'a8a08f', 'a19785', 'b3ab9b', 'cac4b6', 'bfb8a9', 'c0b9aa', 'b0a692', 'afa591')); self.colour = BRICK[0] if 'White' in mat else nearest(front, STONE if stone else BRICK)
        self.kind = kind_of(self.year, floors, use, front, key); self.floor = storey(self.kind, self.eaves, floors); self.back = nearest(side, BACKS); self.ways = np.radians(ways); self.lines = [(np.array(v[:2]) / 10, (np.array(v[2:]) - v[:2]) / 10) for v in party]
        if self.kind == 'glass': self.colour = GLASS[self.bin % 2]
        if old and self.back == BACKS[0] and key % 3: self.back = BACKS[1 + key % 2]
        self.known = k = KNOWN.get(self.bin)
        if k: self.kind, self.colour, self.back = k['kind'], k['colour'], k['back']; self.floor = storey(self.kind, self.eaves, floors)

    def draw(self):
        old, colour, eaves, flat, key = self.old, self.colour, self.eaves, self.flat, self.key; H, G = np.array([h for h, *_ in flat]), np.array([q for _, q, _ in flat]); shapely.prepare(G); over = lambda x, y, z: (shapely.contains_xy(G, x, y) & (H > z + .5)).any()
        shaft = wall(self.kind, colour, self.floor); yard = wall('yard', self.back, 3.4) if old else shaft; line = wall('lot line', self.back if old else BACKS[1] if self.kind == 'glass' else nearest(colour, BACKS)); blank = solid(nearest(self.back if old else colour, BACKS))
        foot = 12.9 if old and eaves > 36 and (not self.known or self.known['foot']) else 0; base = wall('foot', STONE[0 if self.stone and lin(colour)[1] > .36 else key // 5 % 2])

        def look(z, n, c, low, top, area):
            if abs(n[2]) > .6: return None
            d = np.array(n[:2]) / max(np.hypot(*n[:2]), 1e-6)
            if over(*(c[:2] + d * 1.2), z) and not over(*(c[:2] - d * 1.2), z): d = -d   # the city's model turns some walls inside out
            if low > eaves - 1 and top - low < 9 and area < 90: return blank   # stairs, lifts and tanks on the roof
            for a, e in self.lines:
                l = np.hypot(*e); t, off = (c[:2] - a) @ e / l, (c[:2] - a) @ (e[1], -e[0]) / l
                if -1 < t < l + 1 and abs(off) < 1 and abs(d @ e) < .2 * l and (old or low < 1 and top < 24): return line
            if not len(self.ways) and not old: return shaft
            if any(d @ (np.cos(w), np.sin(w)) > .94 for w in self.ways) and not any(over(*(c[:2] + d * t), z) for t in (1.5, 4, 7, 10, 13)): return base if top <= foot + .1 else shaft
            return yard
        b = dressed(self.name, self.faces, self.mid, look, 0., 1.5, [foot] if foot else ()); b.ground = under(STONE[1] if foot else colour if colour in GLASS else BRICK[0] if lin(colour)[1] > .3 else BRICK[7]); b.luck = 0 if foot else key % 2 / 2; b.home = not SHOPS.search(self.name) or old and 'Lex' in self.name and key % 2 == 0
        if old and self.year < 1933 and len(self.ways): cornice(b, NAMES[shaft], eaves, solid(STONE[0] if self.stone else nearest(colour, BACKS)), foot, NAMES[base])
        return b


def fewer(houses, most):
    """Leaves only the walls that most houses share: a rare one goes to the closest of those left."""
    count = {}
    for h in houses: k = (h.kind, h.colour, h.floor); count[k] = count.get(k, 0) + 1
    kept = sorted(count, key=lambda k: -count[k])[:most]
    for h in houses:
        k = (h.kind, h.colour, h.floor)
        if k not in kept: h.kind, h.colour, h.floor = min(kept, key=lambda q: 9 * (q[0].split()[0] != k[0].split()[0]) + .3 * (q[0] != k[0]) + 6 * np.abs(lin(q[1]) ** .42 - lin(k[1]) ** .42).sum() + 2 * abs(q[2] - k[2]) + (2 if (q[1] in STONE) != (k[1] in STONE) else 0))


def cornice(b, shaft, eaves, look, foot, base):
    """A ledge that stands out along the top of the fronts, and a thinner one over the stone foot."""
    done = []; G = np.array([shapely.Polygon(q[:, :2]) for j, q in b.faces if j == 0 and q[:, 2].max() > 6 and np.ptp(q[:, 2]) < .3])
    for i, p in list(b.faces):
        if i not in (shaft, base) or len(p) != 4: continue
        top = p[:, 2].max(); at = p[p[:, 2] > top - .1][:, :2]
        if len(at) != 2 or np.hypot(*(at[1] - at[0])) < 5: continue
        main = i == shaft and abs(top - eaves) < 1.5
        if not main and not (i == base and abs(top - foot) < .2): continue
        n = np.cross(p[1] - p[0], p[2] - p[0]); u = at[1] - at[0]; n = n[:2] / np.hypot(*n[:2]); a, c = (at[0], at[1]) if u @ (-n[1], n[0]) > 0 else (at[1], at[0])
        if shapely.contains_xy(G, *((a + c) / 2 + n * .5)).any(): a, c = c, a
        f = Front(b, a, c); f.b = Raw(b); out, tall = (.8, 1.1) if main else (.25, .5); f.box(0 if not main else -.2, f.width + (.2 if main else 0), top - tall, top + .02, look, out, under=main); done.append(f)
    return done


class Raw:
    """Takes faces in the map's directions."""
    def __init__(self, b): self.b = b
    def face(self, points, look): self.b.faces.append((NAMES[look], np.array(points, float)))


# ---- what is known of single houses, by building number: the kind of wall, its colour, and whether it has a stone foot ----

def is_(kind, colour, back=None, foot=False, year=None, floors=None): return dict(kind=kind, colour=colour, back=back or nearest(colour, BACKS), foot=foot, year=year, floors=floors)


KNOWN = {   # materials as remembered from pictures of them, colours as everywhere from the aerial photographs, tidied up so that the parts of one estate match
    **dict.fromkeys((1084695, 1084696, 1083202, 1089341, 1084699, 1084702), is_('slab b', BRICK[4])),   # Roosevelt Landings, once Eastwood
    **dict.fromkeys((1084704,), is_('slab a', BRICK[1])), **dict.fromkeys((1084707, 1089348, 1083204, 1083216, 1089340), is_('slab a', BRICK[2])),   # Island House and Westview
    **dict.fromkeys((1083217, 1083208, 1083206, 1077365), is_('late', BRICK[6])),   # Manhattan Park
    1089538: is_('late', BRICK[1]), 1087292: is_('late', BRICK[3]),   # The House at Cornell Tech, 425 Main Street
    **dict.fromkeys((1082598, 1082187, 1082183, 1082185), is_('slab a', BRICK[5])), 1082599: is_('slab a', BRICK[0]), **dict.fromkeys((1082182, 1082184), is_('flats a', BRICK[7])),   # Lenox Hill Hospital
    **dict.fromkeys((1083920, 1083922, 1083919, 1087283), is_('slab a', BRICK[3])), 1051485: is_('late', BRICK[4]), 1091029: is_('late', BRICK[1]), 1088796: is_('glass', GLASS[0]),   # Mount Sinai
    **dict.fromkeys((1087246, 1051513, 1087247), is_('flats a', BRICK[4])), 1083930: is_('slab b', BRICK[5]),   # Cardinal Cooke, Metropolitan Hospital
    1042478: is_('slab b', BRICK[2]), 1081418: is_('flats c', STONE[1]),   # Hunter College and Thomas Hunter Hall
    1081252: is_('slab a', BRICK[3]), 1072694: is_('slab a', BRICK[3]),   # Hospital for Special Surgery
    1042480: is_('flats a', STONE[0], foot=True), 1048310: is_('flats c', BRICK[4]),   # Union Club, 92nd Street Y
    1041498: is_('flats c', STONE[1]), 1090474: is_('flats c', STONE[1]), 1050057: is_('flats c', BRICK[5], BACKS[1])}   # Madison Avenue Presbyterian, Holy Trinity


def by_rule(): houses = [House(r) for r in json.load(open(HERE + '/east-side.json')) if r[0] not in OTHERS]; fewer(houses, 40); return [h.draw() for h in houses]


# ---- churches and others drawn by hand: outlines from the city's footprints and the city's photograph from above (2016), heights from the city's records unless said otherwise; windows and trimmings made up ----

WHITE, LIME, DARK, SLATE, COPPER = BRICK[0], STONE[0], '262b2e', '62686a', '7fa394'


def at(name, x, y): return Building(name, x, y, GRID)


def nave(b, u0, u1, v0, v1, eaves, ridge, wall_, roof, along='u', hip=0.):
    """A hall with a gabled roof; its ridge runs along u or v. hip: how far the ridge ends inside the far end."""
    turn = (lambda u, v, z: (u, v, z)) if along == 'u' else (lambda u, v, z: (v, u, z)); a0, a1, c0, c1 = (u0, u1, v0, v1) if along == 'u' else (v0, v1, u0, u1); m = (c0 + c1) / 2; f = lambda *p, look: b.face([turn(*q) for q in (p if along == 'u' else p[::-1])], look)
    f((a0, c0, eaves), (a1, c0, eaves), (a1 - hip, m, ridge), (a0, m, ridge), look=roof); f((a1, c1, eaves), (a0, c1, eaves), (a0, m, ridge), (a1 - hip, m, ridge), look=roof)
    f((a0, c1, 0), (a0, c0, 0), (a0, c0, eaves), (a0, m, ridge), (a0, c1, eaves), look=wall_); f((a1, c0, 0), (a1, c1, 0), (a1, c1, eaves), *(() if hip else ((a1, m, ridge),)), (a1, c0, eaves), look=wall_)
    if hip: f((a1, c0, eaves), (a1, c1, eaves), (a1 - hip, m, ridge), look=roof)
    f((a0, c0, 0), (a1, c0, 0), (a1, c0, eaves), (a0, c0, eaves), look=wall_); f((a1, c1, 0), (a0, c1, 0), (a0, c1, eaves), (a1, c1, eaves), look=wall_)


def steeple(b, u, v, stages, point, dark, tip, r=.05):
    """Stages one above the other: (from, to, half its width, 4 or 8 sides, look, height of the opening or 0). Then a spire up to `point`."""
    for low, high, half, n, look, gap in stages:
        o = circle(u, v, half / np.cos(np.pi / n), n, 180 / n); b.prism(o, low, high, look)
        if gap:
            for f in fronts(b, o): f.arch(f.width / 2, f.width * .42, low + .6, low + .6 + gap, dark)
        for f in fronts(b, o) if n == 4 else (): f.box(-.3, f.width + .3, high - .7, high + .02, look, .4, under=False)
    high, half, n = stages[-1][1:4]; ring = circle(u, v, half * .86 / np.cos(np.pi / n), 8 if n == 8 else 4, 180 / n); b.loft([(high, ring), (point, (ring - (u, v)) * r + (u, v))], tip, tip)


def lit(b, a, c, n, share, z0, z1, look): Front(b, a, c).arches(n, share, z0, z1, look, steps=4)   # a row of tall arched windows


def brick_church():
    b = at('Brick Presbyterian Church, 1140 Park Avenue', -437.2, 5967.9); w, t, d, r = solid(BRICK[7]), solid(WHITE), solid(DARK, .2), solid('7a827f')
    nave(b, -20, 20.8, -14, 7.3, 15, 21, w, r); b.prism([(-20, 7.4), (17.8, 7.4), (17.8, 14.6), (-20, 14.6)], 0, 12, w, r); lit(b, (-20, -14), (20.8, -14), 6, .36, 3.5, 12.5, d)
    f = Front(b, (20.8, -14), (20.8, 7.3)); f.portico(4, 6, 15.3, 1.2, 12.5, .5, t, 2.6, 1.6, 3.2, sides=6); f.arches(2, .3, 3, 9, d, .5, 5.5); f.cornice(14.3, .8, .5, t)
    steeple(b, 15, -3.4, [(15, 26, 3.6, 4, w, 0), (26, 32.5, 3.2, 4, t, 4.6), (32.5, 38.5, 2.5, 8, t, 4.2)], 52, d, t); return b


def all_souls():
    b = at('All Souls Church, 1157 Lexington Avenue', -692.1, 5035.1); w, t, d, r = solid(BRICK[7]), solid(WHITE), solid(DARK, .2), solid(SLATE)
    nave(b, -20.3, 16.4, -6.2, 12.6, 14, 21, w, r); b.prism([(0, -18.8), (12.4, -18.8), (12.4, -6.3), (0, -6.3)], 0, 16, w, r); b.prism([(8, -12.3), (16.4, -12.3), (16.4, -5), (8, -5)], 0, 25, w, r)
    lit(b, (16.4, 12.6), (-20.3, 12.6), 6, .34, 4, 11.5, d); lit(b, (-20.3, -6.2), (0, -6.2), 3, .34, 4, 11.5, d); f = Front(b, (-20.3, 12.6), (-20.3, -6.2)); f.portico(4, 4.5, 14.3, 1.2, 12, .5, t, 2.2, 1.6, 3, sides=6)
    steeple(b, -15.6, 3.2, [(14, 29, 4.7, 4, w, 0), (29, 37, 4., 4, t, 5.6), (37, 44, 3.1, 8, t, 5), (44, 48, 2.2, 8, t, 0)], 68, d, t); return b


def immanuel():
    b = at('Immanuel Lutheran Church, 122 East 88th Street', -422.3, 5630.6); w, t, d = solid(BRICK[7]), solid(LIME), solid(DARK, .2)
    nave(b, -9.6, 9.5, -15, 15, 15, 24, w, solid(SLATE), 'v'); lit(b, (9.5, -15), (9.5, 10), 5, .4, 4, 12.5, d); Front(b, (9.5, 15), (-9.6, 15)).arch(10.5, 6, 5, 16, d); Front(b, (9.5, 15), (-9.6, 15)).arch(10.5, 2.6, 0, 3.8, t, .12)
    steeple(b, 6.6, 12.4, [(0, 24, 2.95, 4, w, 0), (24, 33, 2.8, 4, w, 6.5)], 61, d, solid(COPPER)); return b   # height of the point: 200 feet, as the church says


def russian():
    b = at('St. Nicholas Russian Orthodox Cathedral, 15 East 97th Street', -342.6, 6473.4); w, t, d, g = solid(BRICK[7]), solid(LIME), solid(DARK, .2), solid(COPPER)
    b.prism([(-7.5, -8.2), (7.5, -8.2), (7.5, 7.2), (-7.5, 7.2)], 0, 19, w, g); b.prism([(-7.5, -12), (7.5, -12), (7.5, -8.3), (-7.5, -8.3)], 0, 13, w, g); b.prism([(-3.7, 7.3), (3.3, 7.3), (3.3, 13), (2, 14.5), (-2.4, 14.5), (-3.7, 13)], 0, 14, w, g)
    for f in fronts(b, [(-7.5, -8.2), (7.5, -8.2), (7.5, 7.2), (-7.5, 7.2)]): f.cornice(17.9, 1.1, .5, t); f.arches(3, .5, 13.6, 17.4, t); f.arches(3, .3, 14, 17, d, v=.14)
    lit(b, (-7.5, -12), (7.5, -12), 3, .42, 1, 6, d); Front(b, (-7.5, -12), (7.5, -12)).cornice(12.2, .8, .4, t)
    for x, y, r, z, top in ((-.2, -.6, 3.6, 25, 33.5), (-5, 4.1, 1.35, 23, 27.5), (4.8, 4.2, 1.35, 23, 27.5), (-5, -5.6, 1.35, 23, 27.5), (4.8, -5.5, 1.35, 23, 27.5)):
        n = 12 if r > 2 else 8; b.prism(circle(x, y, r * .8, n, 5.), 19, z, t if r < 2 else w, False); h = top - z; b.loft([(z + h * a, circle(x, y, r * q, n, 5.)) for a, q in ((0, .8), (.12, 1.), (.3, 1.06), (.5, .84), (.68, .42), (.82, .13), (1, .02))], g, g)
    return b


def ferrer():
    b = at('Church of St. Vincent Ferrer, 869 Lexington Avenue', -1240.7, 4019.3); w, t, d, r = solid(BRICK[2]), solid(LIME), solid(DARK, .2), solid('4d4a4b')
    nave(b, -30, 34, -2.9, 12, 24, 34, w, r, hip=6); nave(b, .5, 12.8, -11.5, 19, 24, 33.4, w, r, 'v'); b.prism([(-29, -12.8), (.4, -12.8), (.4, -3), (-29, -3)], 0, 10, w, r); b.prism([(-29, 12.1), (.4, 12.1), (.4, 17.5), (-29, 17.5)], 0, 10, w, r); b.prism([(12.9, 12.1), (34, 12.1), (34, 10.8 + 6), (12.9, 16.8)], 0, 9, w, r)
    f = Front(b, (-30, 12), (-30, -2.9)); f.arch(7.45, 8, 9, 25, d); f.arch(7.45, 5, 0, 7.5, t, .1); lit(b, (-30, -2.9), (.5, -2.9), 5, .45, 12.5, 22, d); lit(b, (.5, 12), (-30, 12), 5, .45, 12.5, 22, d); Front(b, (12.8, 19), (.5, 19)).arch(6.1, 6, 8, 23, d)
    for v in (-3.4, 12.6): b.prism(circle(-29.6, v, 1.7, 8, 22.5), 0, 32, w, t)
    steeple(b, 6.5, 4.6, [(31, 37, 1.5, 8, w, 0)], 50, d, r); return b   # the point is a guess


def heavenly():
    b = at('Church of the Heavenly Rest, 1085 Fifth Avenue', -692.8, 5962.5); w, d, r = solid(STONE[1]), solid(DARK, .2), solid('565a5c')
    nave(b, -30, 31, -6.4, 14.4, 22, 26, w, r); b.prism([(-30, -15), (26, -15), (26, -6.5), (-30, -6.5)], 0, 12, w, r); f = Front(b, (-30, 14.4), (-30, -6.4)); f.arch(10.4, 9, 8, 23, d); f.arches(3, .5, 0, 5.5, d, 3, 17.8); lit(b, (31, 14.4), (-30, 14.4), 7, .4, 7, 19, d)
    for v in (11.8, -3.8): b.box(-31, v, 4.6, 5.2, 0, 27, w); b.box(-31, v, 3, 3.4, 27, 30, w)
    return b


def monica():
    b = at('St. Monica Church, 413 East 79th Street', -154.8, 4705.); w, t, d, r = solid(STONE[1]), solid(LIME), solid(DARK, .2), solid('566663')
    nave(b, -7.4, 5.8, -21.6, 17.4, 19, 27, w, r, 'v'); b.prism([(-13.2, -21), (-7.5, -21), (-7.5, 17.4), (-13.2, 17.4)], 0, 13, w); b.prism([(5.9, -21), (11.4, -21), (11.4, 17.4), (5.9, 17.4)], 0, 13, w); a = np.array([(5.8, 17.5), (4.6, 21.5), (1, 24), (-3, 24), (-6.4, 21.5), (-7.4, 17.5)]); b.prism(a, 0, 17, w, False); b.loft([(17, a), (22.5, a * .05 + (-.76, 16.6))], r, r)
    f = Front(b, (-7.4, -21.6), (5.8, -21.6)); f.arch(6.6, 7, 8, 20, d); f.arches(3, .5, 0, 5.4, d)
    for x in (-7.6, 6): b.box(x, -21.4, 2.2, 2.2, 0, 27, t)
    return b


def park_east():
    b = at('Park East Synagogue, 163 East 67th Street', -1129.9, 4109.4); w, t, d = solid(BRICK[5]), solid(BRICK[3]), solid(DARK, .2)
    b.prism([(-9, -15.6), (10.4, -15.6), (10.4, 14.4), (-9, 14.4)], 0, 12.5, w); nave(b, -4.2, 5.4, -15.7, 13, 14.5, 17, w, solid(BACKS[4]), 'v'); f = Front(b, (-9, -15.7), (10.4, -15.7)); f.arch(9.7, 5.4, 6.6, 12, t, .08, 8); f.arch(9.7, 4.4, 7.1, 11.5, d, .14, 8); f.arches(5, .5, 0, 5, d, 4, 15.4)
    for x, top in ((-6, 25), (8.1, 21)): steeple(b, x, -14, [(0, top - 6, 2.1, 4, w, 0), (top - 6, top - 1.5, 1.8, 4, t, 3.4)], top + 2.5, d, solid(BACKS[4]), .1)   # heights of the towers are guesses
    return b


def asphalt():
    b = at('Asphalt Green, 555 East 90th Street', 554.4, 5356.1); c, r, d = solid(BACKS[0]), solid(BACKS[1]), wall('slab b', BRICK[2], 3.05); t = np.linspace(-1, 1, 13); arc = lambda k: np.c_[t * 14.1 * k, 27. * k * (1 - t * t)]; p, q = arc(.96), arc(1.)
    for a, e in zip(p, p[1:]): b.face([(a[0], -10, a[1]), (a[0], 10, a[1]), (e[0], 10, e[1]), (e[0], -10, e[1])][::-1], r)
    b.face([(x, -9.9, z) for x, z in p[::-1]], d); b.face([(x, 9.9, z) for x, z in p], d)   # the parabola of concrete, open windows at both ends
    for v in (-10.3, -3.4, 3.4, 10.3):
        for a, e, g, h in zip(p * .98, p[1:] * .98, q, q[1:]):
            for s in (-.35, .35): z = [(a[0], v + s, a[1]), (e[0], v + s, e[1]), (h[0], v + s, h[1]), (g[0], v + s, g[1])]; b.face(z if s > 0 else z[::-1], c)
            b.face([(g[0], v - .35, g[1]), (h[0], v - .35, h[1]), (h[0], v + .35, h[1]), (g[0], v + .35, g[1])], c)
    return b


def lighthouse():
    b = at('Roosevelt Island Lighthouse', 829.2, 4757.); s, t, d = solid(BACKS[1]), solid(BRICK[2]), solid(DARK, .3); b.loft([(0, circle(0, 0, 3.6, 8, 22.5)), (2.2, circle(0, 0, 3.4, 8, 22.5)), (2.4, circle(0, 0, 2.7, 8, 22.5)), (12.2, circle(0, 0, 2.3, 8, 22.5)), (13.4, circle(0, 0, 3.2, 8, 22.5)), (14., circle(0, 0, 3.2, 8, 22.5))], s, t)
    b.prism(circle(0, 0, 1.6, 8, 22.5), 14, 16.2, d, False); b.loft([(16.2, circle(0, 0, 1.9, 8, 22.5)), (17.4, circle(0, 0, .2, 8, 22.5))], t, t); return b


def smallpox():
    """The ruin of the smallpox hospital of 1856: walls of grey stone without a roof."""
    b = at('Smallpox Memorial Hospital (ruin)', -809.4, 2399.2); g, dark = wall('foot', BRICK[2]), solid(BACKS[3]); m = lambda q: [((x - 250) * .12, (250 - y) * .12) for x, y in q]
    for o, high in (([(98, 450), (370, 485), (385, 396), (118, 356)], 10.5), ([(166, 360), (286, 380), (309, 126), (196, 111)], 11.), ([(150, 105), (418, 140), (430, 58), (160, 17)], 10.5)):
        o = np.array(m(o)); i = np.array(shapely.Polygon(o).buffer(-.6, join_style='mitre').exterior.coords)[:-1]; i = i[np.argmin(np.hypot(*(i[:, None] - o[None]).transpose(2, 0, 1)), 0)]; b.prism(o, 0, high, g, False); b.prism(i[::-1], .4, high, g, False); b.flat(i, .4, dark)
        for a, c, e, f in zip(o, np.roll(o, -1, 0), i, np.roll(i, -1, 0)): b.face([(*a, high), (*c, high), (*f, high), (*e, high)], solid(BRICK[2]))
        a, c = (i[0] + i[3]) / 2, (i[1] + i[2]) / 2; n = np.array([c[1] - a[1], a[0] - c[0]]) / np.hypot(*(c - a)) * .3; b.prism([a + n, c + n, c - n, a - n], 0, high * .8, dark)   # one of the walls inside
    return b


def coned():
    """The steam plant of 1901 at 74th Street: a long hall of red brick with tall arched windows, and its stack."""
    b = at('Con Edison 74th Street Station', -96.5, 4208.8); w, t, d, r = solid(BRICK[7]), solid(BACKS[1]), solid(DARK, .2), solid(BRICK[0]); o = [(-91, -31), (89, -30.5), (93.5, 31.5), (-91, 31)]; b.prism(o, 0, 33, w); i = [(-20, -29), (87, -28.5), (91, 29.5), (-20, 29)]; e = [(-14, -9), (68, -9), (68, 9), (-14, 9)]
    b.loft([(33.02, i), (38, e)], None, None); 
    for k, f in enumerate(fronts(b, o)): n = round(f.width / 9); f.arches(n, .5, 7, 26, d, steps=4) if k != 3 else None; f.cornice(31.4, 1.6, .7, t); f.box(0, f.width, 0, 4, t, .25)
    b.loft([(33, circle(-41, 26, 4.6, 16)), (76, circle(-41, 26, 3.6, 16)), (76.3, circle(-41, 26, 2.8, 16))], t, solid(DARK)); return b   # height of the stack is a guess


def octagon():
    """The Octagon: the round hall of the asylum of 1841 in grey stone with its dome, between two wings of 2006."""
    h = House(next(r for r in json.load(open(HERE + '/east-side.json')) if r[0] == 1086085)); h.year, h.old, h.kind, h.colour, h.floor = 2006, False, 'late', BRICK[2], 2.95; c, s = np.cos(np.radians(29.24)), np.sin(np.radians(29.24)); mid = np.array([502.3, 4330.1]); local = lambda p: (p[:, :2] - mid) @ np.array([[c, s], [-s, c]]); a = at('The Octagon, 888 Main Street', *mid)
    h.faces = [p for p in h.faces if np.hypot(*(local(p) - (31, 27)).T).max() > 15]; h.flat = roofs(h.faces, h.mid); b = h.draw(); g, t, r, d = wall('foot', BRICK[2]), solid(WHITE), solid(SLATE), solid(DARK, .2); o = circle(31, 27, 13, 8, 22.5); ring = lambda q: circle(31, 27, q, 8, 22.5)
    a.prism(o, 0, 16.5, g, solid(BRICK[2])); a.loft([(16.5, ring(12.4)), (20.5, ring(8.6))], r); a.prism(ring(8.4), 20.5, 24, t, False); a.loft([(24, ring(8.8)), (26.5, ring(8)), (29.5, ring(5.6)), (31.5, ring(2.4))], r, r); a.prism(ring(1.9), 31.5, 34, t, False); a.loft([(34, ring(2.2)), (36.5, ring(.1))], r, r)
    for f in fronts(a, ring(8.4)): f.arches(2, .5, 21, 23.6, d, steps=3)
    b.name = a.name; b.faces += [(i, p + (*(mid - h.mid), 0)) for i, p in a.faces]; return b


def dock():
    """The long shed on the river side of the highway. Its height is a guess: the city's records give it that of the station."""
    b = at('Con Edison dock, East River at 74th Street', -8.4, 4123.1); b.prism([(-7.6, -57), (0, -58), (8.6, 56), (.6, 57)], 5, 14, solid(BACKS[3]), solid(BACKS[2]), solid(BACKS[3]))
    for v in range(-50, 56, 15): b.box(v * .076, v, 6, 1, 0, 5, solid(BACKS[1]))
    return b


HAND = [brick_church, all_souls, immanuel, russian, ferrer, heavenly, monica, park_east, asphalt, lighthouse, smallpox, coned, dock, octagon]
OTHERS = {1047024, 1047486, 1048064, 1086085, 1043154}   # tall ones among them, and St. Jean Baptiste, which uptown.py has


@lean
def buildings():
    out = by_rule() + [f() for f in HAND]
    for b in out: b.thrifty = True   # see build.py: they take the wall of an earlier building where it looks the same
    return out
