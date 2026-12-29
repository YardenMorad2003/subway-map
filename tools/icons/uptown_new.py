"""Uptown and the Bronx: towers that are newer than the city's 3-D model of 2014, and crowns it does not show well; the Obelisk in Central Park.

Drawn by hand. Outlines: the city's building outlines and its aerial photo of 2024. Total heights: the city's. Colours, bays and storeys: read off photographs by eye. Heights of steps and set-backs are estimates.
"""
import json
import os

import numpy as np
import shapely

from kit import NAMES, Building, Model, circle
from uptown_kit import GRID, ROWS, across, balconies, box, crown, dull, look, own, solid, walls


LOTS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uptown-lots.json')))   # outlines, map metres, of buildings newer than the file of tall ones


def begin(name):
    """A building in the axes of its own outline, with that outline as .lot."""
    g = LOTS.get(str(ROWS[name]['bin']))
    if g: g = shapely.Polygon(g); c = np.array(g.centroid.coords[0])
    else: _, g, c = Model.read(ROWS[name]['bin'])
    g = max(shapely.get_parts(g), key=lambda q: q.area); turn = across(g); b = Building(name, *c, turn); a = np.radians(turn)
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
    b, low, w = shell('Fordham Law School and McKeon Hall (150 West 62nd Street)'); t = np.linspace(0, 1, 9); s = solid('c5cacb', .1); b.prism(box(-51.5, .5, 50, 17.2), 0, 44.8, low); b.prism(box(-7.5, -17.2, 51.7, .5), 0, 44.8, low); b.prism(box(-7.5, 17.2, 46, 21.6), 0, 7.4, low); b.prism(box(-7.5, -21.6, 51.7, -17.2), 0, 7.4, low)
    south = [(-7.4 + 59 * v, -20.5 + 27 * v - 9 * v * (1 - v)) for v in t]; north = [(51.5 - 57 * v, 18.5 - 27.5 * v + 15 * v * (1 - v)) for v in t]; p = south + north; b.prism(p, 9.5, 92.5, w); b.prism(p, 92.5, 95.4, s, floor=s); return b


def broadway_4650():
    b, low, w = shell('Forty-Six Fifty (4650 Broadway, Inwood)'); s = solid('d9d5cb'); bronze = solid('5a4f45', .1); b.prism(b.lot, 0, 14.6, low); b.prism(b.lot, 14.6, 15.6, s, floor=s); b.prism(box(-23, -10, -7, 37), 15.6, 19, look('4650 gap', wall='30363a', glass='39464d', kind='bands', bay=2, floor=3.4, x=(.02, .98), y=(.05, .95)))
    b.prism(turned(-15.5, 13.5, 18, 50, 2), 19, 63.5, w); b.prism(turned(-15, 14, 11, 34, 2), 63.5, 68.6, bronze); return b


def victoria():
    b, low, w = shell('Victoria Tower (233 West 125th Street)'); b.prism(b.lot, 0, 18, low); b.prism(box(-9.5, 1, 9.5, 24.5), 18, 95.5, w); b.prism(box(-7, 9, 4.5, 22), 95.5, 101.5, solid('9a9fa1', .15)); return b


def anagram():
    b, low, w = shell('Anagram Columbus Circle (1 West 60th Street)'); body = [(-27, -6.5), (-24, -9.3), (10, -9.3), (13.6, -7.6), (13.8, -4), (9, 4.4), (5.6, 6.8), (-23.6, 8), (-27, 5)]; b.prism(b.lot, 0, 28, low); b.prism(body, 28, 82, w); b.prism(inset(body, 1.8), 82, 87.5, w); b.prism(box(-20, -4.5, 3, 4), 87.5, 91.1, solid('55585a', .15)); return b


def kent():
    """Brick with set-backs near the top and a lantern of upright fins in tiers. Steps after the laser scan of 2017."""
    b, low, w = shell('The Kent, 200 East 95th Street'); s = solid('a9b0b2', .15); b.prism(b.lot, 0, 8, low); b.prism(b.lot, 8, 27, w); b.prism([(-13.4, -19), (7, -19), (7, 3.4), (14, 3.4), (14, 23), (-13.4, 23)], 27, 98, w); b.prism(box(-13, -18.4, 7, 5), 98, 103.2, w); b.prism(box(-12.4, -9, 13, 21), 98, 108.4, w); b.prism(box(-9.4, -2.6, 6.4, 19.6), 108.4, 113.4, w)
    for (x0, y0, x1, y1), lo, hi in (((-11.8, -4, 7.4, 16), 108.4, 114.4), ((-10.6, -3.4, 6.8, 15), 114.4, 118), ((-9, -2, 5.4, 13.4), 118, 121.4)): crown(b, x0, y0, x1, y1, lo, hi, .35, s, 1.5, .8)
    b.prism(box(-8, 0, 4, 12), 113.4, 118.6, solid('6e7274')); return b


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
    """Steps after the laser scan of 2017."""
    b, w, top = shell('Citizen360, 360 East 89th Street'); b.prism(b.lot, 0, 20, w); b.prism(box(-11.6, -15, 11.2, 11), 20, 105.2, w); b.prism(box(1.6, -14.2, 11.2, -7), 105.2, 115.2, top); b.prism(box(-11.6, -7, 5, 8), 105.2, 121.8, top); b.prism(box(-4, -6.6, 6.8, 3.4), 105.2, 125.4, top); return b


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


def radio():
    """Coloured boxes of glazed brick round a court that opens to the west."""
    b = begin('Radio Hotel and Tower (2420 Amsterdam Avenue)'); f = lambda n, c, bay, x, g='3f4a52': look('radio ' + n, wall=c, glass=g, bay=bay, floor=3.3, x=x, y=(.2, .8), gloss=.7); yellow = f('yellow', 'd0b066', 4.2, (.12, .88), '5a6f7c'); green = f('green', '5fa03f', 5, (.42, .58), '39424a')
    b.prism(b.lot, 0, 12, f('plum', '7d4a55', 4, (.2, .8))); b.prism(box(-22.4, 9.5, 19.7, 30.2), 12, 30, f('red', '9a4640', 3, (.3, .7))); b.prism(box(-22.3, -30.2, 22.3, -17.7), 12, 30, f('orange', 'b5603f', 4, (.15, .85))); b.prism(box(5.6, -17.7, 22.3, 9.5), 12, 30, f('sea', '5f8a80', 3, (.25, .75)))
    b.prism(box(5.6, -26, 21.5, 8), 30, 36, f('violet', '6b6f86', 3, (.2, .8))); b.prism(box(4.6, -25, 21.8, -4.5), 36, 71, yellow); b.prism(box(8, -24, 23, -9), 71, 79.6, green); b.prism(box(-20, 13, -8, 26), 30, 34, solid('c9c7c1')); return b


def milstein():
    """A low part that climbs in planted terraces, a slim tower at its north end."""
    b, w, _ = shell('Milstein Center, Barnard College'); g = solid('6f7d4c'); b.prism(b.lot, 0, 9, w); b.prism(box(-16.6, -30, 4, 14), 9, 17, w, g); b.prism(box(-6, -30, 11, 14), 9, 22, w, g); b.prism(box(-4, -12, 11, 14), 22, 27, w, g); b.prism(box(-13, 12.6, 10, 37.4), 9, 55, w); b.prism(box(-14.8, 20, -10, 32), 40, 49, w); b.prism(box(-8, 17, 7, 34), 55, 59.7, solid('8d8a84')); return b


def amsterdam_170():
    """Pale concrete columns lean left and right and cross in front of the glass."""
    b, w, _ = shell('170 Amsterdam Avenue'); c = solid('d3cfc6', .02); b.prism(inset(b.lot, 1.), 0, 51, w); b.prism(inset(b.lot, .2), 50.4, 51.6, c); b.prism(box(-5, 20, 5, 33), 51.6, 56.4, solid('8b8f91')); p = np.array(inset(b.lot, .3)); h, t = 12.6, .85
    for a, e in zip(p, np.roll(p, -1, 0)):
        l = np.hypot(*(e - a)); d = (e - a) / l; o = np.array([d[1], -d[0]]) * .25; n = max(2, round(l / 6.3)); s = l / n
        for i in range(n):
            for k in range(4):
                for way in (0, 1): u, v = (a + d * s * (i + q) for q in ((0, 1) if way else (1, 0))); f = [(*(u - d * t / 2 + o), h * k), (*(u + d * t / 2 + o), h * k), (*(v + d * t / 2 + o), h * k + h), (*(v - d * t / 2 + o), h * k + h)]; b.face(f, c)
    return b


def transfer_station():
    """One big metal shed over the river, with vents like fins on the roof."""
    b, w, _ = shell('East 91st Street Marine Transfer Station'); s = solid('a9b1b5', .2); b.prism(b.lot, 0, 27, w); x0, y0, x1, y1 = *np.min(b.lot, 0), *np.max(b.lot, 0)
    for i in range(4): u = -22 + 11 * i; b.prism(box(u, -10, u + 2, 6), 27, 32.6, s)
    return b


def mural_pavilion():
    """The long front on Lenox Avenue is a mural printed on glass, in the real one after wall paintings of the 1930s; here only fields in its warm colours."""
    b, w, _ = shell('Harlem Hospital Mural Pavilion'); b.prism(b.lot, 0, 29.6, w); b.prism(box(-14, -8, 8, 38), 29.6, 33.8, solid('9aa0a2', .1)); y0, y1 = -40, 40; tones = ['b08a55', '7d5a3e', 'c0a070', '5f7276', '94603f', 'b59a6a', '6d4f3c', 'a9835a']; n = 16
    for i in range(n): a, e = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n; b.face([(-25., e, 7), (-25., a, 7), (-25., a, 28.6), (-25., e, 28.6)], look(f'mural {i % 8}', wall=tones[i % 8], glass=tones[(i * 3 + 2) % 8], bay=1.25, floor=3.6, x=(.05, .95), y=(.04, .96), gloss=.5, shine=.1))
    return b


def e83_200():
    """Limestone that steps in near the top and ends in two eight-sided lanterns."""
    b, low, w = shell('200 East 83rd Street'); c = dull(ROWS[b.name]['wall']); s = solid(c); b.prism(b.lot, 0, 18, low); b.prism(b.lot, 18, 22, w); b.prism(box(-11.4, -15.4, 12.2, 14.2), 22, 108, w); b.prism(box(-9.4, -13.4, 11, 12), 108, 117, w); b.prism(box(-7.4, -11.4, 9.6, 9.8), 117, 125, w); b.prism(box(-4, -9.4, 8, 7.4), 125, 130.4, s)
    for y in (-8.6, 6.4): b.prism(circle(.4, y, 3, 8, 22.5), 125, 135, s); b.loft([(135, circle(.4, y, 2.6, 8, 22.5)), (137, circle(.4, y, 1.2, 8, 22.5))], s, s)
    return b


NEW = {'Milstein Center, Barnard College': milstein, '170 Amsterdam Avenue': amsterdam_170, 'East 91st Street Marine Transfer Station': transfer_station, 'Harlem Hospital Mural Pavilion': mural_pavilion, '200 East 83rd Street': e83_200,
       'Radio Hotel and Tower (2420 Amsterdam Avenue)': radio, 'MSK David H. Koch Center for Cancer Care, 530 E 74th': msk_koch, 'NewYork-Presbyterian David H. Koch Center, 1283 York Ave': nyp_koch, 'The Treadwell, 249 East 62nd Street': treadwell, 'Riverwalk Heights, 430 Main Street, Roosevelt Island': riverwalk,
       'Columbia Business School (Kravis Hall and Geffen Hall)': columbia_business, 'Fordham Law School and McKeon Hall (150 West 62nd Street)': fordham_law, 'Forty-Six Fifty (4650 Broadway, Inwood)': broadway_4650, 'Victoria Tower (233 West 125th Street)': victoria,
       'Anagram Columbus Circle (1 West 60th Street)': anagram, 'The Kent, 200 East 95th Street': kent, 'Sunrose Tower (620 West 153rd Street)': sunrose, '425 Grand Concourse': concourse_425, 'The Delecor, 250 East 83rd Street': delecor, '1164 River Avenue': river_1164,
       'The Remi, 1026 Third Avenue': remi, 'The Arabella (4720 Third Avenue)': arabella, 'Citizen360, 360 East 89th Street': citizen360, 'North Cove (375 West 207th Street)': north_cove, 'Lincoln at Bankside (101 Lincoln Avenue)': bankside, 'Bronx Point (575 Exterior Street)': bronx_point,
       'La Central tower (Brook Avenue)': la_central, 'The Arches (224 East 135th Street)': arches_135}


def obelisk():
    """The terrace of the Obelisk (Cleopatra's Needle) behind the Metropolitan Museum. The city's outline makes a house of 17 m of it, which this replaces; the needle itself is a monument of tools/places/monuments.py, at this very place."""
    b = Building('The Obelisk, Central Park', -1301.1, 5514.4, GRID); grey = solid('a9a59b'); b.prism(circle(0, 0, 12.6, 8, 22.5), 0, .45, solid('8d7468')); b.prism(box(-3.8, -3.8, 3.8, 3.8), .45, 1.1, grey, grey); b.prism(box(-2.8, -2.8, 2.8, 2.8), 1.1, 1.8, grey, grey); b.tops = True; return b


# ---- newer ones that are plain steps: each step an outline ('lot', the lot drawn in by so many metres, corners, or a rectangle), from, to, and what it is made of if not the wall of its row ----

STEPPED = {
    '288 East 88th Street': [('lot', 0, 72), (1.6, 72, 84), (3.4, 84, 89), ((-5, -4, 4, 4), 89, 92.7, 's')],
    'Maison 78 (1487 First Avenue)': [('lot', 0, 20), ((-12.5, -13, 13, 13), 20, 116), ((-11.5, -12, 12, 12), 116, 123.1, 's')],
    'The Duchess, 300 East 83rd Street': [('lot', 0, 60), ((-9.5, -10, 9.5, 10), 60, 68), ((-6, -5, 5, 5), 68, 71.6, 's')],
    'Arloparc, 126 East 86th Street': [('lot', 0, 62), ((-6, -11.5, 7, 10), 62, 66.5), ((-4, -3, 5, 8), 66.5, 70.1, 's')],
    'The Harper, 310 East 86th Street': [('lot', 0, 40), ((-10, -15.5, 14.5, 15.5), 40, 47), ((-5.5, -15, 14, 15), 47, 54), ((-1, -13.5, 12, 13.5), 54, 60.5), ((1, -6, 9, 6), 60.5, 64, 's')],
    '501 East 74th Street': [('lot', 0, 24), ((-14.9, -9.7, 8, 9.8), 24, 58), ((-12.5, -7.6, 5.5, 7.6), 58, 64, 'glass')],
    'Riverwalk Point, 480 Main Street': [('lot', 0, 61), ([(-17.5, -.9), (13, -.9), (18, 0), (18, 8), (4, 13.5), (-17.5, 8)], 61, 64.9), ((3.4, -2, 12.3, 6), 64.9, 71, 's')],
    '460 Main Street, Roosevelt Island': [('lot', 0, 55.6), (2, 55.6, 59.4, 'glass')],
    '150 East 78th Street': [('lot', 0, 46), (1.6, 46, 52), (3.2, 52, 58), ((-4, -6, 4, 5), 58, 63.7, 's')],
    'Brearley School, 590 East 83rd Street': [('lot', 0, 50), ((-12, -8.5, 9, 10.5), 50, 60.7, 'grey')],
    'The Hayworth, 1289 Lexington Avenue': [('lot', 0, 46), (2.4, 46, 55), ((-14, -9, 6, 9), 55, 60), ((-8, 2, 2, 9), 60, 64, 's')],
    '200 East 75th Street': [('lot', 0, 44), (2, 44, 53), (4, 53, 60), ((-7, 0, 2, 7), 60, 65.5, 's')],
    'Inspir Carnegie Hill, 1802 Second Avenue': [('lot', 0, 55), (2, 55, 60.5, 'glass'), ((-14.2, -17, 6.6, 17.4), 60.5, 86), ((-13.4, -16, 5.8, 16.6), 86, 89.6, 's')],
    '949 Park Avenue': [('lot', 0, 48), ((-9, -2.4, 5.6, 2.4), 48, 55.5, 'glass')],
    'Vitre, 302 East 96th Street': [('lot', 0, 46), ((-7.4, -12.5, 7.4, 13), 46, 61), ((-3.5, -5, 3.5, 4), 61, 64, 's')],
    '511 East 86th Street': [('lot', 0, 14), ((0.5, -15, 22.7, 8.2), 14, 62), ((3, -12.5, 20, 6), 62, 68), ((6, -8, 15, 2), 68, 71, 'grey')],
    'The Bellemont, 1165 Madison Avenue': [('lot', 0, 44), (1.6, 44, 52), (3.2, 52, 58.5), ((-4, -6, 4, 5), 58.5, 64, 's')],
    'Trevor Day School, 312 East 95th Street': [('lot', 0, 25), ((-15.6, -9.4, 15.6, 8), 25, 62), ((-15.2, -8.4, 15.2, 7.4), 62, 71.4, 'frame')],
    '96+Broadway (250 West 96th Street)': [('lot', 0, 42), (3, 42, 56), (5.5, 56, 65.6), ((-9, -6, 9, 6), 65.6, 71.6, 'grey')],
    '222 West 80th Street (2230 Broadway)': [([(-15.5, -15.3), (6.6, -15.4), (6.6, -6.4), (15.4, -6.4), (15.3, 15.3), (-15.5, 15.4)], 0, 44), ([(-11.7, -15), (6.2, -15), (6.2, -6.2), (15.2, -6.2), (15.2, 10), (-11.7, 10)], 44, 59.4), ((-8.4, -7, 15, 6.4), 59.4, 63.6, 's')],
    '250 West 81st Street': [('lot', 0, 52), (2, 52, 60), (4, 60, 67), ((-4, -4, 4, 4), 67, 73.2, 's')],
    '266 West 96th Street': [('lot', 0, 70), (2, 70, 79), ((-6, 2, 6, 9), 79, 82, 'grey')],
    'Linden78 (230 West 78th Street)': [((-15, 11, 3, 15.4), 0, 45.4), ((3, 11, 8.4, 15.4), 0, 42), ((3.2, -7, 8.4, 11), 0, 55.4), ((-15, -7, 3.2, 11), 0, 64.6), ((-9, -6.4, 3, 6), 64.6, 67, 's'), ((-6.6, -5.6, -.4, -1.4), 67, 73, 's')],
    'Parker West (214 West 72nd Street)': [('lot', 0, 52), ((-4, -9, 4, 10), 52, 57.5), ((-4, -6.5, 4, 9), 57.5, 63), ((-3, -2, 3, 6), 63, 66.8, 'grey')],
    'Maven Mott Haven (2413 Third Avenue)': [('lot', 0, 20), ((-18.4, -20, 8, -4.5), 20, 79), ((-17.6, -4.5, -6, 12), 20, 66), ((8, -20, 27, -13), 20, 52), ((-9, -19, 3, -11), 79, 87.5, 'dark')],
    'Ray Harlem (National Black Theatre, 2033 Fifth Avenue)': [('lot', 0, 18), ((-11, -20, 12, 26), 18, 72.6), ((-9.4, -17, 10.6, 23.4), 72.6, 75.6), ((-6, 7, 11, 21.5), 75.6, 78.9, 's')],
    '1399 Park Avenue (North Park Tower)': [('lot', 0, 40), ((-13.2, -9, 6, 19), 40, 43, 'dark'), ((-14, -9.6, 6.8, 20), 43, 57), ((-11.8, -7.6, 5, 18), 57, 60, 'dark'), ((-12.6, -8.4, 5.8, 18.8), 60, 72), ((-12.6, -8.4, 5.8, 18.8), 72, 77.1, 'frame')],
    'The Eliza (4790 Broadway, Inwood Library)': [('lot', 0, 40), ((-20, -21, 20, 3), 40, 48.5), ((-14, -16, -4, -6), 48.5, 52, 'grey')],
    'One East Harlem (201 East 125th Street)': [('lot', 0, 14), ((-26, 12.5, 26, 26.2), 14, 60), ((-26, -26.2, 26, -11), 14, 40), ((-12.6, -11, 1.6, 12.5), 14, 22), ((-12, 11.6, -1, 23), 60, 64, 's')],
    '1440 Amsterdam Avenue': [('lot', 0, 14), ((-11, -29, 13, -6), 14, 81), ((-13, 4, 11, 27), 14, 72), ((-8, -6, 8, 4), 14, 69, 'dark'), ((-6, -24, 6, -14), 81, 87.8, 'grey')],
    '1159-1169 River Avenue': [('lot', 0, 17), ((-19.6, -27, 3, 27), 17, 55.6), ((-12, -24, -4, -14), 55.6, 59.4, 's')],
    'Bedford Green House II (2880 Jerome Avenue)': [('lot', 0, 46), ((-9.5, 3, 9, 16), 46, 57.9, 'pale'), ((-8.6, -17, 7, -3), 46, 53.5, 'pale')],
    'Sixty 125 (56-62 West 125th Street)': [('lot', 0, 33), ((-19, -11, 19, 15.2), 33, 52), ((-6, -2, 8, 8), 52, 55.2, 'grey')],
    '322 Grand Concourse (Pointe310)': [('lot', 0, 35), (2, 35, 44.5, 'dark'), ((-14, -12, -6, -4), 44.5, 48, 's')],
    '310 Grand Concourse (Pointe310)': [('lot', 0, 35), (2, 35, 44.5, 'dark'), ((-16, -6, -8, 2), 44.5, 48, 's')],
    # built 2009 to 2025, read off the city's aerial photo of 2024
    'The Laureate (2150 Broadway)': [('lot', 0, 52), ((-20, -18, 10, 12), 52, 62), ((-12, -16, 8, 6), 62, 70), ((-8, -13, 0, 1), 70, 75.6, 's')],
    'Miramar, south tower (407 West 206th Street)': [('lot', 0, 8), ((-4, -29.4, 15.4, 29.4), 8, 40), ((-2.4, -25, 12, 28), 40, 48), ((0, -8, 6, 2), 48, 53.3, 'grey')],
    'Miramar, north tower (415 West 207th Street)': [('lot', 0, 44), ((6, -10, 39, 8), 44, 48), ((14, -6, 28, 4), 48, 51.8, 'grey')],
    'Miramar, west wings (West 207th Street)': [('lot', 0, 6), ((-45.2, 14.4, 45.2, 30.8), 6, 34), ((-45.2, -30.8, 45.2, -12), 6, 34), ((-45.2, -12, -37, 14.4), 6, 30), ((-30, 18, -19, 26), 34, 38, 'grey'), ((-1, -20, 12, -14), 34, 38, 'grey')],
    '20 East End Avenue': [('lot', 0, 18), ([(-10, -13), (20.2, -13), (20.2, 18), (3.6, 18), (3.6, 8.6), (-10, 8.6)], 18, 46), ((-8, -11, 16.6, 8.4), 46, 53), ((-3, -5, 13, 8.2), 53, 59), ((0, -2, 9, 7), 59, 64, 's')],
    'Enclave at the Cathedral, west building, 400 West 113th Street': [('lot', 0, 41), ((-22, -3.5, -6, 3.5), 41, 45.4, 'grey'), ((10, -3.5, 26, 3.5), 41, 45.4, 'grey')],
    'Enclave at the Cathedral, east building, 403 West 113th Street': [('lot', 0, 41), ((-10, 1, 4, 6), 41, 44, 'grey'), ((0, -9.4, 6.4, -2), 41, 45.4, 'grey')],
    'Sendero Verde, 69 East 111th Street': [('lot', 0, 50), ((2, -9, 42, 9), 50, 56), ((-30, -3, -18, 5), 50, 54, 'grey'), ((12, -3, 26, 5), 56, 60.4, 'grey')],
    'Harlem Hospital, West 136th Street': [('lot', 0, 40), ((-7, -1, 4.6, 10.6), 40, 47.9, 'grey')],
    '1110 Park Avenue': [('lot', 0, 46), ([(-12.8, -1.2), (-1.2, -1.2), (-1.2, -6), (8, -6), (8, 5.6), (-12.8, 5.6)], 46, 55), ((-12.4, -0.8, 5.6, 5.4), 55, 63), ((-6, 0.2, 4, 5), 63, 67.9, 's')],
    '60 East 86th Street': [('lot', 0, 50), ((-6.4, -12, 6.8, 13), 50, 59), ((-4, -5, 5, 9), 59, 64, 's')],
    'Jewish Theological Seminary, residence hall': [('lot', 0, 12), ((-6, -20, 9.2, 30), 12, 21), ((-6, -20, 9.2, 4), 21, 46), ((-3, -13, 6, -2), 46, 50.6, 's')],
    '2306 Third Avenue': [('lot', 0, 14), ((-4, -29.8, 11, 29.8), 14, 40.5), ((-1, -10, 8, 8), 40.5, 44.2, 'grey')],
    '2226 Third Avenue': [('lot', 0, 30), ((-9.6, -8.6, 9.6, 8), 30, 39.6), ((-6, -6, 5, 5), 39.6, 44.2, 's')],
    'The Larstrand (227 West 77th Street)': [('lot', 0, 52), (2.2, 52, 62), ((-11, -8, 10, 7), 62, 70), ((-7, -4, 3, 4), 70, 73.8, 's')],
    'Lexington Gardens II, 117 East 107th Street': [('lot', 0, 37), ((-45, -38, -22, 24.2), 37, 46.6), ((-38, 4, -28, 14), 46.6, 51.2, 'grey'), ((20, 9, 32, 17), 37, 41, 'grey')],
    '212 West 93rd Street': [('lot', 0, 18), ((-10.6, -10.4, 10.8, 3), 18, 30), ((-10.6, -9.4, 7.6, 3.6), 30, 38), ((-8, -10.4, 10.8, 2.4), 38, 46), ((-8, -5, 5, 1), 46, 50.3, 'grey')],
    'Marymount School, 115 East 97th Street': [('lot', 0, 46), ((-11, 8, -2, 24), 46, 54.9, 's'), ((-10, -32, -1, -16), 46, 50, 'grey')],
    '109 East 79th Street': [((-14.7, 10, -10.3, 19.2), 0, 15), ((-14.6, -11.9, 15.9, 10.1), 0, 50), ((-13.2, -9.4, 14, 8.4), 50, 58), ((-9, -6, 10, 4), 58, 64, 's')],
    '1228 Madison Avenue': [('lot', 0, 13), ((-4.5, -13.6, 9.6, 10.6), 13, 52), ((-3.6, -11.4, 7.6, 9.4), 52, 64), ((-3, -6.4, 5.4, 8), 64, 72), ((-1.4, -3, 3.4, 3.4), 72, 76.8, 's')],
    '207 West 79th Street': [('lot', 0, 21), ((-10, -15.2, 10, 5.4), 21, 41.6), ((-5, -10.6, 7.4, 3), 41.6, 47.9, 'dark')],
    '323 East 79th Street': [('lot', 0, 46), ((-4.1, -10.8, 4, 0), 46, 51.6), ((-0.8, 2.6, 4, 10.4), 46, 54.9, 'grey')],
    'Dahlia (212 West 95th Street)': [('lot', 0, 31), ((-9.6, -8.4, 13, 8.2), 31, 52.6), ((-6, -7, 6, 4), 52.6, 59.1, 'dark')],
    '155 East 79th Street': [('lot', 0, 38), ((-4.6, -9.6, 4.6, 8), 38, 42.6), ((-2.6, -3, 2.6, 4), 42.6, 45.7, 's')],
    '135 East 79th Street': [('lot', 0, 48), ((-14, -9.6, 14, 9), 48, 57), ((-9.6, -7.4, 10.6, 7.6), 57, 63), ((-3, -3.6, 7, 5), 63, 67.1, 's')],
    'Beckford House (301 East 81st Street)': [('lot', 0, 44), ((-12.4, -7.6, 15, 8), 44, 51.6), ((-9, -5, 12.4, 7.8), 51.6, 59), ((-6.6, 1.6, 8, 7.4), 59, 65.5, 's')],
    'The Motto, 227 East 134th Street': [('lot', 0, 25), ((-10.4, -6.6, 16.3, 10), 25, 74), ((-6, 2, 6, 8.4), 74, 80.2, 'dark')],
    'The Motto, 2455 Third Avenue': [('lot', 0, 25), ((-16.6, -6.6, 6.4, 10), 25, 74), ((-9, 1, 2, 8), 74, 80.2, 'dark')],
    'Bruckner House, 40 Bruckner Boulevard': [('lot', 0, 6), ((-33, -35, -17, 26.4), 6, 31.6), ((-17, -35, 8.8, -20), 6, 31.6), ([(-17, 13), (44, 13), (47.6, 18.6), (47.6, 26.4), (-17, 26.4)], 6, 31.6), ((-30.6, -32, -19.4, 23.6), 31.6, 38.1), ([(-19.4, 15.6), (42, 15.6), (42, 23.6), (-19.4, 23.6)], 31.6, 37)],
    'Compass Residences, 1903 West Farms Road': [('lot', 0, 44.4), ((9, -14, 19, -2), 44.4, 48.8, 'grey')],
    'Compass Residences, 1929 West Farms Road': [('lot', 0, 45), ((-4, -12, 6, 2), 45, 48.8, 'grey')],
    'Compass Residences, 1560 Boone Avenue': [('lot', 0, 46), ((6, -2, 15, 14), 46, 50, 'grey')],
    'Compass Residences, 1544 Boone Avenue': [('lot', 0, 41), ((8, 2, 20, 12), 41, 44.8, 'grey')],
    '1932 Bryant Avenue': [('lot', 0, 37), ((-6, -20, 6, 40), 37, 46), ((-3, -4, 4, 10), 46, 49.7, 'grey')],
    'La Central, 601 Bergen Avenue': [('lot', 0, 44.4), ((-8, -9, 6, 20), 44.4, 49.7, 'glass')],
    'The Peninsula, 720 Tiffany Street': [('lot', 0, 12), ((-20.6, -3.8, 27.6, 13.6), 12, 47), ((-20, -3.4, 27.2, 13.2), 50, 51.2, 'solar'), ((-6, 0, 10, 9), 47, 50, 'grey')],
    '289 East 161st Street': [('lot', 0, 6), ((-17.6, -22, 17.8, -4), 6, 37), ((-9, -4, 9.6, 14), 6, 37), ((7, -22, 17.8, -6), 37, 44.2), ((-14, -18, 5, 9), 37, 41, 'grey')],
    'St Philip Neri Apartments (3054 St Philip Neri Way)': [((-9, -22.8, 9.2, 13.4), 0, 43), ((-6.6, 13.4, 9.2, 24.5), 0, 30, 'cream'), ((-4, -8, 4, 4), 43, 45.7, 's')],
    '1325 Jerome Avenue': [('lot', 0, 9), ([(-6, -30), (10.4, -36), (15.4, -21), (13.8, 35.4), (-6, 32)], 9, 45), ((0, -6, 9, 8), 45, 48.8, 's')],
    '1520 Story Avenue (Story Avenue)': [('lot', 0, 37), ((-16, 3, -3, 15), 37, 41.5, 's')],
    '810 River Avenue': [('lot', 0, 8), ((-15, -29.2, 15, 8), 8, 30), ((-3, -29.2, 15, 8), 30, 47), ((2, -16, 10, -4), 47, 50.3, 'grey')],
    '111 East 172nd Street': [('lot', 0, 30), (1.6, 30, 33.4, 'dark'), ('lot', 33.4, 73), ((-6, -4, 6, 4), 73, 76.2, 'grey')],
    '1761 Walton Avenue': [('lot', 0, 5), ((-4, -18.9, 15.1, 18.9), 5, 41), ((-3.4, -5.6, 14.4, 18), 41, 47.9)],
    '655 Morris Avenue': [('lot', 0, 8), ([(33.6, 4), (33.8, 22), (-13.4, 19), (-12.4, 4)], 8, 40), ((6, 8, 20, 18), 40, 43, 's')],
    'Claremont Hall (100 Claremont Avenue)': [('lot', 0, 30), ((-7.4, -19.4, 14.4, 19.4), 30, 100), ((-5.6, -18.2, 14.2, 18.2), 100, 124), ((-3, -15.6, 14, 15.6), 124, 133), ((-0.6, -12.8, 13.4, 13.6), 133, 142, 'stone')],
}


def stepped(name):
    b = begin(name); tiers = walls(name)[0]; row = ROWS[name]; c = dull(row['wall']) if row['shine'] < .15 else row['wall']
    made = dict(s=lambda: solid(c, row['shine']), grey=lambda: solid('a3a6a6', .1), dark=lambda: solid('45474a', .1), pale=lambda: solid('d2d2cd'), band=lambda: solid('cfc5b0'), stone=lambda: solid('cbc1ab'), solar=lambda: solid('232c3c', .3), cream=lambda: look('cream wing', wall='cbbb9c', glass='2c343a', bay=2.6, floor=3.1, x=(.2, .75), y=(.2, .82)), house=lambda: look('old house', wall='8a5a48', glass='30363a', bay=2.6, floor=3.6, x=(.3, .7), y=(.25, .8)),
                glass=lambda: look('top glass', wall='9aa3a6', glass='51636d', kind='bands', bay=1.6, floor=3.3, x=(.03, .97), y=(.08, .96), shine=.3, gloss=.95))
    for p, low, high, *of in STEPPED[name]:
        p = b.lot if p == 'lot' else p if isinstance(p, list) else inset(b.lot, p) if not isinstance(p, tuple) else box(*p)
        if of == ['frame']: x0, y0, x1, y1 = *np.min(p, 0), *np.max(p, 0); s = solid('cfd2d0', .1); crown(b, x0, y0, x1, y1, low, high, .5, s, 3.4, .5); b.prism(p, high - .6, high, s, False); continue
        if of: b.prism(p, low, high, made[of[0]]()); continue
        for top, s in tiers:
            if low < top: b.prism(p, low, min(high, top), s, None if high <= top else False); low = min(high, top)
            if low >= high: break
    return b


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

YOUNG = {   # the city's photos on the roof (2016, 2022 or 2024, see tools/photo/newer.py) show an older house or a building site here
    '50 West 66th Street', 'One Waterline Square', 'Two Waterline Square', 'One West End', '1520 First Avenue', 'The Leyton (1059 Third Avenue)', 'Victoria Tower (233 West 125th Street)', 'La Central tower (Brook Avenue)', 'The Arches (224 East 135th Street)', 'Parker West (214 West 72nd Street)', 'Riverwalk Point, 480 Main Street',
    'Linden78 (230 West 78th Street)', 'North Cove (375 West 207th Street)', '1440 Amsterdam Avenue', 'Radio Hotel and Tower (2420 Amsterdam Avenue)', '255 East 77th Street', '288 East 88th Street', 'Maison 78 (1487 First Avenue)', 'The Remi, 1026 Third Avenue', '200 East 75th Street', 'Miramar, north tower (415 West 207th Street)'}


def fresh(b):
    """Roofs of their own for those: pale membrane on top, paving on the terraces below."""
    if b.name not in YOUNG: return b
    top = max(p[:, 2].max() for _, p in b.faces); pale, stone, n = NAMES[solid('c9c7c1')], NAMES[solid('a39d92')], len(b.name) % 3
    b.faces = [((stone if p[:, 2].mean() < top * .4 or n == 2 else pale) if s == 0 and np.ptp(p[:, 2]) < .05 else s, p) for s, p in b.faces]; return b


TRUE = {   # height as the city's model has it (above the lowest ground by the building, or before it was finished), height above the street in the laser scan of 2017
    'One Riverside Park': [(0, 0), (29.3, 23.5), (53, 48.6), (66, 61), (100, 116.8), (110, 126)], 'American Museum of Natural History, Rose Center': [(0, 0), (14, 9.5), (36, 29.2), (45.5, 38.2), (52.4, 44.6)], 'American Museum of Natural History, 77th Street': [(0, 0), (17.9, 11.8), (35.5, 28.9), (41.9, 35), (54.4, 47)],
    'Kingsbridge Armory': [(0, 0), (18.3, 14.4), (38.9, 32.4), (44.9, 39.2), (47.5, 41.4)], 'Gottesman Library, Yeshiva University': [(0, 0), (15.7, 8.8), (29.1, 21.4), (33.4, 25.7), (37.5, 29.7)], '1214 Fifth Avenue': [(0, 0), (141.3, 133), (159.4, 151.6), (167, 158.4)], 'Ruppert Towers, 235 East 92nd Street': [(0, 0), (118, 113.4), (128, 124.4)],
    'The Columbia': [(0, 0), (17.6, 12.4), (47, 41.8), (96.9, 91.8), (104, 99)], 'The Chatsworth': [(0, 0), (53.5, 49.6)]}


def true(b):
    if b.name in TRUE: a, c = np.array(TRUE[b.name], float).T; b.faces = [(s, np.c_[p[:, :2], np.interp(p[:, 2], a, c)]) for s, p in b.faces]
    return b
