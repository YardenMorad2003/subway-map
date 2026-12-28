"""Uptown's museums, theatres, churches, universities, hospitals and old apartment houses.

Shapes come from the city's 3-D model (uptown-model.json); columns, arches, glass and colours are drawn by hand from photographs and common knowledge, their sizes by eye.
"""
import numpy as np

from kit import NAMES, Building, circle, modelled, plain, rect
from uptown_kit import GRID, SHAPES, arched, arches, ball, balconies, bay, box, city, colonnade, column, crown, dome, drop, dull, look, own, side, solid

TRAVERTINE = 'd6cbb8'


def windows(name, wall, glass='363d42', bay=3.2, floor=4.2, x=(.32, .68), y=(.2, .78), **q): return look(name, wall=wall, glass=glass, bay=bay, floor=floor, x=x, y=y, **{**dict(gloss=.5, deep=.35), **q})


def steps(b, x0, y0, x1, y1, n, way, look_, rise=.45, run=1.1, low=0.):
    """A flight of n broad steps going down towards `way` (dx, dy)."""
    for i in range(n): k = run * (n - i - 1); b.prism(box(min(x0, x0 + way[0] * k), min(y0, y0 + way[1] * k), max(x1, x1 + way[0] * k), max(y1, y1 + way[1] * k)), low, low + rise * (i + 1), look_, look_)


# ---- Lincoln Center ----

def met_opera():
    """Five arches ten storeys high, open to the plaza, with the bronze and glass wall behind them."""
    s = solid(TRAVERTINE, 0, .05); fins = look('met fins', wall=TRAVERTINE, glass='54504a', bay=2.7, floor=36, x=(.34, .66), y=(.05, .9), gloss=.1, deep=1.1, vary=.1); glass = look('met glass', wall='8f7a52', glass='41484a', bay=1.9, floor=4.7, x=(.06, .94), y=(.05, .95), gloss=.8, night=.14, vary=.4); back = solid('b5aa98')
    b = city('Met Opera', lambda z, n, c, lo, hi, a: False if abs(n[0]) > .9 and c[0] > 60 else None if n[2] > .6 else back if c[0] < -12 and lo > 26 else fins, title='Metropolitan Opera House'); x, y0, y1, top = 68.2, -20.6, 31.2, 33.6
    pitch = (y1 - y0) / 5; r = pitch / 2 - .55; spring, a = 23.4, np.linspace(0, np.pi, 11); front = [(x, y0, 0)]
    for i in range(5):
        m = y0 + pitch * (i + .5); arch = [(m - r, 0)] + [(m - r * np.cos(t), spring + r * np.sin(t)) for t in a] + [(m + r, 0)]; front += [(x, *q) for q in arch]
        for p, q in zip(arch, arch[1:]): b.face([(x, *p), (x, *q), (x - 6.5, *q), (x - 6.5, *p)], s)
    b.face(front + [(x, y1, 0), (x, y1, top), (x, y0, top)], s); b.wall((x - 6.5, y0), (x - 6.5, y1), 0, 30, glass); b.wall((x - 6.5, y0 + .1), (x, y0 + .1), 0, 0.1, s); return b


def geffen():
    """David Geffen Hall: tall white columns all round, glass behind."""
    s = solid(TRAVERTINE, 0, .06); g = look('geffen glass', wall='8d8472', glass='4b5559', bay=1.9, floor=6.2, x=(.04, .96), y=(.05, .95), gloss=.85, night=.14); b = Building('David Geffen Hall', -2789.4, 4755.8, GRID)
    b.prism(box(-25, -35, 25, 35), 0, 21.6, g, False); b.prism(box(-30, -40, 30, 40), 21.4, 25, s, floor=s); b.prism(box(-19, -20, 19, 34), 25, 29, s)
    for y in (-39, 39): colonnade(b, (-29, y), (29, y), 9, .75, 0, 21.4, s, 4)
    for x in (-29, 29): colonnade(b, (x, -32.5), (x, 32.5), 11, .75, 0, 21.4, s, 4)
    return b


def koch():
    """David H. Koch Theater: pairs of columns on a porch towards the plaza, plain travertine elsewhere."""
    s = solid(TRAVERTINE, 0, .06); wall = look('koch wall', wall=TRAVERTINE, glass='b4a996', bay=7.4, floor=23, x=(.485, .515), y=(0, 1), gloss=0, vary=0, deep=.2); g = look('koch glass', wall='9a8c70', glass='4a5458', bay=2.2, floor=5.8, x=(.05, .95), y=(.05, .95), gloss=.85, night=.15)
    b = city('Koch Theater', lambda z, n, c, lo, hi, a: False if abs(n[1]) > .9 and c[1] > 38 else None if n[2] > .6 else wall if hi < 26 else s, title='David H. Koch Theater'); y = 39.8; b.wall((29.6, y - 6), (-29.6, y - 6), 0, 20.5, g); b.prism(box(-29.6, y - 6, 29.6, y), 20.5, 23.4, s, None, floor=s); b.prism(box(-29.6, y - 6, 29.6, y + .8), 5.6, 6.4, s, s, floor=s)
    for x in (-29, 29): b.prism(box(min(x, x * .97), y - 6, max(x, x * .97), y), 0, 20.5, s, False)
    for m in np.linspace(-20.5, 20.5, 5):
        for d in (-1.15, 1.15): column(b, m + d, y - .6, .62, 6.4, 20.5, s, 8); 
        b.box(m, y - .6, 3.4, 1.4, 0, 5.6, s, False)
    return b


def beaumont():
    s = look('beaumont attic', wall='c9beab', glass='a89e8d', bay=6.1, floor=4.4, x=(.12, .88), y=(.2, .8), gloss=0, vary=.1, deep=.6); g = look('beaumont glass', wall='6d665b', glass='3d464a', bay=3, floor=5.8, x=(.04, .96), y=(.05, .95), gloss=.85, night=.11); plain_ = solid('c6bba8'); b = city('Beaumont', plain((12.2, g), (22, s), (99, plain_)), title='Vivian Beaumont Theater and Library for the Performing Arts', cuts=[12.2]); return b


def juilliard():
    t = look('juilliard', wall='cfc3ae', glass='3d454a', bay=3.2, floor=6.4, kind='bands', x=(.0, 1.), y=(.42, .74), gloss=.7, deep=.5, night=.02); g = look('juilliard glass', wall='8a9195', glass='55666d', bay=2.6, floor=10.5, x=(.03, .97), y=(.03, .97), gloss=.95, night=.14, shine=.2); prow = look('juilliard prow', wall='cfc3ae', glass='4a5459', bay=7.5, floor=20, x=(.12, .88), y=(.3, .72), gloss=.8, deep=.7, night=.05)
    return city('Juilliard', lambda z, n, c, lo, hi, a: None if n[2] > .6 else g if hi < 11.6 else prow if n[0] > .5 and c[0] > 20 else t, title='Juilliard School and Alice Tully Hall', cuts=[11.5])


# ---- museums ----

def natural_history():
    """The castle on 77th Street."""
    c = '9d8779'; w = look('amnh', wall=c, glass='34383b', sill='8a7264', bay=4.6, floor=7.4, x=(.27, .73), y=(.16, .84), gloss=.5, deep=.6); roof = solid('5d5450', 0, .01); return city('Natural History', plain(w, slope=roof), title='American Museum of Natural History, 77th Street', least=.8)


def rose_center():
    """A white ball in a cube of glass, and the great arch of the Roosevelt Memorial on Central Park West."""
    c = 'c4b2a0'; w = look('amnh park', wall=c, glass='3a4044', sill='ab9a89', bay=5.2, floor=7.6, x=(.3, .7), y=(.18, .8), gloss=.5, deep=.6); stone = solid('d2c4b2', 0, .05); roof = solid('6d716f'); steel = solid('aeb6bb', .3, .04); granite = solid('6f6c69'); dark = solid('2f3539', .4, .08)
    b = city('Rose Center', plain(w, slope=roof), title='American Museum of Natural History, Rose Center', least=.8); x0, y0, x1, y1 = -30.2, 8., 6.9, 45.1; drop(b, lambda p: p[:, 0].min() > x0 - 1 and p[:, 0].max() < x1 + 1 and p[:, 1].min() > y0 - 1 and p[:, 1].max() < y1 + 1)
    b.prism(box(x0, y0, x1, y1), 0, 9, granite, granite); b.wall((x1, y0), (x0, y0), 9, 41, solid('9aa3a8', 0, .09)); b.prism(box(x0, y0, x1, y1), 40.2, 41, steel, solid('8d979c'), floor=solid('b9c0c4', 0, .07)); ball(b, -11.6, 26.6, 24.6, 13.2, solid('eef0f1', .05, .3), 16, 9)
    for k in np.linspace(0, 1, 7):
        for (ax, ay), (bx, by) in (((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))):
            mx, my = ax + (bx - ax) * k, ay + (by - ay) * k; dx, dy = np.sign(bx - ax) * .13, np.sign(by - ay) * .13; b.face([(mx - dx, my - dy, 9), (mx + dx, my + dy, 9), (mx + dx, my + dy, 40.2), (mx - dx, my - dy, 40.2)], steel); z = 9 + 31.2 * k; b.face([(ax, ay, z - .11), (bx, by, z - .11), (bx, by, z + .11), (ax, ay, z + .11)], steel) if 0 < k < 1 else None
    x, m = 46.4, -24.6; b.prism(box(x - .5, m - 16.5, x + 1.2, m + 16.5), 0, 36, stone, stone); arched(b, x + 1.3, m, 4, 13, 24, dark, (0, 1)); b.box(x + 2.5, m, 5, 34, 33, 36.5, stone, stone); steps(b, x, m - 16, x + 4, m + 16, 6, (1, 0), stone, .6)
    for d in (-13.6, -8.8, 8.8, 13.6): column(b, x + 3, m + d, .95, 3.6, 26, stone, 8); b.box(x + 2.9, m + d, 2.6, 2.6, 26, 28.4, stone, stone); b.box(x + 2.9, m + d, 1.3, 1.3, 28.4, 32.8, stone, stone)
    return b


def met_museum():
    """Fifth Avenue: three arches between four pairs of columns, with the blocks on top that were never carved."""
    c = 'cbc1ae'; w = look('met museum', wall=c, glass='4b5154', bay=6.2, floor=13, x=(.36, .64), y=(.3, .74), gloss=.4, deep=.6); glass = look('met museum glass', wall='99a3a4', glass='74868a', bay=2.4, floor=2.4, x=(.05, .95), y=(.05, .95), shine=.2, gloss=.9, night=.09); s = solid('d3c9b6', 0, .05); dark = solid('30363a', .4, .09); lead = solid('8c9796', .15)
    b = city('Met Museum', lambda z, n, c, lo, hi, a: (glass if c[0] < 40 and abs(n[2]) < .93 else None) if abs(n[2]) > .12 else glass if c[0] < -40 else w, title='Metropolitan Museum of Art', simple=dict(tol=1.6, small=40, gap=5)); m = 0.; x = max(p[:, 0].max() for p in own(b) if p[:, 1].min() < 8 and p[:, 1].max() > -8)
    b.prism(box(x, -31, x + 1.4, 31), 0, 24.5, s, s); b.prism(box(x, -32, x + 5, 32), 21.6, 24.5, s, s, floor=s)
    for k in (-14.8, 0, 14.8): arched(b, x + 1.5, m + k, 4.6, 8.4, 14.6, dark, (0, 1))
    for k in (-24.4, -7.4, 7.4, 24.4):
        for d in (-1.7, 1.7): column(b, x + 3.4, k + d, .82, 5.4, 21.6, s, 8)
        b.box(x + 3.2, k, 3.6, 6.2, 0, 5.4, s, s); b.box(x + 3.2, k, 3.4, 6, 24.5, 26, s, s); b.box(x + 3.2, k, 2.6, 4, 26, 28.6, s, s); b.box(x + 3.2, k, 1.8, 2.2, 28.6, 30.4, s, s)
    steps(b, x, -22, x + 5, 22, 8, (1, 0), solid('bdb6a9'), .55, 1.2); return b


def breuer():
    """Marcel Breuer's upside-down staircase in dark granite, with its single eye on Madison Avenue."""
    b = Building('Breuer Building (945 Madison Avenue)', -1168.4, 4819.6, GRID); g = look('breuer', wall='5d5c5d', glass='535253', bay=1.9, floor=1.0, x=(.01, .99), y=(.02, .98), gloss=.05, vary=.35, shine=.02); con = solid('a7a298'); dark = solid('23282b', .5, .08); rim = solid('4a494a'); y0, y1 = -11, 14.9
    b.prism(box(-9, y0, 18.3, y1), 0, 6.2, look('breuer glass', wall='4d4c4c', glass='394245', bay=3.4, floor=6, x=(.05, .95), y=(.03, .95), gloss=.85, night=.14), False)
    for x, lo, hi in ((-11.6, 6.2, 12.6), (-15, 12.6, 19.2), (-18.4, 19.2, 33)): b.prism(box(x, y0, 18.3, y1), lo, hi, g, None, floor=g)
    b.prism(box(-18.4, -14.7, 14.5, y0), 0, 33.6, con, con); b.prism(box(-10, -9, 10, 8), 33, 37.5, solid('6a696a'))
    for (y, z, w, h) in ((4.5, 23, 6.4, 5.4),): b.loft([(0, [(0, 0)] * 4)] * 0 or [(z, [(-18.4, y - w / 2), (-19.6, y - w / 2 + .6), (-19.6, y + w / 2 - .9), (-18.4, y + w / 2)]), (z + h, [(-18.4, y - w / 2), (-19.6, y - w / 2 + .6), (-19.6, y + w / 2 - .9), (-18.4, y + w / 2)])], rim, rim); b.face([(-19.65, y - w / 2 + .9, z + .4), (-19.65, y + w / 2 - 1.2, z + .4), (-19.65, y + w / 2 - 1.2, z + h - .4), (-19.65, y - w / 2 + .9, z + h - .4)], dark)
    for x, z in ((-12.5, 24.5), (-4, 22.8), (4.5, 25.6), (12.5, 23.6), (0, 15), (9.5, 14.2), (14.2, 8)): b.face([(x + 1, y1 + .08, z), (x - 1.1, y1 + .08, z + .3), (x - 1.1, y1 + .08, z + 2.5), (x + 1, y1 + .08, z + 3)], dark)
    b.box(-13.5, 6, 9.5, 3, 3.8, 4.3, con, con); return b


def frick(): return city('Frick', plain(windows('frick', 'cfc5b0', bay=4.4, floor=6.6, x=(.36, .64), y=(.12, .74)), slope=solid('9aa39f')), title='Frick Collection')


def historical():
    s = 'c0b8a8'; b = city('Historical Society', plain(windows('nyhs', s, bay=5.4, floor=9.5, x=(.36, .64), y=(.2, .7), deep=.5)), title='New-York Historical Society'); y0, y1 = min(p[:, 1].min() for p in own(b)), max(p[:, 1].max() for p in own(b)); x = side(b, 'e', .5, 10)[1]; m = (y0 + y1) / 2; st = solid(s, 0, .04); b.face([(x + .1, m - 13, 7), (x + .1, m + 13, 7), (x + .1, m + 13, 17), (x + .1, m - 13, 17)], look('nyhs glass', wall='8d867a', glass='394044', bay=4.6, floor=10, x=(.2, .8), y=(.1, .9), gloss=.5, night=.07)); colonnade(b, (x + 1, m - 12), (x + 1, m + 12), 6, .7, 7, 17, st); b.box(x + 1, m, 2.6, 28, 17, 19.4, st, st); b.box(x + 1, m, 2.6, 28, 5.8, 7, st, st); return b


def hewitt(): return city('Cooper Hewitt', plain((2.5, solid('c6bba6')), (99, windows('hewitt', dull('8f5c4e', .6), sill='bfb4a0', bay=3.7, floor=4.9, x=(.32, .68), y=(.2, .78))), slope=solid('6f7a74')), cuts=[2.5], title='Cooper Hewitt (Carnegie Mansion)')
def city_museum(): return city('City Museum', plain((5, solid('d8d2c4')), (99, windows('mcny', dull('956050', .6), sill='d5cfc1', bay=4., floor=4.8, x=(.34, .66), y=(.2, .78)))), cuts=[5], title='Museum of the City of New York')


def cloisters():
    c = 'a5947a'; return city('Cloisters', plain(windows('cloisters', c, bay=3.6, floor=5.6, x=(.4, .6), y=(.3, .7), deep=.6, night=.01), slope=solid(dull('8f5640')), roof=None), title='The Cloisters', least=.8)


def islamic():
    """Square windows of glass and pinkish granite, turned to face Mecca, under a copper dome."""
    w = look('islamic', wall='c3b3a3', glass='4f6066', bay=6.6, floor=6.6, x=(.09, .91), y=(.09, .91), gloss=.75, deep=.35, night=.08); copper = solid('7f8f80', .1, .02); b = city('Islamic Cultural Center', lambda z, n, c, lo, hi, a: (copper if hi > 20 else None) if n[2] > .2 else copper if lo > 22 else w); b.name = 'Islamic Cultural Center'; return b


# ---- Columbia and Morningside Heights ----

COL = 'cabfab'


def low_library():
    """Ten columns, broad steps and the dome."""
    s, st = solid(COL, 0, .04), solid('b9b1a2'); w = windows('low', COL, bay=6., floor=11, x=(.38, .62), y=(.2, .7), deep=.5); b = city('Low Library', plain(w, slope=s, roof=None), title='Low Library', simple=dict(tol=.8, small=30, gap=2)); drop(b, lambda p: p[:, 2].max() > 31.5 and np.hypot(*p[:, :2].mean(0)) < 18); b.prism(circle(0, .4, 17.4, 24), 20, 30.6, windows('low drum', COL, bay=6.8, floor=10, x=(.3, .7), y=(.2, .85), deep=.5), s); dome(b, 0, .4, 16, 30.6, 41.2, s, 24, 6); arc = look('low lunette', wall=COL, glass='40474a', bay=14, floor=9, x=(.2, .8), y=(.1, .8), gloss=.5, deep=.6, night=.05); dark = solid('5b564d', 0, .05)
    y = side(b, 's', .5, 12)[1]; b.face([(-13.4, y - .1, 5), (13.4, y - .1, 5), (13.4, y - .1, 16), (-13.4, y - .1, 16)], dark); colonnade(b, (-13, y - 2), (13, y - 2), 10, .72, 4.6, 16, s); b.box(0, y - 1.6, 28.4, 3.4, 16, 20.8, s, s); b.box(0, y - 1.4, 28.4, 3.6, 0, 4.6, s, s); steps(b, -20, y - 4, 20, y, 8, (0, -1), st, .55, 1.4); return b


def butler():
    s = solid(COL, 0, .05); w = windows('butler', COL, sill='b7ad9a', bay=4.4, floor=5.2, x=(.3, .7), y=(.2, .8)); b = city('Butler Library', plain(w), title='Butler Library'); y = side(b, 'n', .5, 14)[1]; b.face([(29, y + .1, 7), (-29, y + .1, 7), (-29, y + .1, 20.5), (29, y + .1, 20.5)], look('butler glass', wall='8f8778', glass='353c40', bay=4.4, floor=13.5, x=(.24, .76), y=(.06, .9), gloss=.5, night=.1)); colonnade(b, (-28.6, y + 1.3), (28.6, y + 1.3), 14, .78, 7, 20.5, s); b.box(0, y + 1, 61, 3, 20.5, 24, s, s); b.box(0, y + 1, 61, 3, 0, 7, look('butler foot', wall=COL, glass='3b4145', bay=4.4, floor=7, x=(.36, .64), y=(.2, .7), deep=.4), s); return b


def chapel():
    brick = dull('946b59', .62); return city("St Paul's Chapel", plain(windows('columbia chapel', brick, sill='c4b79f', bay=5, floor=10, x=(.34, .66), y=(.3, .78), deep=.5), slope=solid('7e8f82', 0, .01)), title="St. Paul's Chapel, Columbia")


def riverside():
    """The tower is 120 m high: buttresses at the corners, three tall lancets on every side, a small copper spire."""
    c = 'c9bfab'; s = solid(c, 0, .04); w = look('riverside', wall=c, glass='3e444c', sill='b9af9c', bay=5.2, floor=26, x=(.32, .68), y=(.2, .78), gloss=.4, deep=.9, night=.05); t = look('riverside tower', wall=c, glass='4a4b4b', bay=3.0, floor=5.2, x=(.38, .62), y=(.25, .75), gloss=.3, deep=.5, night=.04); dark = solid('3b3c3f', 0, .05); lead = solid('7a8580')
    b = city('Riverside Church', plain(w, slope=lead), title='Riverside Church', least=.8); x, y = -15., -17.6; drop(b, lambda p: p[:, 2].min() > 50.8 and np.hypot(*(p[:, :2].mean(0) - (x, y))) < 13); h = 10.2
    drop(b, lambda p: np.ptp(p[:, 2]) < .5 and p[:, 2].min() > 48 and p[:, 1].mean() > -9); b.faces = [(s_, np.c_[p[:, :2], np.where(p[:, 2] > 37, 37, p[:, 2])]) if p[:, 1].mean() > -9 else (s_, p) for s_, p in b.faces]   # the nave has a steep roof, not a flat one (scan of 2017)
    e0, e1, n0, n1, r = -26.9, -1.6, -8., 41.5, -14.3; b.face([(e0, n1, 36.8), (e0, n0, 36.8), (r, n0, 50.2), (r, n1 - 4, 50.2)], lead); b.face([(e1, n0, 36.8), (e1, n1, 36.8), (r, n1 - 4, 50.2), (r, n0, 50.2)], lead); b.face([(e1, n1, 36.8), (e0, n1, 36.8), (r, n1 - 4, 50.2)], lead)
    b.prism(rect(x, y, 2 * h, 2 * h), 44, 62, t, s); b.prism(rect(x, y, 2 * h - 1.6, 2 * h - 1.6), 62, 98, s, s); b.prism(rect(x, y, 14.4, 14.4), 98, 109, t, s); b.prism(circle(x, y, 5.6, 8, 22.5), 109, 117.4, s, s); b.loft([(117.4, circle(x, y, 5.2, 8, 22.5)), (121.4, circle(x, y, .15, 8, 22.5))], solid('7c9384'))
    for i in (-1, 1):
        for j in (-1, 1): b.box(x + i * h, y + j * h, 4.2, 4.2, 30, 92, s, s); b.box(x + i * h * .96, y + j * h * .96, 3, 3, 92, 101, s, False); b.loft([(101, rect(x + i * h * .96, y + j * h * .96, 3, 3)), (106, rect(x + i * h * .96, y + j * h * .96, .2, .2))], s); b.loft([(109, rect(x + i * 6.6, y + j * 6.6, 1.8, 1.8)), (113.5, rect(x + i * 6.6, y + j * 6.6, .1, .1))], s)
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        for k in (-4.7, 0, 4.7): o = h - .75; arched(b, x + dx * o - dy * k, y + dy * o + dx * k, 66, 2.9, 27, dark, (-dy, dx), 1.8)
    return b


def tomb():
    """A square temple with a ring of columns on top and a stepped cone."""
    c = 'c9c4b8'; s = solid(c, 0, .05); dark = solid('77736a', 0, .04); b = city("Grant's Tomb", lambda z, n, c_, lo, hi, a: look('tomb', wall=c, glass='bdb7aa', bay=9, floor=20, x=(.12, .88), y=(.12, .8), gloss=0, vary=0, deep=.4) if abs(n[2]) < .5 else s, turn=-21.3, title="Grant's Tomb"); drop(b, lambda p: p[:, 2].min() > 19.8); y = -13.5
    b.prism(box(-14, -14, 14, 14), 18.6, 20.4, s, s, floor=s); b.prism(circle(0, 0, 11.6, 24), 20.4, 22.6, s, s); b.prism(circle(0, 0, 9, 20), 22.6, 31.4, dark, False); b.prism(circle(0, 0, 11.5, 24), 31.4, 34, s, s, floor=s); b.prism(circle(0, 0, 9.6, 24), 34, 37.4, look('tomb attic', wall=c, glass='6e6a62', bay=2.5, floor=3.4, x=(.3, .7), y=(.25, .8), gloss=.1), s)
    for t in np.linspace(0, 2 * np.pi, 25)[:-1]: column(b, 10.6 * np.cos(t), 10.6 * np.sin(t), .55, 22.6, 31.4, s, 5)
    b.loft([(z, circle(0, 0, r, 20)) for z, r in ((37.4, 9), (39.4, 8.4), (39.4, 7.4), (41.4, 6.8), (41.4, 5.8), (43.4, 5), (43.4, 3.4), (46.4, 2.6))], s, s); b.face([(-7.4, y - .1, 3), (7.4, y - .1, 3), (7.4, y - .1, 13), (-7.4, y - .1, 13)], solid('6c675e', 0, .04))
    colonnade(b, (-7.6, y - 5), (7.6, y - 5), 6, .85, 2.8, 13, s); colonnade(b, (-7.6, y - 2), (7.6, y - 2), 2, .85, 2.8, 13, s); b.prism(box(-9, y - 6.2, 9, y + .2), 13, 16, s, s, floor=s); b.box(0, y - 3, 18, 6.4, 0, 2.8, s, s); steps(b, -9, y - 9.5, 9, y - 6, 6, (0, -1), s, .47, .9); return b


def st_john():
    """Never finished: the great west front with one tower higher than the other, a nave with flying buttresses, the rough crossing under its tile dome, the ring of chapels. Blocks and roofs by hand from the heights of the city's model."""
    c = 'b1a997'; w = look('st john', wall=c, glass='3c4147', sill='9f9786', bay=8.2, floor=21, x=(.3, .7), y=(.22, .84), gloss=.35, deep=.8, night=.04); low = look('st john aisle', wall=c, glass='3c4147', bay=8.2, floor=19, x=(.36, .64), y=(.25, .74), gloss=.35, deep=.7, night=.04); rough = solid('8f8a80', 0, .03); s = solid('bab19f', 0, .04); dark = solid('343a42', .3, .08); roof = solid('6f7a74'); m = -8.
    x, y, _ = SHAPES['St John the Divine']; b = Building('Cathedral of St. John the Divine', x, y, GRID)

    def gable(x0, x1, half, eaves, ridge):
        b.face([(x0, m - half, eaves), (x1, m - half, eaves), (x1, m, ridge), (x0, m, ridge)], roof); b.face([(x0, m + half, eaves), (x1, m + half, eaves), (x1, m, ridge), (x0, m, ridge)], roof)
        for x_ in (x0, x1): b.face([(x_, m - half, eaves), (x_, m + half, eaves), (x_, m, ridge)], s)
    b.prism(box(-76, m - 20, -4, m + 20), 0, 21, low, roof, floor=None); b.prism(box(-76, m - 12.6, -4, m + 12.6), 21, 43, w, False); gable(-76, -4, 13, 43, 58)
    for x_ in (-68, -56.5, -48, -39.5, -31, -20, -11):
        for d in (-1, 1): b.box(x_, m + d * 19.6, 2.4, 3.6, 0, 40, s, s); b.face([(x_, m + d * 18, 30), (x_, m + d * 12.6, 38), (x_, m + d * 12.6, 41), (x_, m + d * 18, 34)], s)
    b.prism(box(-86, m - 13.5, -76, m + 13.5), 0, 50, s, s); b.face([(-86, m - 13.5, 50), (-86, m + 13.5, 50), (-86, m, 58)], s)
    for y0, y1, h in ((m - 28, m - 13.5, 60), (m + 13.5, m + 26, 47)):
        b.prism(box(-87, y0, -74, y1), 0, h, look('st john tower', wall=c, glass='46484a', bay=4.4, floor=15.6, x=(.36, .64), y=(.2, .8), gloss=.2, deep=.8, night=.02), s)
        for i in (-87, -74):
            for j in (y0, y1): b.box(i, j, 2.6, 2.6, 0, h + 3.5, s, s)
    for k, wd, h in ((-20.5, 6, 13), (-9.6, 6.2, 14), (0, 8, 18), (9.6, 6.2, 14), (19.6, 6, 13)): arched(b, -87.4 if abs(k) > 13 else -86.4, m + k, .5, wd, h, dark, (0, -1), 1.35)
    t = np.linspace(0, 2 * np.pi, 21)[:-1]; b.face([(-86.3, m + 7.2 * np.cos(q), 33 + 7.2 * np.sin(q)) for q in t], solid('c8c0af', 0, .05)); b.face([(-86.4, m + 6.2 * np.cos(q), 33 + 6.2 * np.sin(q)) for q in t], solid('3d4a63', .3, .11))
    b.prism(box(-4, m - 17, 34, m + 17), 0, 46, rough, rough); dome(b, 16, m, 15.5, 46, 55, solid('a08a72', 0, .02), 20, 4); b.prism(box(0, 12, 32, 34), 0, 14.5, low, roof)
    b.prism(box(34, m - 12.6, 64, m + 12.6), 0, 41, w, False); gable(34, 64, 13, 41, 51); ring = [(64 + 13 * np.cos(q), m + 13 * np.sin(q)) for q in np.linspace(-np.pi / 2, np.pi / 2, 9)]; b.prism(ring, 0, 41, w, False)
    for p, q in zip(ring, ring[1:]): b.face([(*p, 41), (*q, 41), (64, m, 51)], roof)
    out = [(34, m + 21), (34, m - 21)] + [(63 + 27 * np.cos(q), m + 27 * np.sin(q)) for q in np.linspace(-np.pi / 2, np.pi / 2, 11)]; b.prism(out, 0, 20, low, roof); b.prism(box(52, m - 34, 68, m - 22), 0, 20, low, roof); return b


# ---- synagogue, armoury, churches, halls ----

def emanu_el():
    """One arch as high as the front, with a rose window in it."""
    c = 'c9bea9'; b = city('Emanu-El', plain(windows('emanu', c, sill='b8ae9a', bay=7, floor=20, x=(.36, .64), y=(.25, .8), deep=.8, night=.04), slope=solid('8d938d')), title='Temple Emanu-El'); u, x, _, _ = side(b, 'w', .5, 24); s, dark = solid('d3c9b6', 0, .05), solid('5a564d', 0, .04); m = -6.4; x = -39.; arched(b, x - .1, m, 0, 17, 32, solid('b7ad9b', 0, .05), (0, -1)); arched(b, x - .2, m, 0, 14.2, 30, dark, (0, -1)); t = np.linspace(0, 2 * np.pi, 21)[:-1]; b.face([(x - .3, m + 5.2 * np.cos(q), 21.6 + 5.2 * np.sin(q)) for q in t], look('emanu rose', wall='c0b6a3', glass='3f5470', kind='net', bay=2.2, every=2, thick=.18, gloss=.5, night=.14))
    for k in (-4.4, 0, 4.4): arched(b, x - .3, m + k, 0, 3, 6.5, solid('2f3437', .3, .09), (0, -1)); arched(b, x - .3, m + k, 8, 2.6, 7.4, solid('3f5470', .3, .13), (0, -1))
    return b


def armory():
    brick = dull('85493c', .62); return city('Armory', plain((2.6, solid('8d8578')), (99, windows('armory', brick, sill='a8927c', bay=3.6, floor=6.4, x=(.33, .67), y=(.2, .78), deep=.45)), slope=solid('6b6f6d')), cuts=[2.6], title='Park Avenue Armory')
def st_jean(): return city('St Jean', plain(windows('st jean', 'c8bda8', bay=5, floor=12, x=(.36, .64), y=(.25, .75), deep=.6, night=.04), slope=solid('77877e')), title='St. Jean Baptiste Church')
def st_ignatius(): return city('St Ignatius', plain(windows('st ignatius', 'bdb4a3', bay=5, floor=11, x=(.34, .66), y=(.22, .78), deep=.6, night=.04), slope=solid('7a7d78')), title='St. Ignatius Loyola')


# ---- old apartment houses ----

OLD = [   # name, model, brick or stone, trim below, trim's height, roof, crown from (0 none), the rest
    ('The Ansonia', 'Ansonia', 'cfc6b4', 'c6bca8', 12, '676b6d', 0, dict(bay=2.9, floor=3.75, x=(.29, .71), y=(.14, .8), sill='a9a295', deep=.4)),
    ('The Dorilton', 'Dorilton', '915d4d', 'cabfab', 10, '66706c', 37, dict(bay=2.9, floor=3.7, x=(.3, .7), y=(.18, .8), sill='c2b6a2', deep=.4)),
    ('The Belnord', 'Belnord', 'c8bda8', 'bdb29e', 10, '7a7a74', 0, dict(bay=2.9, floor=3.8, x=(.31, .69), y=(.18, .78))),
    ('Yeshiva University, Zysman Hall', 'Zysman Hall', 'a78a69', '9c8a72', 5, '7a8f80', 0, dict(bay=3.2, floor=4.2, x=(.32, .68), y=(.2, .78))),
]


def old(name, key, wall, trim, to, roof, up, q):
    base = windows(name + ' base', trim, bay=q['bay'] * 1.1, floor=4.6, x=(.32, .68), y=(.15, .78)); w = windows(name, dull(wall), **q); cr = windows(name + ' crown', roof, bay=q['bay'], floor=q['floor'], x=q['x'], y=q['y']); return city(key, plain((to, base), *([(up, w), (999, cr)] if up else [(999, w)]), slope=solid(roof, 0, .01)), cuts=[to] + ([up] if up else []), title=name, least=6)


def apthorp():
    """A whole block of limestone around a courtyard, from its outline on OpenStreetMap."""
    import json
    import os
    import shapely
    p = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uptown-outlines.json')))['The Apthorp']; b = Building('The Apthorp', p['x'], p['y'], GRID); g = shapely.Polygon(p['rings'][0], p['rings'][1:]); c = 'cbc0aa'; base, w, top = windows('apthorp base', 'c2b7a1', bay=3.2, floor=4.4, x=(.3, .7), y=(.14, .78)), windows('apthorp', c, bay=3., floor=3.75, x=(.31, .69), y=(.18, .78)), windows('apthorp top', 'c2b7a1', bay=3., floor=4.4, x=(.3, .7), y=(.18, .72)); s = solid(c)
    for r in (g.exterior, *g.interiors):
        q = np.array(shapely.simplify(r, .5).coords)[:-1]; q = q if shapely.LinearRing(q).is_ccw == (r is g.exterior) else q[::-1]
        for a, e in zip(q, np.roll(q, -1, 0)): b.wall(a, e, 0, 9.4, base); b.wall(a, e, 9.4, 39.6, w); b.wall(a, e, 39.6, 45.1, top)
        big = np.array(shapely.simplify(shapely.buffer(shapely.Polygon(q), .9 if r is g.exterior else -.9, join_style='mitre'), .3).exterior.coords)[:-1]
        for z, h in ((9, .8), (38.8, 1.), (44.2, 1.1)): b.prism(big, z, z + h, s, False)
    b.flat(np.array(shapely.simplify(g.exterior, .5).coords)[:-1], 45.1, None, [np.array(shapely.simplify(r, .5).coords)[:-1] for r in g.interiors]); return b


def buildings():
    return [f() for f in (met_opera, geffen, koch, beaumont, juilliard, natural_history, rose_center, met_museum, breuer, frick, historical, hewitt, city_museum, cloisters, islamic, low_library, butler, chapel, riverside, tomb, st_john, emanu_el, armory, st_jean, st_ignatius, apthorp)] + [old(*r) for r in OLD]
