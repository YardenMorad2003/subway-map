"""The special buildings of SoHo, the Village, Chelsea and the East Side: cast-iron fronts, museums, churches, and the odd shapes of the last twenty years.

Outlines and heights are from the city's footprints and 3-D model or OpenStreetMap (parts-lower.json). Fronts, arches, bulges and steps are drawn by hand after photographs and published descriptions;
bays and floors are counted where that was possible, sizes and colours are by eye. A plain guess says so.
"""
import numpy as np
import shapely

from kit import Building, Model, ccw, circle, modelled, rect, style
from lower import GRID, WALL, S, city, glazed, looks, osm, solid, stone, tone
from ornament import Front, dome, finished, fronts, grown, lean, ledge, spire
from wallst import scaled

DARK = '2b3237'


def lit(name, colour, night, shine=.2): return style('village ' + name, tone(colour, WALL), kind='solid', shine=shine, night=night)


def by_side(front, side, test, roof=None, slope=None):
    """look() for a building of the city's model with a front to the street (test(n) of its outward direction) and plain walls to its neighbours. The model's faces look inwards, hence the minus."""
    a, b = looks(front, None, slope, roof), looks(side, None, slope, roof); return lambda z, n, *more: (a if test(-n) else b)(z, n, *more)


def iron(name, x, y, turn, outline, faces, floors, colour, side, arched=True, glass='343c41', wide=.66, top=1.1, crown=1.4, look=None, cols=True):
    """A cast-iron palace: faces = {edge: bays}; floors = heights of the floor lines from the ground to the eaves. Every bay a window, a thin column between, a ledge on every floor."""
    b, p = Building(name, x, y, turn), ccw(outline); metal, pane = solid(colour), glazed('2c3236', glass, bay=1.1, floor=30, x=(.06, .94), y=(0, 1), vary=.35, shine=.2); b.prism(p, 0, floors[-1] + top, [metal if i in faces else side for i in range(len(p))], look)
    for i, f in enumerate(fronts(b, p)):
        if i not in faces: continue
        n = faces[i]; step = f.width / n
        for z0, z1 in zip(floors, floors[1:]):
            h = z1 - z0; f.cornice(z1 - .28, .34, .5, metal)
            for u in f.spread(n):
                if arched and z0 > 0: f.arch(u, wide * step, z0 + .14 * h, z1 - .14 * h, pane, steps=5)
                else: f.pane(u - (wide + .06) * step / 2, u + (wide + .06) * step / 2, z0 + (.03 if z0 == 0 else .12) * h, z1 - .14 * h, pane)
        if cols:
            for k in range(n + 1): u = np.clip(k * step, .3, f.width - .3); w = .3; q = f.at; [b.face([q(u + a, o, 0), q(u + c, r, 0), q(u + c, r, floors[-1]), q(u + a, o, floors[-1])], metal) for a, o, c, r in ((-w, 0, -w * .6, .36), (-w * .6, .36, w * .6, .36), (w * .6, .36, w, 0))]
        f.box(-.3, f.width + .3, floors[-1], floors[-1] + top, metal, crown)
    return b


def soho():
    out = []; brick = stone('7c6054', bay=4, floor=4.4, x=(.38, .62), y=(.3, .72))
    out.append(iron('Haughwout Building', -4178.9, -910, -33.1, [(-15.7, -10.1), (15.6, -7.4), (15.6, 4.4), (9.4, 4.4), (9.4, 10.1), (-15.7, 10.1)], {0: 9, 5: 5}, [0, 5.4, 9.6, 13.7, 17.6, 21.3], 'dcd3bd', brick, top=1.7, crown=1.5))
    out.append(iron('Gunther Building', -4366.5, -833.6, -33.1, [(-7.6, -9.1), (7.5, -9.1), (7.5, 5.6), (6.6, 7.9), (4.6, 9.1), (-7.6, 9.1)], {1: 5, 2: 1, 3: 1, 4: 4}, [0, 5, 9.4, 13.7, 17.9, 21.9, 25.8], 'dfdcd2', brick, False, top=1.8, crown=1.2))
    b = iron('King of Greene Street (72-76 Greene)', -4268.9, -747.8, -32.7, [(-13.1, -11.3), (13, -11.3), (13, 11.4), (-13.1, 11.4)], {3: 10}, [0, 5, 9.3, 13.5, 17.6, 21.6], 'd9cdb0', brick, False, top=1.3, crown=1.1); metal = solid('d9cdb0'); f = Front(b, (-13.1, 11.4), (-13.1, -11.3))   # its middle bays stand out like a porch, floor upon floor, up to a pediment
    for z0, z1 in ((0, 5), (5, 9.3), (9.3, 13.5), (13.5, 17.6), (17.6, 21.6)): f.columns(4, 7.4, 15.3, 1.3, z0 + .2, z1 - .5, .3, metal, sides=5, cap=0); f.box(6.8, 15.9, z1 - .5, z1, metal, 1.8)
    f.gable(6.8, 15.9, 22.9, 2.2, metal, 1.5, -2); out.append(b)
    b = iron('Queen of Greene Street (28-30 Greene)', -4420.7, -984.9, -32.9, [(-14.5, -7.5), (14.5, -7.5), (14.5, 7.5), (-14.5, 7.5)], {3: 8}, [0, 4.9, 8.9, 12.8, 16.6, 20.3, 23.6], 'c3c8ca', brick, False, top=.9, crown=1.2); f = Front(b, (-14.5, 7.5), (-14.5, -7.5)); metal, slate = solid('c3c8ca'), S('6e777c', bay=.5, floor=.45, x=(.03, .97), y=(.08, .94), glass='747e83', gloss=.2, vary=.5)
    b.loft([(24.5, [(-14.5, -7.5), (14.5, -7.5), (14.5, 7.5), (-14.5, 7.5)]), (30.8, [(-11.6, -7.5), (14.5, -7.5), (14.5, 7.5), (-11.6, 7.5)])], [brick, brick, brick, slate], None); f.box(4.4, 10.6, 24.5, 32.6, metal, .7, -3); f.pane(5.4, 9.6, 25.4, 30.6, solid(DARK), .8)
    for u in (2.1, 12.9): f.box(u - 1.2, u + 1.2, 24.5, 28.8, metal, .2, -2.4); f.arch(u, 1.5, 25, 28.2, solid(DARK), .3)
    out.append(b)
    b = iron('Cary Building', -4896.7, -1634, -31.2, [(-7.4, -23.3), (7.4, -23.3), (7.4, 23.4), (-7.4, 23.4)], {0: 7, 2: 7}, [0, 5.2, 9.8, 14, 18, 21.8], 'dcd4c0', stone('86675a', bay=5, floor=4.2, x=(.4, .6), y=(.35, .65)), top=1.4, crown=1); metal = solid('dcd4c0')
    for f in (fronts(b, [(-7.4, -23.3), (7.4, -23.3), (7.4, 23.4), (-7.4, 23.4)])[k] for k in (0, 2)): f.gable(4.2, 10.6, 23.2, 2, metal, .8, -2)
    out.append(b)
    tc = S('9c5f49', '3d484c', '4f6b5a', bay=1.75, floor=3.85, x=(.07, .93), y=(.2, .9), every=4, thick=.2, gloss=.8, vary=.35, deep=.5); b = modelled('Little Singer Building', 1007574, by_side([(46, tc)], stone('a37a63', bay=4, floor=3.85), lambda n: n[0] > .7 or n[1] > .7), GRID, 1.5); add_top(b, 45.4, 1.6, 1.4, solid('4f6b5a')); out.append(b)
    white = stone('e4dfd0', '3a4246', 'd3cdbd', bay=2.25, floor=3.85, x=(.2, .8), y=(.24, .86), every=2, thick=.22, deep=.5, start=6.5); b = modelled('Bayard-Condict Building', 1008454, by_side([(6.5, stone('d8d3c4', bay=4.5, floor=6.5, x=(.12, .88), y=(.06, .86))), (400, white)], stone('b7a48e', bay=4.5, floor=3.85), lambda n: n[1] < -.7), GRID, 1.5, [6.5]); f = low_front(b, 1); pale = solid('e4dfd0')
    if f: f.cornice(46.8, 1.5, 1.6, pale); f.arches(5, .72, 38.6, 46, solid(DARK), .6, f.width - .6)
    out.append(b)
    b = city('Cable Building', 1008240, [(9.6, stone('c9bfab', bay=4.6, floor=9.6, x=(.14, .86), y=(.06, .8))), (29.4, stone('c2a984', '3a4044', bay=4.6, floor=19.8, x=(.14, .86), y=(.05, .93), start=9.6, deep=.7)), (400, stone('c2a984', bay=2.3, floor=4, x=(.24, .76), y=(.2, .8), start=29.4))], turn=-33.1, least=1.5); p = [(-31.9, -15.7), (-26.7, -20.4), (27, -20.4), (31.7, -15.5), (31.7, 20.3), (-31.9, 20.4)]; ledge(b, p, 39.4, 1.9, 2.1, solid('8aa392')); ledge(b, p, 9.2, .8, .6, solid('c9bfab')); out.append(b)
    pane = solid('30353a'); b = Building('De Vinne Press Building', -3609.8, -229.8, -32.9); p = [(-11.2, -15.5), (7.6, -15.5), (7.6, 11.4), (11.2, 11.4), (11.2, 15.5), (-11.2, 15.5)]; b.prism(p, 0, 26.4, solid('8f5140'), None); f = Front(b, (-11.2, 15.5), (-11.2, -15.5)); f.gable(0, f.width, 26.4, 4.5, solid('8f5140'), 0, -18.8, None, solid('6f706c')); b.face([(7.6, -15.5, 26.4), (7.6, 15.5, 26.4), (7.6, 0, 30.9)], solid('8f5140'))   # a fortress of dark brick with three tall arches
    f.arches(3, .5, 6.2, 19, pane, 7.5, 23.5); f.arch(3.6, 1.9, 6.6, 12.5, pane); f.arch(27.4, 1.9, 6.6, 12.5, pane); f.arches(3, .5, .3, 5, pane, 7.5, 23.5); f.panes(9, .4, 20.4, 23, pane, 2, 29); f.arches(3, .5, 24.4, 28.4, pane, 11, 20)
    g = Front(b, (-11.2, -15.5), (7.6, -15.5)); g.arches(2, .42, 6.2, 19, pane, 2, 17); g.panes(6, .4, 20.4, 23.4, pane, 1, 18); g.arches(2, .42, .3, 5, pane, 2, 17); out.append(b)
    r = stone('9a5342', '363c40', bay=3.9, floor=4.5, x=(.2, .8), y=(.14, .82), deep=.5); b = city('Puck Building', 1007941, [(8, solid('9a5342')), (400, r)], turn=-25, least=2); p = [(-17.8, -30.5), (17.9, -39), (12.1, 38.5), (-9.1, 39)]; dark = solid('30353a')   # rows of round arches, five floors in three bands
    for f, n in zip(fronts(b, p), (9, 18, 5, 17)): f.arches(n, .74, .4, 7.4, dark, v=.12); f.cornice(7.9, .5, .45, solid('9a5342')); f.cornice(23.4, .5, .45, solid('9a5342')); f.cornice(31.2, .9, .8, solid('9a5342'))
    b.box(11.4, 37.2, 1.1, 1.1, 32.4, 36.4, style('village gilt', tone('c9a04e', WALL), kind='solid', shine=.5, night=.3), None); out.append(b); return out


def low_front(b, axis):
    """The Front of a modelled building's widest wall on its low side of an axis, for hanging a cornice on."""
    w = [(q[:, axis].mean(), q) for q in ((p @ np.r_[np.c_[b.R.T, [0, 0]], [[0, 0, 1]]]) for _, p in b.faces) if np.ptp(q[:, axis]) < 1.2 and np.ptp(q[:, 1 - axis]) > 6 and np.ptp(q[:, 2]) > 6]
    if not w: return None
    m = min(v for v, _ in w); q = np.concatenate([q for v, q in w if v < m + 1.5]); lo, hi = q[:, 1 - axis].min(), q[:, 1 - axis].max(); return Front(b, (lo, m), (hi, m)) if axis == 1 else Front(b, (m, hi), (m, lo))


def add_top(b, z, high, out, look):
    """A cornice along the front that looks to the high side of the x axis."""
    q = np.concatenate([p @ np.r_[np.c_[b.R.T, [0, 0]], [[0, 0, 1]]] for _, p in b.faces]); x = q[:, 0].max(); s = q[np.abs(q[:, 0] - x) < 1]; f = Front(b, (x, s[:, 1].min()), (x, s[:, 1].max())); f.cornice(z, high, out, look)


def police_hq():
    """The old police headquarters, 240 Centre Street: a palace of limestone with a dome."""
    lime, green = stone('d5ccb8', bay=3, floor=5, x=(.3, .7), y=(.16, .8)), solid('93a99a'); inner = looks([(7, stone('c4bba8', bay=3, floor=7, x=(.3, .7), y=(.14, .8))), (400, lime)], None, solid('8f9a94'))
    b = modelled('240 Centre Street (old Police Headquarters)', 1075959, lambda z, n, c, low, high, area: False if z > 29.5 and np.hypot(c[0] + 4, c[1] + 3.2) < 9 else inner(z, n, c, low, high, area), GRID, 2.5, [7, 29.5]); x, y = -4, -3.2
    b.prism(circle(x, y, 7.6, 12), 29.2, 34, solid('d5ccb8')); b.prism(circle(x, y, 6.4, 14), 34, 43.4, stone('d5ccb8', bay=2.8, floor=9.4, x=(.24, .76), y=(.1, .84), start=34, deep=.8), False); ledge(b, circle(x, y, 6.4, 14), 42.6, 1, .8, solid('d5ccb8')); dome(b, x, y, 6.2, 43.6, 8.6, green, 14, 5); b.prism(circle(x, y, 1.5, 8), 52, 55.4, solid('d5ccb8'), False); spire(b, circle(x, y, 1.7, 8), 55.4, 58.6, green); return b


def con_ed():
    """The Con Edison tower: a clock on each side, a temple on top, a bronze lantern above, all lit at night."""
    lime, glow, green = stone('d8cfba', bay=2.6, floor=3.95, x=(.28, .72), y=(.2, .8)), stone('ddd4bf', bay=2.7, floor=11, x=(.28, .72), y=(.02, .86), start=116.5, deep=1.4, night=.55), lit('lantern', '9ab59e', .8)
    b = osm('Consolidated Edison Building', [(12, stone('cfc6b2', bay=4.2, floor=12, x=(.26, .74), y=(.08, .82))), (88, lime), (400, solid('d8cfba', night=.45))], {'#b4cfb0': green}, slope=solid('d8cfba', night=.45), change=lambda bl: [q for q in bl if q[0].area > 1.6 and not 124 < q[3] < 127 or q[3] > 140])
    b.prism(rect(-31.8, -15.1, 16, 15.4), 116.5, 127.5, glow, solid('d8cfba')); face = lit('clock', 'f0ead8', .9)
    for f in fronts(b, [(-43.9, -27), (-19.6, -26.9), (-19.6, -3), (-43.9, -3.1)]):
        m = f.width / 2; f.panel([(m + 3 * np.cos(q), 97.5 + 3 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 13)[:-1]], face, .12); f.panel([(m - .2, 97.3), (m + .2, 97.3), (m + .1, 100.1), (m - .1, 100.1)], solid(DARK), .2); f.panel([(m - .2, 97.7), (m - .2, 97.3), (m + 2, 96.4), (m + 2, 96.7)], solid(DARK), .2)
    return b


def union_square():
    out = [con_ed()]; tan = stone('a9826a', '3e484d', 'b8967b', bay=2.9, floor=2.85, x=(.2, .8), y=(.26, .84), gloss=.65)
    out.append(osm('Zeckendorf Towers', [(24, stone('9c7a66', '3c464b', bay=5, floor=5, x=(.16, .84), y=(.16, .84))), (85.2, tan), (400, stone('a9826a', bay=5, floor=9.6, x=(.3, .7), y=(.2, .7)))], slope=lit('zeckendorf', '9da59a', .9), change=lambda bl: [q for q in bl if q[0].area > 30]))
    b = osm('One Union Square South', [(27.2, stone('97695a', '4a585f', bay=5, floor=6.7, x=(.12, .88), y=(.1, .86), gloss=.8)), (400, stone('9d7362', '46535a', bay=2.8, floor=3.2, x=(.18, .82), y=(.2, .86)))], {'#778899': glazed('8c9aa2', '5a6c78')}, slope=solid('8a7a70')); f = Front(b, (13.4, 31.3), (-49.3, 31.3)); m = 25.4   # Metronome: rings of brick around a dark hole, and a clock of fifteen digits
    f.box(m - 8.5, m + 8.5, 5, 34, solid('8d6153'), .5, -2); disc = lambda u, z, r, look, v: f.panel([(u + r * np.cos(q), z + r * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 15)[:-1]], look, v)
    disc(m, 22, 6.6, solid('a67a68'), .58); disc(m, 22, 4.9, solid('8d6153'), .64); disc(m, 22, 3.4, solid('b79a72'), .7); disc(m, 22, 1.6, solid('151617'), .76); f.pane(m - .35, m + .35, 6, 31.5, solid('c2a255'), .82)
    led, black = lit('digits', 'd9702e', 1.4), glazed('30373b', '1f262a', bay=2, floor=5, shine=.4); f.box(m - 28.5, m - 9.5, 17.6, 21.4, black, .4, 0)
    for k in range(15): f.pane(m - 27.8 + k * 1.2, m - 27 + k * 1.2, 18.4, 20.6, led, .5)
    out.append(b)
    b = Building('W Union Square (Guardian Life)', -3255.9, 731.6, -29); p = [(-17.6, -12.5), (17.6, -12.5), (17.6, 12.5), (4.7, 12.5), (4.7, 4.4), (-3.5, 4.4), (-3.5, 12.5), (-17.6, 12.5)]; pale = solid('c9c1b1'); b.prism(p, 0, 14, stone('bdb5a5', bay=4.3, floor=7, x=(.2, .8), y=(.08, .84)), False); b.prism(p, 14, 73, stone('c9c1b1', bay=2.2, floor=3.9), None); ledge(b, p, 70.6, 2, 1.7, pale); ledge(b, p, 13.4, 1, .6, pale)   # a mansard of four floors over a wide cornice
    r = [(-17, -12), (17, -12), (17, 12), (-17, 12)]; b.loft([(73, r), (87.5, scaled(r, .84, .78)), (91.8, scaled(r, .66, .52))], S('6f7a74', '394248', bay=4.3, floor=5, x=(.32, .68), y=(.16, .74), start=73, gloss=.6), None); out.append(b)
    out.append(modelled('Decker Building', 1016085, by_side([(400, stone('c9bca2', '383f43', bay=1.55, floor=4.1, x=(.2, .8), y=(.14, .82), deep=.5))], stone('a4806a', bay=5, floor=4.1, x=(.4, .6), y=(.3, .7)), lambda n: n[0] > .7), GRID, 1)); add_top(out[-1], 45, 1.4, 1.3, solid('c9bca2'))
    out.append(city('Bank of the Metropolis (31 Union Square West)', 1078701, [(12, stone('d3cab6', bay=3.6, floor=12, x=(.24, .76), y=(.06, .82))), (400, stone('d3cab6', bay=2.3, floor=3.9))], least=1.5))
    out.append(osm('Century Building', [(5.4, stone('b9ab96', bay=4.4, floor=5.4, x=(.1, .9), y=(.06, .84))), (400, stone('95594a', '383d40', 'cfc2a8', bay=2.4, floor=4.3, x=(.24, .76), y=(.18, .8)))], slope=solid('6f7472')))
    b = Building('44 Union Square (Tammany Hall)', -3272.4, 692.1, -29.1); p = [(-22.4, -11.6), (15.3, -11.6), (15.3, -12.9), (22.5, -12.9), (22.5, 12.8), (-22.4, 12.8)]; stone_ = solid('d5ccb9'); b.prism(p, 0, 5.6, stone('cfc6b3', bay=4.5, floor=5.6, x=(.14, .86), y=(.05, .84)), False); b.prism(p, 5.6, 17.4, stone('9a5a48', '3a4145', bay=4.5, floor=5.9, x=(.32, .68), y=(.14, .78), start=5.6), None); ledge(b, p, 16.6, 1.1, .8, stone_)
    f = Front(b, (-22.4, 12.8), (-22.4, -11.6)); f.portico(4, 5.4, 19, 5.8, 16.4, .55, stone_, 1, 1.4, 2.6, cap=.1); e = lambda k, dx=0: np.array([(20.5 * k * np.cos(t) + dx, 11 * k * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 21)[:-1]])   # the glass turtle shell of 2020
    b.loft([(17.4, e(1)), (20.5, e(.985)), (23.6, e(.9, -.4)), (25.8, e(.7, -.8)), (27, e(.4, -1.2)), (27.3, e(.03, -1.5))], S('c5cbca', '6f8791', bay=1.9, floor=1.5, kind='strips', x=(.07, .93), y=(.08, .92), gloss=1, shine=.4, night=.35, vary=.3)); out.append(b)
    out.append(city('Siegel-Cooper Store', 1080644, [(7, stone('cdc5b4', bay=5.4, floor=7, x=(.1, .9), y=(.06, .82))), (400, stone('d8d0bd', bay=2.7, floor=4.9, x=(.2, .8), y=(.14, .84)))], least=4)); f = low_front(out[-1], 0)
    if f: w = f.width; m = w / 2; f.box(m - 9, m + 9, 0, 37.6, solid('d8d0bd'), 1.4, -4); f.arch(m, 9.4, .4, 17, solid(DARK), 1.5); f.columns(4, m - 7.6, m + 7.6, 1.9, 17.8, 30, .6, solid('d8d0bd'), cap=.1); f.pane(m - 6.8, m + 6.8, 18.5, 29.5, solid('3a4246'), 1.5); f.cornice(31, 1.6, 1.8, solid('d8d0bd'))
    return out


def cooper():
    out = []; brown, dark = solid('9d7d69'), solid('30353a'); b = Building('Cooper Union Foundation Building', -3422.4, -66.7, -29.3); p = [(-13.8, 22.8), (-12.7, 19.1), (-20.6, 16.8), (-4.7, -29.5), (20.7, -29), (20.7, 29.4), (9.9, 26.2), (8.9, 29.4)]; arcade = stone('9d7d69', '353b3f', bay=3.7, floor=5, x=(.26, .74), y=(.12, .84), deep=.5); b.prism(p, 0, 27.9, arcade, None); ledge(b, p, 27, 1.2, .9, brown); ledge(b, p, 7.4, .7, .5, brown)
    b.prism([(-3.7, -28.5), (19.7, -28), (19.7, 10), (9.5, 10), (9.5, -4), (-9.6, -11.4)], 27.9, 34, stone('9d7d69', '353b3f', bay=3.7, floor=6, x=(.26, .74), y=(.14, .8), start=27.9)); b.prism(circle(8.4, -21.6, 5, 12), 34, 38, stone('b0a08c', bay=2.6, floor=4)); f = Front(b, (-4.7, -29.5), (20.7, -29)); f.box(-.2, f.width + .2, 0, 27.9, brown, .4)
    f.arches(5, .66, .3, 7, dark, 1, f.width - 1, v=.5)
    for z in (9.2, 15.4, 21.4): f.arches(9, .56, z, z + 4.4, dark, 1, f.width - 1, v=.5, steps=5)
    f.panel([(f.width / 2 + 1.5 * np.cos(q), 31 + 1.5 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 13)[:-1]], solid('e3dcc8'), .1); out.append(b)
    out.append(cooper41()); black = glazed('2f373c', '262f36', '3a444a', bay=1.6, floor=4.2, y=(.1, 1), shine=.7, vary=.22); out.append(osm('51 Astor Place', black, slope=black)); out.append(osm('Astor Place Tower', [(12.1, stone('d9d3c6', '4e5c63', bay=3, floor=6, x=(.12, .88), y=(.1, .9), gloss=.8)), (400, glazed('9db1ba', '7d99a8', '8ba3af', bay=1.6, floor=3.3, y=(.08, 1), shine=.7, vary=.25))]))
    # heights and outlines of this one from the laser scan of 2017: glass that leans out towards the west on its way up
    b = Building('The Standard, East Village', -3449, -246.6, -29.9); low = stone('8d8a84', '4b575e', bay=3, floor=4.5); b.prism([(-12.5, -3), (6, -3), (6, 3), (-12.5, 4.5)], 0, 13, low); b.prism([(-12, 20), (5.6, 20), (5.6, 26), (-12, 26)], 0, 15.4, low); b.prism([(-12, 4.5), (15.6, 4.5), (15.6, 20), (-12, 20)], 0, 5, low)
    w = S('e2e5e4', '8ba0aa', 'd5dad9', bay=1.5, floor=3.05, x=(.08, .72), y=(.12, .92), gloss=1, vary=.45, shine=.3); foot, body = [(-4.6, 4), (-1.5, 2.6), (3, 2.3), (15.2, 5), (15.8, 14), (14.4, 18.6), (9, 19.8), (-1, 20.2), (-4.4, 19.4)], [(-6, 3.6), (-1.6, 2.4), (3, 2.1), (15.4, 4.9), (16.2, 14), (14.6, 18.9), (9, 20.2), (-1.4, 21), (-6, 20)]
    b.loft([(5, foot), (61.3, body)], w, None); b.prism([(-6, 3.6), (-1.6, 2.4), (10, 5.8), (10.4, 15), (2, 19.6), (-1.4, 21), (-6, 20)], 61.3, 71, w); b.prism([(-1.3, 7), (6.7, 7), (6.7, 15), (-1.3, 15)], 71, 75, w); out.append(b); return out


def cooper41():
    """41 Cooper Square: a skin of perforated steel, folded and torn open in the middle."""
    b = Building('41 Cooper Square', -3400.8, -165.1, -29); steel, dark = S('adb1b2', '8a9093', bay=3.05, floor=4.2, x=(.1, .9), y=(.1, .9), gloss=.35, shine=.4, vary=.5), glazed('6a767c', '34424a', bay=1.6, floor=4.2, y=(.12, .98), night=.25); b.prism(rect(0, 0, 28.6, 53.4), 0, 36.6, dark, None); e = [(-15, -27.3), (14.9, -27.3), (14.9, 27.3), (-15, 27.3)]
    for i, f in enumerate(fronts(b, e)):
        if i != 3: f.pane(0, f.width, 5.2, 37.5, steel, 0); continue
        L = f.width; P = lambda u, z, v: f.at(u, v, z); g = ((23, 5, .4), (25.5, 11, 1.8), (21, 20, 2.9), (24.5, 29, 1.7), (23.5, 37.5, .3)); h = ((29, 5, .4), (32.5, 11, 1.9), (30, 20, 2.5), (35.5, 29, 1.5), (37, 37.5, .3)); mid = (11, 19, 1.9); far = (45, 21, 2.1)
        for edge, c, s in ((((0, 37.5, 0), (0, 5, 0), *g), mid, 1), (((L, 5, 0), (L, 37.5, 0), *h[::-1]), far, 1)):
            for a, d in zip(edge, (*edge[1:], edge[0])): b.face([P(*a), P(*d), P(*c)], steel)
        for a, d in zip(g, g[1:]): b.face([P(*a), P(a[0] + .8, a[1], -.7), P(d[0] + .8, d[1], -.7), P(*d)], solid('c9cccc'))
        for a, d in zip(h, h[1:]): b.face([P(a[0] - .8, a[1], -.7), P(*a), P(*d), P(d[0] - .8, d[1], -.7)], solid('c9cccc'))
    for u in np.linspace(-24, 24, 9):   # leaning columns under the skin
        b.beam((-14.6, u, 0), (-14.6, u + 2, 5.2), .5, solid('b9bab7'))
    return b


def village():
    out = []; red = stone('9a4f3e', '363b3f', 'cdbfa8', bay=3.1, floor=6.4, x=(.3, .7), y=(.16, .82), deep=.5); slate = solid('6f7679'); band = solid('cdbfa8')
    b = Building('Jefferson Market Library', -4155.3, 513.4, GRID); g = shapely.simplify(shapely.union_all(Model.read(1082668)[1]), .5); q = (np.array(shapely.get_parts(g)[0].exterior.coords)[:-1, :2] - (b.x, b.y)) @ b.R.T; b.prism(q, 0, 18.5, red, slate)   # outline from the city's footprints, heights of walls, roofs and tower from the laser scan of 2017
    x, y = 7.2, 16.7; o = circle(x, y, 4.3, 8, 22.5); b.prism(o, 0, 43.6, stone('9a4f3e', bay=3.3, floor=15.6, x=(.3, .7), y=(.52, .86), start=28), False); ledge(b, o, 43, 1, .8, band); spire(b, grown(o, .4), 44, 53.4, slate); ledge(b, o, 34.4, .7, .4, band); ledge(b, o, 18.3, .7, .4, band)
    for i, f in enumerate(fronts(b, o)):
        if i % 2 == 0: m = f.width / 2; f.panel([(m + 1.25 * np.cos(q), 40.6 + 1.25 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 11)[:-1]], lit('jefferson clock', 'ece6d3', .8), .1)
    b.loft([(18.5, [(-8.6, -10.6), (11.4, -10.6), (11.4, 3.4), (-8.6, 3.4)]), (27, [(-6.8, -3.6), (11.4, -3.6), (11.4, -3.6), (-6.8, -3.6)])], slate)   # one steep roof across, lower ones on both sides of it
    b.loft([(18.5, [(-6.4, 3), (11.2, 3), (11.2, 12.4), (2, 13)]), (21.6, [(-3.6, 3), (9, 3), (9, 9.8), (3, 10.4)])], slate, slate); b.loft([(18.5, [(11.2, -10), (-7, -10), (-4.6, -14), (.6, -18), (11.2, -18.6)][::-1]), (21.6, [(9, -10), (-4.4, -10), (-2.6, -12.4), (1.4, -15.4), (9, -15.8)][::-1])], slate, slate)
    for u, v, r, h in ((-8.4, 6, 1.7, 21.5), (8.6, -20, 2, 21)): b.prism(circle(u, v, r, 8), 0, h, solid('9a4f3e'), False); spire(b, circle(u, v, r + .3, 8), h, h + 4.5, slate)
    f = Front(b, (11.6, -18.4), (11.6, 11)); f.gable(7.8, 21.8, 18.7, 8.4, solid('9a4f3e'), .3, -8, None, slate); f.gable(.6, 6.6, 18.7, 4, solid('9a4f3e'), .3, -5, None, slate); f.box(9, 20.6, 9.4, 18.5, solid('9a4f3e'), .25); f.arches(2, .7, 10.2, 17.6, solid(DARK), 9.4, 20.2, v=.33); f.cornice(8.8, .6, .35, band); f.cornice(4.4, .6, .35, band); out.append(b)
    marble, roof = stone('dcd7ca', '35393f', bay=3.4, floor=9, x=(.32, .68), y=(.16, .84), deep=.5), solid('8a8e8c'); b = Building('Grace Church', -3446.7, 223.7, -12.4); pale = solid('dcd7ca')   # white marble, with a spire that stops the view up Broadway
    for x0, x1, y0, y1, h, rise, along in ((-28, 16, -9.6, 2.2, 13.4, 6.2, 1), (4, 13.6, -22.9, 14, 13, 5.4, 0), (14, 31, 9, 24, 9, 7.5, 0), (16, 33.6, -24.4, -10.6, 14, 5, 1)):
        q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; b.prism(q, 0, h, marble, False)
        for s in (0, 1): a = (q[3], q[0]) if along and s == 0 else (q[1], q[2]) if along else (q[0], q[1]) if s == 0 else (q[2], q[3]); f = Front(b, *a); f.gable(-.2, f.width + .2, h, rise, pale, .1, -((x1 - x0) if along else (y1 - y0)) / 2, None, roof)
    b.prism([(-28, -17.6), (10, -17.6), (10, -9.6), (-28, -9.6)], 0, 8.4, marble, roof); b.prism([(-25, 2.2), (4, 2.2), (4, 10.4), (-25, 10.4)], 0, 8.4, marble, roof); t = rect(-30, -4, 7.4, 7.6); b.prism(t, 0, 27, stone('dcd7ca', '35393f', bay=7.4, floor=13.5, x=(.34, .66), y=(.24, .82), deep=.6), pale); ledge(b, t, 26.4, .9, .5, pale)
    for x_, y_ in grown(t, -.7): spire(b, rect(x_, y_, 1.3, 1.3), 27, 34, pale)
    b.prism(circle(-30, -4, 3.1, 8, 22.5), 27, 37, stone('dcd7ca', bay=2.4, floor=10, x=(.3, .7), y=(.1, .82), start=27), pale); spire(b, circle(-30, -4, 3.1, 8, 22.5), 37, 69.5, pale); out.append(b)
    amber, cream = stone('b98f68', '383c40', bay=4, floor=9.5, x=(.3, .7), y=(.18, .84)), solid('d9ccb1'); b = Building('Judson Memorial Church', -4094.3, 25.4, -32.8); p = [(-3.8, -15.4), (15.6, -15.4), (15.6, 15.4), (-3.8, 15.4)]; b.prism(p, 0, 17, amber, False); f = Front(b, (15.6, 15.4), (-3.8, 15.4)); f.gable(0, f.width, 17, 4.6, solid('b98f68'), .2, -30.8, cream, solid('9a5a45')); f.arches(3, .62, 6.4, 13.6, solid(DARK), 1.5, f.width - 1.5); f.arch(f.width / 2, 3.4, .3, 5.4, solid(DARK)); f.cornice(5.8, .5, .4, cream)
    t = rect(-8.4, 10.8, 8, 8); b.prism([(-15.7, -9.7), (-3.8, -9.7), (-3.8, 6.8), (-15.7, 6.8)], 0, 24, stone('b98f68', bay=2.6, floor=3.8)); b.prism(t, 0, 40, stone('b98f68', '383c40', bay=2.6, floor=3.9, x=(.3, .7), y=(.2, .78)), False); ledge(b, t, 33.4, .7, .5, cream); ledge(b, t, 39.4, 1.2, 1, cream); spire(b, grown(t, .7), 40.4, 43.6, solid('9a5a45')); out.append(b)   # the bell tower's height is by eye
    b = Building("Lenox Health (O'Toole Building)", -4297.6, 861.3, -29.2); white = S('e6e5df', 'dcdbd4', bay=.6, floor=.6, x=(.04, .96), y=(.04, .96), gloss=.15, vary=.35); dark, tile = solid('343c42'), solid('c9c8c2')   # like a ship: white tiles, each layer out over the one below, scalloped at its foot; heights from the laser scan of 2017
    p = [(-11.5, -30.3), (28.4, -30.3), (28.4, 30.2), (-11.5, 30.2)]; b.prism(grown(p, -3.4), 0, 6.4, glazed('50595e', '39464d', bay=2, floor=4.6), False)
    for k, (z0, z1) in enumerate(((5.6, 11.9), (11.9, 18.4))):
        r = grown(p, -2 + 2 * k); b.prism(r, z0, z1, white, None, tile)
        for i, f in enumerate(fronts(b, r)):
            if i in (0, 1, 2): n = int(round(f.width / 4.6)); [f.panel([(u - 1.75, z0), (u + 1.75, z0), (u + 1.25, z0 + 1.5), (u, z0 + 2.1), (u - 1.25, z0 + 1.5)], dark, .08) for u in f.spread(n, 1, f.width - 1)]
    b.prism([(-11.5, -29.8), (4.8, -29.8), (4.8, 28.8), (-11.5, 28.8)], 18.4, 22.4, white); b.prism([(-16.7, -31.4), (-11.5, -31.4), (-11.5, 30.6), (-16.7, 30.6)], 0, 27, white)
    for y in np.linspace(-23, 21, 8): b.prism([(-10, y - 1.2), (3, y - 1.2), (3, y + 1.2), (-10, y + 1.2)], 22.4, 25.9, tile)   # the skylights in a row
    b.prism(circle(21.6, -.4, 3.8, 14), 18.4, 24, white); b.prism(circle(5.5, 13.6, 7, 16), 18.4, 21.3, white); b.prism([(-31, -25), (-16.7, -25), (-16.7, -13), (-31, -13)], 0, 21.6, white); b.prism([(-31, -28.4), (-16.7, -28.4), (-16.7, -.4), (-31, -.4)], 0, 7.4, white); out.append(b)
    p = [(-13.9, -28.5), (2, -17.2), (1.2, -.5), (11.4, 9.8), (.4, 27.4), (-12.6, 19.5), (-13.4, 18), (-12, 14.3), (-13.9, 7.3)]; b = Building('One Jackson Square', -4424.5, 1026.3, 25.2); w = S('8f9698', '6d8088', bay=1.3, floor=3.35, kind='bands', x=(.05, .95), y=(.1, .84), gloss=1, vary=.4, shine=.3)   # glass that ripples along Greenwich Avenue
    def wave(q, k, i0=8): l = []; q = np.array(q, float); [l.extend([a + (c - a) * t + np.array([(c - a)[1], -(c - a)[0]]) / np.hypot(*(c - a)) * (k * np.sin(t * np.pi * 5) if i == i0 else 0) for t in (np.linspace(0, 1, 20)[:-1] if i == i0 else (0,))]) for i, (a, c) in enumerate(zip(q, np.roll(q, -1, 0)))]; return l
    b.prism(wave(p, 1.1), 0, 21.8, w); b.prism([(2, -17.2), (8.5, -12.2), (8.6, 5), (1.2, -1)], 0, 5.5, w)   # steps from the laser scan of 2017: seven floors along Greenwich Avenue, eleven where it meets Eighth
    b.prism(wave([(-11.2, -25), (.6, -16.8), (.1, 0), (-3.9, 4.6), (-11.2, 11.6)], 1.1, 4), 21.8, 26.2, w); b.prism(wave([(0, -.6), (10.3, 10.4), (3.7, 21), (-.5, 25.8), (-10.3, 19.2), (-10.7, 11.6)], 1.1, 5), 21.8, 39.7, w); b.prism([(3.3, 5.6), (10.1, 12), (4.1, 20.4), (-4.3, 12.8)], 39.7, 44.6, w); out.append(b)
    p = [(13.9, -18.1), (1.7, -17.2), (-1.4, -13.9), (-1.9, -10.5), (.9, -5.1), (2.3, 2.9), (2.2, 5), (-.5, 9.7), (-.8, 14.3), (.4, 17.8), (22.7, 24.2), (22.7, 30.9), (4.6, 29.3), (-8.7, 30.9), (-15.9, 28.8), (-21, 23.4), (-22.8, 17.3), (-21.8, 11.2), (-16.7, 3.4), (-15, -2.5), (-15.3, -8.6), (-19.2, -18.9), (-17.7, -25.5), (-14.4, -29.1), (-9.9, -30.9), (4.4, -27.7), (14.3, -27.7)]
    b = Building('160 Leroy Street', -5072.3, 17.7, -9.3); w = S('dfe0da', '7b929d', bay=1.6, floor=3.9, kind='bands', x=(.03, .97), y=(.14, .84), gloss=1, vary=.3); b.prism(p, 0, 48.7, w); b.prism(circle(-7.4, 17, 9.6, 20), 48.7, 52.6, w); b.prism(circle(-8.2, -19, 9.4, 20), 48.7, 52.3, w); b.prism(circle(-9, 17.6, 5.8, 14), 52.6, 58.4, w); out.append(b); p = [(-22.3, -26.4), (22.2, -26.4), (22.2, .3), (13.7, 1.7), (13.7, 26.4), (-22.3, 26.4)]; b = Building('565 Broome', -4697.7, -660.4, -6.9); w = glazed('d3d8d7', '8ea5b0', 'b9c4c6', bay=1.5, floor=3.6, y=(.12, .98), shine=.45, vary=.25); b.prism(p, 0, 12, w)
    for x0 in (-21.4, .6): b.prism([(x0 + (10.3 + s * (10.3 - 3) + 3 * np.cos(q)), -14 + t * (12 - 3) + 3 * np.sin(q)) for s, t, a in ((-1, -1, 180), (1, -1, 270), (1, 1, 0), (-1, 1, 90)) for q in np.radians(np.linspace(a, a + 90, 5))], 12, 96, w)   # two towers with round glass corners; how they stand on the plot is by eye
    out.append(b)
    brass = S('8f7e62', '49565c', bay=2.4, floor=3.75, kind='bands', x=(.03, .97), y=(.42, .96), gloss=.85, shine=.2, vary=.35); b = city('New School University Center', 1088879, brass, turn=GRID, least=3); glass = glazed('9aa5a8', '5e7480', bay=1.4, floor=1.6)   # stairs climb behind slanting glass
    for a, c, l in (((-22.7, 31.8), (-22.7, -31.7), ((4, 4, 26, 25), (34, 25, 58, 5))), ((20.5, 31.8), (-22.7, 31.8), ((8, 25, 32, 6),)), ((-22.7, -31.7), (22.7, -31.7), ((8, 5, 32, 25),))):
        f = Front(b, a, c)
        for u0, z0, u1, z1 in l: f.panel([(u0, z0 - 2), (u1, z1 - 2), (u1, z1 + 2), (u0, z0 + 2)] if u1 > u0 else [], glass, .14)
    out.append(b)
    sand = S('a5735e', '3b3834', bay=4.75, floor=13.6, x=(.2, .8), y=(.06, .94), gloss=.5, deep=1.3, start=2, vary=.4); out.append(osm('Bobst Library', [(400, sand)], change=lambda bl: [q for q in bl if q[2] > 1])); conc = S('cdb899', '3d3d3a', bay=3.2, floor=2.86, x=(.15, .85), y=(.3, .9), gloss=.7, vary=.6, deep=.7)   # buff concrete, a deep grid
    for n in ('Silver Tower, 100 Bleecker', 'Silver Tower, 110 Bleecker', '505 LaGuardia Place'): out.append(osm(n, conc, turn=-33))
    out.append(city('Brown Building (Triangle Shirtwaist)', 1008823, stone('c3ad8d', bay=2.6, floor=4.2, x=(.2, .8), y=(.2, .82)), least=1.5)); return out


def riverside():
    """Along the Hudson and the High Line."""
    out = [whitney()]; metal = S('b9b9b2', '8297a2', bay=3.6, floor=3.05, x=(.05, .95), y=(.08, .96), gloss=1, vary=.4, deep=.4); out.append(osm('The Standard, High Line', [(5.1, stone('6f5a4e', bay=4, floor=5)), (15.1, solid('8f8e88')), (400, metal)], {'#a7aeaa': metal}, turn=-49, change=lambda bl: [q for q in bl if q[0].area > 3]))
    p = [(-21.4, -31.8), (21.5, -31.8), (11.7, -.9), (.8, -.6), (.9, 26.1), (-5, 26.2), (-4.9, 31.8), (-20.6, 30.7)]; b = Building('40 Tenth Avenue (Solar Carve)', -4907.6, 1291.6, -28.4); w = glazed('8ea0a8', '5a7482', '74909c', bay=1.5, floor=4.6, y=(.05, 1), shine=.55, vary=.35); b.prism(p, 0, 12.3, w)   # its corners are cut like a gem so that the sun still reaches the park
    ring = lambda c, d: [(-21.2 + c, -31.8), (18.8 - c, -31.8), (18.8, -31.8 + 1.4 * c), (10.4, -1.2 - d), (10.4 - d, -.2), (-1, .4), (-1, 25.5 - d), (-1 - d, 30.5), (-21 + c, 30.5), (-21, 30.5 - 1.4 * c), (-21, -31.8 + 1.4 * c)][:11]; b.loft([(12.3, ring(.3, .3)), (34, ring(7.6, 4)), (56, ring(.8, .6)), (60.7, ring(.3, .3))], w, None); out.append(b)
    out.append(osm('Chelsea Market', [(6.4, stone('8c5340', '3a4144', bay=4.6, floor=6.4, x=(.14, .86), y=(.08, .82))), (400, stone('95604c', '3b4347', bay=2.7, floor=4.3, x=(.2, .8), y=(.2, .82)))], {'#ff0000': stone('8c4638', bay=2.7, floor=4.3), '#000000': S('4a4f52', bay=3, floor=4)}, least=1.5))
    grey = S('857a6e', '78909b', '6d645a', bay=4.7, floor=3.45, x=(.14, .86), y=(.1, .93), gloss=1, vary=.35, deep=.2); b = Building('Lantern House', -4802.3, 1690.8, GRID)   # every two floors of windows swell outwards like a lantern
    for q, h in (([(-49, -28.6), (7.8, -28.6), (7.8, -14), (-14, -.2), (-49, -.2)], 75.6), ([(24.6, -27.2), (49.2, -27.2), (49.2, 28), (24.6, 28)], 36)):
        r, z = [], 5.4 if h < 40 else 8.4; b.prism(grown(q, -1), 0, z, stone('6f665b', '55656d', bay=4.7, floor=5), False); n = int((h - z - 1.2) / 6.9)
        for k in range(n): r += [(z + k * 6.9, grown(q, -.7)), (z + k * 6.9 + 2.1, grown(q, .1)), (z + k * 6.9 + 4.8, grown(q, .1))]
        b.loft([*r, (z + n * 6.9, grown(q, -.7)), (h, grown(q, -.7))], grey, None)
    b.prism([(-3.2, -.2), (7.6, -.2), (7.6, 27.9), (-3.4, 27.8)], 0, 36, stone('8d5a49', bay=2.6, floor=4)); out.append(b)
    b = Building('One High Line', -4865, 1640.7, GRID); w = stone('b7a68c', '5e737e', '9c8b70', bay=3.7, floor=3.55, x=(.12, .88), y=(.12, .9), gloss=1, deep=.4, vary=.35)   # two towers that lean and twist away from each other; the corners at mid-height are measured, the twist is by eye
    for q, h, d in ((np.array([(-33.4, -22.5), (-7.9, -11.2), (-21.4, 22.4), (-51.4, 22)]), 122.4, ((6, 1), (-6, 2), (5, 0), (-5, -1))), (np.array([(15.3, -24.1), (54.3, -22.9), (39.4, 15.5), (6.1, 0)]), 90, ((5, 0), (-6, -1), (5, 1), (-4, 2)))):
        d = np.array(d, float); b.loft([(h * t, q + d * (1 - 2 * t)) for t in np.linspace(0, 1, 7)], w, None)
    out.append(b); tiles = S('4a5357', '7f98a4', '3f474b', bay=1.9, floor=2.1, x=(.05, .95), y=(.05, .95), gloss=1, shine=.5, vary=1.1); out.append(osm('100 Eleventh Avenue', [(20.1, glazed('8a979c', '5c717c', bay=1.9, floor=2.4, vary=.5)), (400, tiles)], change=lambda bl: bl))   # about 1,650 panes, each tilted its own way
    meier = S('e6e9e9', '8ea7b2', bay=3.1, floor=3.45, x=(.04, .96), y=(.12, .97), gloss=1, vary=.3); out += [city('173 Perry Street', 1086051, meier, least=1.5), city('176 Perry Street', 1080244, meier, least=1.5), osm('165 Charles Street', meier)]
    out.append(osm('Superior Ink', [(400, stone('b99a7c', '444f55', bay=2.9, floor=3.5, x=(.18, .82), y=(.18, .84)))], {'#babcaf': S('b5b7ae', '586971', bay=2.9, floor=3.5, x=(.1, .9), y=(.1, .9))}))
    pink = stone('c48f82', '3b4145', 'd5ab9d', bay=3.4, floor=5.2, x=(.28, .72), y=(.14, .84)); b = city('Palazzo Chupi', 1087671, [(26.9, stone('b58a76', bay=3, floor=4.4)), (400, pink)], turn=10.9, least=1.5); f = Front(b, (-11, 12.7), (-11, -7.8)); f.arches(4, .5, 28.4, 36.6, solid(DARK), 5, 19, v=.1); out.append(b)
    red, dark = stone('9b5442', '373d41', bay=3.8, floor=4.3, x=(.28, .72), y=(.2, .8)), solid('30353a'); b = Building('The Archive (666 Greenwich Street)', -4914.1, 256.4, -8.3); p = [(-34.3, -40.5), (-30.5, -44), (27.2, -42.6), (29.8, -39), (34.2, 40.3), (30.1, 43.8), (-34.3, 20.4)]; [b.prism(p, z0, z1, l, None if z1 > 50 else False) for z0, z1, l in ((0, 13, solid('9b5442')), (13, 40.4, red), (40.4, 50.9, solid('9b5442')))]; b.prism(scaled(p, .62), 50.9, 57.4, red); ledge(b, p, 49.6, 1.2, .7, solid('9b5442')); ledge(b, p, 12.6, .9, .5, solid('9b5442'))   # a customs warehouse: two rows of great arches
    for f, n in zip(fronts(b, p), (0, 8, 0, 11, 0, 9, 8)):
        if n: f.arches(n, .66, .4, 11.6, dark, v=.1); f.arches(n, .5, 41.6, 48.6, dark, v=.1)
    out.append(b); return out


def whitney():
    """The Whitney Museum: pale blue-grey steel plates, terraces like decks to the east, big windows to the river."""
    skin, glass = S('b3bec4', 'a3afb6', bay=1.1, floor=60, x=(.06, .94), y=(0, 1), gloss=.3, shine=.35, vary=.25), glazed('8d9ba2', '5a6f7a', bay=1.6, floor=5.8, y=(.08, .96), night=.25); b = osm('Whitney Museum', [(5.8, glass), (400, skin)], roof=None, turn=-3.7); top = solid('9aa5ab', shine=.2)
    q = np.concatenate([p for _, p in b.faces]) @ np.r_[np.c_[b.R.T, [0, 0]], [[0, 0, 1]]]; west = q[:, 0].min()
    f = Front(b, (west, 1.6), (west, -20.4)); f.pane(3, f.width - 3, 9, 13.6, glass, .1); f.pane(3, f.width - 3, 20, 24.4, glass, .1)
    south = Front(b, (west, -20.4), (40, -20.4)); [south.pane(u0, u1, z0, z1, glass, .1) for u0, u1, z0, z1 in ((8, 34, 9.4, 11.6), (8, 34, 14.6, 16.8), (44, 78, 8.4, 12.8), (52, 78, 20, 24.2))]
    for z, x0, x1 in ((25, 24, 34), (32.2, 16, 26), (39.2, 10, 18)): b.beam((x1, -12, z), (x0, -12, z + 7), (2.2, .4), top); b.beam((x1, -12, z + 1.1), (x0, -12, z + 8.1), .12, solid('6b7478'))   # outside stairs from deck to deck; their place is by eye
    b.box(33, 13.1, 37, 14.6, 0, 16.4, S('8b9296', '46525a', bay=1.8, floor=4.1, x=(.1, .9), y=(.3, .8), gloss=.7), None); return b   # the High Line's own house next door; the city's list of heights has the two mixed up


def bowery():
    out = []; mesh, win = S('cdd0cf', 'c0c4c4', bay=.9, floor=1.5, x=(.05, .95), y=(.05, .95), gloss=.4, shine=.3, vary=.25, night=.12), solid('46525a'); b = Building('New Museum', -3619.4, -849.1, -21.4)   # seven boxes in aluminium mesh, each pushed aside a little
    q = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; b.prism(q(-15, 16.2, -11, 11), 0, 5.2, glazed('9aa5a8', '5f727b', bay=2.4, floor=5.2, night=.4), False)
    for r, z0, z1 in ((q(-15, 16.2, -11.1, 11.2), 5.2, 12), (q(-13.2, 10.3, -11.2, 9.4), 12, 18.6), (q(-15.2, 9.3, -11.2, 10.6), 18.6, 25.7), (q(-11, 9.3, -8, 10.6), 25.7, 34.4), (q(-13.4, 7.9, -6, 10.4), 34.4, 42.9), (q(-10, 6.2, -5.9, 8.5), 42.9, 49)): b.prism(r, z0, z1, mesh, None, solid('b5b8b8'))
    f = Front(b, (-13.4, 10.4), (-13.4, -6)); f.pane(1, f.width - 1, 34.7, 35.9, win); f = Front(b, (-13.2, 9.4), (-13.2, -11.2)); f.pane(1, 9, 17.4, 18.3, win); out.append(b)
    b = Building('Bowery Savings Bank (Capitale)', -3818.8, -1236.2, -24.5); p = [(-31.5, 14.9), (-27.5, -14.8), (.2, -14.8), (.2, -.3), (31.5, -.3), (29.5, 14.9)]; pale = solid('d3cab7'); b.prism(p, 0, 23.4, stone('cfc6b3', bay=5, floor=11, x=(.3, .7), y=(.14, .84)), None); f = Front(b, (-31.5, 14.9), (-27.5, -14.8)); f = Front(b, (31.5, -.3), (29.5, 14.9)); f.portico(2, 5, f.width - 5, 1, 15.6, .8, pale, .8, 2.4, 3, 1.6, solid(DARK)); b.prism(rect(-13.9, -.8, 16.4, 16.4), 23.4, 27, pale, S('b9c0bd', '8ba09c', bay=2, floor=2)); out.append(b)
    b = osm("Citizens Savings Bank", [(400, stone('cbc3b2', '363c40', bay=6.4, floor=17, x=(.24, .76), y=(.1, .82), deep=.8))], slope=solid('8d7a58', shine=.15), turn=-29.24); dome(b, 6.1, .3, 1.5, 33.4, 3.4, solid('8d7a58'), 8, 2); out.append(b)
    pix = S('35587c', '5d8dc0', '2c4c70', bay=1.55, floor=3.15, x=(.05, .95), y=(.06, .94), gloss=.55, shine=.15, vary=1.2); out.append(osm('Blue Condominium', [(5.1, S('3a3f44', '55656d', bay=2, floor=5)), (400, pix)], slope=pix))
    out.append(osm('The Bowery Hotel', [(5, stone('6e4c41', bay=4, floor=5, x=(.1, .9), y=(.05, .85))), (400, stone('935c4c', '4a575e', bay=3.9, floor=3.25, x=(.14, .86), y=(.16, .88), gloss=.7, deep=.2))])); out.append(city('Hotel on Rivington', 1075676, glazed('b9c5c8', '839aa4', '9fb0b6', bay=1.6, floor=3.1, vary=.35), least=1.5))
    out.append(city('Forward Building', 1003623, [(6, stone('cfc5b0', bay=4, floor=6, x=(.16, .84), y=(.06, .84))), (400, stone('d8cdb5', '393f43', bay=2.4, floor=3.9, x=(.2, .8), y=(.16, .82)))], turn=6.5)); b = out[-1]; f = Front(b, (8.3, 15.5), (-8.3, 15.5)); f.box(3, 13.6, 44, 49.4, solid('d8cdb5'), .3, -2); f.panel([(8.3 + 1.7 * np.cos(t), 46.6 + 1.7 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 13)[:-1]], solid('ece6d6'), .4)   # the clock of the Yiddish newspaper
    out.append(city('Christodora House', 1004784, [(9, stone('c5b79f', bay=3, floor=4.5, x=(.24, .76), y=(.12, .8))), (400, stone('a37a60', bay=2.6, floor=3.7))], least=1.5))
    b = osm('Con Ed East River Station', [(400, S('8f6a5a', '3b4246', bay=6, floor=14, x=(.36, .64), y=(.2, .82)))], change=lambda bl: [q for q in bl if q[0].area > 100])
    for x, y, z in ((68.4, -15.3, 110), (29.4, -15.8, 110), (-49.2, -19.6, 100), (-103.5, -20.3, 100)): b.loft([(38, circle(x, y, 4.6, 12)), (z, circle(x, y, 3.7, 12))], solid('b9ada0')); b.prism(circle(x, y, 3.8, 12), z - 7, z + .2, solid('8a6f66'), solid('30302f'))   # the four chimneys
    out.append(b); out.append(city('American Thread Building', 1002740, [(9, stone('c2b7a2', bay=4, floor=4.5, x=(.14, .86), y=(.1, .84))), (400, stone('b9906d', '383e42', bay=2.5, floor=4, x=(.2, .8), y=(.2, .82)))], turn=-8.2, least=1.5)); out.append(city('Powell Building', 1083366, [(9.5, stone('bfae97', bay=3.7, floor=4.7, x=(.18, .82), y=(.1, .84))), (400, stone('a8765c', '383e42', 'c5a98a', bay=2.3, floor=4, x=(.22, .78), y=(.18, .8)))], turn=-6.9, least=1.5))
    out.append(osm('35XV', [(30, stone('b5aea3', '4a565d', bay=3, floor=4.2, x=(.22, .78), y=(.16, .84))), (400, glazed('a9bcc6', '7391a1', '8ba5b2', floor=3.3, vary=.3))], slope=glazed('a9bcc6', '7391a1', '8ba5b2', floor=3.3, vary=.3)))
    return out


@lean
def buildings(): return finished([*soho(), police_hq(), *union_square(), *cooper(), *village(), *riverside(), *bowery()])
