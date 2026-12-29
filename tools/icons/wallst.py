"""The special buildings around Wall Street, City Hall and Foley Square: temples, courthouses, churches, and new towers whose shape the city's model of 2014 doesn't know.

Outlines and heights are from the city's footprints and 3-D model or OpenStreetMap (parts-lower.json). Columns, pediments, arches, cornices and domes are drawn by hand after photographs and published descriptions:
their number and place are right, their sizes are by eye. Every colour is by eye. A plain guess says so.

Woolworth, City Hall, the Stock Exchange, the Custom House, the Municipal Building and Trinity Church are drawn from close by in site/js/famous-*.js, which counts on their shapes elsewhere: they are left out here.
"""
import numpy as np

from kit import Building, ccw, circle, modelled, notched, rect, style
from lower import GRID, WALL, S, city, glazed, osm, solid, stone, tone
from ornament import Front, dome, finished, grown, lean, ledge, spire

DARK, BRONZE, SLATE, COPPER = '2b3237', '6a5a44', '767c7d', '93ab9b'


def lit(name, colour, night=.35): return style('wallst ' + name, tone(colour, WALL), kind='solid', shine=.35, night=night)


def scaled(p, sx, sy=None, at=None): p = np.asarray(p, float); m = p.mean(0) if at is None else np.array(at, float); return m + (p - m) * (sx, sx if sy is None else sy)


def federal_hall():
    """A Doric temple of marble, eight columns at each end, with George Washington on the steps to Wall Street.

    Sizes from the measured drawings of 1940. The close-up model in site/js/famous-downtown.js takes its place by name, so the two must line up."""
    b, pale, w = Building('Federal Hall', -5089.77, -2516.85, -36.42), solid('c5bfb1'), 26.9; b.prism(rect(0, 0, 27.4, 55.2), 0, 3.5, pale); b.prism(rect(0, 0, 25, 47.4), 3.5, 13.28, stone('c5bfb1', bay=4.74, floor=9.78, x=(.32, .68), y=(.2, .78), start=3.5), False); b.prism(rect(0, 0, w, 54.4), 13.28, 16.6, pale, False, pale)
    for y in (-26, 26):
        for x in (1.82, 5.46, 9.1, 12.74): [b.loft([(3.5, circle(u, y, .86, 8)), (13.28, circle(u, y, .66, 8))], pale) for u in (-x, x)]
        b.face([(-w / 2, y * 27.2 / 26, 16.6), (w / 2, y * 27.2 / 26, 16.6), (0, y * 27.2 / 26, 20.5)], pale)
    for x in (-w / 2, w / 2): b.face([(x, -27.2, 16.6), (x, 27.2, 16.6), (0, 27.2, 20.5), (0, -27.2, 20.5)], solid('8d9490'))
    for i in range(5): b.box(0, -27.6 - (5 - i) / 2, 24, 5 - i, .7 * i, .7 * (i + 1), pale, pale)
    b.box(0, -30, 2.2, 2.4, 0, 4.6, pale, pale); b.box(0, -30, .95, .9, 4.6, 8, solid(BRONZE)); return b


def reserve():
    """Federal Reserve Bank: a Florentine palace of rough blocks, arches on the ground, small barred windows, a turret at the corner."""
    wall = lambda **k: stone('b3a892', '2f3437', deep=.6, **k); b = osm('Federal Reserve Bank of New York', [(13, wall(bay=8.6, floor=13, x=(.5, .5), y=(.2, .7))), (50.7, wall(bay=4.3, floor=4.7, x=(.34, .66), y=(.24, .74))), (400, wall(bay=3.1, floor=5.6, x=(.3, .7), y=(.18, .8)))], slope=solid('8f7a66')); dark = solid(DARK)
    for a, c, n in (((-65, -3.2), (52.7, -42.2), 13), ((55.2, -17.6), (-50.9, 41.5), 12)): f = Front(b, a, c); f.arches(n, .46, 2.2, 10.6, dark, 3, f.width - 3); f.cornice(13, .9, .5, solid('bcb19b')); f.cornice(49.6, 1.3, .9, solid('bcb19b'))
    return b


def st_pauls():
    """St. Paul's Chapel, stone of the island itself, 1766."""
    b = osm("St. Paul's Chapel", [(20.4, stone('9c8872', '3a3f42', bay=4.6, floor=10, x=(.32, .68), y=(.16, .82))), (400, stone('b89a72', '3a3f42', bay=5, floor=10, x=(.34, .66), y=(.2, .78)))], slope=solid('8a7f72'), change=lambda bl: [q for q in bl if q[0].area > 1.5]); f = Front(b, (22.2, -11.2), (23.2, 8.2)); f.columns(4, .8, f.width - .8, -.7, .5, 10, .62, solid('a08a70')); f.box(-.4, f.width + .4, 0, .6, solid('a08a70'), .4, -4); return b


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
    pale = solid('d3cdbf'); wall = stone('cac3b3', bay=4.4, floor=6.4, x=(.3, .7), y=(.16, .8)); court = stone('beb7a7', bay=3.6, floor=4.6, x=(.3, .7), y=(.24, .78)); b = Building('New York County Courthouse', -4354.3, -1741.4, -42.2); p = [(-22.1, -42), (-19.4, -40.6), (26.8, -43.7), (28, -43.1), (54.2, -2.5), (33.3, 39.9), (32.1, 40.6), (-15.1, 43.7), (-41.8, 4.6), (-44.5, 3.3)]
    six = [(-20.7, -42), (27.4, -43.7), (54.6, -2.5), (32.7, 40.6), (-15.5, 43.7), (-43.2, 4)]; a, c, d, e = (grown(six, -v) for v in (4.6, 11, 11.1, 16.5))   # six courts around a drum that is open above its dome: from the laser scan of 2017, like the heights
    b.prism(p, 0, 39.4, wall, False); b.flat(ccw(p), 39.4, None, [c]); b.prism(c, 31, 39.4, court, False); b.flat(d, 31, None, [e]); b.prism(e, 0, 31, court, False); b.flat(e, 1); ledge(b, p, 28.2, 1.4, 1.1, pale); ledge(b, p, 38.3, 1.2, .7, pale)
    for i in (1, 2, 4, 5): j = (i + 1) % 6; b.prism([a[i], a[j], c[j], c[i]], 39.4, 44, wall)
    m = np.array([6.3, .6]); drum, eye = circle(*m, 17.4, 20), circle(*m, 8.2, 20); b.prism(drum, 1, 40.6, court, False); b.flat(drum, 40.6, None, [eye]); b.prism(eye, 19, 40.6, pale, False); b.flat(eye, 19); spire(b, circle(*m, 7.6, 12), 19, 28, solid('a9a99f'), point=.2)
    for i in range(6): q = (e[i] + e[(i + 1) % 6]) / 2; u = (q - m) / np.hypot(*(q - m)); n = np.array([-u[1], u[0]]) * 3; f = m + u * 16.6; q = q + u; b.prism([f - n, q - n, q + n, f + n], 1, 39 if i in (2, 5) else 31, court)
    a, c = (-54.3, -6.8), (-36, -43.7); f = Front(b, a, c); inner = [(-50.2, -4.7), (-32, -41.6), (-24.1, -37.9), (-42.4, -.9)]; b.prism(inner, 0, 31.5, wall, None)
    f.box(-1, f.width + 1, 0, 6.2, pale, .6, -5); f.pane(1, f.width - 1, 6.2, 24, solid('8f897c'), -4.4)
    for i in range(6): f.box(1.5, f.width - 1.5, 0 if i == 0 else i * 1.03, (i + 1) * 1.03, pale, 10.4 - i * 1.6, .6)
    f.columns(10, 1.8, f.width - 1.8, -1.2, 6.2, 23.4, 1.05, pale); f.box(0, f.width, 23.4, 27.4, pale, .4, -5); f.gable(-.4, f.width + .4, 27.6, 6.2, pale, .4, -12, solid('beb8aa')); return b


def police():
    """One Police Plaza: a cube of brick with a machine floor on top, over halls of different heights; those are from the laser scan of 2017."""
    wall = S('8d6354', '262b2e', '7f584a', bay=3.3, floor=4.4, x=(.18, .82), y=(.22, .78), gloss=.6, vary=.4, deep=.9); brick = solid('8a6152'); b = Building('One Police Plaza', -4379.7, -1977.4, -29.24)
    for p, z in (([(-20.8, 39.4), (36.3, 37.1), (35.3, -20.3), (-22.3, -18.2)], 64.4), ([(-21, 34.7), (-21.5, 4.8), (-35.5, 5.2), (-34.5, 35.1)], 12.6), ([(3.3, 61), (32.5, 60.2), (31.8, 36), (2.6, 37)], 17), ([(32.5, 60.2), (21.7, 60.5), (21.9, 68.3), (41.9, 67.7), (40.5, 23.5), (35.8, 23.6), (36.2, 36), (31.8, 36.2)], 6), ([(35.8, 23.6), (67.9, 22.7), (67, -6.7), (49, -6.1), (49.6, 13.6), (35.6, 14)], 9.4),
                 ([(35.6, 14), (49.6, 13.6), (48.7, -15.8), (35.2, -15.4)], 20.6), ([(-17.4, -26.2), (-17.4, -20.7), (2.4, -21.3), (2.4, -18.9), (12, -19.5), (11, -51.2), (-17.8, -50.6)], 17.4),
                 ([(-17.8, -50.6), (1.9, -50.9), (1.7, -55.5), (-7.8, -55.2), (-8, -59.2), (-35.8, -58.4), (-35.7, -53.7), (-44.6, -53.4), (-44.4, -48.7), (-55, -48.5), (-53.8, -10.4), (-43.1, -10.7), (-43.5, -25.4), (-40.1, -25.5), (-39.9, -19.4), (-20.8, -20), (-21.1, -26.1), (-17.4, -26.2)], 8.8)): b.prism(p, 0, z, wall)
    b.prism([(-8, 24.7), (22.5, 23.6), (21.6, -5.6), (-8.8, -4.6)], 64.4, 68.4, brick); b.prism([(-14, -6), (8.5, -6.8), (8.2, -14.4), (-14.2, -13.6)], 64.4, 67.2, brick); return b


def marshall():
    """Thurgood Marshall Courthouse: a tower on a temple, with a gilded pyramid."""
    pale, gold = solid('d9d1bf'), lit('gold leaf', 'd0a955', .4); low = stone('cfc7b5', bay=4.2, floor=6, x=(.3, .7), y=(.16, .8)); shaft = stone('d4ccba', bay=2.7, floor=3.9, x=(.3, .7), y=(.22, .8)); b = Building('Thurgood Marshall Courthouse', -4419.3, -1809.2, -53.7); x, y = -9.7, -13.7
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
    add(police())
    add(osm('Chatham Towers', S('b2a893', '39424a', 'a1977f', bay=3.7, floor=2.85, x=(.24, .7), y=(.24, .86), gloss=.6, vary=.6, deep=.9)))
    add(osm('Chatham Green', S('b08d72', '4a5054', '9f7c62', bay=3.4, floor=2.75, kind='bands', x=(.08, .92), y=(.36, .9), gloss=.4, vary=.7, deep=.8)))
    b = osm('111 Broadway (Trinity Building)', [(20, stone('cbc3b0', bay=3.6, floor=10, x=(.22, .78), y=(.06, .86))), (400, stone('d2cab7', bay=2.4, floor=3.85, x=(.26, .74)))], slope=solid('8d9a88')); add(b)
    add(osm('1 Broadway (International Mercantile Marine)', [(10, stone('d8d1bf', bay=4.4, floor=10, x=(.24, .76), y=(.1, .8))), (400, stone('dcd5c3', bay=2.9, floor=4))], slope=solid('7f8a82')))
    b = osm('Home Life Insurance Building', [(400, stone('dfd9c6', bay=2.5, floor=4.1, x=(.26, .74)))], slope=solid('7d8a80')); add(b)   # the colour of its pyramid is a guess
    tiers = [(z, stone('d8d3c5', '2f3538', bay=4.5, floor=12.6, x=(.2, .8), y=(.1, .82), deep=1.1, start=14)) for z in (113,)]; b = osm('195 Broadway', [(14, stone('d3cebf', '2f3538', bay=4.5, floor=14, x=(.2, .8), y=(.06, .8), deep=1.2)), *tiers, (400, stone('b9b4a6', bay=4.5, floor=6))], slope=solid('b7a77e'))   # eight layers of columns, three floors each
    p = [(-43, -22.1), (41.4, -24.8), (43, 22.2), (-18.8, 24.1), (-19.6, -.1), (-42.2, .7)]
    for i in range(8): ledge(b, p, 13.2 + 12.6 * i, .9, .55, cap)
    add(b)
    for n in ('Independence Plaza North', 'Independence Plaza II'): add(osm(n, S('927d6d', '424b50', 'a89a88', bay=3.6, floor=2.75, x=(.16, .84), y=(.3, .86), gloss=.6, vary=.7, deep=.4)))
    add(osm('Fiterman Hall', S('7d5146', '4d5f69', '8c5f52', bay=2.9, floor=4.5, x=(.16, .84), y=(.12, .9), gloss=.8, vary=.35)))
    # the steps of its crown and its heights are from the laser scan of 2017
    w = S('b89a80', '434d52', 'cbb79e', bay=2.9, floor=2.8, x=(.18, .82), y=(.28, .86), gloss=.6, vary=.6); b = osm('200 Rector Place', w); b.faces = [(i, np.c_[p[:, :2], np.interp(p[:, 2], (0, 8, 31.1, 134.2), (0, 8, 26.5, 115))]) for i, p in b.faces]
    for x0, y0, x1, y1, low, top in ((-2, -25.8, 24.5, 3.2, 115, 122.6), (.5, -18.8, 22, -3.8, 122.6, 129), (4.5, -18.8, 17.5, -3.8, 129, 134)): b.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], low, top, w)
    add(b)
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
    b = Building('Castle Clinton', -5640.7, -2947.4, GRID); q, wall = 28, solid('8f6a5a'); o, i = circle(0, 0, 30.4, q), circle(0, 0, 18.9, q); b.prism(o, 0, 7.8, wall, False)   # one tone all round: as a wall with bays every side of the ring got a tone of its own, in stripes
    for k in range(q): j = (k + 1) % q; m, d = (o[k] + o[j]) / 2 * 1.003, (o[j] - o[k]) / np.hypot(*(o[j] - o[k])); b.wall(m - d * .55, m + d * .55, 3.3, 4.9, solid('2b2623'))   # a gun port in each side
    for k in range(q): j = (k + 1) % q; b.wall(i[j], i[k], 0, 5, wall); b.face([(*o[k], 7.8), (*o[j], 7.8), (*o[j] * .955, 7.8), (*o[k] * .955, 7.8)], solid('9c6f5c')); b.wall(o[j] * .955, o[k] * .955, 5, 7.8, solid('9c6f5c')); b.face([(*o[k] * .955, 5), (*o[j] * .955, 5), (*i[j], 5), (*i[k], 5)], solid('77716a'))
    out.append(b)
    b = Building('Perelman Performing Arts Center', -5260.7, -1928.5, -13.3); p = [(-25.6, -24.4), (25.7, -24.5), (25.7, 24.5), (-25.6, 24.4)]; b.prism(scaled(p, .9), 0, 6.6, glazed('4a4f52', '2f373c', bay=2.4, floor=6.6, night=.3), False); b.flat(p, 6.6, solid('b9ae9a')); b.prism(p, 6.6, 42.7, S('d5cab6', 'c4b69c', bay=1.53, floor=.91, x=(.015, .985), y=(.025, .975), gloss=.12, vary=.5, night=.75)); out.append(b)   # marble so thin that light shines through at night
    b = Building('9/11 Memorial Museum', -5301.2, -2053.1, -16.6); p = np.array([(-29.7, -6.3), (-5.8, -12.2), (29.7, -18.1), (29.7, 18.1), (-4.6, 8.7), (-24.2, 7.7)]); h = [16, 18, 23.8, 23.8, 13, 12]; skin = S('b3b8b9', '7f8a90', bay=30, floor=1.1, kind='bands', x=(0, 1), y=(.5, .92), shine=.45, gloss=.7, vary=.1)
    for k in range(6): j = (k + 1) % 6; b.face([(*p[k], 0), (*p[j], 0), (*p[j], h[j]), (*p[k], h[k])], glazed('9aa7ad', '677d89', bay=2.2, floor=2.6) if k in (3, 4) else skin)
    for t in ((0, 1, 5), (1, 4, 5), (1, 3, 4), (1, 2, 3)): b.face([(*p[k], h[k]) for k in t], solid('a4abad', shine=.3))
    out.append(b); return out


def ferries():
    """The two ferry houses at the foot of Whitehall Street, which the city's model leaves out. Outlines from the city and OpenStreetMap, the ferry hall's 23 m of glass and the number of bays from descriptions; heights within the walls are by eye."""
    b = Building('Whitehall Terminal (Staten Island Ferry)', -5329.3, -3180.3, 7.4); pale, clear = solid('b9c0c0', shine=.2), glazed('b7c6c9', '7f9aa2', bay=2.8, floor=4.6, y=(.05, .97), shine=.5, night=.5)
    b.prism([(-44.7, -71.1), (-50.4, -71), (-50.6, -85.7), (4.1, -87.1), (50.8, -79.7), (46.1, -55), (40, -56), (31.5, -30), (-43.3, -30)], 0, 15, S('a9b2b3', '5c7078', bay=4.2, floor=7.5, x=(.06, .94), y=(.36, .9), gloss=.9, night=.3))
    hall = [(31.5, -30), (20.7, 2.9), (-22, 13.1), (-38.8, -8.9), (-43.3, -30)]; b.prism(hall, 0, 23.4, clear, False); b.prism(grown(hall, 1.6), 23.4, 24.6, pale, None, pale); b.prism(grown(hall, -9), 24.6, 27.7, pale)
    b.prism([(38, -29.1), (23.8, 11.8), (23.4, 26.5), (20.8, 30.9), (11.7, 34), (5, 30.1), (7.5, 26.5), (13.3, 29.1), (18.3, 25.6), (17.5, 20.8), (12.1, 16.4), (-12, 20.2), (-16.5, 23), (-16.8, 27.8), (-6.7, 40.7), (-6.7, 54.5), (-38.3, 92.6), (-42.2, 89.1), (-15.1, 58.4), (-10.5, 48.6), (-14, 38.1), (-50.2, -.1), (-42.9, -29.1), (-38.9, -8.9), (-22, 13.1), (20.7, 2.9), (31.5, -30)], 4.5, 5, pale, pale, pale)   # the long roof that leads to the square and the bus stops
    out = [b]; b = Building('Battery Maritime Building', -5213.7, -3213.2, 16.5); sage, cream, dark = solid('a3b09b'), solid('d3cda9'), solid('39474a'); wall = S('a3b09b', '46565a', bay=4, floor=5.2, x=(.24, .76), y=(.2, .82), deep=.3)
    b.prism([(-39, -5), (40.6, -5), (40.6, 31), (-41.2, 31), (-41.2, 21.5), (-39, 21.5)], 0, 16.4, wall); b.prism([(-48.6, -30), (48.5, -30), (48.5, -12.6), (40.7, -12.6), (40.7, -5), (-45.7, -5), (-45.7, -11.5), (-48.6, -11.5)], 0, 21.6, wall)
    f = Front(b, (40.6, 31), (-41.2, 31)); w = f.width   # to the street: a deep porch on tall iron columns above five wide doorways
    f.pane(4, w - 4, 7.4, 14, dark); f.panes(5, .72, .2, 5.6, dark, 4, w - 4); f.box(2, w - 2, 6.2, 7.2, cream, 2.2); f.box(0, w, 14, 16.6, sage, 2.4); f.cornice(16.6, .9, 3.2, cream)
    for u in f.spread(5, 4, w - 4): f.columns(2, u - 8.2, u - 6.4, 1.4, 7.2, 14, .5, cream, sides=6)
    f.columns(2, w - 5.6, w - 3.8, 1.4, 7.2, 14, .5, cream, sides=6)
    f = Front(b, (-48.6, -30), (48.5, -30)); f.arches(3, .74, 0, 14.6, dark, 2, f.width - 2, v=.12); f.cornice(21, 1, 1.4, cream); f.box(0, f.width, 15.8, 16.6, cream, .5)   # to the harbour: three ferry slips
    b.prism(rect(0, -8, 66, 26), 16.4, 27.6, glazed('a9bcc0', '6b858e', bay=1.8, floor=3.7, night=.4))
    p = Building('New Amsterdam Pavilion', -5343.6, -3097.4, 0); p.prism([(-1.8, -4.2), (-0.3, -3.1), (2.9, -7.7), (3.8, -6.8), (4.1, -2.1), (3.0, -0.6), (7.9, 3.3), (6.9, 4.1), (1.8, 3.9), (0.4, 2.7), (-3.4, 7.6), (-4.2, 6.7), (-4.1, 1.6), (-2.9, 0.2), (-7.9, -3.0), (-6.9, -3.9)], 0, 4.6, solid('eeeeea', shine=.15, night=.5), solid('f2f2ee')); return [*out, b, p]   # white, with four petals, by UNStudio


def by_the_trade_center():
    """St. Nicholas Shrine (Santiago Calatrava), Fulton Center (Grimshaw) and the Corbin Building beside it. Outlines and roof heights are the city's; four corner towers, forty ribs in the dome, the round stair towers and the size of Fulton Center's skylight are from published descriptions; the rest is by eye."""
    b = Building('St. Nicholas National Shrine', -5337, -2204.3, -32.8); white, band = solid('eeebe3'), S('ebe8e0', 'bfbcb4', bay=40, floor=2.1, kind='bands', x=(0, 1), y=(.55, 1), gloss=.55, vary=0, night=0)
    x, y = -.5, -2.4; b.prism(circle(x, y, 8.4, 24), 0, 16.2, white)
    for i in (-1, 1): [b.prism(rect(x + 6.6 * i, y + 6.6 * j, 5.6, 5.6), 0, 16.8, band, white) for j in (-1, 1)]; b.prism(circle(-14.6, y + 5.1 * i, 3, 12), 0, 14, band, white)   # the towers to the west hold the stairs
    b.prism(rect(-12, y, 6, 8), 0, 13, white, white); dome(b, x, y, 8.4, 16.2, 7.3, S('f1eee6', 'fbf2d8', bay=1.32, floor=30, x=(.22, .78), y=(0, 1), gloss=.6, vary=0, night=.9), n=20)
    out = [b]; b = Building('Fulton Center', -4979.2, -2171.7, -33.5); steel = S('9aa1a3', '6c838b', bay=3, floor=5.3, x=(.04, .96), y=(.06, .95), shine=.35, gloss=1, vary=.3, night=.4); dull = S('a4a9aa', '5f6d73', bay=1.8, floor=4.4, x=(.08, .92), y=(.4, .9), gloss=.7)
    b.prism([(-24.4, -18.4), (24.5, -18.4), (24.5, 25.9), (21.1, 25.9), (21.1, 27.6), (-24.4, 27.6)], 0, 16, steel); b.prism([(-11.3, -20.3), (24.5, -20.3), (24.5, 14.4), (12, 14.4), (12, -8.8), (-11.3, -8.8)], 16, 27, dull)
    b.prism(rect(-6.2, -23.9, 23.3, 7.3), 0, 33.7, dull); b.prism(rect(14.9, -22.9, 19.2, 7.3), 0, 39.5, dull); b.loft([(16, circle(.3, 2.8, 10.9, 20)), (26.6, circle(.3, 2.8, 9.4, 20))], S('c4cbcd', '9db3b9', bay=1.7, floor=2.6, x=(.05, .95), y=(.05, .95), shine=.4, gloss=1, night=.6), solid('a9bfc6', shine=.6, night=.5)); out.append(b)
    b = Building('Corbin Building', -4995.9, -2198, -33.5); body = [(-25, -2.8), (17.5, -9.6), (23.9, -10.6), (23.9, 3.7), (-25, 3.7)]; brick, stone_ = stone('8a5540', bay=2.5, floor=4.2, x=(.16, .84), y=(.18, .84), every=2, thick=.14, deep=.4), stone('8f7663', bay=3.4, floor=4.6, x=(.14, .86), y=(.12, .84), deep=.5)
    b.prism(body, 0, 9.4, stone_, False); b.prism(body, 9.4, 34.5, brick); ledge(b, body, 33.2, 1.1, .8, solid('6f4a3a'))
    for q in ([(-25, -2.8), (-18.4, -3.9), (-18.4, 3.7), (-25, 3.7)], [(17, -9.5), (23.9, -10.6), (23.9, 3.7), (17, 3.7)]): b.prism(q, 34.5, 37.4, brick, False); spire(b, q, 37.4, 41.6, solid('7d4a37'))
    return [*out, b]


SOOT = {'Federal Hall': 1, "St. Paul's Chapel": .92, 'Tweed Courthouse': 1.06, "Surrogate's Courthouse": .95, 'New York County Courthouse': .92, 'Federal Reserve Bank of New York': .9, 'Manhattan Criminal Courthouse': .88, '195 Broadway': .94, 'Park Row Building': .92, 'Liberty Tower': 1.05, '90 West Street': .95, '41 Park Row (New York Times)': .84,
        '150 Nassau Street (American Tract Society)': .88, 'Chatham Towers': .92, '1 Broadway (International Mercantile Marine)': 1.05, 'St. Nicholas National Shrine': 1.1, 'New Amsterdam Pavilion': 1.1, 'Castle Clinton': .9, 'One Police Plaza': .9, 'Perelman Performing Arts Center': 1.12}


@lean
def buildings():
    return finished([federal_hall(), reserve(), st_pauls(), tweed(), surrogates(), county_court(), marshall(), wall55(), park_row(), liberty_tower(), west90(), *beekman(), *new_towers(), *civic(), *small(), *ferries(), *by_the_trade_center()], SOOT,
                    ['Federal Hall', 'Castle Clinton', 'New Amsterdam Pavilion', 'St. Nicholas National Shrine', 'Museum of Jewish Heritage', 'Whitehall Terminal (Staten Island Ferry)'])
