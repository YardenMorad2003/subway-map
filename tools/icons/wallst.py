"""The special buildings around Wall Street, City Hall and Foley Square: temples, courthouses, churches, and new towers whose shape the city's model of 2014 doesn't know.

Outlines and heights are from the city's footprints and 3-D model or OpenStreetMap (parts-lower.json). Columns, pediments, arches, cornices and domes are drawn by hand after photographs and published descriptions:
their number and place are right, their sizes are by eye. Every colour is by eye. A plain guess says so.
"""
import numpy as np
import shapely

from kit import Building, ccw, circle, modelled, notched, rect, style
from lower import GRID, S, city, glazed, osm, solid, stone
from ornament import Front, dome, fronts, grown, ledge, spire
from parts import blocks_of

DARK, BRONZE, SLATE, COPPER = '2b3237', '6a5a44', '767c7d', '93ab9b'


def lit(name, colour, night=.35): return style('wallst ' + name, colour, kind='solid', shine=.35, night=night)


def scaled(p, sx, sy=None, at=None): p = np.asarray(p, float); m = p.mean(0) if at is None else np.array(at, float); return m + (p - m) * (sx, sx if sy is None else sy)


def exchange():
    """New York Stock Exchange: a podium, six Corinthian columns before a wall of glass, a pediment. 11 Wall Street stands behind it."""
    pale = solid('ece7db'); f0 = [(45.5, stone('e2dccd', bay=3.5, floor=4.5, x=(.28, .72), y=(.2, .76))), (400, stone('d8ceb8', bay=2.3, floor=3.7))]; b = osm('New York Stock Exchange', f0, turn=-27.5)
    f = Front(b, (23.1, -34.8), (21.6, 6.5)); f.box(3.6, 37.7, 0, 9.4, pale, 1.9); f.panes(7, .36, .4, 5.4, solid(DARK), 5.5, 35.8, 1.98); f.panes(7, .4, 6.6, 8.4, solid(DARK), 5.5, 35.8, 1.98)
    f.pane(7.2, 34.1, 9.5, 26.2, glazed('6b7478', '3f4d55', bay=2.7, floor=3.2, y=(.06, .96)), .12)
    for u in (3.6, 34.3): f.box(u, u + 3.4, 9.4, 26.2, pale, 1.5)
    f.columns(6, 9.2, 32.1, .85, 9.4, 26.2, .95, pale); f.box(3.6, 37.7, 26.2, 30, pale, 2); f.gable(3.4, 37.9, 30.2, 6.6, pale, 2, 0, solid('d6cfbf')); f.cornice(44.2, 1.3, 1.1, pale); return b


def federal_hall():
    """A Doric temple of marble, eight columns at each end, with George Washington on the steps to Wall Street."""
    b, pale, w, y = Building('Federal Hall', -5089.6, -2517.8, -36.4), solid('d9d6cb'), 28.3, 23.2; b.prism(rect(0, 0, w, 2 * y), 0, 15.4, stone('d3d0c4', bay=4.6, floor=7.7, x=(.3, .7), y=(.12, .74)), None)
    for s, foot, run in ((-1, 3.4, 6.), (1, .9, 1.5)):
        f = Front(b, (s * w / 2, s * y), (-s * w / 2, s * y)); f = Front(b, *(((-w / 2, -y), (w / 2, -y)) if s < 0 else ((w / 2, y), (-w / 2, y))))
        f.portico(8, 1.1, w - 1.1, foot, 15.4, .85, pale, 4., 2.6, 0, run, solid('4a4a48'), cap=.09); f.gable(-.5, w + .5, 15.5, 4.1, pale, 5., -y, solid('cbc8bc'), solid('8d9490'))
    f = Front(b, (-w / 2, -y), (w / 2, -y)); f.box(w / 2 - 1.1, w / 2 + 1.1, 0, 3.6, pale, 11.2, 8.8); f.box(w / 2 - .5, w / 2 + .5, 3.6, 6.9, solid(BRONZE), 10.5, 9.6); return b


def custom_house():
    """Alexander Hamilton Custom House: 44 columns round the three street sides, a mansard roof, the four Continents by the stairs."""
    pale, slate = solid('c3bdb0'), stone('7a7f80', bay=4.4, floor=9, x=(.34, .66), y=(.2, .56)); keep = lambda bl: [q for q in bl if q[2] > 10 and q[0].area > 90]
    b = osm('Alexander Hamilton Custom House', [(7, stone('b8b2a5', bay=4.6, floor=7, x=(.3, .7), y=(.12, .74))), (400, stone('bdb7aa', bay=4.6, floor=7.4, x=(.28, .72), y=(.14, .8)))], turn=-.8, change=keep, least=3)
    q = max((x for x in blocks_of('Alexander Hamilton Custom House', 'lower')[0] if x[2] > 28.5), key=lambda x: x[0].area)[0]; a = np.radians(-.8); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); p = ccw(np.array(shapely.simplify(q, .5).exterior.coords)[:-1]) @ R.T
    for f in fronts(b, p):
        if f.width < 40: continue
        north = f.n[1] > .9; k = 12; f.cornice(21.6, 2.2, 1.6, pale); f.cornice(6.6, .8, .5, pale)
        for i in range(k):
            u = f.width * (i // 2 + .5) / (k // 2) * .94 + f.width * .03 + (-1.1 if i % 2 else 1.1)
            f.column(u, .75, 7.4, 21.6, .72, pale, 6 if north else 4, .12 if north else 0)
        f.b.face([f.at(1, .1, 27.6), f.at(f.width - 1, .1, 27.6), f.at(f.width - 4, -4, 34), f.at(4, -4, 34)], slate); f.b.face([f.at(4, -4, 34), f.at(f.width - 4, -4, 34), f.at(f.width - 4, -12, 34.6), f.at(4, -12, 34.6)], solid(SLATE))
        if north:
            m = f.width / 2; f.box(m - 9, m + 9, 0, 2.2, pale, 9); f.box(m - 8, m + 8, 2.2, 5, pale, 5); f.arch(m, 4.6, 5, 14, solid(DARK), .1)
            for u in (m - 21, m - 11.5, m + 11.5, m + 21): f.box(u - 1.7, u + 1.7, 0, 3.2, pale, 5.4, 1.4); f.box(u - 1.3, u + 1.3, 3.2, 5.4, solid('dcd8cc'), 5, 1.8); f.box(u - .8, u + .8, 5.4, 7.4, solid('dcd8cc'), 4.2, 2.4)
    return b


def reserve():
    """Federal Reserve Bank: a Florentine palace of rough blocks, arches on the ground, small barred windows, a turret at the corner."""
    wall = lambda **k: stone('b3a892', '2f3437', deep=.6, **k); b = osm('Federal Reserve Bank of New York', [(13, wall(bay=8.6, floor=13, x=(.5, .5), y=(.2, .7))), (50.7, wall(bay=4.3, floor=4.7, x=(.34, .66), y=(.24, .74))), (400, wall(bay=3.1, floor=5.6, x=(.3, .7), y=(.18, .8)))], slope=solid('8f7a66')); dark = solid(DARK)
    for a, c, n in (((-65, -3.2), (52.7, -42.2), 13), ((55.2, -17.6), (-50.9, 41.5), 12)): f = Front(b, a, c); f.arches(n, .46, 2.2, 10.6, dark, 3, f.width - 3); f.cornice(13, .9, .5, solid('bcb19b')); f.cornice(49.6, 1.3, .9, solid('bcb19b'))
    return b


def trinity():
    """Trinity Church, brownstone, its spire once the highest point of the city."""
    wall, brown, dark = stone('8f7260', '2b2a2c', bay=5.2, floor=12, x=(.32, .68), y=(.18, .86), deep=.6), solid('8f7260'), solid('2b2a2c'); keep = lambda bl: [q for q in bl if q[0].area > 3]; b = osm('Trinity Church', wall, slope=solid('6d6e6c'), change=keep); x, y, a = 27.1, 2.5, -2.6
    spire(b, circle(x, y, 4.5, 8, 22.5), 41, 84.5, brown); b.box(x, y, .3, .3, 84, 87, brown, None)
    t = rect(x, y, 10.9, 10.9, a)
    for i, f in enumerate(fronts(b, t)):
        f.arch(f.width / 2, 3.4, 26, 38.5, dark, .1)
        if i == 1: f.arch(f.width / 2, 3.2, .3, 8, dark, 2.1); f.arch(f.width / 2, 4.6, 11, 19.5, dark, 1.2)
        f.panel([(f.width / 2 + 1.2 * np.cos(q), 23.4 + 1.2 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 9)[:-1]], solid('d8cfb4'), .12)
    return b


def st_pauls():
    """St. Paul's Chapel, stone of the island itself, 1766."""
    b = osm("St. Paul's Chapel", [(20.4, stone('9c8872', '3a3f42', bay=4.6, floor=10, x=(.32, .68), y=(.16, .82))), (400, stone('b89a72', '3a3f42', bay=5, floor=10, x=(.34, .66), y=(.2, .78)))], slope=solid('8a7f72'), change=lambda bl: [q for q in bl if q[0].area > 1.5]); f = Front(b, (22.2, -11.2), (23.2, 8.2)); f.columns(4, .8, f.width - .8, -.7, .5, 10, .62, solid('a08a70')); f.box(-.4, f.width + .4, 0, .6, solid('a08a70'), .4, -4); return b


def city_hall():
    """City Hall, 1812: two wings, a porch of columns, a cupola with Justice on top."""
    pale = solid('e9e5d8'); b = osm('City Hall', [(14, stone('e6e1d3', '3b4347', bay=3.5, floor=6.5, x=(.3, .7), y=(.16, .82))), (400, stone('e9e5d8', '4a5358', bay=2.8, floor=7, x=(.32, .68), y=(.14, .84)))], slope=solid('8e9791'), turn=-31.3, change=lambda bl: [q for q in bl if q[3] not in (36.6, 7.7)])
    f = Front(b, (-9.7, -11.4), (8.4, -12.1)); f.portico(8, 1, f.width - 1, 1.5, 7.9, .42, pale, 3.2, 1.2, 0, 5, solid(DARK)); f.arches(5, .56, 8.6, 13.2, solid(DARK)); f.cornice(13.2, .7, .6, pale)
    dome(b, -.3, -2.9, 2.2, 31, 2.4, solid('b9beb4'), 10, 3); b.box(-.3, -2.9, .7, .7, 33.4, 36.6, pale, None); return b


def tweed():
    """Tweed Courthouse: four Corinthian columns at the top of a great stair to Chambers Street."""
    pale = solid('e0dac9'); b = osm('Tweed Courthouse', stone('dcd6c5', '3a4146', bay=3.7, floor=5.6, x=(.28, .72), y=(.16, .8)), slope=solid('8b9396'), turn=-31.3); f = Front(b, (8.5, 27.9), (-8.8, 27.9))
    f.portico(4, 1.4, f.width - 1.4, 5.2, 18, .8, pale, 2.8, 2.6, 3.4, 8, solid(DARK), solid('cfc9b8')); f = Front(b, (-9, -28.4), (9.3, -28.4)); f.arches(3, .5, 1, 14, solid(DARK)); f.gable(-.4, f.width + .4, 17.2, 3.4, pale, .4, -5); return b


def surrogates():
    """Surrogate's Courthouse, Hall of Records: granite, eight columns to Chambers Street, a steep slate roof like a Paris town hall."""
    b = Building("Surrogate's Courthouse", -4582.2, -1822.6, -30.8); pale = solid('d6d2c6'); p = [(-29.5, -22.6), (-14.6, -22.6), (-14.6, -24.7), (13.6, -24.7), (13.6, -22.6), (29.4, -22.6), (29.4, 23.5), (14.7, 23.5), (14.7, 24.8), (-13.5, 24.8), (-13.5, 23.5), (-29.5, 23.5)]
    b.prism(p, 0, 13.5, stone('cbc7bb', bay=3.6, floor=6.7, x=(.28, .72), y=(.14, .8)), False); b.prism(p, 13.5, 37, stone('d3cfc3', bay=3.6, floor=5.9, x=(.3, .7), y=(.16, .78)), False); ledge(b, p, 12.8, .9, .6, pale); ledge(b, p, 35, 1.8, 1.4, pale)
    top = grown(p, -4.); b.loft([(36.9, grown(p, -.4)), (46.5, top)], stone('787f80', bay=3.6, floor=9.6, x=(.32, .68), y=(.12, .5), start=37)); b.flat(top, 46.5, None); f = Front(b, (-14.6, -24.7), (13.6, -24.7)); f.box(0, f.width, 13.6, 14.6, pale, 1.9)
    f.columns(8, 1.6, f.width - 1.6, .95, 14.6, 29.4, .8, pale); f.box(0, f.width, 29.4, 31.8, pale, 2); f.arches(3, .5, .3, 9, solid(DARK), 5, f.width - 5); return b


def county_court():
    """New York County Courthouse, 60 Centre Street: six sides around a round court, ten columns and a great pediment above the stairs to Foley Square."""
    pale = solid('d3cdbf'); wall = stone('cac3b3', bay=4.4, floor=6.4, x=(.3, .7), y=(.16, .8)); b = Building('New York County Courthouse', -4354.3, -1741.4, -42.2); p = [(-22.1, -42), (-19.4, -40.6), (26.8, -43.7), (28, -43.1), (54.2, -2.5), (33.3, 39.9), (32.1, 40.6), (-15.1, 43.7), (-41.8, 4.6), (-44.5, 3.3)]
    b.prism(p, 0, 39.8, wall, None); ledge(b, p, 28.2, 1.4, 1.1, pale); ledge(b, p, 38.7, 1.2, .7, pale); b.prism(circle(5.2, 0, 17.4, 20), 39.8, 44.5, wall, False); spire(b, circle(5.2, 0, 17.8, 20), 44.5, 49.6, solid('a9a99f'), point=.3)
    a, c = (-54.3, -6.8), (-36, -43.7); f = Front(b, a, c); inner = [(-50.2, -4.7), (-32, -41.6), (-24.1, -37.9), (-42.4, -.9)]; b.prism(inner, 0, 31.5, wall, None)
    f.box(-1, f.width + 1, 0, 6.2, pale, .6, -5); f.pane(1, f.width - 1, 6.2, 24, solid('8f897c'), -4.4)
    for i in range(6): f.box(1.5, f.width - 1.5, 0 if i == 0 else i * 1.03, (i + 1) * 1.03, pale, 10.4 - i * 1.6, .6)
    f.columns(10, 1.8, f.width - 1.8, -1.2, 6.2, 23.4, 1.05, pale); f.box(0, f.width, 23.4, 27.4, pale, .4, -5); f.gable(-.4, f.width + .4, 27.6, 6.2, pale, .4, -12, solid('beb8aa')); return b


def marshall():
    """Thurgood Marshall Courthouse: a tower on a temple, with a gilded pyramid."""
    pale, gold = solid('d9d1bf'), lit('gold leaf', 'd0a955', .8); low = stone('cfc7b5', bay=4.2, floor=6, x=(.3, .7), y=(.16, .8)); shaft = stone('d4ccba', bay=2.7, floor=3.9, x=(.3, .7), y=(.22, .8)); b = Building('Thurgood Marshall Courthouse', -4419.3, -1809.2, -53.7); x, y = -9.7, -13.7
    p = [(-36.4, -42.8), (-30.4, -43), (-30.5, -49.6), (-8.2, -58.9), (1.3, -30.2), (6.8, -30.2), (7, -16.2), (48.9, -4.9), (47.7, -.9), (49, 4), (54.9, 11.7), (55.1, 21.5), (50.1, 28.8), (41, 32.3), (39.9, 36.2), (37.3, 35.4), (36, 40.1), (-5.7, 28.4), (-6.1, 29.6), (-29.9, 22.9), (-30, 14.9), (-35.3, 15)]
    b.prism(p, 0, 30.4, low, None); ledge(b, p, 27.6, 1.6, 1.1, pale); b.prism(rect(x, y, 33, 32.6), 30.4, 112, shaft); b.prism(notched_(x, y, 30.4, 2), 112, 121, stone('d4ccba', bay=3.4, floor=9, x=(.28, .72), y=(.12, .82))); ledge(b, rect(x, y, 33, 32.6), 110.6, 1.6, .7, pale)
    b.prism(rect(x, y, 27.6, 27.6), 121, 141, stone('d9d1bf', bay=3.4, floor=20, x=(.26, .74), y=(.12, .8), night=.2)); ledge(b, rect(x, y, 27.6, 27.6), 140, 1.8, 1, pale); b.loft([(141.8, rect(x, y, 25.4, 25.4)), (171, rect(x, y, 3.6, 3.6))], gold); b.box(x, y, 3.2, 3.2, 171, 176, pale); spire(b, rect(x, y, 3.8, 3.8), 176, 180, gold)
    f = Front(b, (-36.4, -42.8), (-35.3, 15)); f = Front(b, (-35.3, 15), (-36.4, -42.8)); f.columns(10, 9, f.width - 9, 1.1, 5.2, 23.4, 1.05, pale); f.box(6, f.width - 6, 23.4, 27.4, pale, 2.5)
    for i in range(4): f.box(7, f.width - 7, i * 1.3, (i + 1) * 1.3, pale, 8 - i * 1.5)
    return b


def notched_(x, y, w, c): return notched(w, w, c) + (x, y)


def wall55():
    """55 Wall Street: two rows of twelve columns, one bank's above the other's."""
    pale = solid('b9b4a6'); b = city('55 Wall Street', 1000827, stone('b1ac9e', bay=4.7, floor=8, x=(.28, .72), y=(.14, .84)), turn=-25, least=3); f = Front(b, (30, 18.9), (-30.2, 26.3))
    for z0, z1 in ((3.4, 16.6), (20.4, 33.4)): f.columns(12, 8, f.width - 8, 1.1, z0, z1, .95, pale, cap=.1); f.box(5, f.width - 5, z1, z1 + 3.2, pale, 2.6)
    f.box(5, f.width - 5, 0, 3.4, pale, 2.6); f.box(5, f.width - 5, 19.8, 20.4, pale, 2.6); f.cornice(39, 1.2, 1, pale); return b


def park_row():
    """Park Row Building, 1899, the highest in the world for nine years: two towers with copper domes."""
    wall, mids = stone('d2c5ab', bay=2.6, floor=3.7, x=(.26, .74), y=(.2, .8)), [((-8.4, 25.1), 5.2), ((-24.2, 6.7), 5.2)]
    def look(z, n, c, low, high, area): return False if z > 112.6 else None if abs(n[2]) > .9 else wall
    b = modelled('Park Row Building', 1001249, look, GRID, 1.5, [112.6])
    for (x, y), r in mids: b.flat(circle(x, y, r, 12), 112.6, wall); ledge(b, circle(x, y, r, 12), 112, .9, .8, solid('d2c5ab')); dome(b, x, y, r * .92, 112.8, 5.4, solid('8b9c86'), 12, 4); b.box(x, y, .8, .8, 118, 121.5, solid('8b9c86'), None)
    return b


def liberty_tower():
    """Liberty Tower: white Gothic terra cotta with a steep green roof."""
    b, p = Building('Liberty Tower', -5016.8, -2348.7, -38.7), np.array([(-9.6, -14.1), (9.1, -12.5), (9.6, 14.2), (-9.6, 12.9)]); wall = stone('e3dcc8', bay=2.35, floor=3.75, x=(.24, .76), y=(.2, .8)); b.prism(p, 0, 14, stone('ddd6c2', bay=4.7, floor=7, x=(.18, .82), y=(.1, .84)), False); b.prism(p, 14, 100, wall, None); ledge(b, p, 97.6, 1.6, .8, solid('e3dcc8'))
    b.loft([(100, scaled(p, .95)), (117.8, scaled(p, .3, .62))], S('8fa798', bay=3.2, floor=7.6, x=(.36, .64), y=(.12, .5), start=100), solid('8fa798')); return b


def west90():
    """90 West Street: Gothic, by the architect of the Woolworth Building, with a copper mansard."""
    return city('90 West Street', 1001064, [(16, stone('cfc6b2', bay=3.8, floor=7.6, x=(.2, .8), y=(.08, .84))), (72, stone('d8ccb0', bay=2, floor=3.8, x=(.24, .76), y=(.2, .82))), (84.6, stone('cdb795', bay=4, floor=12.6, x=(.24, .76), y=(.1, .8), start=72)), (400, stone('7f9c8b', bay=4, floor=8.8, x=(.34, .66), y=(.16, .62), start=84.6))], roof=None, slope=solid('7f9c8b'))


def beekman():
    """The Beekman and Temple Court: a tower with two open pyramids above the red brick towers of 1883."""
    t = city('Temple Court (5 Beekman Street)', 1079072, [(8.4, stone('b9ab95', bay=3.6, floor=8.4, x=(.2, .8), y=(.1, .82))), (400, stone('97543f', '34383a', 'c2ab8a', bay=2.7, floor=4.2, x=(.28, .72), y=(.18, .8)))], turn=42.8, least=1.5)
    for x, y, w, d in ((18.1, 11.1, 8.7, 8.2), (18.5, -10.4, 7.7, 9.4)): b, q = t, rect(x, y, w, d); b.prism(q, 46.3, 48.6, stone('97543f', 'c2ab8a', bay=2.7, floor=2.3), None); ledge(b, q, 48.2, .7, .6, solid('c2ab8a')); spire(b, grown(q, -.3), 48.9, 59, solid('8a8f8a'))
    b, w = Building('The Beekman', -4829.3, -2108.3, 42.8), [(-7.4, -15.5), (8.2, -15.5), (8.2, 14.8), (-8.2, 15.5)]; skin = S('a5907b', '56666e', bay=3.3, floor=3.45, x=(.14, .86), y=(.12, .88), gloss=.85, vary=.4, deep=.3); b.prism(w, 0, 181.5, skin)
    bars = solid('8d7a66', night=.9)
    for y in (-7.8, 7.6):   # the pyramids are frames of bars, lit at night
        q = rect(.2, y, 13.6, 13.4); tip = np.array([.2, y, 208]); b.prism(rect(.2, y, 6.6, 6.6), 181.5, 188, solid('8d7a66'))
        for x_, y_ in q: b.beam((x_, y_, 181.5), tip, .8, bars)
        for z in (188.5, 195.5):
            k = 1 - (z - 181.5) / 26.5; r = scaled(q, k)
            for i in range(4): b.beam((*r[i], z), (*r[(i + 1) % 4], z), .5, bars)
    return [t, b]


def new_towers():
    """Glass towers finished after the city's model was made. The outline is the city's; how they step and flare is by eye."""
    out = []; b = Building('111 Murray Street', -5299.9, -1616.1, -28); p = np.array([(-13.4, -12.4), (-15.9, .1), (-15.5, 13.9), (7.9, 15.8), (9.5, 11.2), (14.8, 10.4), (16.3, 8.2), (16.2, .3), (15.5, -7.3), (14, -10.2), (13.3, -15.1), (-6.8, -15.7), (-11.3, -14.4)][::-1])   # a tall vase, wider towards the top
    b.loft([(z, scaled(p, k)) for z, k in ((0, .93), (22, .87), (140, .865), (176, .885), (204, .925), (226, .975), (241.4, 1.03))], glazed('b5c5cd', '7f9cab', '93adba', bay=1.6, floor=3.45, y=(.08, 1), shine=.5, vary=.2), None); out.append(b)
    b = Building('25 Park Row', -4846.5, -2077.5, 18.9); w = stone('ddd6c6', '4b5a62', 'a58d73', bay=3.4, floor=3.5, x=(.17, .83), y=(.18, .92), deep=.5); q = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]   # the steps are a guess from photographs
    b.prism([(-22.3, -21.4), (-6.9, -17.7), (22.3, -4.9), (22.3, 21.3), (-22.2, 21.3)], 0, 27, stone('d5cdbc', '4b5a62', 'a58d73', bay=5, floor=6.4, x=(.14, .86), y=(.1, .88)))
    for z0, z1, r in ((27, 108, q(-20, 20, -2, 19.5)), (108, 150, q(-16.6, 16.6, -1, 18.6)), (150, 178, q(-13, 13, 0, 17.6)), (178, 196, q(-9.6, 9.6, 1.2, 16.4)), (196, 204, q(-6.4, 6.4, 3, 14.6))): b.prism(r, z0, z1, w); ledge(b, r, z1 - .7, .8, .35, solid('ddd6c6'))
    out.append(b); b = Building('19 Dutch', -4847.3, -2240.6, -35); p = [(-16, -13.1), (15.3, -13.1), (16.1, 13.2), (-14.8, 12.5)]; b.prism(p, 0, 34, glazed('8d989e', '53656f', bay=1.5, floor=4.2)); b.prism(scaled(p, .97), 34, 221.6, glazed('c3ccd0', '7d95a2', '9fb0b8', bay=1.5, floor=3.25, x=(.1, .9), y=(.08, 1), vary=.3)); out.append(b)
    b = Building('161 Maiden Lane', -4626.6, -2719.9, 42.3); p = [(-6.7, -15.6), (7.7, -16.2), (7.7, 15.8), (-7.8, 16.2)]; b.prism(p, 0, 172, glazed('8fa3ae', '5d7787', '748a97', bay=1.5, floor=3.35, y=(.06, 1), vary=.35)); b.prism(p, 172, 204, S('9b9992', '4b4c4b', bay=4.6, floor=3.35, kind='bands', x=(.03, .97), y=(.12, .98), gloss=0, deep=1.6)); out.append(b)   # stands unfinished; where the glass ends is a guess
    b = Building('45 Park Place', -5052, -1808, -30.7); w = glazed('a9b4ba', '6e8793', '8d9da5', bay=2.2, floor=4.1, x=(.05, .95), y=(.08, .97), vary=.3)
    for z0, z1, r in ((0, 72, q(-13, 13, -9.8, 9.8)), (72, 132, q(-12, 13, -9.8, 9.8)), (132, 176, q(-12, 11.6, -9.8, 9.2)), (176, 203, q(-9.6, 11.6, -8.4, 9.2))): b.prism(r, z0, z1, w)
    out.append(b); b = Building('8 Carlisle Street', -5398.7, -2355.8, -19.3); w = glazed('b4bcc0', '6f8794', '93a1a8', bay=2.9, floor=3.2, x=(.09, .91), y=(.1, .97), vary=.3); p = np.array([(-13.3, -20.2), (10.7, -19.8), (11.1, -12.9), (14.4, -13.2), (14.3, -3.5), (11.2, -3.1), (14.4, 15.4), (-11.2, 20.3), (-11.2, 9.3), (-14.4, 9.3)])
    for z0, z1, k in ((0, 214, (1, 1)), (214, 224, (.86, .9)), (224, 232, (.72, .78)), (232, 239.3, (.56, .62))): b.prism(scaled(p, *k), z0, z1, w)
    out.append(b); return out


def civic():
    """The ones whose shape is drawn on OpenStreetMap or in the city's model already."""
    out = []; add = out.append; cap = solid('d6cfbd')
    add(osm('Manhattan Criminal Courthouse', [(10, stone('9d978a', bay=4, floor=10, x=(.3, .7), y=(.1, .8))), (400, stone('cdc6b4', '383f43', '8f8a7e', bay=2.7, floor=3.9, x=(.3, .72), y=(.2, .84), deep=.5))]))
    add(osm('One Police Plaza', S('8d6354', '262b2e', '7f584a', bay=3.3, floor=4.4, x=(.18, .82), y=(.22, .78), gloss=.6, vary=.4, deep=.9)))
    add(osm('Chatham Towers', S('b2a893', '39424a', 'a1977f', bay=3.7, floor=2.85, x=(.24, .7), y=(.24, .86), gloss=.6, vary=.6, deep=.9)))
    add(osm('Chatham Green', S('b08d72', '4a5054', '9f7c62', bay=3.4, floor=2.75, kind='bands', x=(.08, .92), y=(.36, .9), gloss=.4, vary=.7, deep=.8)))
    b = osm('111 Broadway (Trinity Building)', [(20, stone('cbc3b0', bay=3.6, floor=10, x=(.22, .78), y=(.06, .86))), (400, stone('d2cab7', bay=2.4, floor=3.85, x=(.26, .74)))], slope=solid('8d9a88')); add(b)
    add(osm('1 Broadway (International Mercantile Marine)', [(10, stone('d8d1bf', bay=4.4, floor=10, x=(.24, .76), y=(.1, .8))), (400, stone('dcd5c3', bay=2.9, floor=4))], slope=solid('7f8a82')))
    b = osm('Home Life Insurance Building', [(400, stone('dfd9c6', bay=2.5, floor=4.1, x=(.26, .74)))], slope=solid('7d8a80')); f = Front(b, (-15.3, -7.3), (-14.9, 8.5)); add(b)   # the colour of its pyramid is a guess
    tiers = [(z, stone('d8d3c5', '2f3538', bay=4.5, floor=12.6, x=(.2, .8), y=(.1, .82), deep=1.1, start=14)) for z in (113,)]; b = osm('195 Broadway', [(14, stone('d3cebf', '2f3538', bay=4.5, floor=14, x=(.2, .8), y=(.06, .8), deep=1.2)), *tiers, (400, stone('b9b4a6', bay=4.5, floor=6))], slope=solid('b7a77e'))   # eight layers of columns, three floors each
    p = [(-43, -22.1), (41.4, -24.8), (43, 22.2), (-18.8, 24.1), (-19.6, -.1), (-42.2, .7)]
    for i in range(8): ledge(b, p, 13.2 + 12.6 * i, .9, .55, cap)
    add(b)
    for n in ('Independence Plaza North', 'Independence Plaza II'): add(osm(n, S('927d6d', '424b50', 'a89a88', bay=3.6, floor=2.75, x=(.16, .84), y=(.3, .86), gloss=.6, vary=.7, deep=.4)))
    add(osm('Fiterman Hall', S('7d5146', '4d5f69', '8c5f52', bay=2.9, floor=4.5, x=(.16, .84), y=(.12, .9), gloss=.8, vary=.35)))
    add(osm('200 Rector Place', S('b89a80', '434d52', 'cbb79e', bay=2.9, floor=2.8, x=(.18, .82), y=(.28, .86), gloss=.6, vary=.6)))
    add(osm('Tribeca Pointe', S('b38c70', '434d52', 'c9b294', bay=2.9, floor=2.8, x=(.18, .82), y=(.28, .86), gloss=.6, vary=.6)))
    add(city('Potter Building', 1001355, [(9, stone('6f5a50', '2d3235', bay=3.2, floor=4.5, x=(.16, .84), y=(.1, .82))), (400, stone('8f4f3e', '2f3437', 'a9674f', bay=1.9, floor=3.9, x=(.28, .72), y=(.18, .8), every=3, thick=.24, deep=.6))], least=1.5))
    add(city('41 Park Row (New York Times)', 1001356, [(14, stone('a8a194', bay=4.4, floor=7, x=(.2, .8), y=(.08, .82))), (400, stone('c5bba6', bay=2.2, floor=4.2, x=(.26, .74), y=(.16, .82), every=3, thick=.22, deep=.5))], slope=solid('8d9088')))
    b = city('150 Nassau Street (American Tract Society)', 1087756, [(18, stone('a9a398', bay=3, floor=4.5, x=(.28, .72), y=(.14, .78))), (72, stone('bfa88a', bay=2.3, floor=3.9)), (400, stone('c3b195', bay=4.6, floor=16, x=(.24, .76), y=(.08, .8), start=72))], slope=solid('8a8d85')); add(b)
    b = city('Broadway-Chambers Building', 1001635, [(13, stone('cdb7a8', bay=4.2, floor=6.5, x=(.24, .76), y=(.1, .8))), (51.5, stone('985f4d', '34393b', bay=2.4, floor=3.8)), (400, stone('d5c4a0', bay=4.2, floor=13, x=(.26, .74), y=(.08, .78), start=51.5))]); add(b)
    add(city('Emigrant Savings Bank (51 Chambers Street)', 1079216, stone('cfc8b7', bay=2.8, floor=4, x=(.26, .74)), least=1))
    add(city('1 Wall Street Court (Cocoa Exchange)', 1000835, [(13, stone('cfc6b2', bay=3.4, floor=6.5, x=(.22, .78), y=(.1, .82))), (52, stone('c0a27e', bay=2.2, floor=3.8)), (400, stone('cdb999', '3a4144', '9c7a5c', bay=2.2, floor=3.8))], least=1))
    return out


def small():
    out = []; b = Building("Delmonico's (56 Beaver Street)", -5099.3, -2780.9, -39.4); brick, pale = stone('b08a69', '34383a', 'c9b291', bay=2.5, floor=4.1, x=(.26, .74), y=(.16, .82)), solid('a98d78'); p = [(8.6, -20.9), (9.6, -8.9), (7.6, 17.9), (6.2, 20.3), (3.5, 21), (1.4, 19.9), (-9.7, 7.8), (-.9, 1.3), (-3, -7.6), (-7.2, -6.7), (-9.7, -15.5)]
    b.prism(p, 0, 8.4, stone('a2826d', '34383a', bay=3.4, floor=8.4, x=(.2, .8), y=(.1, .8)), False); b.prism(p, 8.4, 33.6, brick); ledge(b, p, 8, .9, .5, pale); ledge(b, p, 32, 1.4, 1, pale); f = Front(b, (7.6, 17.9), (1.4, 19.9)); f.portico(2, .8, f.width - .8, .8, 7.2, .5, solid('e6e1d5'), 2.6, 1.3, 0, 1.4, solid(DARK)); b.prism(circle(4.4, 18.2, 3.2, 10), 33.6, 37, brick, False); dome(b, 4.4, 18.2, 3.4, 37, 2.6, pale, 10, 3); out.append(b)
    b = Building('Museum of Jewish Heritage', -5807.4, -2660.8, GRID); wall, step = S('b9b2a5', bay=1.8, floor=1.1, x=(.012, .988), y=(.03, .97), glass='c0b9ac', gloss=.1, vary=.2), S('a9aeae', '8b9192', bay=40, floor=.55, kind='bands', x=(0, 1), y=(.3, .9), gloss=.4, vary=.1, shine=.2)   # six sides and six steps, for the star and the six million
    h = lambda r: [(-14.9 + r * np.cos(t), 19.3 + r * np.sin(t)) for t in np.radians(np.arange(30, 390, 60))]
    for (z0, z1), r in zip(((0, 13.6), (13.6, 15.9), (15.9, 18.1), (18.1, 20.4), (20.4, 22.8), (22.8, 25.8)), (18.9, 16.5, 13.9, 11, 8, 5.5)): b.prism(h(r), z0, z1, step if z0 else wall, solid('a9aeae') if z0 else solid('b9b2a5'))
    b.prism([(1.6, 28.6), (1.6, 9.3), (11.4, -1.6), (7.7, -18.7), (1.8, -38), (26.5, -31.6), (30.6, .6), (32.1, 37.7), (9, 37.3), (2.7, 32.6)], 0, 20.2, S('b9b2a5', '5d6d74', bay=3.6, floor=5, x=(.3, .7), y=(.14, .8), gloss=.7)); out.append(b)
    b = Building('Castle Clinton', -5640.7, -2947.4, GRID); q, wall = 28, stone('9c6f5c', bay=6, floor=8, x=(.44, .56), y=(.4, .62)); o, i = circle(0, 0, 30.4, q), circle(0, 0, 18.9, q); b.prism(o, 0, 7.8, wall, False)
    for k in range(q): j = (k + 1) % q; b.wall(i[j], i[k], 0, 5, wall); b.face([(*o[k], 7.8), (*o[j], 7.8), (*o[j] * .955, 7.8), (*o[k] * .955, 7.8)], solid('9c6f5c')); b.wall(o[j] * .955, o[k] * .955, 5, 7.8, solid('9c6f5c')); b.face([(*o[k] * .955, 5), (*o[j] * .955, 5), (*i[j], 5), (*i[k], 5)], solid('77716a'))
    out.append(b)
    b = Building('Perelman Performing Arts Center', -5260.7, -1928.5, -13.3); p = [(-25.6, -24.4), (25.7, -24.5), (25.7, 24.5), (-25.6, 24.4)]; b.prism(scaled(p, .9), 0, 6.6, glazed('4a4f52', '2f373c', bay=2.4, floor=6.6, night=.3), False); b.flat(p, 6.6, solid('b9ae9a')); b.prism(p, 6.6, 42.7, S('d5cab6', 'c4b69c', bay=1.53, floor=.91, x=(.015, .985), y=(.025, .975), gloss=.12, vary=.5, night=.75)); out.append(b)   # marble so thin that light shines through at night
    b = Building('9/11 Memorial Museum', -5301.2, -2053.1, -16.6); p = np.array([(-29.7, -6.3), (-5.8, -12.2), (29.7, -18.1), (29.7, 18.1), (-4.6, 8.7), (-24.2, 7.7)]); h = [16, 18, 23.8, 23.8, 13, 12]; skin = S('b3b8b9', '7f8a90', bay=30, floor=1.1, kind='bands', x=(0, 1), y=(.5, .92), shine=.45, gloss=.7, vary=.1)
    for k in range(6): j = (k + 1) % 6; b.face([(*p[k], 0), (*p[j], 0), (*p[j], h[j]), (*p[k], h[k])], glazed('9aa7ad', '677d89', bay=2.2, floor=2.6) if k in (3, 4) else skin)
    for t in ((0, 1, 5), (1, 4, 5), (1, 3, 4), (1, 2, 3)): b.face([(*p[k], h[k]) for k in t], solid('a4abad', shine=.3))
    out.append(b); return out


def buildings():
    return [exchange(), federal_hall(), custom_house(), reserve(), trinity(), st_pauls(), city_hall(), tweed(), surrogates(), county_court(), marshall(), wall55(), park_row(), liberty_tower(), west90(), *beekman(), *new_towers(), *civic(), *small()]
