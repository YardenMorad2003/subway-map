"""Harlem, Washington Heights and the Bronx.

Yankee Stadium is not in the city's 3-D model, nor in the other outlines the map uses: its edges are traced from the city's aerial photograph of 2024, its heights are guesses from photographs.
"""
import json
import os

import numpy as np

from kit import NAMES, Building, circle, modelled, plain, rect
from uptown_kit import GRID, ROWS, arched, balconies, bay, box, city, colonnade, dome, drop, dull, look, own, ribbed, side, solid, stack, start, tower, walls
from uptown_halls import steps, windows

HERE = os.path.dirname(os.path.abspath(__file__))
PX = lambda l: (np.array(l, float) - (550, 550)) * (1, -1) / 3.4375   # from the photograph's points to metres
FIELD = PX([(372, 575), (378, 600), (400, 625), (450, 655), (520, 690), (590, 712), (660, 724), (700, 700), (745, 690), (760, 680), (800, 610), (830, 560), (838, 480), (828, 420), (805, 385), (760, 350), (700, 315), (650, 298), (585, 300), (570, 325), (555, 355), (530, 385), (470, 430), (420, 490), (385, 545)])
RIM = PX([(850, 705), (820, 770), (780, 815), (730, 845), (660, 862), (560, 855), (470, 835), (400, 800), (340, 765), (290, 725), (250, 680), (230, 620), (225, 560), (228, 500), (260, 430), (310, 370), (370, 305), (430, 255), (500, 215), (560, 195), (630, 185), (690, 190), (750, 215)])   # the roof's inner edge with the white frieze, from the right-field to the left-field end
OUTER = PX([(885, 705), (820, 870), (775, 990), (640, 995), (560, 975), (470, 945), (380, 905), (290, 860), (230, 810), (180, 760), (150, 700), (112, 620), (150, 510), (200, 430), (300, 310), (380, 225), (450, 165), (520, 130), (560, 140), (600, 140), (700, 150), (780, 180), (860, 240)])
FAR = PX([(800, 235), (850, 285), (890, 340), (920, 400), (935, 470), (930, 560), (905, 640), (885, 705)])   # behind the bleachers


def along(line, n):
    """n points at equal steps along a line."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]; t = np.linspace(0, d[-1], n); return np.c_[np.interp(t, d, line[:, 0]), np.interp(t, d, line[:, 1])]


def stadium():
    """Two tiers of dark blue seats round the field, the white frieze hanging from the roof's edge, a wall of tall narrow openings outside."""
    b = Building('Yankee Stadium', 1984, 11059, 0); stone = solid('c9bfa9', 0, .05); wall = look('stadium', wall='c9bfa9', glass='4d4f52', bay=4.6, floor=30, x=(.3, .7), y=(.24, .8), gloss=.15, deep=1.4, vary=.1, night=.06); seats = look('stadium seats', wall='2d3850', glass='3a465e', kind='bands', bay=9, floor=1.7, x=(0, 1), y=(.3, .7), gloss=0, vary=0, deep=.02, night=.04); white = look('stadium frieze', wall='eef0ee', glass='8f9aa3', bay=3.1, floor=4, x=(.2, .8), y=(.0, .55), gloss=0, vary=0, deep=.1, night=.11, start=0); roof = solid('c4c6c4', 0, .05); under = solid('aaa598', 0, .07)
    n = 25; rim, out = along(RIM, n), along(OUTER, n); start = int(np.argmin(np.hypot(*(FIELD - PX([(745, 690)])[0]).T))); field = along(np.array([FIELD[(start - 0 - i) % len(FIELD)] for i in range(0, 0)] or FIELD), 200)
    inner = np.array([field[np.argmin(np.hypot(*(field - p).T) + 0)] for p in rim]); inner[0], inner[-1] = PX([(760, 680), (690, 312)]); mid = inner + (rim - inner) * .62; back = rim + (out - rim) * .35
    for i in range(n - 1):
        j = i + 1; q = lambda P, z, k: (*P[k], z)
        b.face([q(inner, 1.5, i), q(inner, 1.5, j), q(mid, 12.5, j), q(mid, 12.5, i)], seats); b.face([q(mid, 12.5, i), q(mid, 12.5, j), q(mid, 17, j), q(mid, 17, i)], look('stadium boxes', wall='b9b3a4', glass='38424c', bay=4, floor=4.5, x=(.1, .9), y=(.2, .8), gloss=.6, night=.16)); b.face([q(mid, 17, i), q(mid, 17, j), q(back, 35, j), q(back, 35, i)], seats)
        b.wall(rim[i], rim[j], 38.2, 41.6, white); b.face([q(rim, 41.6, i), q(rim, 41.6, j), q(back, 42.6, j), q(back, 42.6, i)], roof); b.wall(back[i], back[j], 30, 42.6, under); b.face([q(back, 30, i), q(back, 30, j), q(out, 29.5, j), q(out, 29.5, i)], stone); b.wall(out[i], out[j], 0, 30.5, wall)
    for k in (0, -1): b.face([(*inner[k], 0), (*mid[k], 0), (*mid[k], 12.5), (*inner[k], 1.5)], stone); b.face([(*mid[k], 0), (*back[k], 0), (*back[k], 42.6), (*rim[k], 41.6), (*rim[k], 38), (*mid[k], 17)], stone); b.face([(*back[k], 0), (*out[k], 0), (*out[k], 30.5), (*back[k], 30.5)], stone)
    fence = PX([(745, 300), (805, 372), (836, 418), (846, 480), (838, 560), (808, 615), (768, 684)]); far = along(FAR, 7)
    for i in range(6): b.face([(*fence[i], 3), (*fence[i + 1], 3), (*far[i + 1], 13.5), (*far[i], 13.5)], seats); b.wall(far[i], far[i + 1], 0, 14.5, look('stadium back', wall='c9bfa9', glass='5a5c5e', bay=5, floor=14.5, x=(.25, .75), y=(.2, .8), gloss=.15, deep=.8)); b.wall(fence[i], fence[i + 1], 0, 3, solid('263043'))
    p, q = PX([(913, 385), (938, 500)]); d = np.array([5., 0]); b.prism([p, q, q + d, p + d], 11, 31, [solid('d6d3c9', 0, .05)] * 3 + [solid('20262c', .2, .13)], stone, floor=stone); b.box(*((p + q) / 2 + (3, 0)), 2.4, 30, 31, 34, solid('e8e8e2', 0, .14)); return b


def gould():
    """Stanford White's round library on the Bronx campus that was New York University's: a green dome and a porch of columns."""
    p = json.load(open(os.path.join(HERE, 'uptown-outlines.json')))['Gould Memorial Library']; b = Building('Gould Memorial Library', p['x'], p['y'], GRID); q = np.array(p['rings'][0]); w = windows('gould', dull('b09a78'), sill='cfc5b0', bay=4.4, floor=6.4, x=(.32, .68), y=(.18, .8)); s = solid('cdc3af', 0, .05); green = solid('7fa08f', .1, .02); b.prism(q, 0, 14, w, solid('8d9490'), floor=None); x, y = -8.6, -.8
    b.prism(circle(x, y, 14.6, 24), 14, 19.4, windows('gould drum', 'cdc3af', bay=3.8, floor=5.4, x=(.34, .66), y=(.2, .8)), s); dome(b, x, y, 13.8, 19.4, 29.9, green, 24, 6); colonnade(b, (26.8, -4.6), (26.0, 9.2), 6, .75, 1.6, 11, s); b.prism([(24, -6.4), (28.2, -6), (27.4, 11), (23.2, 10.6)], 11, 14, s, s, floor=s); b.prism([(24, -6.4), (28.2, -6), (27.4, 11), (23.2, 10.6)], 0, 1.6, s, s); return b


def courthouse():
    """The Bronx County Courthouse: a limestone block on a rough granite foot, tall strips of windows, a porch on every side."""
    c = 'c6bda9'; s = solid(c, 0, .04); w = look('bronx courthouse', wall=c, glass='4a4a48', sill='6a6355', bay=4.4, floor=4.3, x=(.26, .74), y=(.3, .92), kind='strips', gloss=.4, deep=.7, night=.07); foot = look('bronx courthouse foot', wall='a8a194', glass='3a3f42', bay=6, floor=9, x=(.36, .64), y=(.2, .6), deep=.5); b = city('Bronx Courthouse', plain((9, foot), (45, w), (999, s)), turn=-24.5, cuts=[9, 45], title='Bronx County Courthouse')
    for way in 'nsew':
        u, v, axis, sign = side(b, way, .5, 14); f = (lambda a, o: (a, o)) if axis else (lambda a, o: (o, a)); dark = [f(u - 10, v + sign * .1), f(u + 10, v + sign * .1)]; b.face([(*dark[0], 7), (*dark[1], 7), (*dark[1], 17), (*dark[0], 17)], solid('55524b', 0, .06)); colonnade(b, f(u - 8.4, v + sign * 3), f(u + 8.4, v + sign * 3), 4, .85, 7, 17, s); m = f(u, v + sign * 2); a = (22, 4.6) if axis else (4.6, 22); b.box(*m, *a, 17, 20, s, s); b.box(*m, *a, 0, 7, foot, s)
    return b


def armory_bronx():
    """The drill hall's huge round roof behind a castle front with two towers."""
    brick = dull('8f5241', .65); w = windows('kingsbridge', brick, sill='a8927c', bay=4.2, floor=8, x=(.36, .64), y=(.25, .75), deep=.5, night=.02); b = city('Kingsbridge Armory', plain((6, solid('9d9382')), (999, w), slope=solid('747a78', .1)), cuts=[6], title='Kingsbridge Armory', simple=dict(tol=1, small=20, gap=2)); drop(b, lambda p: p[:, 2].max() > 42 and np.ptp(p[:, 0]) + np.ptp(p[:, 1]) > 40); x0, x1, y0, y1 = -91.5, 89.5, -33.5, 54.5; t = np.linspace(0, 1, 11); arc = [(y0 + (y1 - y0) * u, 31.5 + 13.5 * (1 - (2 * u - 1) ** 2)) for u in t]; roof = solid('8d918d', .1, .03)
    for (ya, za), (yb, zb) in zip(arc, arc[1:]): b.face([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)], roof)
    for x in (x0, x1): b.face([(x, y0, 31.5 - 1)] + [(x, *q) for q in arc] + [(x, y1, 31.5 - 1)], solid(brick))
    return b


def walsh(): return city('Keating Hall', plain(windows('keating', '928b80', sill='b5ad9d', bay=3.8, floor=4.4, x=(.3, .7), y=(.2, .78), deep=.5), slope=solid('6b7370')), title='William D. Walsh Library, Fordham University', least=.8)


# ---- Harlem and Washington Heights ----

def shepard():
    """City College: dark stone dug on the spot, edged with white terracotta."""
    w = look('shepard', wall='6a645a', glass='33383c', sill='918a7d', bay=4., floor=5.4, x=(.3, .7), y=(.2, .82), gloss=.45, deep=.4); return city('Shepard Hall', plain(w, slope=solid('6d7470')), title='Shepard Hall, City College', simple=dict(tol=.5, small=4, gap=2))


def bus_station():
    """Nervi's concrete butterflies on the roof, open to the air through nets of triangles."""
    c = 'b6b0a4'; s = solid(c, 0, .04); net = look('bus station', wall=c, glass='4e5150', kind='net', bay=2.4, every=1, thick=.5, floor=4.2, gloss=.15, deep=.8, night=.11); base = look('bus station foot', wall=c, glass='4b5558', bay=6, floor=5, x=(.06, .94), y=(.15, .85), gloss=.6, night=.13); return city('Bus Station', lambda z, n, c_, lo, hi, a: s if abs(n[2]) > .1 and abs(n[2]) < .995 else None if abs(n[2]) > .9 else net if lo > 8 else base, title='George Washington Bridge Bus Station')


EASY = dict(tol=.6, small=12, gap=2)


def tracey(name):
    """Paul Rudolph's bundles of concrete columns: round ends without a window, a pale line at every floor."""
    return ribbed(name, 4.6, look('tracey ends', wall=dull('857a6f'), glass='b9b1a5', kind='bands', bay=6, floor=2.95, x=(0, 1), y=(.93, 1), gloss=0, vary=0, deep=.02, night=0), simple=dict(tol=.7, small=20, gap=3))


def schomburg(name):
    """Eight sides: four of windows, and four that are one deep stack of balconies."""
    b = tower(name, simple=EASY); w = balconies('a99b88', '3b3f41', 2.95, .4); out = []
    for (i, f), p in zip(b.faces, own(b)):
        n = np.cross(p[1] - p[0], p[2] - p[0]); n = n / np.linalg.norm(n); out.append((NAMES[w], f) if abs(n[2]) < .3 and np.ptp(p[:, 2]) > 50 and abs(abs(n[0]) - abs(n[1])) < .4 else (i, f))
    b.faces = out; b.box(0, 0, 9, 9, 95, 104, solid(dull('8a6d5b'))); return b


def bridge(name):
    """Four aluminium slabs across the motorway, with balconies up the long fronts."""
    b = tower(name, simple=EASY); w = balconies('c2bfb5', '34393b', 2.9, .3)
    for way in 'ew':
        for at in (.17, .37, .63, .83): bay(b, way, at, 4, 1.3, 24, 98, w, solid('c2bfb5'), z=60)
    return b


def powell():
    """Pairs of piers that flare at the foot and stand above the roof; the glass ends hang out from the middle up."""
    c = 'b7aea0'; s = solid(c, 0, .04); g = look('powell glass', wall='4a4a46', glass='3d4549', bay=1.5, floor=3.9, x=(.06, .94), y=(.3, .96), shine=.1, gloss=.8, night=.09, deep=.1); n_ = look('powell north', wall=c, glass='34393c', bay=9, floor=3.9, x=(.46, .54), y=(.25, .8), gloss=.4, deep=.3); b = Building('Adam Clayton Powell Jr. State Office Building', 218, 8798, GRID)
    b.prism(box(-25, -8.5, 25, 8.5), 0, 9, look('powell foot', wall='6b665e', glass='2b2f31', bay=5, floor=9, x=(.04, .96), y=(0, .9), gloss=.7, night=.13), False); b.prism(box(-26, -9.6, 26, 9.6), 9, 83, [g, g, n_, g], None, floor=s); b.prism(box(-28.4, -8.4, 28.4, 8.6), 9, 45, g, s, floor=s); b.prism(box(-31, -8.4, 31, 8.6), 47, 83, g, s, floor=s); b.prism(box(-31.2, -8.8, 31.2, 9), 82.4, 84.6, s, None, floor=s); b.prism(box(-15, -6, 15, 6), 84, 89.5, s)
    for y, o in ((-9.6, -1), (9.6, 1)):
        for x in (-24.7, -14.4, -12.2 + 2, 12.2 - 2, 14.4, 24.7):
            q = lambda out, z: [(x - 1.05, y - o * .3), (x + 1.05, y - o * .3), (x + 1.05, y + o * out), (x - 1.05, y + o * out)][::o] ; b.loft([(0, q(4.6, 0)), (4, q(3.2, 4)), (11, q(2.2, 11)), (86.6, q(2.2, 86))], s, s)
    return b


def haven(name):
    """An open grid of concrete and balconies to the river, plain brown brick at the ends."""
    b = tower(name, simple=EASY); brick = look('haven ends', wall=dull('96796c'), glass='bdb2a4', kind='bands', bay=8, floor=2.85, x=(0, 1), y=(.93, 1), gloss=0, vary=0, deep=.02, night=0); out = []
    for i, f in b.faces:
        n = np.cross(f[1] - f[0], f[2] - f[0]); n = n / np.linalg.norm(n); w = np.hypot(*np.ptp(f[:, :2], 0)); out.append((NAMES[brick], f) if abs(n[2]) < .3 and abs(n[1]) > .55 and np.ptp(f[:, 2]) > 40 and w > 5 else (i, f))   # the ends look north and south on the map
    b.faces = out; return b


def annenberg(): return ribbed('Annenberg Building, Mount Sinai', 5, solid('54473f', .1, .03), simple=EASY)


def hammer():
    """Brown steel and dark glass between brick ends, with the trusses showing halfway up."""
    b = tower('Hammer Health Sciences Center'); brick = dull('86594a'); w = look('hammer ends', wall=brick, glass='4d575c', bay=17, floor=5.2, x=(.32, .68), y=(.36, .74), gloss=.6); steel = solid('6a615b', .2, .04); out = []
    for (i, f), p in zip(b.faces, own(b)):
        n = np.cross(f[1] - f[0], f[2] - f[0]); n = n / np.linalg.norm(n); m = p.mean(0); out.append((NAMES[w], f) if abs(n[2]) < .3 and np.ptp(p[:, 2]) > 30 and (m[0] < -11 or m[0] > 31.5) else (i, f))
    b.faces = out
    for (ax, ay), (bx, by) in (((-4.2, -18.2), (29.6, -11)), ((23.5, 18.4), (-10.4, 11.1))):
        o = np.array([by - ay, ax - bx]) / np.hypot(by - ay, ax - bx) * .35; P = [np.array([ax, ay]) + np.array([bx - ax, by - ay]) * t + o for t in np.linspace(0, 1, 6)]; b.wall(P[0] - o * .6, P[-1] - o * .6, 44, 50.4, solid('23282b', .2, .09))
        for p, q in zip(P, P[1:]):
            for u, v in ((44, 50.4), (50.4, 44)): b.face([(*p, u - .45), (*q, v - .45), (*q, v + .45), (*p, u + .45)], steel)
    return b


def theresa():
    """White, with pointed gables over 125th Street and Seventh Avenue."""
    c = 'c6c2b5'; s = solid(c, 0, .04); dark = solid('4a5053', .3, .07)

    def gables(b):
        for y0, y1 in ((-30.2, -15.2), (15.1, 30.2)):
            for x, o in ((-9.4, -1), (9.4, 1)):
                m = (y0 + y1) / 2; b.prism([(x, y0), (x, y1), (x - o * .8, y1), (x - o * .8, y0)][::o], 46, 50, s, s); b.face([(x, y0, 50), (x, y1, 50), (x, m, 57)], s); b.face([(x - o * 2.5, y0, 50), (x - o * 2.5, y1, 50), (x, m, 57)], s); [arched(b, x + o * .1, m + d, 47, 2.6, 6.4 - abs(d) * .5, dark, (0, 1)) for d in (-3.6, 0, 3.6)]
        for y, o in ((-30.2, -1), (30.2, 1)): b.face([(-9.4, y, 48), (9.4, y, 48), (0, y, 56)], s); [arched(b, d, y + o * .1, 46, 2.8, 6.4 - abs(d) * .5, dark) for d in (-4, 0, 4)]
    return tower('Hotel Theresa', gables)


def justice():
    """A long street front of glass folded like a fan."""
    n = 'Bronx County Hall of Justice'; b = tower(n, simple=dict(tol=.8, small=30, gap=3)); g, f = look('justice clear', wall='8fa3a3', glass='6d8c8d', kind='net', bay=2.6, floor=4.6, every=1, thick=.06, shine=.3, gloss=.95, night=.11), look('justice frosted', wall='aebfbd', glass='a3b8b6', kind='net', bay=2.6, floor=4.6, every=1, thick=.06, shine=.3, gloss=.6, night=.13); top = max(p[:, 2].max() for p in own(b) if np.hypot(*(p[:, :2].mean(0) - (5, -40))) < 30 and np.ptp(p[:, 2]) > 10); A, B = np.array([-65.4, -51.8]), np.array([75.2, -35.7]); d = (B - A) / np.hypot(*(B - A)); o = np.array([d[1], -d[0]]); k = 27; P = [A + (B - A) * i / (2 * k) + o * (1.9 if i % 2 else .1) for i in range(2 * k + 1)]
    for i, (p, q) in enumerate(zip(P, P[1:])): b.wall(p, q, 8, top + .6, f if i % 2 else g)
    return b


def master():
    """The brick turns from dark purple-brown at the foot to pale at the top, in ten shades."""
    n = 'Master Building'; q = {k: v for k, v in ROWS[n].items() if k not in ('bin', 'name', 'base', 'top', 'wall')}; t = np.array([[0x66, 0x4c, 0x43], [0x8a, 0x6a, 0x57], [0xa0, 0x83, 0x67], [0xb7, 0xa3, 0x82]]); z = np.arange(9, 90, 9.); c = lambda h: ''.join(f'{int(np.interp(h, (4, 30, 55, 80), t[:, i])):02x}' for i in range(3)); return modelled(n, ROWS[n]['bin'], plain(*[(h, look(f'master {i}', wall=dull(c(h - 4.5), .8), **q)) for i, h in enumerate(z)], (999, look('master top', wall=dull(c(99), .8), **q))), cuts=z, least=1.5)


def sendero():
    b, tiers = start('Sendero Verde tower, 50 East 112th Street', 1090697), walls('Sendero Verde tower, 50 East 112th Street')[0]; stack(b, box(-15.2, -21.4, 6.5, 21.6), tiers=[(117, tiers[-1][1])]); b.prism(box(6.5, -.6, 14.8, 21.6), 0, 117, tiers[-1][1]); b.prism(box(-3, 6, 12, 18), 117, 125, solid('8e8f8d')); b.prism(box(-14.4, -20.6, 4, 3), 119, 119.4, solid('27313c', .2, .11), solid('27313c', .2, .11), floor=solid('55595c')); return b


def broadway_600():
    """Columbia's slim white tower beside the railway arch: a bundle of white shafts that end at different heights."""
    n = '600 West 125th Street (3191 Broadway), Columbia'; b = start(n, 1091635); w = walls(n)[0][-1][1]; g = look('b600 lobby', wall='9aa0a2', glass='5f7072', bay=4, floor=8, x=(.03, .97), y=(.02, .96), gloss=.9, night=.16); s = solid('c6cacc', .1, .04); b.prism(box(-13, -19.5, 12.6, 5), 0, 8, g, False)
    for x0, y0, x1, y1, h in ((-14.7, -21.1, 14.2, 2, 118), (-12, 2, 14.2, 7, 95), (-14.2, 7, 6, 12, 65), (-14.2, 12, 14.6, 7.2 + 5, 0), ): b.prism(box(x0, y0, x1, y1), 8, h, w, None, floor=s) if h else None
    b.prism([(-14.4, 6), (14.8, 6), (14.8, 7), (-14.4, 21.5)], 8, 24, w, None, floor=s)
    for x, y, h in ((-14.7, -17.5, 118), (-14.7, -7, 118), (14.2, -17.5, 118), (14.2, -8, 118), (14.2, 3.5, 95)): b.box(x, y, 1.2, 3, 8, h + 1, s, s)
    for x in (-11, 0, 11): b.box(x, -21.1, 3, 1.2, 8, 119, s, s)
    b.prism(box(-10, -17, 10, -2), 118, 122.8, look('b600 screen', wall='4a4f52', glass='23282b', bay=1.2, floor=5, x=(.2, .8), y=(0, .95), shine=.2, gloss=.2)); return b


def vagelos():
    """A glass slab whose south end is a pile of tilted concrete trays, stairs and rooms. Which tray slopes where is a guess."""
    b = start('Vagelos Education Center', 1090165); g = walls('Vagelos Education Center')[0][-1][1]; c = solid('cfccc5', 0, .05); wood = solid('86604c', 0, .05); clear = look('vagelos clear', wall='8b9698', glass='4d5f66', kind='net', bay=2.4, floor=4.4, every=2, thick=.08, shine=.2, gloss=.95, night=.16); lo, hi = -18.4, 18.4; w0 = lambda y: -15.4 + (18.4 - y) / 36.8 * 9.7; w1 = lambda y: 5.8 + (18.4 - y) / 36.8 * 9.5; cut = -8.5
    b.prism([(w0(cut), cut), (w1(cut), cut), (w1(hi), hi), (w0(hi), hi)], 0, 66.7, g); b.prism([(w0(lo) + 1, lo + 2.5), (w1(lo) - 1, lo + 2.5), (w1(cut) - 1, cut), (w0(cut) + 1, cut)], 0, 63, clear)
    x0, x1 = w0(lo), w1(lo); rows = [(0, 0), (0, 2.2), (2.2, 0), (0, 0), (0, 2.6), (2.4, 0), (0, 0), (0, 2), (0, 0), (2.6, 0), (0, 2.4), (0, 0), (2, 0), (0, 0), (0, 0)]
    for i, (p, q) in enumerate(rows):
        z = 4 + i * 4.3; out = (2.8 if i % 3 == 1 else .4 if i % 3 == 2 else 1.4); y0 = lo - out + 2; s0, s1 = x0 - (1.8 if i % 4 == 1 else 0), x1 + (1.8 if i % 4 == 3 else 0)
        P = [(s0, y0, z + p), (s1, y0, z + q), (s1, cut, z + q), (s0, cut, z + p)]; b.face(P, c); b.face([(*P[0][:2], P[0][2] - 1), (*P[1][:2], P[1][2] - 1), P[1], P[0]], c); b.face([(*k[:2], k[2] - 1) for k in P], c)
        for u, v in ((1, 2), (3, 0)): b.face([(*P[u][:2], P[u][2] - 1), (*P[v][:2], P[v][2] - 1), P[v], P[u]], c)
        if i % 4 == 2: b.box((x0 + x1) / 2 + (4 if i % 8 == 2 else -4), lo + 3, 7, 3, z, z + 3.3, wood)
    return b


def bankside():
    """Three towers on a brick block by the Third Avenue Bridge, one of them black-framed glass with an open screen on top. Read off the aerial photograph; heights from the city's records."""
    n = 'Third at Bankside, 2401 Third Avenue'; b = start(n, 2129132); (_, base), (_, w) = walls(n)[0]; g = look('bankside glass', wall='2f3638', glass='5d7479', bay=1.5, floor=3.05, x=(.06, .94), y=(.12, .96), shine=.2, gloss=.9); black = solid('2f3638', .3, .04); dark = look('bankside bays', wall='33393b', glass='50636a', bay=2, floor=3.05, x=(.05, .95), y=(.14, .96), gloss=.9); b.prism(b.lot, 0, 20, base)
    for x, y, a, e, h, s in ((31.5, -38.5, 25, 18, 82, w), (-7.5, -11, 25, 21, 85, w), (-30, 24, 23, 22, 80, g)):
        q = rect(x, y, a, e, -35 if s is w else -17); b.prism(q, 20, h, s)
        if s is w: [b.prism(rect(*(np.array(q[i]) * .985 + np.array([x, y]) * .015), 4, 4, -35), 20, h * .68, dark, black) for i in (1, 3)]; b.prism(rect(x, y, a * .6, e * .6, -35), h, h + 4, solid(dull('8d7a68')))
        else: b.prism(q, 80, 88, look('bankside screen', wall='3a4245', glass='8ea3a8', bay=3.8, floor=8, x=(.04, .96), y=(.03, .97), shine=.3, gloss=.8, night=.04), False)
    return b


EVEN = ('Haven Avenue', 'Polo Grounds', 'Co-op City')   # plain slabs whose models are fuller of ledges than they are
SPECIAL = {'Adam Clayton Powell Jr. State Office Building': powell, 'Annenberg Building, Mount Sinai': annenberg, 'Hammer Health Sciences Center': hammer, 'Hotel Theresa': theresa, 'Bronx County Hall of Justice': justice, 'Master Building': master, 'Sendero Verde tower, 50 East 112th Street': sendero, '600 West 125th Street (3191 Broadway), Columbia': broadway_600, 'Vagelos Education Center': vagelos, 'Third at Bankside, 2401 Third Avenue': bankside}
for n in ROWS:
    for start_, f in (('Tracey', tracey), ('Schomburg', schomburg), ('Bridge Apartments', bridge), ('Haven Avenue', haven)): SPECIAL.update({n: (lambda n=n, f=f: f(n))} if n.startswith(start_) else {})


def buildings(): return [f() for f in (stadium, gould, courthouse, armory_bronx, walsh, shepard, bus_station)]
