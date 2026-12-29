"""Manhattan above 59th Street and the Bronx: the towers. uptown_halls.py has museums, theatres, churches and old apartment houses, uptown_bronx.py Harlem and the Bronx.

uptown-walls.json has a row for each tower: colours, width of a bay, height of a floor and the shape of the windows, read off photographs by eye (never measured).
Where the city's 3-D model of 2014 shows today's tower, that is its shape; newer ones are drawn by hand from their outline today, their height and photographs, so their steps and crowns are approximate.
"""
import numpy as np

import uptown_bronx
import uptown_campus
import uptown_large
import uptown_listed
import uptown_landmarks
import uptown_quads
import uptown_roofs
import uptown_tiles
import uptown_steeples
import uptown_wings
import uptown_spires
import uptown_halls
import uptown_new
import uptown_old
from kit import NAMES, STYLES, Building, circle, rect, sliced
from parapets import finish
from uptown_kit import GRID, ROWS, arched, arches, balconies, bay, box, crown, drop, dull, look, lot, solid, start, tower, walls

# ---- towers newer than the city's model, or not the way it shows them ----

def west_66():
    """Snøhetta's tower: bronze lines on glass, two corners cut from top to bottom, a roof folded along the diagonal, on a base of stone frames."""
    b = start('50 West 66th Street', 1028168); b.x, b.y = -2560.4, 4736.7; g = look('w66', wall='b7a48b', glass='7d919d', sill='97907f', bay=1.55, floor=3.95, x=(.05, .95), y=(.12, .97), shine=.35, gloss=.95, vary=.35); cut = look('w66 cut', wall='8a6748', glass='262b2f', kind='bands', bay=2.5, floor=3.95, x=(0, 1), y=(.3, .96), gloss=.6, deep=.9, shine=.2); bronze = solid('9b7350', .3); stone = look('w66 base', wall='bdae92', glass='343c40', bay=3.1, floor=7.9, x=(.2, .8), y=(.08, .9), gloss=.7, deep=.5)
    b.prism([(14.6, 5.5), (9.4, .4), (-29.8, 0), (-29.8, -13.9), (-8.8, -13.8), (-8.5, -18.5), (20.6, -17.9), (20.4, .2)], 0, 50, stone, bronze); b.prism([(-29.8, 25), (-29.8, 0), (9.4, .4), (14.6, 5.5), (14.1, 25.3)], 0, 52, stone, bronze); b.prism([(-29.7, -30.6), (29.9, -30.3), (23.4, 30.6), (-29.8, 30.3)], 0, 9, stone)
    p = [(-29.8, 0), (9.4, 0), (14.6, 5.5), (14.6, 25.2), (-24.7, 25.2), (-29.8, 19.7)]; b.prism(box(-27, 2, 12, 23), 52, 59, cut, False); tip = [236, 224, 219, 236, 224, 219]
    b.flat(p, 58, bronze)
    for i in range(6):   # the roof is highest at the south-west and north-east corners
        j = (i + 1) % 6; b.face([(*p[i], 58), (*p[j], 58), (*p[j], tip[j]), (*p[i], tip[i])], cut if i in (1, 4) else g)
    q = [(*v, t) for v, t in zip(p, tip)]
    for f in ([q[0], q[1], q[2]], [q[0], q[2], q[3]], [q[3], q[4], q[5]], [q[3], q[5], q[0]]): b.face(f, bronze)
    return b


def amsterdam_200():
    from parts import parted
    pier = look('ams', wall='b9b2a6', glass='3c464c', sill='7b756b', bay=2.0, floor=3.75, x=(.06, .94), y=(.16, .92), every=3, thick=.2, shine=.12, gloss=.8, deep=.3); top = look('ams top', wall='c3c0ba', glass='60676d', sill='60676d', bay=2.0, floor=1.9, x=(.05, .95), y=(.2, .9), every=3, thick=.22, gloss=.3, shine=.2, deep=.5, night=.02); dark = look('ams slot', wall='46505a', glass='333d47', sill='3c464f', bay=2, floor=3.7, x=(.04, .96), y=(.05, .95), shine=.4, gloss=.9)
    b = parted('200 Amsterdam Avenue', lambda z, n, c, lo, hi, a, tag, roof: None if n[2] > .6 else dark if hi < 13 else pier, 'uptown')
    out = []
    for s, p in b.faces:   # the last 32 m are a ribbed screen
        if s == NAMES[pier] and p[:, 2].max() > 190: lo, hi = sliced(p, 171); out += [(s, lo), (NAMES[top], hi)]
        else: out.append((s, p))
    b.faces = out; return b


def park_520():
    b = start('520 Park Avenue', 1090526); c = 'cbc0ab'; w = look('520', wall=c, glass='3c464d', sill='a39a88', bay=3.05, floor=4.2, x=(.18, .82), y=(.2, .86), deep=.3, gloss=.7); base = look('520 base', wall=c, glass='3c464d', bay=4.4, floor=5.5, x=(.32, .68), y=(.18, .74), deep=.4); s = solid(c, 0, .03); loggia = look('520 crown', wall=c, glass='3a4046', bay=4.4, floor=15, x=(.2, .8), y=(.05, .84), gloss=.5, deep=1.2, night=.05)
    b.prism(box(-9.1, -10.5, 9.1, 10.3), 0, 22, base); b.prism(box(-8.6, -9.8, 8.6, 9.6), 22, 190, w); b.prism(box(-7.4, -9, 7.4, 6.6), 190, 208, w); b.prism(box(-7.4, 6.6, 5, 9), 190, 198, w); b.prism(box(-6.2, -7.4, 6.2, 5.2), 208, 226, loggia, s)
    for x in (-6.2, 6.2):
        for y in (-7.4, 5.2): b.box(x, y, 2.6, 2.6, 190, 231, s, s); b.box(x, y, 1.6, 1.6, 231, 236.5, s, s)
    for y in (-7.4, 5.2): b.box(0, y, 12, 1.2, 226, 229, s, s)
    for x in (-6.2, 6.2): b.box(x, -1.1, 1.2, 12, 226, 229, s, s)
    b.prism(box(-3, -4, 3, 2), 226, 234, s, s); return b


def e59_200():
    b = start('200 East 59th Street'); (_, base), (_, w) = walls(b.name)[0]; b.prism(b.lot, 0, 17, base); b.prism(box(-11.6, -7, 11.6, 7), 17, 138, look('e59 glass', wall='c9cccd', glass='56666f', bay=1.6, floor=3.7, x=(.04, .96), y=(.08, .92), gloss=.9, shine=.2))
    edge = solid('dfe0df'); rail = look('e59 rail', wall='a9b6bb', kind='solid', shine=.5)
    for z in np.arange(21, 139, 3.7): b.prism(box(-13.6, -8.9, 13.6, 8.9), z, z + .32, edge, edge, floor=edge)
    b.prism(box(-8, -5.5, 8, 5.5), 138, 149.4, solid('c3c6c7')); return b


def e77_255():
    b = start('255 East 77th Street'); (_, w), = walls(b.name)[0]; c = dull('d6cdbf'); s = solid(c, 0, .02); dark = solid('30373c', .4, .04)
    b.prism(b.lot, 0, 24, w); b.prism(box(-12.5, -19.4, 15.5, 14), 24, 46, w)
    for x0, y0, x1, y1, lo, hi in ((-9.5, -18.6, 15, 9.5, 46, 101), (-8, -17.4, 13.8, 8, 101, 110), (-6.4, -16, 12.4, 6.6, 110, 119), (-4.6, -14.4, 10.8, 5, 119, 127), (-2.8, -12.8, 9.2, 3.2, 127, 134), (-.6, -10.4, 7, 1, 134, 141), (1.2, -8.6, 5.2, -.8, 141, 146.9)): b.prism(box(x0, y0, x1, y1), lo, hi, w if hi < 135 else s)
    arches(b, (15.5, -19.4), (15.5, 14), 5, 37, 3.4, 7.5, dark); arches(b, (-12.5, -19.4), (15.5, -19.4), 4, 37, 3.4, 7.5, dark); arches(b, (15.5, 14), (-12.5, 14), 4, 37, 3.4, 7.5, dark)
    p, q = max(zip(b.lot, np.roll(b.lot, -1, 0)), key=lambda e: (e[0] + e[1])[0] * (abs(e[1] - e[0])[1] > 15)); arches(b, *sorted((p, q), key=lambda v: v[1]), 6, 12, 3.4, 7.5, dark, out=.1)   # the avenue's side of the lot lies a little askew: an arch laid along a straight line sank into the wall by half
    return b


def the_74():
    b = start('The 74'); (_, base), (_, w) = walls(b.name)[0]; s = solid(dull('d3d0c9'), .05, .02); b.prism(b.lot, 0, 20, base); b.prism(box(-14.2, -20, 16.5, -3), 20, 35, base); body = box(-16.5, -19.5, 17.3, -1.5); b.prism(body, 35, 119.5, w, floor=s)
    for (ax, ay), (bx, by) in zip(body, np.roll(body, -1, 0)):   # piers that run past the roof and are cut on a slant
        n = round(np.hypot(bx - ax, by - ay) / 3.3)
        for i in range(n): t = i / n; x, y = ax + (bx - ax) * t, ay + (by - ay) * t; b.box(x, y, .7, .7, 35, 123.5 + 5 * (x + 16.5) / 34, s, s)
    b.prism(box(-8, -15, 9, -6), 119.5, 125, solid('8d8d8b')); return b


def e88_180():
    """DDG's grey brick tower with its tall loggia arches, and the lift shaft that stands above it."""
    b = start('180 East 88th Street'); (_, w), = walls(b.name)[0]; c = dull('aba196'); s = solid(c, 0, .01); dark = solid('343a3e', .3, .06); gold = solid('b08d4f', .4, .07); low = look('e88 low', wall=c, glass='3b434a', bay=3.6, floor=4.4, x=(.26, .74), y=(.2, .8), deep=.35)
    b.prism(b.lot, 0, 30, low); t = box(-6, -17.6, 16.2, 4.6); b.prism(t, 30, 139, w, s); b.prism(box(-3, .5, 7, 9.5), 30, 143, s, s); b.prism(box(-2.5, -4.5, 6.5, 8.5), 139, 160, s, s); b.face([(1.4, -4.6, 143), (2.8, -4.6, 143), (2.8, -4.6, 157), (1.4, -4.6, 157)], gold)
    for z, h in ((45, 10.5), (127.5, 10)):
        for p, q in ((t[0], t[1]), (t[1], t[2]), (t[3], t[0])): arches(b, p, q, 4, z, 4.5, h, dark, 1.9)
    return b


def e63_504():
    b = start('Scholars Residence, 504 East 63rd Street'); (_, w), = walls(b.name)[0]; con = solid('a19c92'); glass = look('sch bay', wall='6f6a62', glass='465157', bay=1.4, floor=2.9, x=(.05, .95), y=(.28, .94), gloss=.8)
    b.prism(b.lot, 8, 16, con, con, floor=con)
    for x in (-15, -4, 7): b.box(x, -11, 3, 3, 0, 8, con); b.box(x, 9, 3, 3, 0, 8, con)
    b.prism(box(-16, -10.5, 13, 8), 16, 112, w); b.prism(box(-19, -10.5, -16, 8), 16, 118, solid(dull(ROWS[b.name]['wall'])))
    for x in (-9.5, -1.5, 6.5):
        for sgn, y in ((-1, -10.5), (1, 8)): b.prism([(x - 2, y), (x - 1, y + sgn * .8), (x + 1, y + sgn * .8), (x + 2, y)], 16, 109, glass, None)
    return b


def beckford():
    b = start('Beckford Tower'); t = walls(b.name)[0]; w, st = t[0][1], t[-1][1]; c = dull('d6ccb8'); s = solid(c, 0, .04); dark = solid('343b40', .3, .07); base = look('beck base', wall=c, glass='39434a', bay=3.3, floor=4.4, x=(.28, .72), y=(.18, .8), deep=.3)
    b.prism(b.lot, 0, 13, base); b.prism(box(-15, -19, 15, 19), 13, 32, w); b.prism(box(-11.5, -15.5, 12.5, 13), 32, 92, w); b.prism(box(-10.4, -14.4, 11.4, 12), 92, 101, st, s); b.prism(box(-8, -11.6, 9, 9.2), 101, 108, s, s); b.prism(box(-3.5, -6.5, 4.5, 4.3), 108, 118.3, s, s)
    arches(b, (-10.4, -14.4), (11.4, -14.4), 5, 93.5, 2.5, 6, dark); arches(b, (11.4, -14.4), (11.4, 12), 6, 93.5, 2.5, 6, dark); arches(b, (11.4, 12), (-10.4, 12), 5, 93.5, 2.5, 6, dark); arches(b, (-10.4, 12), (-10.4, -14.4), 6, 93.5, 2.5, 6, dark)
    for p, q in (((-3.5, -6.5), (4.5, -6.5)), ((4.5, -6.5), (4.5, 4.3)), ((4.5, 4.3), (-3.5, 4.3)), ((-3.5, 4.3), (-3.5, -6.5))): arches(b, p, q, 2, 109.5, 2.4, 6.5, dark)
    return b


def first_1520():
    b = start('1520 First Avenue'); t = walls(b.name)[0]; low, mid, fins = t[0][1], t[-2][1], t[-1][1]; b.prism(b.lot, 0, 28, low); b.prism(box(-15.5, -30.5, 15.5, 22), 28, 45, low if len(t) > 2 else mid); b.prism(box(-15.5, -30.5, 15.5, 12), 45, 62, mid); b.prism(box(-13, -30.5, 15.5, 4), 62, 114.6, mid); b.prism(box(-13, -30.5, 15.5, 4), 114.6, 125.6, fins, False); b.prism(box(-9, -26, 11, 0), 114.6, 122, solid('9b9b98')); return b


def leyton():
    b = start('The Leyton (1059 Third Avenue)'); (_, w), = walls(b.name)[0][-1:]; s = solid(dull(ROWS[b.name]['wall'])); line = look('ley box', wall='4a545b', glass='6f838f', kind='bands', bay=1.5, floor=3.6, x=(.02, .98), y=(.12, .97), shine=.35, gloss=.95); front = balconies('b9b3a6', '30363a', 3.6, .3)
    b.prism(b.lot, 0, 20, w); body = box(-14.5, -7.5, 12.5, 6.4); b.prism(body, 20, 137, w); b.prism(box(12.5, -6.2, 14.1, 4.6), 20, 55, front, s, floor=s); b.prism(box(12.5, -2.6, 15, 6.4), 75, 137, line, floor=s); crown(b, -14.5, -7.5, 12.5, 6.4, 137, 141.4, .5, s, 1.7, .5); b.prism(box(-6, -4, 4, 3), 137, 141, solid('8c8c88')); return b


def loggia():
    b = tower('The Park Loggia'); faces = [f for f in b.faces if f[1][:, 2].min() < 40 or np.ptp(f[1][:, 2]) < .1]; b.faces = faces; t = walls(b.name)[0]; w, top = t[0][1], t[-1][1]; p = lot(ROWS[b.name]['bin'])[0]; s = solid(dull('d6d1c6'))
    b.prism(p, 0, 115, w); inner = p * (.9, .82); b.prism(inner, 115, 121, solid('4b4f52')); ring = [tuple(v) for v in p]
    for a, q in zip(p, np.roll(p, -1, 0)):
        n = max(1, round(np.hypot(*(q - a)) / 4.4))
        for i in range(n): m = a + (q - a) * i / n; b.box(*m * .985, 1.1, 1.1, 115, 124, s, s)
    b.prism(p, 124, 125.6, s, s, floor=s)
    return b


def w96_15():
    b = start('15 West 96th Street'); w = walls(b.name)[0][-1][1]; s = solid(dull('d0c7b4')); wood = solid('6b5240'); b.prism(b.lot, 0, 24, w); b.prism(box(-8.6, -13.8, 8.6, 9), 24, 84, w); b.prism(box(-7, -12, 7, 6), 84, 90, w); b.prism(box(-4, -9, 5, 2), 90, 93, s)
    for x in (-1.6, 2.8): b.prism(circle(x, -3.5, 1.9, 8), 93, 96.4, wood, False); b.loft([(96.4, circle(x, -3.5, 2.1, 8)), (97.8, circle(x, -3.5, .1, 8))], wood)
    b.prism(box(5.4, -15, 8.2, -13.8), 24, 80, balconies('6f5a45', '2b2f31', 3.4), s, floor=s); return b


def encore():
    b = start('The Encore'); t = walls(b.name)[0]; w = t[0][1]; top = t[-1][1]; s = solid(dull('d0c3b0')); blue = look('encore glass', wall='d5dadc', glass='5d7c92', kind='bands', bay=3, floor=3.1, x=(.02, .98), y=(.12, .95), shine=.3, gloss=.95)
    b.prism(b.lot * .985, 0, 143, w); b.prism(b.lot * .9, 143, 148, top); b.prism(b.lot * 1.06, 148, 149.2, s, floor=s); b.prism(box(-5, -6, 5, 6), 149.2, 162.5, solid('8f9395'))
    for x in (-1, 1):
        for y in (-1, 1): b.prism(rect(x * 11.2, y * 9.6, 3.2, 3.2), 20, 143, blue)
    return b


def west_end_1():
    from parts import parted
    row = walls('One West End')[0]; w, base = row[-1][1], look('owe base', wall='b9ae9c', glass='3b454c', bay=3.6, floor=4.6, x=(.14, .86), y=(.16, .86), deep=.4); flash = look('owe flash', wall='d5dfe4', glass='c3d0d8', kind='bands', bay=1.6, floor=3.35, x=(.05, .95), y=(.1, .95), shine=.4, gloss=.9)
    b = parted('One West End', lambda z, n, c, lo, hi, a, tag, roof: None if n[2] > .6 else base if hi < 22 else w, 'uptown')
    for way, at, lo in (('w', .3, 44), ('w', .7, 88), ('s', .2, 64), ('s', .55, 104), ('s', .8, 34), ('n', .4, 112), ('n', .7, 72), ('e', .3, 98), ('e', .75, 52)): bay(b, way, at, 1.7, .12, lo, lo + 18, flash, flash, z=lo + 9)
    return b


def west_end_21():
    from parts import parted
    w, cube, base = walls('21 West End Avenue')[0][-1][1], look('21we cube', wall='39444c', glass='3f4c57', bay=1.6, floor=3.9, x=(.04, .96), y=(.12, .96), shine=.4, gloss=.95), look('21we base', wall='b5a68c', glass='4a5359', bay=3.4, floor=4.4, x=(.16, .84), y=(.25, .85), deep=.3)
    b = parted('21 West End Avenue', lambda z, n, c, lo, hi, a, tag, roof: None if n[2] > .6 else cube if tag == '#2b3e5c' else base if hi < 23 else w, 'uptown'); top = max(p[:, 2].max() for _, p in b.faces); x = np.concatenate([p[:, 0][p[:, 2] > top - 1] for _, p in b.faces]); lo, hi = x.min(), x.max()
    for _, p in b.faces: k = p[:, 2] > top - 1; p[k, 2] -= 13 * (hi - p[k, 0]) / (hi - lo)   # its roof climbs to one corner
    return b


def waterline(name, looks):
    from parts import parted
    return parted(name, looks, 'uptown')


def waterline_1():
    """Its fronts are glass and white panels like a checkerboard, folded, under a roof like a tent."""
    b = Building('One Waterline Square', -3604.7, 4759., GRID); w = look('wl1', wall='dfe4e7', glass='6d8aa3', sill='c9d2d8', bay=3.0, floor=3.4, x=(.3, .97), y=(.05, .96), shine=.3, gloss=.95, vary=.6); g = look('wl1 glass', wall='bccad4', glass='6e8ca6', bay=1.5, floor=3.4, x=(.04, .96), y=(.14, .97), shine=.4, gloss=1, vary=.25); s = solid('d3dadd', .2)
    p = [(-27.5, -15.4), (15.3, -17.3), (14.9, 10.2), (-25.7, 5.9), (-28.4, -2.5)]; q = [(-26.4, -14.6), (14.4, -16.4), (14, 9.2), (-24.8, 5.2), (-27.6, -2.6)]; tip = [119, 117, 121, 124, 131]
    for i in range(5): j = (i + 1) % 5; b.face([(*p[i], 0), (*p[j], 0), (*q[j], tip[j]), (*q[i], tip[i])], g if i == 2 else w)
    r = [(*v, t) for v, t in zip(q, tip)]
    for f in ([r[4], r[0], r[1]], [r[4], r[1], r[2]], [r[4], r[2], r[3]]): b.face(f, g)
    b.prism([(15.2, -8.1), (26.1, -2.5), (27.5, -.1), (26.9, 13.1), (25, 15.8), (16.2, 18.2)], 0, 36, g); b.prism([(15.3, -17.3), (-14.6, -18.3), (17.1, -18.4), (16.7, -7.4), (15.2, -8.1)], 0, 66, g); b.prism([(-20.1, 6.5), (8.6, 9.5), (8.5, 11.3), (-20.3, 8.2)], 10, 108, g); return b


def waterline_2():
    g = look('wl2', wall='b4c6d4', glass='6d8fae', bay=1.55, floor=3.4, x=(.04, .96), y=(.16, .97), shine=.4, gloss=1, vary=.25); low = look('wl2 low', wall='c5d2da', glass='7f9cae', sill='a9bac4', bay=1.55, floor=3.4, x=(.05, .95), y=(.2, .96), shine=.35, gloss=.95); return waterline('Two Waterline Square', lambda z, n, c, lo, hi, a, tag, roof: g if roof else None if n[2] > .6 else g if hi > 100 else low)


def waterline_3():
    w = walls('Three Waterline Square')[0][-1][1]; side = look('wl3 side', wall='6d767c', glass='a9bcc6', sill='8d9ba3', bay=3.0, floor=3.4, x=(.2, .98), y=(.08, .97), shine=.35, gloss=.95); return waterline('Three Waterline Square', lambda z, n, c, lo, hi, a, tag, roof: side if roof else None if n[2] > .6 else side if hi < 72 else w)


def easton():
    # two curved screens of glass cross the long house from corner to corner; between them the roof is open, with tanks and fans (crowns.txt) in its deep north end, and a terrace lies outside each. Heights from the laser scan of 2017
    b = start('The Easton'); (_, base), (_, w) = walls(b.name)[0]; g = look('easton glass', wall='939a9b', glass='76868c', kind='bands', bay=1.6, floor=3.2, x=(.03, .97), y=(.16, .96), shine=.25, gloss=.95); b.prism(b.lot, 0, 20, base); b.prism([(15, -27.6), (14.6, 25.3), (-4.1, 24.7), (-3.9, -27.7)], 20, 96.6, w)
    p = [(3, -26.8), (9.7, -26.8), (9.7, -7.1), (9.3, -2.1), (8, 2.9), (7.2, 5.2), (6, 9.4), (2.5, 14.9), (-1.5, 20.4), (-6, 26.5), (-9.8, 26.5), (-9.8, 5.2), (-9, -.1), (-6.5, -10.1), (-2.5, -19.1)]; at = lambda q: np.asarray(q, float) + (5.4, -1.2); s, floor = solid(dull('a9aba8')), solid(dull('8f8d87'))
    b.prism(at(p), 20, 105, g, False)
    for part, low in ((p[:6] + p[11:], 104.2), (p[5:12], 96.7)):
        b.flat(at(part), low, floor); q = at(part)
        for u, v in zip(q, np.roll(q, -1, 0)):
            if abs(u[1] - v[1]) > .01 or abs(u[1] - at((0, 5.2))[1]) > .01: b.wall(v, u, low, 105, s)
            elif low < 100: b.wall(v, u, low, 104.2, s)
    return b


def ruppert(name):
    b = start(name); (_, w), = walls(name)[0]; s = solid(dull(ROWS[name]['wall'])); b.prism(b.lot, 0, 118, w); x0, y0 = b.lot.min(0); x1, y1 = b.lot.max(0); m = (b.lot.min(0) + b.lot.max(0)) / 2; f = .38 if x1 - x0 > 40 else .55; b.prism(rect(*m, (x1 - x0) * f, (y1 - y0) * (.45 if y1 - y0 > 40 else .6)), 118, 127.7, s); return b


SPECIAL = {'200 East 59th Street': e59_200, '255 East 77th Street': e77_255, 'The 74': the_74, '180 East 88th Street': e88_180, 'Scholars Residence, 504 East 63rd Street': e63_504, 'Beckford Tower': beckford, '1520 First Avenue': first_1520, 'The Leyton (1059 Third Avenue)': leyton, 'The Park Loggia': loggia, '15 West 96th Street': w96_15,
           'The Encore': encore, 'One West End': west_end_1, '21 West End Avenue': west_end_21, 'Three Waterline Square': waterline_3, 'The Easton': easton}
MORE = [west_66, amsterdam_200, park_520, waterline_1, waterline_2]


# ---- what else makes a tower recognizable; which side the balconies are on is partly a guess ----

def zuckerman(b): c = solid('b9663f', 0, .05); b.prism(box(-21.3, -27, -19.2, 28.8), 0, 113.8, c, c)


def chatham(b):
    """A brick drum between stone corners with a curved gable on every side."""
    brick, stone, dark = solid(dull('995b46')), solid('cbbfa9', 0, .05), solid('3f474c', .3, .09); x0, y0, x1, y1 = -6.6, -4.4, 6.6, 9.4; mx, my = 0, 2.5; b.prism(box(x0, y0, x1, y1), 108, 120, brick, stone)
    for x in (x0, x1):
        for y in (y0, y1): b.box(x, y, 2.6, 2.6, 108, 123, stone, stone)
    t = np.linspace(0, np.pi, 9)
    for x, y, a, o, w in ((mx, y0, (1, 0), (0, -1), 5.4), (mx, y1, (1, 0), (0, 1), 5.4), (x0, my, (0, 1), (-1, 0), 5.6), (x1, my, (0, 1), (1, 0), 5.6)):
        P = [(x + a[0] * w * np.cos(q) + o[0] * .1, y + a[1] * w * np.cos(q) + o[1] * .1, 119.6 + 4.4 * np.sin(q)) for q in t]; b.face(P, stone); arched(b, x + o[0] * .15, y + o[1] * .15, 110, 4, 8.5, dark, a)


def grand_sutton(b):
    roof = solid('8a6455', .1, .03); b.prism(box(-7.4, -6.1, 8.5, 5.5), 108, 113, roof, None); b.loft([(113, box(-7.4, -6.1, 8.5, 5.5)), (121.8, box(-5.2, -4.2, 6.6, 2.6))], roof, roof); b.prism(box(-1.6, -3, 3.4, 1.4), 121.8, 124.4, roof); bay(b, 'w', .5, 6, 1.4, 14, 104, balconies('4e484b', '272a2d', 3., .3), z=60)


def element(b):
    w = balconies('c5cdd1', '46565f', 3.05, .34); [b.prism(circle(x, y, 3.4, 12), 81, 108, w, None) for x, y in ((-18.6, -13), (8, -13))]; bay(b, 's', .45, 4, 1.5, 24, 78, w, z=60)


def stacks(edge, floor, low, high, where, wide=4., deep=1.4, dark='33383a'):
    """Stacks of balconies: where holds (side, share of its length)."""
    def extra(b): w = balconies(dull(edge), dark, floor, .36); [bay(b, way, at, wide, deep, low, high, w, solid(dull(edge)), z=(low + high) / 2) for way, at in where]
    return extra


def rio(b):
    glass = look('rio corner', wall='6b5a50', glass='3c4a54', bay=1.8, floor=2.95, x=(.05, .95), y=(.16, .94), gloss=.9, shine=.1); white = solid('d5d3cc', 0, .07)
    for x in (-10, 12):
        for y in (-11, 12): b.prism(circle(x * .93, y * .93, 3.3, 8, 22.5), 45, 112, glass, None, floor=white)
    b.prism(circle(1, .5, 8.5, 20), 114.5, 116.5, white, white, floor=white); stacks('c0ae95', 2.95, 14, 108, [(w, a) for w in 'nsew' for a in (.36, .64)], 3.2, 1.3)(b)


def royale(b): cap = solid('d6d5cf', 0, .05); b.prism(circle(-.5, -10, 7.4, 8, 22.5), 124, 134, cap, cap); stacks('b9b2a6', 3., 12, 118, [('e', .3)], 5, 1.5)(b)


def america(b): c = solid(dull(ROWS[b.name]['wall'])); b.prism(box(-12.3, -5.1, -1.3, 3.5), 108, 121.6, c); b.prism(circle(9.2, -7.4, 5.4, 14), 10, 100, balconies('77655c', '2f3437', 2.95, .34), None)


def accordion(b):
    """30 Lincoln Plaza: rounded folds along the front towards Lincoln Center, from the 11th floor up."""
    w = walls('30 Lincoln Plaza')[0][-1][1]
    for i, h in enumerate((93, 99, 105, 105, 99, 93)): bay(b, 'w', .12 + i * .152, 7.4, 2.6, 33, h - 6, w, None, cut=2.4, z=60)


def faculty(b):
    """The city's model has the Scholars Residence next door in it too: that goes, and the shared base gets a roof."""
    drop(b, lambda p: p[:, 0].mean() > 24 if p[:, 2].max() > 25 else p[:, 0].min() > (4 if p[:, 2].max() > 18 else 30))
    b.prism([(5, 20), (21, 20), (21, 3), (29, 3), (29, 30), (5, 29)], 0, 18.5, walls(b.name)[0][0][1], solid('8d8a82'))


EXTRA = {**uptown_new.CROWNS, 'Faculty House, 500 East 63rd Street': faculty,
         'Zuckerman Research Center': zuckerman, 'The Chatham': chatham, 'The Grand Sutton': grand_sutton, 'The Element': element, 'The Rio': rio, 'The Royale': royale, 'The America': america, '30 Lincoln Plaza': accordion,
         'One Sherman Square': stacks('c2bba9', 2.9, 6, 108, [(w, a) for w in 'ew' for a in (.14, .38, .62, .86)]), 'The Kingsley': stacks('9a7a68', 2.95, 14, 100, [(w, a) for w in 'nsew' for a in (.25, .75)]), '45 East 89th Street': stacks('7b5148', 2.95, 14, 112, [(w, a) for w in 'ew' for a in (.12, .4, .6, .88)]),
         'The Promenade': stacks('b3a48c', 2.95, 20, 100, [(w, a) for w in 'ns' for a in (.3, .7)])}
HEAVY = {'220 Riverside Boulevard', '180 Riverside Boulevard', '77 West 66th Street (ABC)', 'The Element', 'The Heritage at Trump Place'}   # their models have hundreds of ledges
HUGE = {'Milstein Hospital Building': dict(tol=1.6, small=40, gap=5), '3333 Broadway (Riverside Park Community), main tower': dict(tol=1.2, small=30, gap=4)}


BARE = 'Yankee Stadium', 'Metropolitan Museum'   # no parapets there


def alike(some, wide=1.):
    """Walls that look the same share a row of the table of styles, which has room for 16,384: each wall of these buildings takes the nearest one there is, if nobody could tell the two apart.
    build.py's thrifty() does it for all areas together, but has to go up to 1.7 times as far to stay within its 150 rows, and then small windows become large ones."""
    from build import ALIKE
    area = {}
    for b in some:
        for s, p in b.faces: area[s] = area.get(s, 0) + np.linalg.norm(np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0))
    rows = np.array(STYLES, float); brick = rows[:, 9] < .55 * rows[:, 8]; there = [s for s in range(1, len(rows)) if s not in area]; to = {}
    for s in sorted(area, key=lambda s: -area[s]):
        if not s: continue
        g = [q for q in there if rows[q][2] == rows[s][2] and brick[q] == brick[s]]; off = np.abs(rows[g] - rows[s]) / ALIKE if g else np.ones((0, 24)); off = off[:, 8:12] if rows[s][2] == 3 else off
        if len(off) and off.max(1).min() <= wide: to[s] = g[int(off.max(1).argmin())]
        else: there.append(s)
    for b in some: b.faces = [(to.get(s, s), p) for s, p in b.faces]


def buildings():
    tonight = uptown_campus.buildings() + uptown_large.buildings() + uptown_spires.buildings() + uptown_quads.buildings() + uptown_landmarks.buildings() + uptown_roofs.buildings() + uptown_tiles.buildings() + uptown_listed.buildings() + uptown_wings.buildings() + uptown_steeples.buildings()
    alike(tonight)
    out = [f() for f in MORE + [uptown_new.obelisk]] + uptown_halls.buildings() + uptown_bronx.buildings() + uptown_old.buildings() + tonight
    for name in ROWS: out.append(SPECIAL[name]() if name in SPECIAL else uptown_new.NEW[name]() if name in uptown_new.NEW else uptown_new.stepped(name) if name in uptown_new.STEPPED else uptown_bronx.SPECIAL[name]() if name in uptown_bronx.SPECIAL else uptown_old.SPECIAL[name]() if name in uptown_old.SPECIAL else ruppert(name) if name.startswith('Ruppert') else tower(name, EXTRA.get(name), simple=HUGE.get(name) or (uptown_bronx.EASY if name in HEAVY or name.startswith(uptown_bronx.EVEN) else None)))
    return [uptown_new.fresh(b) for b in finish([uptown_new.true(b) for b in out if b.faces], 'uptown', BARE)]
