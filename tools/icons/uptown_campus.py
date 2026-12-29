"""Campuses and landmarks north of 110th Street and in the Bronx, drawn by hand: Columbia's halls by McKim, Mead & White, the seminaries, City College, Fordham, churches, an armory, Castle Village, Riverbend Houses, the Botanical Garden.

Outlines are the city's footprints (uptown-lots.json), heights of eaves and ridges from its laser scan of 2017. Colours, windows and the height of the stone base are by eye. The slopes carry the aerial photo, so copper and skylights are the real ones.
"""
import json
import os

import numpy as np
import shapely

from kit import Building, circle, rect
from uptown_kit import across, box, dull, look, solid
from uptown_new import LOTS, inset

BRICK, STONE = dull('9a5a4a'), dull('d2c8b4')


def lot(name, bin_):
    """A building in the axes of its outline."""
    g = shapely.Polygon(LOTS[str(bin_)]); c = np.array(g.centroid.coords[0]); turn = across(g); b = Building(name, *c, turn); a = np.radians(turn)
    b.lot = (np.array(shapely.simplify(g, .8).exterior.coords)[:-1] - c) @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]).T; return b


def hip(b, r, z, top, look_=None, flat=0.):
    """A hipped roof on the rectangle r, or with `flat` one that is cut off that far from its eaves."""
    x0, y0, x1, y1 = r; w, d = x1 - x0, y1 - y0; h = flat or min(w, d) / 2
    if flat: p = [(x0 + h, y0 + h, top), (x1 - h, y0 + h, top), (x1 - h, y1 - h, top), (x0 + h, y1 - h, top)]
    elif w > d: p = [(x0 + h, y0 + h, top), (x1 - h, y0 + h, top), (x1 - h, y0 + h, top), (x0 + h, y0 + h, top)]
    else: p = [(x0 + h, y0 + h, top), (x0 + h, y0 + h, top), (x0 + h, y1 - h, top), (x0 + h, y1 - h, top)]
    q = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    for i in range(4): j = (i + 1) % 4; b.face([q[i], q[j], p[j], p[i]], look_)
    if flat: b.face(p, None)


def styles(bay=3.1, floor=4.4):
    return (look('campus base', wall=STONE, glass='30363a', bay=bay, floor=4.8, x=(.3, .7), y=(.2, .74), gloss=.5, vary=.5, deep=.3), look('campus brick', wall=BRICK, sill=between(BRICK, STONE, .4), glass='30363a', bay=bay, floor=floor, x=(.27, .73), y=(.24, .8), gloss=.5, vary=.6, deep=.28), solid(STONE))


def hall(name, bin_, parts, eaves, top, foot=5., flat=0., low=(), bay=3.1, floor=4.2, corners=True):
    """parts: rectangles that reach the eaves, each with its roof; low: (outline, height) of what is lower."""
    b = lot(name, bin_); base, brick, stone = styles(bay, floor)
    for o, h in low: b.prism(o if len(o) > 4 or np.ndim(o) > 1 else box(*o), 0, h, base if h < 11 else brick)
    whole = shapely.union_all([shapely.box(*r) for r in parts]); o = np.array(shapely.simplify(whole, .05).exterior.coords)[:-1]; o = o if shapely.Polygon(o).exterior.is_ccw else o[::-1]
    b.prism(o, 0, foot, base, False); b.prism(o, foot, eaves - 1.4, brick, False); w = inset(o, -.75); b.prism(w, eaves - 1.4, eaves, stone, False, floor=stone)
    if corners:
        for i, p in enumerate(o):   # quoins
            a, c = o[i - 1], o[(i + 1) % len(o)]; d, e = (a - p) / np.hypot(*(a - p)), (c - p) / np.hypot(*(c - p))
            if d[0] * e[1] - d[1] * e[0] > 0: continue
            for s, t in ((d, e), (e, d)):
                u = [p - t * .07, p - t * .07 + s * 1.3]; u = u if s is e else u[::-1]; b.face([(*u[0], foot), (*u[1], foot), (*u[1], eaves - 1.4), (*u[0], eaves - 1.4)], stone)
    for r in parts: hip(b, (r[0] - .75, r[1] - .75, r[2] + .75, r[3] + .75), eaves, top, solid('93b3a5') if flat and (top - eaves) / flat > .7 else None, flat)
    return b


def halls():
    H = [('Hamilton Hall, Columbia', 1084846, [(-32.7, -7.6, 30, 8.7)], 27.8, 32.6, dict(low=[((23.6, -15.4, 30, -7.6), 9.)])),
         ('Kent Hall, Columbia', 1082159, [(-31.3, -8.9, 31.3, 7.8)], 25.4, 30, dict(low=[((-7.8, 7.8, 7.8, 11.6), 17.9)])),
         ('Philosophy Hall, Columbia', 1084458, [(-8.7, -22.7, 8.7, 22.7)], 24.3, 28.6, {}),
         ('Avery Hall, Columbia', 1084460, [(-8.6, -22.6, 8.6, 22.6)], 22.2, 26.4, {}),
         ('Fayerweather Hall, Columbia', 1084459, [(-8.4, -22.8, 8.4, 22.8)], 29.2, 33.6, {}),
         ('Dodge Hall, Columbia', 1084457, [(-31.4, -8.6, 31.4, 8.6)], 28, 32.2, {}),
         ('Lewisohn Hall, Columbia', 1084465, [(-8.8, -22.2, 8.8, 22.2)], 27.4, 32, {}),
         ('Mathematics Hall, Columbia', 1084467, [(-8.6, -22.8, 8.6, 22.8)], 27, 32, {}),
         ('Schermerhorn Hall, Columbia', 1084461, [(-32, -10.5, 30.5, 9.6), (-32, -14.4, -15.4, 9.6), (13.4, -14.4, 30.5, 13.8)], 31.4, 36, dict(low=[(circle(-2, 9.6, 10, 16), 19.7)])),
         ('Havemeyer Hall, Columbia', 1084468, [(-30.5, -15.4, 25.6, 4.6), (6, -15.4, 25.6, 25.6)], 30.4, 35.8, dict(low=[(circle(-3, 4.6, 9.4, 16), 18.2)])),
         ('Pulitzer Hall (Journalism), Columbia', 1082164, [(-31.4, -8.1, 31.4, 8.1)], 28.3, 31.2, dict(flat=2.8)),
         ('Chandler Hall, Columbia', 1084469, [(-10, -14.4, 10, 17.2)], 37.6, 41.4, dict(flat=5.)),
         ('Furnald Hall, Columbia', 1082163, [(-9.4, -24.8, 5, 16.4), (-9.4, -24.8, 9.7, -13.3), (-9.4, 5, 9.7, 16.4)], 29.4, 33.4, dict(low=[((-9.4, 16.4, 9.4, 24.8), 8.6)], bay=2.7, floor=3.3)),
         ('Hartley Hall, Columbia', 1084845, [(-3, -18, 9.5, 25.2), (-9.5, 12, 9.5, 25.2), (-9.5, -18, 9.5, -6)], 28.7, 32.6, dict(low=[((-9.5, -25.2, 9.5, -18), 7.2)], bay=2.7, floor=3.3)),
         ('Wallach Hall, Columbia', 1082160, [(-2.4, -21.2, 9.5, 21.2), (-9.5, 9, 9.5, 21.2), (-9.5, -21.2, 9.5, -11)], 29.2, 32.8, dict(bay=2.7, floor=3.3)),
         ('John Jay Hall, Columbia', 1083301, [(-31.1, -8.6, 31.1, 3.6), (-31.1, -12.5, -19.4, 3.6), (17.4, -12.5, 31.1, 3.6)], 43.4, 47.2, dict(foot=9.3, flat=4., low=[((-31.1, 3.6, 31.1, 11.3), 9.3), ((-19.4, -12.5, 17.4, -8.6), 9.2)], bay=2.7, floor=3.1)),
         ('Schermerhorn Extension, Columbia', 1084463, [(-9.6, -15.2, 9.6, 15.2)], 39.2, 43.4, dict(flat=3.))]
    out = [hall(n, b, p, e, t, **q) for n, b, p, e, t, q in H]
    b = hall('Pupin Hall, Columbia', 1084474, [(-29, -9.4, 28.6, 9.4), (-29, -11.6, -15, 9.4), (15, -11.6, 28.6, 9.4), (-8.6, -8.8, 8.6, 10.2)], 44.6, 48.6, bay=2.9, floor=4.1, flat=5.); g = solid('8fb0a0'); b.prism(circle(0, -3.4, 3.4, 12), 47, 52, solid(STONE), False)
    b.loft([(52, circle(0, -3.4, 3.5, 12)), (53.6, circle(0, -3.4, 2.9, 12)), (54.7, circle(0, -3.4, 1.6, 12)), (55.1, circle(0, -3.4, .1, 12))], g); out.append(b)
    return out



def gable(b, r, z, top, wall, along='y', roof=None):
    """A gabled roof on the rectangle r; its ends are upright and look like `wall`."""
    x0, y0, x1, y1 = r
    if along == 'y': m = (x0 + x1) / 2; a, c = [(x1, y0, z), (x1, y1, z), (m, y1, top), (m, y0, top)], [(x0, y1, z), (x0, y0, z), (m, y0, top), (m, y1, top)]; e = [[(x0, y0, z), (x1, y0, z), (m, y0, top)], [(x1, y1, z), (x0, y1, z), (m, y1, top)]]
    else: m = (y0 + y1) / 2; a, c = [(x0, y0, z), (x1, y0, z), (x1, m, top), (x0, m, top)], [(x1, y1, z), (x0, y1, z), (x0, m, top), (x1, m, top)]; e = [[(x1, y0, z), (x1, y1, z), (x1, m, top)], [(x0, y1, z), (x0, y0, z), (x0, m, top)]]
    b.face(a, roof); b.face(c, roof)
    for t in e: b.face(t, wall)


def range_(b, r, z, top, wall, along='y', roof=None, stone=None):
    """A wing with a gabled roof, and a course of stone under its eaves."""
    b.prism(box(*r), 0, z, wall, False); gable(b, r, z, top, stone or wall, along, roof)


def pinnacled(b, x, y, w, d, low, high, wall, stone, up=4., n=1.4, turn=0.):
    """A square tower with a parapet and a pinnacle on each corner."""
    b.prism(rect(x, y, w, d, turn), low, high, wall); a = np.radians(turn); c, s = np.cos(a), np.sin(a)
    for i in (-1, 1):
        for j in (-1, 1):
            u, v = i * (w - n) / 2, j * (d - n) / 2; p, q = x + u * c - v * s, y + u * s + v * c; b.prism(rect(p, q, n, n, turn), high, high + up * .45, stone, False); b.loft([(high + up * .45, rect(p, q, n, n, turn)), (high + up, rect(p, q, .1, .1, turn))], stone)


def between(a, c, by):
    """The wall under a window: by that much of the trim c, for from the air a frame of stone only lightens the wall."""
    return ''.join(f'{round(int(a[i:i + 2], 16) * (1 - by) + int(c[i:i + 2], 16) * by):02x}' for i in (0, 2, 4))


def gothic(name, wall, trim, bay=3.4, floor=4., x=(.24, .76), y=(.18, .8)): return look(name, wall=dull(wall), sill=between(dull(wall), dull(trim), .3), glass='32373a', bay=bay, floor=floor, x=x, y=y, gloss=.45, vary=.6, deep=.3), solid(dull(trim)), solid(dull(wall))


def chapel():
    """St. Paul's Chapel: a cross of brick under a dome of olive tile, sixteen windows round the drum."""
    b = lot("St. Paul's Chapel, Columbia", 1084464); w = look('chapel', wall=BRICK, sill=STONE, glass='3a3a38', bay=4.4, floor=9, x=(.3, .7), y=(.3, .8), gloss=.4, vary=.6, deep=.5); t, tile = solid(STONE), solid('83866f')
    b.prism(box(-15.6, -9, 17, 8.4), 0, 14.6, w); range_(b, (-15.6, -5.8, 17, 5.6), 16.4, 18.6, w, 'x', tile); range_(b, (-6, -12.4, 6.4, 12.8), 16.4, 18.6, w, 'y', tile); b.prism([(17, -5.6), (20.6, -4.4), (22.8, -1.6), (22.8, 1.4), (20.6, 4.2), (17, 5.4)], 0, 15.6, w)
    b.prism(box(-20.4, -9, -15.6, 9), 11.4, 14.4, t, t, floor=t); b.prism(box(-15.8, -9, -15.4, 9), 0, 11.4, solid('4a4540')); [b.prism(circle(-19.4, y, .8, 8), 0, 11.4, t, False) for y in (-5.6, -1.9, 1.9, 5.6)]; [b.prism(box(-20.4, y - 1, -15.6, y + 1), 0, 11.4, w, False) for y in (-8, 8)]
    b.prism(circle(0, 0, 9, 16), 16, 24.4, look('chapel drum', wall=BRICK, sill=STONE, glass='3a3a38', bay=3.5, floor=8.4, x=(.24, .76), y=(.3, .84), gloss=.4, deep=.5), False); b.loft([(24.4, circle(0, 0, 9.6, 16)), (27.4, circle(0, 0, 8.6, 16)), (30.6, circle(0, 0, 6.2, 16)), (32.8, circle(0, 0, 3.2, 16)), (33.6, circle(0, 0, 1.1, 16))], tile); b.prism(circle(0, 0, 1.1, 8), 33.4, 35.3, t, t); return [b]


def seminaries():
    out = []; b = lot('Union Theological Seminary', 1059836); w, t, s = gothic('union', '8f8a7e', 'bfb7a5')   # rough local schist with limestone round the windows
    range_(b, (11, -33, 24, 90), 20, 24.8, w, 'y'); range_(b, (-33, -46, 24, -33), 20, 24.6, w, 'x'); range_(b, (-33.6, -33, -20, 14), 20, 24.8, w, 'y'); b.prism(box(-20, -33, 11, -14), 0, 4.6, w); range_(b, (-10, -33, 2, -12), 12, 16, w, 'y')
    pinnacled(b, 17.4, -40.4, 10.6, 10.6, 0, 46, w, t, 5.5, 1.8); pinnacled(b, -26.4, 21, 14, 13.6, 0, 37, w, t, 4, 1.8); out.append(b)
    b = lot('Union Theological Seminary, north range', 1086560); range_(b, (-22.4, -6.6, 22.4, 6.6), 23, 26.6, w, 'x'); out.append(b)
    b = lot('Jewish Theological Seminary', 1059669); w, t, s = gothic('jts', '9a5d4a', 'd3c9b5', 3.2, 3.7, (.28, .72)); b.prism(box(-21, 12, 35, 25.8), 0, 25.4, w, False); hip(b, (-21, 12, 35, 25.8), 25.4, 28.2, None, 4.4)
    b.prism(box(-21, -20, -7, 12), 0, 25.4, w, False); hip(b, (-21, -20, -7, 14), 25.4, 28.2, None, 4.4); b.prism([(-9, -31.9), (20.6, -31.9), (20.6, -18.3), (-1, -18.3)], 0, 25.4, w, False); hip(b, (-6, -31.9, 20.6, -18.3), 25.4, 28.2, None, 4.4)
    q = [(-20.6, -20.9), (-9, -31.7), (1.2, -20.6), (-10.4, -9.8)]; b.prism(q, 0, 42, w); b.prism(inset(np.array(q), -.5), 42, 44.6, t, t, floor=t); b.prism(inset(np.array(q), 4.4), 44.6, 49, w, False); b.loft([(49, inset(np.array(q), 4.)), (52, inset(np.array(q), 7.))], solid('8fb0a0'), solid('8fb0a0')); out.append(b)
    return out


def teachers():
    """Teachers College and Barnard."""
    out = []; w, t, s = gothic('teachers', '93503f', 'b58f76', 3., 4.2, (.26, .74)); slate = None
    b = lot('Teachers College, main building', 1088704); range_(b, (-36, -14, -18, 19), 24, 29.5, w, 'y'); range_(b, (-36, -14, 34, 5), 24, 29.5, w, 'x'); range_(b, (19, -14, 34, 26), 24, 28.6, w, 'y'); range_(b, (-9, -20, 10, 0), 24, 30.6, w, 'y'); out.append(b)
    b = lot('Teachers College, corner of Amsterdam Avenue', 1088703); range_(b, (-29, -10.6, 30, 10.4), 28.4, 33, w, 'x'); pinnacled(b, -24.4, -6.8, 10, 10, 0, 41, w, t, 5, 1.6); out.append(b)
    b = lot('Teachers College, Horace Mann Hall', 1059646); range_(b, (-15, -31, 2, 30), 22.4, 27.6, w, 'y'); range_(b, (-15, 17.6, 15.6, 30), 22, 26.6, w, 'x'); range_(b, (-15, -31, 15, -17), 22, 26.6, w, 'x'); b.prism(box(2, -11, 18, 11), 0, 12.4, w); b.prism(circle(-6.5, 0, 1.6, 8), 26, 30.6, t, False); b.loft([(30.6, circle(-6.5, 0, 1.9, 8)), (35, circle(-6.5, 0, .1, 8))], solid('7d9a8c')); out.append(b)
    b = lot('Teachers College, north-east wing', 1083643); range_(b, (-38, -7, 36, 9), 30.4, 35, w, 'x'); b.prism(box(-1, -14, 6, -6), 0, 30, w); out.append(b)
    b = lot('Milbank Hall, Barnard College', 1059816); w, t, s = gothic('barnard', '98604c', 'cfc3ad', 3.1, 4.4, (.28, .72)); b.prism(box(-30, 0, 30, 20), 0, 23.6, w); b.prism(box(-14, 3, 18, 14.6), 23.6, 27.8, look('milbank glasshouse', wall='c9cfcd', glass='93a5a4', bay=1.6, floor=2.1, x=(.07, .93), y=(.08, .92), gloss=.8, shine=.2)); b.prism(box(-30, -29, -14, 0), 0, 27.4, w); b.prism(box(14, -29, 30, 0), 0, 24.4, w); b.prism(box(19, -4, 28, 7), 23.6, 28, t); b.prism(box(-28, -4, -23, 5), 23.6, 28, t)
    for r in ((-30.6, -29.6, -13.4, 20.6), (13.4, -29.6, 30.6, 20.6)): b.prism(box(*r), 21.4, 22.2, t, t, floor=t)
    out.append(b)
    b = lot('Barnard Hall, Barnard College', 1082351); b.prism(box(-19.6, -20.6, 9, 14), 0, 28, w); b.prism(box(-19.4, 14, -7.1, 27.7), 0, 21.4, w); b.prism(box(9, -25.8, 19.2, 21.8), 0, 26.2, w); b.prism(box(8.6, -26.4, 19.8, 22.4), 22.6, 23.6, t, t, floor=t); b.prism(box(19.2, -9, 21.6, 7), 0, 6, t); b.prism(box(19.2, -9, 21.8, 7), 18.6, 21.4, t, t, floor=t)
    for y in np.linspace(-7.8, 5.8, 6): b.prism(circle(20.6, y, .62, 8), 6, 18.6, t, False)
    out.append(b); return out


def city_college():
    """Dark schist dug out on the spot, and white terracotta round every window."""
    w, t, s = gothic('city college', '6f6a62', 'e0dbcf', 3.3, 4.8, (.2, .8), (.16, .82)); lead = solid('6b6f70'); out = []
    b = lot('Compton-Goethals Hall, City College', 1084082); range_(b, (-8.8, -29.6, 14.5, 29.6), 21.6, 26.4, w, 'y'); range_(b, (-23.7, -9.2, 15, 9.4), 23, 28.4, w, 'x'); pinnacled(b, 10.6, 0, 11, 11, 0, 32, w, t, 3.4, 1.4)
    for y in (-29.6, 29.6): [pinnacled(b, x, y * .96, 2.6, 2.6, 0, 24.6, s, t, 2.4, .8) for x in (-8.2, 13.9)]
    out.append(b); b = lot('Wingate Hall, City College', 1084084); range_(b, (-22, -11.5, 22, 11.5), 18.4, 22.8, w, 'x')
    for x in (-20.6, 20.6): [pinnacled(b, x, y, 3.6, 3.6, 0, 23.2, w, t, 2.6, .9) for y in (-10.2, 10.2)]
    out.append(b); b = lot('Baskerville Hall, City College', 1084085); range_(b, (-25.3, -9.4, 25.2, 8.4), 18, 22, w, 'x'); range_(b, (-8.5, -10.6, 8.4, 12.2), 19.6, 24, w, 'y'); b.loft([(23, circle(0, .8, 1.1, 8)), (25.4, circle(0, .8, 1.1, 8)), (28.6, circle(0, .8, .08, 8))], t); out.append(b)
    b = lot('Townsend Harris Hall, City College', 1084083); range_(b, (-19, -29, -4, 29), 18, 21.6, w, 'y'); range_(b, (5, -29, 20.4, 30), 14.2, 17.8, w, 'y'); range_(b, (-25, -5.6, 5, 5.8), 17, 20.4, w, 'x'); b.prism(circle(20.8, .2, 2.2, 8), 0, 28, w, False); b.loft([(28, circle(20.8, .2, 2.5, 8)), (36, circle(20.8, .2, .1, 8))], t); out.append(b)
    return out


def fordham():
    """The older halls on Rose Hill, of grey stone."""
    w, t, s = gothic('rose hill', '918d83', 'cbc5b7', 3.2, 4.); slate = solid('666a6d'); out = []
    b = lot('Fordham University Church', 2102051); range_(b, (-7, -29, 7, 0), 12, 17, w, 'y', slate); range_(b, (-16, -2, 15, 10), 12, 17.4, w, 'x', slate); range_(b, (-8, 8, 8.6, 22), 12, 17, w, 'y', slate); b.prism(circle(-.4, 4.4, 6.6, 8, 22.5), 12, 18.6, look('church lantern', wall=dull('a39e92'), glass='4a4642', bay=2.7, floor=3.6, x=(.2, .8), y=(.1, .84), gloss=.4), False); b.loft([(18.6, circle(-.4, 4.4, 7, 8, 22.5)), (23, circle(-.4, 4.4, 1.2, 8, 22.5)), (27.6, circle(-.4, 4.4, .08, 8, 22.5))], solid('7d9a8c'))
    pinnacled(b, -1.5, -31, 5.4, 5.4, 0, 20, w, t, 3, .9); b.loft([(20, circle(-1.5, -31, 2.4, 8, 22.5)), (31, circle(-1.5, -31, .08, 8, 22.5))], slate); out.append(b)
    b = lot('Keating Hall, Fordham University', 2102036); [b.prism(box(*r), 0, 16.8, w) for r in ((-28, -27, 28.8, -15), (-28, 14.4, 28.8, 26.6), (-28, -15, -14, 14.4), (10, -10.4, 28.8, 10), (20, -15, 28.8, -10.4), (20, 10, 28.8, 14.4))]; b.prism(box(-4, -15, 4, 14.4), 0, 10, w); b.prism(box(-14, -3.4, 10, 3.4), 0, 10, w)
    for r in ((-5.4, -27.6, 5.6, -15.6), (-5.4, 15.4, 5.6, 27.2), (-28.6, -5, -15.4, 5.2)): b.prism(box(*r), 16.8, 21.8, w); [b.prism(circle(x, y, 1.2, 8), 16.8, 23.6, s, t) for x in (r[0], r[2]) for y in (r[1] + .6, r[3] - .6)]
    b.prism(box(-5, -5, 5.6, 5.4), 0, 39.4, w); b.prism(box(-5.3, -5.3, 5.9, 5.7), 37.6, 38.6, t, t, floor=t)
    for x in (-5, 5.6): [(b.prism(circle(x, y, 1.6, 8), 10, 43.6, s, False), b.loft([(43.6, circle(x, y, 1.6, 8)), (46, circle(x, y, .1, 8))], t)) for y in (-5, 5.4)]
    [b.face([(p[0], p[1], z) for p, z in ((a, 32), (c, 32), (c, 36.4), (a, 36.4))], solid('d9d6cb')) for a, c in (((-2, -5.1), (2.6, -5.1)), ((5.7, -2), (5.7, 2.4)), ((2.6, 5.5), (-2, 5.5)), ((-5.1, 2.4), (-5.1, -2)))]; out.append(b)
    b = lot('Cunniffe House, Fordham University', 2102049); white = look('cunniffe', wall=dull('c3bcac'), sill=dull('d6d0c2'), glass='32373a', bay=3., floor=4., x=(.3, .7), y=(.2, .74), gloss=.5, vary=.5); c = solid(dull('d6d0c2')); b.prism(box(-8.5, -13.3, 9.2, 8), 0, 13.6, white, False); hip(b, (-9, -13.8, 9.7, 8.5), 13.6, 15, None, 4)
    b.prism(box(-7.3, 8, 6.3, 36.4), 0, 12, white); b.prism(box(-7.3, -41.7, 4.3, -13.3), 0, 12, white); b.prism(circle(.4, -2.6, 2.6, 12), 14.6, 18.6, white, False); b.loft([(18.6, circle(.4, -2.6, 2.8, 12)), (20.4, circle(.4, -2.6, 2., 12)), (21.4, circle(.4, -2.6, .1, 12))], solid('c9a24a', .2)); out.append(b)
    b = lot('Duane Library, Fordham University', 2102025); b.prism(box(-11.6, -21, 9, 21), 0, 13.4, w); range_(b, (-7, -6.4, 17.2, 6.4), 17.4, 23.4, w, 'x', slate); b.prism(box(-14.6, -7, -7, 7.4), 0, 23, w); [pinnacled(b, 13.4, y, 3.4, 3.4, 0, 9, s, t, 2, .8) for y in (-11.4, 11.4)]; out.append(b)
    b = lot('Dealy Hall, Fordham University', 2102034); b.prism(box(-19, -22.6, -4.8, 29), 0, 27.2, w); b.prism(box(-4.8, -4, 32, 14), 0, 23.4, w); b.prism(box(32, 0, 37, 10), 0, 19, w); b.prism(box(-14, 2, -5.4, 18), 27.2, 31.2, s); b.prism(box(6, 2, 22, 8), 23.4, 26.4, s); out.append(b)
    b = lot('Finlay Hall, Fordham University', 2102024); b.prism(box(-11.2, -25, 5.7, 25), 0, 20.6, w, False); hip(b, (-11.7, -25.5, 6.2, 25.5), 20.6, 24, None); b.prism([(5.7, -7.3), (13.8, -7.3), (18.2, -3), (18.2, 3.3), (13.8, 7.8), (5.7, 7.8)], 0, 20.6, w, False); hip(b, (-2, -7.8, 18.6, 8.3), 20.6, 23.4, None); out.append(b)
    b = lot('Collins Hall, Fordham University', 2102029); b.prism(box(-9.9, -20.7, 9.9, 20.7), 0, 20.2, w, False); hip(b, (-10.6, -21.4, 10.6, 21.4), 20.2, 24, None); out.append(b)
    b = lot("Martyrs' Court, Fordham University", 2097320); red, c, _ = gothic('martyrs', '8c4c3c', 'c9bda8', 3., 3.2, (.28, .72)); b.prism([(-37, -5), (-26, -10), (-24, -73), (-35, -73)], 0, 11.8, red); b.prism([(-37, -5), (-26, -13), (11, 25.6), (4, 37)], 0, 14.6, red); b.prism(box(9, 25.6, 72, 36.4), 0, 15.6, red); b.prism(box(48, 25.6, 72, 36.4), 15.6, 17.4, red); out.append(b)
    return out


def churches():
    out = []; w, t, s = gothic('intercession', '9a9284', 'c4bcab', 4.2, 9., (.3, .7), (.16, .84)); tile = solid('8a7c68')
    b = lot('Church of the Intercession', 1084180); b.prism(box(-42, -8, 14, 10), 0, 9.6, w); range_(b, (-42, -4.6, 15.6, 6.6), 17.6, 23.4, w, 'x', tile); pinnacled(b, .2, 14.2, 9.4, 9.4, 0, 35, w, t, 4.4, 1.6); b.loft([(35, circle(3.4, 17.2, 1.4, 8)), (39.6, circle(3.4, 17.2, .1, 8))], t); range_(b, (11, -16, 42, -1), 9, 14.6, w, 'x', solid('75837a')); b.prism(box(14, 1, 28, 17), 0, 8.6, w); out.append(b)
    b = lot('St Nicholas of Tolentine', 2094686); w, t, s = gothic('tolentine', 'a39d90', 'd0c9ba', 4.4, 11., (.3, .7), (.14, .84)); roof = solid('6f7476'); b.prism(box(-23, -11, 33, 11.4), 0, 14.6, w); range_(b, (-27, -5.4, 30, 5.6), 22, 30, w, 'x', roof); range_(b, (-19.4, -16.4, -4, 16.6), 22, 29.4, w, 'y', roof); b.prism(circle(-26, 0, 5.4, 10), 0, 21, w, False); b.loft([(21, circle(-26, 0, 5.6, 10)), (28.6, circle(-26, 0, .2, 10))], roof)
    for y in (-8.4, 8.4): pinnacled(b, 29.4, y, 7, 7, 0, 35.6, w, t, 3.8, 1.3)
    out.append(b)
    b = lot('Church of SS Peter and Paul', 2001155); w, t, s = gothic('peter paul', '958f84', 'c8c1b1', 4.4, 9., (.3, .7), (.16, .84)); b.prism(box(-26, -11.2, .2, 11.2), 0, 8.8, w); range_(b, (-28, -7, 23.6, 7.4), 16, 22.6, w, 'x', roof); range_(b, (.2, -15.4, 12.6, 15.2), 16, 22.6, w, 'y', roof); b.prism(box(12.6, -15.4, 23.6, 15.2), 0, 9, w); pinnacled(b, -23.6, -8.8, 6.4, 6.4, 0, 27, w, t, 3, 1.1); b.loft([(27, circle(-23.6, -8.8, 3, 8, 22.5)), (36.4, circle(-23.6, -8.8, .1, 8, 22.5))], roof); out.append(b)
    b = lot('Abyssinian Baptist Church', 1060013); w, t, s = gothic('abyssinian', '7e776d', 'c3bbab', 4.2, 9., (.28, .72), (.14, .84)); b.prism(box(-20.8, -14.5, 7.7, 13), 0, 12.6, w); range_(b, (-13.4, -14.5, .6, 13.4), 16.4, 22, w, 'y', solid('77736d')); [pinnacled(b, x, 9.8, 7, 7, 0, 21, w, t, 2.8, 1.2) for x in (-17, 4)]; b.prism(box(11.5, -13, 21.4, 13.8), 0, 12.6, w); b.prism(box(7.5, -.6, 11.5, 13.8), 0, 12.6, w); out.append(b)
    b = lot('Malcolm Shabazz Mosque', 1055048); c = look('shabazz', wall='d6cbb2', sill='c9a94f', glass='4a5452', bay=3.2, floor=4.4, x=(.24, .76), y=(.16, .82), gloss=.5); b.prism(box(-13, -9, 13, 9), 0, 13.4, c); g = solid('6f8f5a', .15); b.prism(circle(-2.6, 0, 5, 16), 13.4, 15.6, solid('d6cbb2'), False); b.loft([(15.6, circle(-2.6, 0, 5, 16)), (18.2, circle(-2.6, 0, 5.4, 16)), (20.8, circle(-2.6, 0, 4.4, 16)), (22.8, circle(-2.6, 0, 2.4, 16)), (24.4, circle(-2.6, 0, .4, 16)), (26, circle(-2.6, 0, .06, 16))], g); out.append(b)
    return out


def others():
    out = []; b = lot('High Bridge Water Tower', 1089162); g = solid(dull('a39c8f')); w = look('water tower', wall=dull('a39c8f'), glass='4b4843', bay=4.3, floor=9.4, x=(.38, .62), y=(.2, .8), gloss=.3, deep=.5); o = circle(0, 0, 5.4, 8, 22.5); b.prism(circle(0, 0, 6.2, 8, 22.5), 0, 5, g, g); b.prism(o, 5, 39, w); [b.prism(circle(0, 0, 5.9, 8, 22.5), z, z + .9, g, g, floor=g) for z in (15, 38.2)]; b.prism(circle(0, 0, 5, 8, 22.5), 39, 43.4, look('water tower top', wall=dull('a39c8f'), glass='33312e', bay=2, floor=4.4, x=(.2, .8), y=(.12, .8), gloss=.2, deep=.6), False)
    c = solid('86a99a'); b.prism(circle(0, 0, 5.9, 8, 22.5), 43.2, 44, g, g, floor=g); b.loft([(44, circle(0, 0, 5.2, 8, 22.5)), (49.6, circle(0, 0, 1.5, 8, 22.5))], c); b.prism(circle(0, 0, 1.3, 8, 22.5), 49.6, 51.6, g, False); b.loft([(51.6, circle(0, 0, 1.7, 8, 22.5)), (54, circle(0, 0, .06, 8, 22.5))], c); out.append(b)
    b = lot('Fort Washington Avenue Armory', 1063381); w = look('fort armory', wall=dull('a88a66'), sill=dull('c9bda6'), glass='33383a', bay=4.6, floor=5.2, x=(.3, .7), y=(.2, .74), gloss=.45, vary=.5, deep=.3); t = solid(dull('c9bda6')); b.prism([(-71, 28), (-70, -9), (-62.6, -26.6), (68, -29.4), (69, 25.4)], 0, 16.4, w); b.prism(box(-46, -21.4, 47, 20), 16.4, 19, look('armory clerestory', wall='8e8f8c', glass='4a5154', bay=3, floor=2.6, x=(.08, .92), y=(.2, .85), gloss=.6), False); hip(b, (-46.6, -22, 47.6, 20.6), 19, 30.4, None)
    for x, y in ((-68, 23), (-66, -6), (-58.6, -22.6)): b.prism(circle(x, y, 3.8, 12), 0, 20, w, t)
    out.append(b)
    b = lot('United Palace (Loew\'s 175th Street Theatre)', 1063557); terra = look('united palace', wall=dull('c2a781'), sill=dull('a98a62'), glass='8b7352', bay=2.4, floor=7.6, x=(.3, .7), y=(.08, .92), gloss=.2, vary=.3, deep=.6); plain_ = solid(dull('c2a781')); b.prism([(-29.7, 28.6), (-17.4, -31.8), (21.7, -34.6), (26.3, 27.5), (-27.4, 31.2)], 0, 11, terra); b.prism([(-15.4, 25), (-15, -20), (-17, -22), (-16, -31.6), (21.6, -34.4), (25.8, 21), (14, 28)], 11, 23.6, terra); b.prism(box(-6, -20, 15, 19), 23.6, 26.6, solid('c9c6bd')); b.prism(box(-12, -32, 20, -20.6), 23.6, 25, plain_)
    b.prism(circle(18.8, 22, 5.4, 12), 0, 28, terra, plain_); b.prism(circle(18.8, 22, 5.8, 12), 27, 28.6, plain_, plain_, floor=plain_); b.prism(circle(18.8, 22, 4.4, 12), 28.6, 31.6, terra, False); b.loft([(31.6, circle(18.8, 22, 4.8, 14)), (34.4, circle(18.8, 22, 4.2, 14)), (36.6, circle(18.8, 22, 2.5, 14)), (37.6, circle(18.8, 22, .6, 14)), (39.4, circle(18.8, 22, .1, 14))], solid('a9c6bb', .1)); out.append(b)
    b = lot('Harlem YMCA', 1058250); w = look('harlem ymca', wall=dull('8a604a'), sill=dull('6e4a39'), glass='30353a', bay=2.7, floor=3.2, x=(.3, .7), y=(.22, .78), gloss=.5, vary=.6, deep=.25); s = solid(dull('8a604a')); b.prism(box(-22, -14.7, 16.4, 11.8), 0, 13, w); b.prism(box(-22, -6.6, 16.4, 2.6), 13, 37.6, w); b.prism(box(-22, 2.6, -12, 11.6), 13, 37.6, w); b.prism(box(6.6, 2.6, 16.4, 11.6), 13, 37.6, w); b.prism(box(6.6, -2.4, 16.4, 6.4), 37.6, 46.4, w); b.prism(box(8.4, -.6, 14.6, 4.6), 46.4, 51, s); b.loft([(51, box(8.4, -.6, 14.6, 4.6)), (56, box(11.2, 1.7, 11.8, 2.3))], solid('8d8275')); out.append(b)
    b = lot('Andrew Freedman Home', 2002893); w = look('freedman', wall=dull('cfc3a8'), glass='474540', bay=3.6, floor=6., x=(.3, .7), y=(.16, .78), gloss=.4, vary=.5, deep=.45); t = solid(dull('d6ccb5')); b.prism(box(-6, -59, 7, 59), 0, 17, w); b.prism(box(-9.4, -29, 10, 29), 0, 21, w); [b.prism(box(-12, a, -9, c), 0, 17, w) for a, c in ((-29, -15), (15, 29))]; b.prism(box(-10, -29.6, 10.6, 29.6), 20, 21.4, t, t, floor=t); b.prism(box(-6.6, -59.6, 7.6, 59.6), 16.2, 17.4, t, t, floor=t); hip(b, (-7, -26, 7.6, 26), 21.4, 23.6, None, 3.); out.append(b)
    b = lot('Lewis Morris Apartments', 2007857); w = look('lewis morris', wall=dull('c4ab82'), sill=dull('d8ceb8'), glass='30353a', bay=2.9, floor=3.5, x=(.3, .7), y=(.24, .78), gloss=.5, vary=.6, deep=.22); s = solid(dull('d8ceb8')); b.prism(b.lot, 0, 52.4, w); b.prism(inset(b.lot, -.5), 48.6, 49.4, s, s, floor=s); b.prism(box(-9, -14, 2, 12), 52.4, 56.6, w); b.prism(box(-6, 14, -1, 22), 52.4, 61, solid(dull('c4ab82'))); b.prism(box(9, -26, 14, 8), 52.4, 55.6, w); out.append(b)
    return out


def castle_village():
    """Five cross-shaped towers above the Hudson. Height of the roofs: the city's top less the 12 m that the machine house stands higher in the laser scan."""
    w = look('castle village', wall=dull('9f6a55'), sill=dull('b58572'), glass='343a3d', bay=2.7, floor=2.95, x=(.2, .8), y=(.26, .8), gloss=.5, vary=.7, deep=.2); s, c = solid(dull('9f6a55')), solid(dull('cbbfa9')); out = []
    for n, id_, h in ((120, 1079985, 38.3), (140, 1079986, 40.8), (160, 1079987, 38.7), (180, 1079988, 36.4), (200, 1079989, 33.2)):
        b = lot(f'Castle Village, {n} Cabrini Boulevard', id_); b.prism(b.lot, 0, h, w); b.prism(inset(b.lot, -.3), h - .2, h + .8, c, None); b.prism(circle(1, 0, 6.6, 4), h, h + 12, s, solid('55585a')); out.append(b)
    return out


def riverbend():
    """Davis and Brody's Riverbend Houses: brown brick, a line of concrete at every floor, open galleries as streets in the air."""
    w = look('riverbend', wall=dull('8d5f4d'), sill=dull('b9b0a0'), glass='33383b', bay=3.3, floor=2.75, kind='strips', x=(.22, .78), y=(.24, .8), gloss=.5, vary=.7, deep=.3); g = look('riverbend gallery', wall=dull('bdb4a4'), sill=dull('bdb4a4'), glass='4a413b', bay=6.6, floor=2.75, x=(.06, .94), y=(.36, .94), gloss=.2, vary=.4, deep=.9); s = solid(dull('8d5f4d')); out = []
    b = lot('Riverbend Houses, 2289 Fifth Avenue', 1054344); b.prism(box(-32.8, -21.4, 32.7, .6), 0, 44.6, lambda a: g if 45 < a < 135 or 225 < a < 315 else w); b.prism(box(-47.3, -11.3, -32.8, 18.7), 0, 26.4, w); b.prism(box(32.7, -11.3, 47.3, 18.7), 0, 26.4, w); b.prism(box(-32.8, .6, 32.7, 18.7), 0, 5.4, s); b.prism(box(-4, -12, 4, -5), 44.6, 51.4, s); out.append(b)
    for n, id_, h in ((2, 1085298, 31), (3, 1085294, 30), (4, 1085296, 51.8), (5, 1085297, 23), (6, 1085295, 25)):
        b = lot(f'Riverbend Houses, building {n}', id_); b.prism(b.lot, 0, h, lambda a: g if 45 < a < 135 or 225 < a < 315 else w)
        if h > 40: b.prism(box(-1.6, -5, 4.6, 4), h, h + 9.6, s)
        out.append(b)
    return out


def garden():
    """The New York Botanical Garden's glasshouse and library."""
    b = lot('Enid A. Haupt Conservatory', 2113012); w = look('conservatory', wall='e3e6e2', glass='9fb3b2', bay=1.3, floor=2.4, x=(.08, .92), y=(.08, .9), gloss=.85, vary=.3, shine=.1); g = look('conservatory roof', wall='dfe5e2', glass='aebfbd', bay=1.4, floor=60., x=(.09, .91), y=(0., 1.), gloss=.85, vary=.15, shine=.15); s = solid('dfe5e2')
    for r, a in (((-50, 11.4, -6, 19.8), 'x'), ((15, 11.4, 58, 19.8), 'x'), ((65, -22, 73, 6), 'y'), ((-62, -22, -54, 6), 'y'), ((-52, -33.6, -24, -23.4), 'x'), ((35, -33, 64, -23), 'x')): b.prism(box(*r), 0, 5, w, False); gable(b, r, 5, 8.2, w, a, g)
    for x, y in ((-23.6, -28.5), (35.4, -28)): b.prism(circle(x, y, 5.1, 12), 0, 5, w, False); b.loft([(5, circle(x, y, 5.1, 12)), (8.2, circle(x, y, .5, 12))], g)
    for x, y, q, h in ((-58.6, 15.4, 11.4, 1.), (70.4, 15.4, 11.4, 1.), (-57.4, -28.4, 7., .8), (70.6, -28, 7., .8)):
        for r in ((x - q, y - q * .56, x + q, y + q * .56), (x - q * .56, y - q, x + q * .56, y + q)): b.prism(box(*r), 0, 6.4 * h, w, False); gable(b, r, 6.4 * h, 10.4 * h, w, 'x' if r[2] - r[0] > r[3] - r[1] else 'y', g)
        b.prism(box(x - q * .3, y - q * .3, x + q * .3, y + q * .3), 9 * h, 11.6 * h, w, False); hip(b, (x - q * .34, y - q * .34, x + q * .34, y + q * .34), 11.6 * h, 13.6 * h, g)
    x, y = 5, 15.4; b.prism(circle(x, y, 15.2, 24), 0, 7.2, w, False); b.loft([(7.2, circle(x, y, 15.2, 24)), (10.6, circle(x, y, 14, 24)), (13.6, circle(x, y, 11.4, 24)), (15.6, circle(x, y, 7.8, 24)), (16.4, circle(x, y, 5.8, 24))], s); b.prism(circle(x, y, 5.6, 16), 16, 19.4, w, False); b.loft([(19.4, circle(x, y, 5.8, 16)), (22, circle(x, y, 4.8, 16)), (24, circle(x, y, 2.4, 16)), (24.6, circle(x, y, .9, 16)), (27.4, circle(x, y, .08, 16))], s)
    out = [b]; b = lot('Mertz Library, New York Botanical Garden', 2118170); w = look('mertz', wall=dull('b9a98c'), sill=dull('cfc4ad'), glass='383a3a', bay=4.2, floor=6.4, x=(.3, .7), y=(.14, .82), gloss=.45, vary=.4, deep=.4); t = solid(dull('cbbfa6')); c = solid('86a99a')
    b.prism([(-57, -18), (-42, -18), (-42, -7), (21, -7), (21, -18), (36, -18), (36, 8), (23, 8), (23, 5), (-43, 5), (-43, 8), (-57, 8)], 0, 23.6, w); b.prism(box(-23, 5, 17, 21), 0, 21.6, w); b.prism(box(-18, -14.4, -2, 5), 0, 24.6, w); b.prism(box(-18.6, -15, -1.4, -6.4), 21.6, 23.4, t, t, floor=t); b.prism(box(45, -19, 58, 7), 0, 4.6, look('mertz glasshouse', wall='dfe5e2', glass='aebfbd', bay=1.4, floor=2.2, x=(.08, .92), y=(.08, .92), gloss=.8)); [b.prism(circle(x, -15.4, .8, 8), 7, 21.6, t, False) for x in (-16.6, -12.2, -7.8, -3.4)]; b.prism(box(-18.6, -17, -1.4, -14), 0, 7, t, t); b.prism(box(-18.6, -17, -1.4, -14.4), 21.6, 23.4, t, t, floor=t)
    b.prism(circle(-10, 0, 9., 16), 23.6, 26.4, t, t); b.prism(circle(-10, 0, 8.2, 16), 26.4, 28, w, False); b.loft([(28, circle(-10, 0, 8.4, 20)), (30.2, circle(-10, 0, 7.4, 20)), (32.4, circle(-10, 0, 4.9, 20)), (33.6, circle(-10, 0, 1.6, 20)), (34.6, circle(-10, 0, .2, 20))], c); return out + [b]


def buildings(): return halls() + chapel() + seminaries() + teachers() + city_college() + fordham() + churches() + others() + castle_village() + riverbend() + garden()
