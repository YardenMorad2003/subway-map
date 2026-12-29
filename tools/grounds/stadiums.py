"""Stadiums that the map had only as flat lids with a photo on top: MetLife Stadium, the arena in Harrison, Etihad Park in Willets Point, the Grandstand and Stadium 17 of the tennis center with the stands of its outer courts; and light masts, scoreboards
and other things that Citi Field and Yankee Stadium lacked, whose bowls are drawn in tools/icons.

Outlines, courts and fields: OpenStreetMap and the aerial photos of the city (2024) and New Jersey (2020). Heights, tiers, roofs and colours are by eye, from descriptions; the pictures on screens are left dark.
"""
import json

from stands import *

OUT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'outlines.json')))
LEVEL = 512   # as in central.py
GONE = []   # outlines whose plain buildings go, for tools/icons/clear.py
STEELY, ALU, ALU2, PANEL, SLAT = tone('4d5358', 'seats'), tone('a9b0b4', 'ribs'), tone('7d858a', 'ribs'), tone('5a6f80', 'glass'), tone('d9dbd8', 'ribs')
STAIR, NAVY, BLUE, RED, FROST, FOLD, SILVER = tone('a5a39c', 'stone'), tone('23304a', 'seats'), tone('32507c', 'seats'), tone('8c2f2f', 'seats'), tone('e9ebea', 'matt'), tone('dfe2e2', 'metal'), tone('aab0b4', 'seats')
SKY, FINS, LID = tone('5b8db3', 'seats'), tone('b4bbbf', 'ribs'), tone('bfc3c4', 'metal')


def gone(o, ring=None): GONE.append((np.asarray(ring or o['ring']) + ([0, 0] if ring else [o['x'], o['y']])).round(1).tolist())


def metlife(q):
    """Grey seats in three tiers, walls of aluminium slats, a ring of panels on the rim and a screen in each corner."""
    s = Solid(); o = OUT['metlife']; out = ccw(o['ring']); n = [56, 40, 24][q]; field = turned(rounded(136, 76, 26, [6, 5, 3][q]), 101); b = Bowl(s, field, out, n, aisle=1.5 if q < 2 else 0); st = STAIR if q < 2 else None
    b.tier(.0, 1.6, .34, 13, STEELY, st, 17.5); b.flat(.34, .37, 13, CONCRETE); b.wall(.37, 13, 17, BLACK, inside=True); b.tier(.355, 17.5, .52, 24, STEELY, st, 32); b.wall(.53, 24, 31, BLACK, inside=True); b.tier(.50, 31, .885, 49.5, STEELY, st); b.wall(0, .2, 1.6, DARK, inside=True)
    b.flat(.885, .90, 49.5, CONCRETE); b.flat(.90, .985, 52.6, PANEL, 51.2); b.wall(.90, 49.5, 52.6, STEEL, inside=True)
    b.wall(1., 0, 7, BLACK); b.wall(1.012, 7, 26, ALU); b.wall(1.006, 26, 27.6, DARK); b.wall(1.012, 27.6, 47.5, ALU2); b.flat(1.012, .985, 47.5, STEEL, 51.2)
    ground = np.array(shapely.Polygon(field).buffer(1).exterior.coords)[:-1]; s.face(at(ccw(ground), .2), CONCRETE); football(s, 101, .3)
    if q < 2:
        for a in (55, 128, 232, 307):   # the screens, about 36 m wide
            a = np.radians(a); c = b_at(b, a, .80); d = np.array([-np.sin(a), np.cos(a)]) * 18; screen(s, c + d, c - d, 43, 53.5, 1.5)
        for a in (101, 281): g = turned([(58.5, 0)], a)[0]; e = turned([(0, 2.8)], a)[0]; s.beam((*(g + turned([(1.6, 0)], a)[0]), 0), (*g, 3.4), .3, tone('e0b93a')); s.beam((*(g - e), 3.4), (*(g + e), 3.4), .2, tone('e0b93a')); [s.beam((*(g + k * e), 3.4), (*(g + k * e), 13), .2, tone('e0b93a')) for k in (-1, 1)]
    return s


def b_at(b, a, u):
    i = int(np.argmin(np.abs((b.a - a + np.pi) % (2 * np.pi) - np.pi))); return (b.p + (b.q - b.p) * u)[i]


def harrison(q):
    """The football arena at Harrison: one smooth white shell of metal and cloth right round, open over the pitch."""
    s = Solid(); o = OUT['red bull arena']; out = ccw(np.array(shapely.Polygon(o['ring']).buffer(-22).buffer(22, quad_segs=9).exterior.coords)); n = [72, 48, 28][q]; A = 92.9; c = (-3.1, .6); hole = turned(rounded(121, 79, 9, [5, 4, 3][q]), A, *c); field = turned(rounded(117, 76, 5, [4, 3, 2][q]), A, *c)
    b = Bowl(s, hole, out, n, c, aisle=0); line = [(1., 2.6), (1.02, 9), (1.0, 16), (.94, 21.5), (.84, 25), (.62, 27.4), (.3, 27.8), (0, 26.6)]; line = line if q < 2 else [line[i] for i in (0, 2, 4, 7)]
    for (u, z), (v, Z) in zip(line, line[1:]):
        P, R = b.ring(u), b.ring(v)
        for i in range(len(b.a)): j = (i + 1) % len(b.a); s.face([(*P[i], z), (*P[j], z), (*R[j], Z), (*R[i], Z)], (FOLD if i % 2 else FROST) if z > 24 or q == 2 else FOLD)
    b.wall(.985, 0, 2.6, BLACK); b.wall(0, 25.4, 26.6, STEEL, inside=True)
    if q < 2:
        w = Bowl(s, field, out, n // 2, c, aisle=1.2); w.tier(0, 1, .44, 9, lambda a: RED if abs(np.sin(a - np.radians(A))) < .5 else BLUE, STAIR, 11.5); w.wall(.46, 9, 12, BLACK, inside=True); w.tier(.42, 12, .88, 22, lambda a: BLUE, STAIR)
        U = b.ring(0); V = b.ring(.9)
        for i in range(len(b.a)): j = (i + 1) % len(b.a); s.face([(*U[i], 25.4), (*V[i], 22.4), (*V[j], 22.4), (*U[j], 25.4)][::-1][::-1], STEEL)
    s.face(at(ccw(np.array(shapely.Polygon(field).buffer(1).exterior.coords)[:-1]), .15), TURF2); soccer(s, A, 110, 68.5, .25, *c); return s


def etihad(q):
    """Etihad Park in Willets Point, New York City FC's: nearly finished in late 2026, opens in 2027. Sky-blue seats on all four sides, a light canopy over them, walls of metal and glass, and the Cube, seven floors of glass, as the entrance at the southwest corner.
    Outline: the city's building footprints. Everything above it is by eye, from descriptions in the press: 25,000 seats, the Cube, two large screens."""
    s = Solid(); o = OUT['etihad']; A = 109.3; c = (1., -1.5); out = ccw(np.array(shapely.Polygon(o['ring']).buffer(-9).buffer(9, quad_segs=[4, 2, 1][q]).exterior.coords)); n = [64, 44, 24][q]; field = turned(rounded(121, 82, 7, [4, 3, 2][q]), A, *c); b = Bowl(s, field, out, n, c, aisle=1.3 if q < 2 else 0); st = STAIR if q < 2 else None
    b.tier(.0, 1.2, .50, 11.5, SKY, st, 15); b.wall(.51, 11.5, 15.5, BLACK, inside=True); b.tier(.48, 15.5, .90, 25, lambda a: SKY if abs(np.sin(a - np.radians(A))) < .9 else NAVY, st); b.wall(0, .2, 1.2, DARK, inside=True)
    b.flat(.90, 1., 19, CONCRETE); b.wall(1., 0, 5.5, BLACK); b.wall(1., 5.5, 17, FINS); b.wall(1., 17, 19, STEEL); b.wall(.9, 19, 25, STEEL)
    b.flat(.40, 1.02, 30.5, LID, 28.6); b.wall(1.02, 27.2, 28.6, STEEL); b.wall(.40, 29.2, 30.5, STEEL, inside=True)
    if q < 2: P, R = b.ring(.40), b.ring(1.02); [s.face([(*P[i], 29.2), (*R[i], 27.2), (*R[(i + 1) % len(P)], 27.2), (*P[(i + 1) % len(P)], 29.2)], STEEL) for i in range(len(P))]
    if q < 2:   # what holds the canopy up
        P = b.ring(.985)
        for i in range(0, len(b.a), b.step * 2): x, y = P[i]; s.face([(x - .4, y, 19), (x + .4, y, 19), (x + .4, y, 28.4), (x - .4, y, 28.4)], STEEL); s.face([(x, y + .4, 19), (x, y - .4, 19), (x, y - .4, 28.4), (x, y + .4, 28.4)], STEEL)
    m = np.array([-30., -103.]); box = turned([(-12, -10), (12, -10), (12, 10), (-12, 10)], 17, *m)
    for i in range(4): p, r = box[i], box[(i + 1) % 4]; s.face([(*p, 0), (*r, 0), (*r, 23), (*p, 23)], PANEL)
    s.face(at(box, 23), CONCRETE)
    for k in (-1, 1): e = turned([(k * 57, -9), (k * 57, 9)], A, *c); screen(s, *(e if k > 0 else e[::-1]), 21.5, 28.5)
    s.face(at(ccw(np.array(shapely.Polygon(field).buffer(1).exterior.coords)[:-1]), .15), TURF2); soccer(s, A, 105, 68.5, .25, *c); return s


def grandstand(q):
    """The round stadium of 2016 for 8,125, wrapped in folded white cloth whose rim leans over the upper rows."""
    s = Solid(); o = OUT['grandstand']; out = ccw(np.array(shapely.Polygon(o['ring']).convex_hull.buffer(-.1).exterior.coords)); hole = ccw(o['holes'][0]); c = np.mean(hole, 0); n = [48, 36, 20][q]; shut = lambda a: not (-24 < (a + 180) % 360 - 180 < 62); round_ = np.array(shapely.Polygon(out).exterior.coords)[:-1]
    b = Bowl(s, hole, round_, n, c, aisle=1.2 if q < 2 else 0, open_=lambda a: not shut(a)); st = STAIR if q < 2 else None; low = Bowl(s, hole, round_, n, c, aisle=1.2 if q < 2 else 0)
    low.wall(0, 0, 1.6, tone('2c4a6b')); low.wall(0, 0, 1.6, tone('2c4a6b'), inside=True); low.tier(0, 1.4, .40, 5.2, SILVER, st, 8); b.flat(.40, .45, 5.2, CONCRETE); b.wall(.45, 5.2, 7.4, DARK, inside=True); b.tier(.45, 7.4, .95, 17.6, SILVER, st); b.wall(.97, 0, 6.2, tone('8d9296', 'matt'))
    P, Q, R, T = b.ring(1.), b.ring(1.05), b.ring(1.0), b.ring(.80); m = len(b.a)
    for i in range(m):   # each fold is a tall leaf with a crease
        j = (i + 1) % m
        if b.open[i]: continue
        mid = (Q[i] + Q[j]) / 2 * 1.012; z, Z = 5.4, 18.4; top = (R[i] + R[j]) / 2
        s.face([(*P[i], z), (*mid, z + 1.2), (*mid, Z - 2), (*R[i], Z)], CLOTH); s.face([(*mid, z + 1.2), (*P[j], z), (*R[j], Z), (*mid, Z - 2)], FOLD); s.face([(*R[i], Z), (*mid, Z - 2), (*R[j], Z)], CLOTH)
        s.sheet([(*R[i], Z), (*R[j], Z), (*T[j], 20.2), (*T[i], 20.2)], CLOTH)
    ends = [i for i in range(m) if b.open[i] != b.open[i - 1]]; C, D = b.ring(.45), b.ring(.95)
    for i in ends: s.sheet([(*C[i], 0), (*D[i], 0), (*D[i], 17.6), (*C[i], 7.4)], GREY)
    low.wall(.40, 0, 5.2, GREY); tennis(s, 113.3, .12, *c); return s


def seventeen(q):
    """Stadium 17, a low round bowl for 2,800."""
    s = Solid(); o = OUT['court 17']; out = ccw(np.array(shapely.Polygon(o['ring']).simplify(.8).convex_hull.exterior.coords)); hole = ccw(o['holes'][0]); c = np.mean(hole, 0); b = Bowl(s, hole, out, [30, 22, 14][q], c, aisle=1.1 if q < 2 else 0)
    b.wall(0, 0, 1.3, tone('2c4a6b'), inside=True); b.tier(0, 1.2, .96, 7.6, SILVER, STAIR if q < 2 else None); b.flat(.96, 1., 7.6, CONCRETE); b.wall(1., 0, 8.2, tone('8d9296', 'ribs')); b.wall(1., 7.6, 8.2, STEEL, inside=True); tennis(s, 113.3, .12, *c); return s


def outer_courts(q):
    """The open stands beside the outer courts, and the masts that light them for the night matches."""
    s = Solid(); o = OUT['tennis center']; at_ = np.array([8759, 2110]); courts = np.array(o['courts']) - at_
    for r in o['stands']:
        r = np.array(r) - at_; m = r.mean(0); c = np.array(shapely.oriented_envelope(shapely.Polygon(r)).exterior.coords); deep = min(np.hypot(*(c[1] - c[0])), np.hypot(*(c[2] - c[1]))); near = courts[np.argmin(np.hypot(*(courts - m).T))]
        # long ones between two courts are cut, so that each piece looks at the nearest court
        e = c[1] - c[0] if np.hypot(*(c[1] - c[0])) > np.hypot(*(c[2] - c[1])) else c[2] - c[1]; long = np.hypot(*e); e = e / long; k = max(1, round(long / 30)) if deep < 12 else 1
        for i in range(k):
            f = (-.5 + (np.array([i, i + 1]) + (.03, -.03)) / k) * long; g = np.array([-e[1], e[0]]) * deep / 2; p = [m + e * f[0] - g, m + e * f[1] - g, m + e * f[1] + g, m + e * f[0] + g]; h = np.mean(p, 0); bleacher(s, p, courts[np.argmin(np.hypot(*(courts - h).T))], 1., SILVER, 1 + min(8.5, deep * .5))
    for x, y in np.array(o['masts']) - at_: mast(s, x, y, 24, courts[np.argmin(np.hypot(*(courts - (x, y)).T))], (4, 3), plain=q > 0)
    return s


def citi(q):
    """Light banks on the roof's edge and the scoreboards of Citi Field."""
    s = Solid(); mid = np.array([45., 45.]); hole = shapely.Polygon([(-16.7, 93.7), (-30.2, 78.1), (-11.2, 46.6), (-10.7, 25.9), (1.5, -6.8), (5.9, -12.6), (18.2, -20.5), (29, -22.1), (35.3, -21.1), (44.4, -16.8), (70.1, 6.1), (80.6, 25.3), (110.7, 43.7), (98.6, 76.3), (101.8, 83.8), (91.1, 111.2), (79.8, 103.6), (75, 107.8), (44.6, 115.1)])
    roofed = shapely.Polygon([(-60, 60), (-120, 60), (-60, -160), (220, 20), (120, 62), (95, 40), (60, 0), (30, -14), (6, -4), (-5, 30), (-20, 60)]); edge = max(shapely.get_parts(shapely.intersection(shapely.buffer(hole, 29.).exterior, roofed)), key=lambda q: q.length)   # field and roof as in citi_field() of tools/icons/civic.py
    for k in range(8):
        x, y = edge.interpolate((k + .5) / 8, normalized=True).coords[0]; z = 34
        d = mid - (x, y); d /= np.hypot(*d); e = np.array([-d[1], d[0]]); p = np.array([x, y]); w = 11
        for k in (-1, 0, 1): s.beam((*(p + e * k * w * .45), z + 2), (*(p + e * k * w * .45), z + 9), .5, STEEL)
        f = [(*(p + e * a + d * b), h) for a, b, h in ((-w, .4, z + 5), (w, .4, z + 5), (w, 2., z + 11), (-w, 2., z + 11))]; s.sheet(f, DARK); r = [4, 2, 1][q]
        for i in range(r): u, v = (i + .16) / r, (i + .84) / r; g = np.array(f); L = lambda k, side: g[side] + (g[3 - side] - g[side]) * k + np.r_[d * .12, 0]; s.sheet([tuple(L(u, 0)), tuple(L(u, 1)), tuple(L(v, 1)), tuple(L(v, 0))], LAMP)
    screen(s, (118, 112), (92, 138), 15, 34, 2.4); screen(s, (52, 134), (30, 128), 15, 27, 2.); [s.beam((x, y, 0), (x, y, 26), .4, tone('e07a26')) for x, y in ((106.5, 47), (-6, 106))]
    a = tone('b3262a'); s.turned([(1.2, 4), (2.3, 5), (2.6, 6.5), (2.0, 7.9), (.3, 8.1)], 10, a, 88, 118); return s


def yankee(q):
    """Light banks along the roof's edge and the foul poles of Yankee Stadium. The stands are in tools/icons/uptown_bronx.py; this uses its outlines."""
    s = Solid(); PX = lambda l: (np.array(l, float) - (550, 550)) * (1, -1) / 3.4375; mid = PX([(690, 500)])[0]; rim = PX([(820, 770), (780, 815), (730, 845), (660, 862), (560, 855), (470, 835), (400, 800), (340, 765), (290, 725), (250, 680), (230, 620), (225, 560), (228, 500), (260, 430), (310, 370), (370, 305), (430, 255), (500, 215), (560, 195), (630, 185)]); l = shapely.LineString(rim)
    for i in range(n := 14):
        c = np.array(l.interpolate((i + .5) / n, normalized=True).coords[0]); d = mid - c; d /= np.hypot(*d); e = np.array([-d[1], d[0]]); c = c - d * 2.5; w = 7.; f = [(*(c + e * a + d * b), h) for a, b, h in ((-w, .2, 43.2), (w, .2, 43.2), (w, 1.2, 46.4), (-w, 1.2, 46.4))]; s.sheet(f, tone('c9ccca', 'metal')); r = [2, 1, 1][q]
        if q == 0: [s.beam((*(c + e * k * w * .7), 41.5), (*(c + e * k * w * .7), 45), .35, STEEL) for k in (-1, 1)]
        for j in range(r): u, v = (j + .14) / r, (j + .86) / r; g = np.array(f); L = lambda k, side: g[side] + (g[3 - side] - g[side]) * k + np.r_[d * .12, 0]; s.sheet([tuple(L(u, 0)), tuple(L(u, 1)), tuple(L(v, 1)), tuple(L(v, 0))], LAMP)
    for x, y in PX([(655, 298), (757, 690)]): s.beam((x, y, 0), (x, y, 28), .4, tone('e8c53a'))
    return s


def build():
    for name, make in (('metlife', metlife), ('red bull arena', harrison), ('etihad', etihad), ('grandstand', grandstand), ('court 17', seventeen)):
        o = OUT[name]; part(name + ' stadium', (make(0), 700), (make(1), 2200), (make(2), 9000), reach=9., step=(.01, .02, .05)); put(name + ' stadium', o['x'], o['y'], seed=LEVEL); gone(o)   # LEVEL: with hills the whole stadium stands on the ground at its middle (places.js); corner by corner the concrete came to lie over the turf
    part('outer courts', (outer_courts(0), 600), (outer_courts(1), 3000), reach=6., step=.02); put('outer courts', 8759, 2110); [gone(None, r) for r in OUT['tennis center']['stands']]
    part('citi field lights', (citi(0), 700), (citi(1), 1600), (citi(2), 5000), shade=False, step=.02); put('citi field lights', 8760, 2960); part('yankee stadium lights', (yankee(0), 700), (yankee(1), 5000), shade=False, step=.02); put('yankee stadium lights', 1984, 11059)
