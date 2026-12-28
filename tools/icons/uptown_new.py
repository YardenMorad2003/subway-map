"""Uptown and the Bronx: towers that are newer than the city's 3-D model of 2014, and crowns it does not show well; the Obelisk in Central Park.

Drawn by hand. Outlines: the city's building outlines and its aerial photo of 2024. Total heights: the city's. Colours, bays and storeys: read off photographs by eye. Heights of steps and set-backs are estimates.
"""
import numpy as np
import shapely

from kit import NAMES, Building, Model, circle
from uptown_kit import GRID, ROWS, across, balconies, box, crown, dull, look, own, solid, walls


def begin(name):
    """A building in the axes of its own outline, with that outline as .lot."""
    _, g, c = Model.read(ROWS[name]['bin']); g = max(shapely.get_parts(g), key=lambda q: q.area); turn = across(g); b = Building(name, *c, turn); a = np.radians(turn)
    b.lot = (np.array(shapely.simplify(g, .8).exterior.coords)[:-1] - c) @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]).T
    if shapely.Polygon(b.lot).exterior.is_ccw is False: b.lot = b.lot[::-1]
    return b


def shell(name): t = walls(name)[0]; return begin(name), t[0][1], t[-1][1]


def round_(x0, y0, x1, y1, r, n=3):
    """A rectangle with round corners."""
    out = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)): out += [(cx + r * np.cos(t), cy + r * np.sin(t)) for t in np.radians(np.linspace(a, a + 90, n))]
    return out


def inset(p, d): q = shapely.Polygon(p).buffer(-d, join_style='mitre'); q = max(shapely.get_parts(q), key=lambda v: v.area); q = np.array(shapely.geometry.polygon.orient(q).exterior.coords)[:-1]; return [tuple(v) for v in q]


def turned(x, y, w, h, degrees):
    a = np.radians(degrees); return [(x + u * np.cos(a) - v * np.sin(a), y + u * np.sin(a) + v * np.cos(a)) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def msk_koch():
    """Striped boxes stacked with dark glass floors between them, the smallest one in the corner by the river."""
    b, low, w = shell('MSK David H. Koch Center for Cancer Care, 530 E 74th'); gap = look('msk gap', wall='2f373d', glass='33434e', kind='bands', bay=2, floor=5, x=(.02, .98), y=(.06, .96), gloss=.9, shine=.2)
    b.prism(b.lot, 0, 33, low); b.prism(box(-23, -25, 25, 23), 33, 38, gap); b.prism(box(-25.5, -28, 26.8, 24), 38, 88, w); b.prism(box(-10, -10, 25, 22), 88, 93, gap); b.prism(box(-11.5, -11.5, 28, 24.5), 93, 126.8, w); return b


def nyp_koch():
    b, low, w = shell('NewYork-Presbyterian David H. Koch Center, 1283 York Ave'); s = solid('d9d8d2'); b.prism(b.lot, 0, 16, low); b.prism(b.lot, 16, 89, w); b.prism(inset(b.lot, 2.6), 89, 92.5, s, floor=s)
    b.prism(box(2, -4, 38, 21), 92.5, 97.5, solid('b9bab6')); return b


def treadwell():
    b, low, w = shell('The Treadwell, 249 East 62nd Street'); c = dull(ROWS[b.name]['wall']); s = solid(c); b.prism(b.lot, 0, 36, low); b.prism(round_(-7, -7.3, 15.8, 15, 1.8), 36, 88, w); b.prism(round_(-5.5, -6.5, 13, 11, 2), 88, 97, w)
    b.prism(box(-4.8, -.5, 9.4, 8.2), 97, 100, s); crown(b, -4.8, -.5, 9.4, 8.2, 100, 105.8, .5, s, 1.6, .9); return b


def riverwalk():
    b, _, w = shell('Riverwalk Heights, 430 Main Street, Roosevelt Island'); s = solid(dull('c9c6bd')); b.prism(b.lot, 0, 85, w); b.prism(inset(b.lot, 1.4), 85, 88.6, look('rw top', wall='4a5356', glass='46555b', kind='bands', bay=2, floor=3.6, x=(.02, .98), y=(.05, .95), gloss=.9), floor=s)
    b.prism(b.lot, 88.6, 89.7, s, floor=s); b.prism(box(-9, -9, 13, 2.5), 89.7, 93, s); return b


def columbia_business():
    """Two halls of stacked storeys, by turns pushed out in white glass and drawn back in clear glass."""
    b = begin('Columbia Business School (Kravis Hall and Geffen Hall)'); white = look('cbs white', wall='d5dadb', glass='b6c3c8', bay=1.5, floor=4.4, x=(.06, .94), y=(.12, .88), shine=.2, gloss=.7); clear = look('cbs clear', wall='59686f', glass='4c6675', kind='bands', bay=1.5, floor=4.4, x=(.03, .97), y=(.04, .96), shine=.3, gloss=.95); rim = solid('e2e4e2', .1)
    pave = solid('bdbab2'); b.prism(b.lot, 0, .35, pave, pave); b.flat(circle(-12, 0, 28, 28), .4, solid('74814f'))   # the square between them, with its round lawn
    for x0, x1, floors in ((-84, -46, 11), (43, 83, 8)):
        for i in range(floors):
            out = i % 2 == 1 or i == floors - 1; z = i * 4.55; e = 0 if out else 2.2; p = round_(x0 + e, -27.5 + e, x1 - e, 27.5 - e, 6 - e * .4, 3); b.prism(p, z, z + 4.55, white if out else clear, rim, floor=rim if out and i else None)
        h = floors * 4.55; b.prism(round_(x0 + 6, -21, x1 - 6, 21, 3, 2), h, h + 4.85, solid('b4b9ba'))
    return b


def fordham_law():
    """A slim lens of glass, bowed on both sides, that stands askew on a stone base."""
    b, low, w = shell('Fordham Law School and McKeon Hall (150 West 62nd Street)'); t = np.linspace(0, 1, 9); s = solid('c5cacb', .1); b.prism(box(-51.5, .5, 46, 21.6), 0, 41, low); b.prism(box(-7.5, -21.6, 51.7, .5), 0, 9.5, low)
    south = [(-7.4 + 59 * v, -20.5 + 27 * v - 9 * v * (1 - v)) for v in t]; north = [(51.5 - 57 * v, 18.5 - 27.5 * v + 15 * v * (1 - v)) for v in t]; p = south + north; b.prism(p, 9.5, 92.5, w); b.prism(p, 92.5, 95.4, s, floor=s); return b


def broadway_4650():
    b, low, w = shell('Forty-Six Fifty (4650 Broadway, Inwood)'); s = solid('d9d5cb'); bronze = solid('5a4f45', .1); b.prism(b.lot, 0, 14.6, low); b.prism(b.lot, 14.6, 15.6, s, floor=s); b.prism(box(-23, -10, -7, 37), 15.6, 19, look('4650 gap', wall='30363a', glass='39464d', kind='bands', bay=2, floor=3.4, x=(.02, .98), y=(.05, .95)))
    b.prism(turned(-15.5, 13.5, 18, 50, 2), 19, 63.5, w); b.prism(turned(-15, 14, 11, 34, 2), 63.5, 68.6, bronze); return b


def victoria():
    b, low, w = shell('Victoria Tower (233 West 125th Street)'); b.prism(b.lot, 0, 18, low); b.prism(box(-9.5, 1, 9.5, 24.5), 18, 95.5, w); b.prism(box(-7, 9, 4.5, 22), 95.5, 101.5, solid('9a9fa1', .15)); return b


def anagram():
    b, low, w = shell('Anagram Columbus Circle (1 West 60th Street)'); body = [(-27, -6.5), (-24, -9.3), (10, -9.3), (13.6, -7.6), (13.8, -4), (9, 4.4), (5.6, 6.8), (-23.6, 8), (-27, 5)]; b.prism(b.lot, 0, 28, low); b.prism(body, 28, 82, w); b.prism(inset(body, 1.8), 82, 87.5, w); b.prism(box(-20, -4.5, 3, 4), 87.5, 91.1, solid('55585a', .15)); return b


def kent():
    """Brick with set-backs near the top and a lantern of upright fins in three tiers."""
    b, low, w = shell('The Kent, 200 East 95th Street'); s = solid('a9b0b2', .15); brick = solid(dull(ROWS[b.name]['wall'])); b.prism(b.lot, 0, 8, low); b.prism(b.lot, 8, 27, w); b.prism([(-12, -19), (5, -19), (5, 4), (13, 4), (13, 21), (-2, 21), (-2, 16), (-12, 16)], 27, 97, w); b.prism(box(-11.2, -9, 5, 15), 97, 102.6, w); b.prism(box(3.5, 6, 11, 18.5), 97, 100, brick)
    for (x0, y0, x1, y1), lo, hi in (((-11, -1.5, 5, 14.6), 102.6, 105.8), ((-9.4, 0, 3.4, 13), 105.8, 108.9), ((-7.4, 2, 1.4, 11), 108.9, 111.9)): crown(b, x0, y0, x1, y1, lo, hi, .35, s, 1.5, .8)
    b.prism(box(-6, 3, 0, 10), 102.6, 109, solid('6e7274')); return b


def sunrose():
    b, low, w = shell('Sunrose Tower (620 West 153rd Street)'); b.prism(b.lot, 0, 12, low); b.prism(box(-8, -21, 9, 14.5), 12, 86, w); b.prism(box(-2.6, 1, 1.6, 12), 86, 89.6, solid(dull('c4bcaa'))); return b


def concourse_425():
    """Bent white sides and a slanting sun screen over the south end."""
    b, low, w = shell('425 Grand Concourse'); s = solid('d6d8d8'); b.prism(b.lot, 0, 10, low); b.prism(box(-22, -29, -9.5, -1), 10, 34, w); p = [(-2.2, -27.5), (15.8, -28.2), (17.8, -14), (18.4, 0), (17.8, 12), (15.4, 21.5), (-.8, 22), (-3, 12), (-4, 0), (-3.6, -14)]; b.prism(p, 10, 74, w); b.prism(box(3, -9, 11, 5), 74, 82.3, solid('b8bbbb'))
    for x in np.linspace(-1.6, 16.6, 8): b.face([(x, -29, 81.4), (x + .5, -29, 81.4), (x + .5, -13.5, 76.5), (x, -13.5, 76.5)], s); b.face([(x, -13.5, 76.4), (x + .5, -13.5, 76.4), (x + .5, -29, 81.3), (x, -29, 81.3)], s)
    for y, z in ((-28.8, 81.3), (-24, 79.8), (-19, 78.2), (-14, 76.6)): b.box(7.5, y, 19, .5, z - .5, z, s, s)
    for x in (-1.2, 16.4): b.box(x, -28.6, .6, .6, 74, 81, s)
    return b


def delecor():
    b, _, w = shell('The Delecor, 250 East 83rd Street'); s = solid(dull('d2cdc2')); b.prism(b.lot, 0, 21, w); b.prism(box(-13.5, -14, 13, 11.5), 21, 88, w); b.prism(box(-11.5, -13, 11, 10), 88, 95, w); b.prism(box(-9.5, -9, 10, 8.6), 95, 102, w); b.prism(box(-7, -5, 8.6, 6), 102, 110.3, s); return b


def river_1164():
    b, low, w = shell('1164 River Avenue'); g = solid('8f8f8b'); b.prism(b.lot, 0, 6.5, low); b.prism(box(-13, -71, 6.5, -2), 6.5, 50, w); b.prism(box(-10.8, -2, 8, 64), 6.5, 50, w); b.prism(box(-11, -14, -4, -7), 50, 55.2, g); b.prism(box(-8, 48, -1, 54), 50, 55.2, g); b.prism(box(1, 5, 7, 11), 50, 53.5, g); return b


def remi():
    b, _, w = shell('The Remi, 1026 Third Avenue'); c = dull(ROWS[b.name]['wall']); s = solid(c); b.prism(b.lot, 0, 103, w); p = inset(b.lot, .5); b.prism(p, 103, 109.4, look('remi crown', wall=c, glass='9a917f', bay=3.2, floor=6.4, x=(.2, .8), y=(.2, .85), gloss=0, deep=.3)); return b


def arabella():
    b, low, w = shell('The Arabella (4720 Third Avenue)'); s = solid(dull('5d5148')); b.prism(b.lot, 0, 19, low); b.prism([(-31.9, 32), (4, -33.4), (21, -35.4), (-14.5, 34.6), (-29.2, 36.2)], 19, 47, w); b.prism([(11, 17), (15, 6), (31, 9), (33.5, 17), (29, 26), (24, 26)], 19, 41, w); b.prism([(-6, 14), (0, 2.5), (16, 9), (11, 20)], 19, 47, w); b.prism(box(-14, 20, -8, 27), 47, 51.8, s); return b


def citizen360():
    b, w, top = shell('Citizen360, 360 East 89th Street'); b.prism(b.lot, 0, 20, w); p = box(-10.8, -14, 10, 12.6); b.prism(p, 20, 105, w); b.prism(p, 105, 114.9, top); return b


def north_cove():
    """A brick tower and lower wings over a base whose front swings like a wave."""
    b, low, w = shell('North Cove (375 West 207th Street)'); wave = [(33, 26), (33, -9), (12, -9), (12, -25.7), (27.4, -25.9), (32.5, -24.3), (36.5, -19), (40.9, -13), (45, -10), (49.8, -8.9), (50, 26)]
    b.prism(b.lot, 0, 5, low); b.prism(wave[::1], 5, 25, w); b.prism(box(-31.5, -25.6, 12, -9), 5, 50, w); b.prism(box(-5, -9, 12, 18), 5, 50, w); b.prism(box(-49.4, 6, -32, 26.2), 5, 62, w); b.prism(box(-49.4, -25.8, -31.5, 6), 5, 84.5, w); b.prism(box(-45, -18, -37, -8), 84.5, 89.3, solid(dull('c9bda6'))); return b


def bankside():
    """Four brick towers round a court by the river."""
    b, low, w = shell('Lincoln at Bankside (101 Lincoln Avenue)'); c = solid(dull(ROWS[b.name]['wall'])); b.prism(b.lot, 0, 24, low)
    for x, y, u, v, turn, h in ((-21, 24.5, 21, 25, 11, 73), (38.5, 35.5, 30, 24, 10, 76.2), (-3.5, -14.5, 26, 27, -14, 74), (50, -15.5, 27, 26, 10, 72)):
        b.prism(turned(x, y, u, v, turn), 24, h - 4.5, w); p = turned(x, y, u - 5, v - 5, turn)
        for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):   # the open brick frame round the machines
            for t in (0, .25, .5, .75): b.box(ax + (bx - ax) * t, ay + (by - ay) * t, 1.2, 1.2, h - 4.5, h - 1, c)
        b.prism(p, h - 1, h, c, floor=c)
    return b


def bronx_point():
    b, low, w = shell('Bronx Point (575 Exterior Street)'); fins = look('bxp band', wall='b9babb', glass='5a5450', bay=1.2, floor=4, x=(.45, .95), y=(.02, .98), gloss=.1); b.prism(b.lot, 0, 11, low); b.prism(b.lot, 11, 15, fins)
    for (x0, y0, x1, y1), h in (((19, -38.5, 36.5, 14), 79.2), ((-10.5, -38.5, 19, -22.5), 58), ((-29, -38.5, -10.5, 11.5), 49)): b.prism(box(x0, y0, x1, y1), 15, h - 15, w); b.prism(box(x0 + 1, y0 + 1, x1 - 1, y1 - 1), h - 15, h - (3 if h > 60 else 0), w)
    b.prism(box(23, -24, 33, -15), 76.2, 79.2, solid(dull('7c5b4b'))); return b


def la_central():
    b, low, w = shell('La Central tower (Brook Avenue)'); top = walls(b.name)[0][-1][1]; body = walls(b.name)[0][-2][1]; b.prism(b.lot, 0, 9, low)
    for y0, y1, h in ((20, 30.5, 36), (10, 20, 47), (-23, -13.5, 58)): b.prism(box(-7, y0, 9, y1), 9, h, body)
    b.prism(box(-7, -13.5, 9, 10), 9, 69, body); b.prism(box(-7, -13.5, 9, 10), 69, 75.6, top); return b


def arches_135():
    """Two slim brick slabs side by side, glass on top."""
    b, low, w = shell('The Arches (224 East 135th Street)'); body, top = walls(b.name)[0][-2][1], walls(b.name)[0][-1][1]; dark = solid('303335', .1); b.prism(b.lot, 0, 7, low); b.prism(box(27, -18, 42, 22), 0, 7, low); rail = balconies(dull('8f9aa0'), '3a4448', 2.95, .34)
    for x0, y0, x1, y1 in ((-14.4, -7, 4.6, 27), (27, -16, 42, 20)):
        b.prism(box(x0, y0, x1, y1), 7, 61, body); b.prism(box(x0 + 2, y0 + 2, x1 - 2, y1 - 2), 61, 67, top); x, y = (x0 + x1) / 2, (y0 + y1) / 2; b.prism(box(x - 4, y - 4, x + 4, y + 5), 67, 76.2, dark); b.prism(box(x - 4, y + 5, x + 2, y + 10), 67, 71, dark)
        for y in (y0 + 6, y0 + 17, y0 + 28): b.prism(box(x0 - 1.4, y - 2, x0 + .2, y + 2), 9, 58, rail, solid(dull('8f9aa0')))
    return b


NEW = {'MSK David H. Koch Center for Cancer Care, 530 E 74th': msk_koch, 'NewYork-Presbyterian David H. Koch Center, 1283 York Ave': nyp_koch, 'The Treadwell, 249 East 62nd Street': treadwell, 'Riverwalk Heights, 430 Main Street, Roosevelt Island': riverwalk,
       'Columbia Business School (Kravis Hall and Geffen Hall)': columbia_business, 'Fordham Law School and McKeon Hall (150 West 62nd Street)': fordham_law, 'Forty-Six Fifty (4650 Broadway, Inwood)': broadway_4650, 'Victoria Tower (233 West 125th Street)': victoria,
       'Anagram Columbus Circle (1 West 60th Street)': anagram, 'The Kent, 200 East 95th Street': kent, 'Sunrose Tower (620 West 153rd Street)': sunrose, '425 Grand Concourse': concourse_425, 'The Delecor, 250 East 83rd Street': delecor, '1164 River Avenue': river_1164,
       'The Remi, 1026 Third Avenue': remi, 'The Arabella (4720 Third Avenue)': arabella, 'Citizen360, 360 East 89th Street': citizen360, 'North Cove (375 West 207th Street)': north_cove, 'Lincoln at Bankside (101 Lincoln Avenue)': bankside, 'Bronx Point (575 Exterior Street)': bronx_point,
       'La Central tower (Brook Avenue)': la_central, 'The Arches (224 East 135th Street)': arches_135}


def obelisk():
    """The terrace of the Obelisk (Cleopatra's Needle) behind the Metropolitan Museum. The city's outline makes a house of 17 m of it, which this replaces; the needle itself is a monument of tools/places/monuments.py, at this very place."""
    b = Building('The Obelisk, Central Park', -1301.1, 5514.4, GRID); grey = solid('a9a59b'); b.prism(circle(0, 0, 12.6, 8, 22.5), 0, .45, solid('8d7468')); b.prism(box(-3.8, -3.8, 3.8, 3.8), .45, 1.1, grey, grey); b.prism(box(-2.8, -2.8, 2.8, 2.8), 1.1, 1.8, grey, grey); b.tops = True; return b


# ---- crowns that belong to a tower of uptown-walls.json: its roof, piece by piece ----

def empire(b):
    """Two steep roofs of pale green metal that cross, with a brick gable at each of the four ends."""
    green, brick, white = solid('93ab9e', .08), solid(dull(ROWS[b.name]['wall'])), solid('d9d2c2'); x0, x1, y0, y1, z, top = -9, 9, -9.4, 5.6, 98.2, 108.6; mx, my = (x0 + x1) / 2, (y0 + y1) / 2; b.faces = [f for f, p in zip(b.faces, own(b)) if p[:, 2].min() < z - .5 or p[:, 2].max() < z + .5]
    for along in (0, 1):   # one roof from side to side, one from front to back
        w = 4.4; a, c, m = (x0, x1, my) if not along else (y0, y1, mx); P = lambda u, v, h: (u, v, h) if not along else (v, u, h); turn = (lambda f: f) if not along else (lambda f: f[::-1])
        b.face(turn([P(a, m - w, z), P(c, m - w, z), P(c, m - w, z + 3), P(a, m - w, z + 3)]), brick); b.face(turn([P(c, m + w, z), P(a, m + w, z), P(a, m + w, z + 3), P(c, m + w, z + 3)]), brick)
        b.face(turn([P(a, m - w - .4, z + 2.6), P(c, m - w - .4, z + 2.6), P(c, m, top), P(a, m, top)]), green); b.face(turn([P(c, m + w + .4, z + 2.6), P(a, m + w + .4, z + 2.6), P(a, m, top), P(c, m, top)]), green)
        for u, way in ((a, 1), (c, -1)): f = [P(u, m + w * way, z), P(u, m - w * way, z), P(u, m - w * way, z + 3), P(u, m, top), P(u, m + w * way, z + 3)]; b.face(turn(f), brick); e = u - way * .12; k = [P(e, m + (w + .5) * way, z + 2.2), P(e, m, top - .8), P(e, m - (w + .5) * way, z + 2.2), P(e, m - (w + .5) * way, z + 3.4), P(e, m, top + .5), P(e, m + (w + .5) * way, z + 3.4)]; b.face(turn(k), white)


def e85_30(b):
    """A cut-off pyramid of dark glass between bright yellow frames."""
    z = 100.7; b.faces = [f for f, p in zip(b.faces, own(b)) if p[:, 2].min() < z - .4 or p[:, 2].max() < z + .4]; g = look('85 pyramid', wall='d9ac42', glass='2c3a42', bay=1.5, floor=1.6, x=(.1, .9), y=(.1, .9), shine=.3, gloss=.9)
    b.prism(box(-4.2, -7, 9, 7), z - 4, z, solid(dull(ROWS[b.name]['wall']))); b.loft([(z, box(-4, -6.8, 8.8, 6.8)), (z + 6.6, box(-1.2, -4, 6, 4))], g, solid('d9ac42'))


def siena(b):
    """A pale eight-sided drum between four square turrets."""
    z = 99.9; b.faces = [f for f, p in zip(b.faces, own(b)) if p[:, 2].min() < z - .4 or p[:, 2].max() < z + .4 or abs(p[:, 0]).min() > 8]; pale = solid('c9c9c3'); cream, brick = solid('d5ccb8'), solid(dull(ROWS[b.name]['wall'])); b.prism(circle(-.1, 3.8, 6.4, 8, 22.5), z, 109.5, pale)
    for x in (-10, 9.8):
        for y in (-2.6, 10.2): b.box(x, y, 3.1, 3.1, 96, 104, brick, cream); b.box(x, y, 3.6, 3.6, 104, 104.8, cream, cream); b.loft([(104.8, box(x - 1.5, y - 1.5, x + 1.5, y + 1.5)), (106.8, box(x - .1, y - .1, x + .1, y + .1))], cream, cream)


def delmonico(b):
    """A low hipped roof in orange-red."""
    red = solid('a5644a'); b.loft([(104.9, box(2.4, -7.8, 20.9, 7.8)), (109.2, box(9, -1.2, 14.3, 1.2))], red, red)


CROWNS = {'The Empire, 188 East 78th Street': empire, '30 East 85th Street': e85_30, 'The Siena, 188 East 76th Street': siena, 'Trump Park Avenue (former Hotel Delmonico), 502 Park Avenue': delmonico}

YOUNG = {*NEW, '50 West 66th Street', '200 Amsterdam Avenue', '520 Park Avenue', 'One Waterline Square', 'Two Waterline Square', 'Three Waterline Square', '200 East 59th Street', '255 East 77th Street', 'The 74', '180 East 88th Street', 'Beckford Tower', '1520 First Avenue', 'The Leyton (1059 Third Avenue)',
         '15 West 96th Street', 'One West End', 'The Park Loggia', 'Third at Bankside, 2401 Third Avenue', '600 West 125th Street (3191 Broadway), Columbia'} - {'Fordham Law School and McKeon Hall (150 West 62nd Street)'}


def fresh(b):
    """The city's photo of 2016, which lies on all roofs close by, shows the building site or the old houses of these: they get roofs of their own, pale membrane on top, paving on the terraces below."""
    if b.name not in YOUNG: return b
    top = max(p[:, 2].max() for _, p in b.faces); pale, stone, n = NAMES[solid('c9c7c1')], NAMES[solid('a39d92')], len(b.name) % 3
    b.faces = [((stone if p[:, 2].mean() < top * .4 or n == 2 else pale) if s == 0 and np.ptp(p[:, 2]) < .05 else s, p) for s, p in b.faces]; return b
