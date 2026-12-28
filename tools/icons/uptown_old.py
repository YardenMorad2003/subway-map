"""The older towers and apartment houses beside Central Park, and a few that need more than their walls.

Shapes are the city's own, crowns are drawn by hand; colours and windows are read off photographs (rows of uptown-walls.json), sizes of ornament by eye.
"""
import numpy as np

from kit import Building, Model, circle, dressed, modelled, plain, rect
from uptown_kit import GRID, ROWS, arches, arched, balconies, ball, bay, box, drop, dull, lot, look, own, ribbed, side, simpler, solid, start, tower, walls


def bevel(x0, y0, x1, y1, c): return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def faded(name, stops, step=6., power=.8, least=1.2, **q):
    """Brick that changes its colour with the height: stops are (height, colour)."""
    row = {k: v for k, v in ROWS[name].items() if k not in ('bin', 'name', 'base', 'top', 'wall', 'sill')}; h, c = zip(*stops); c = np.array([[int(s[i:i + 2], 16) for i in (0, 2, 4)] for s in c]); top = h[-1]; z = np.arange(h[0] + step, top, step)
    shade = lambda v: dull(''.join(f'{int(np.interp(v, h, c[:, i])):02x}' for i in range(3)), power); tiers = [(v, look(f'{name} {i}', wall=shade(v - step / 2), **{**row, **q})) for i, v in enumerate(z)]; return modelled(name, ROWS[name]['bin'], plain(*tiers, (999, look(f'{name} top', wall=shade(top), **{**row, **q}))), cuts=z, least=least)


def sherry():
    """A steep copper roof between four chimneys, and the thin green spire."""
    b = tower('The Sherry-Netherland'); drop(b, lambda p: p[:, 2].min() > 60 and p[:, 2].max() > 100); w = walls(b.name)[0][-1][1]; stone, copper = solid(dull('a08a6c')), solid('6f9485', .1, .02); x0, y0, x1, y1 = -14.3, -8.7, 7.1, 8.7; b.prism(box(x0, y0, x1, y1), 83, 134, w, None); mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    b.prism(box(x0 - .5, y0 - .5, x1 + .5, y1 + .5), 128, 129.4, stone, stone, floor=stone); b.loft([(134, box(x0 + 1, y0 + 1, x1 - 1, y1 - 1)), (150, box(mx - 3, my - 1.3, mx + 3, my + 1.3))], copper, copper)
    for x in (x0 + 1.6, x1 - 1.6):
        for y in (y0 + 1.6, y1 - 1.6): b.box(x, y, 3.2, 3.2, 130, 143, stone, stone); b.loft([(143, rect(x, y, 1.6, 1.6)), (146, rect(x, y, .1, .1))], stone)
    for x, y, a, o in ((mx, y0, (1, 0), (0, -1)), (mx, y1, (1, 0), (0, 1)), (x0, my, (0, 1), (-1, 0)), (x1, my, (0, 1), (1, 0))): e = lambda u, z, d=.15: (x + a[0] * u + o[0] * d, y + a[1] * u + o[1] * d, z); b.face([e(-3.6, 134), e(3.6, 134), e(3.6, 140), e(0, 147), e(-3.6, 140)], stone); [arched(b, x + a[0] * u + o[0] * .25, y + a[1] * u + o[1] * .25, 135, 1.5, 5.6, solid('394247', .3, .09), a) for u in (-1.2, 1.2)]
    b.prism(circle(mx, my, 1.7, 8), 149, 157, copper, copper); b.loft([(157, circle(mx, my, 2.3, 8)), (159, circle(mx, my, 1.4, 8)), (171.5, circle(mx, my, .08, 8))], copper); return b


def pierre():
    """A cream tower under a green copper roof with tall dormers."""
    b = tower('The Pierre'); drop(b, lambda p: p[:, 2].max() > 142); copper, s = solid('86a294', .1, .02), solid(dull('cbbd9f')); w = walls(b.name)[0][-1][1]; x0, y0, x1, y1 = -17.2, -15.2, 16.8, 3.4; b.prism(bevel(x0, y0, x1, y1, 4.5), 71, 141, w, s); b.prism(bevel(x0 - .5, y0 - .5, x1 + .5, y1 + .5, 4.6), 138.5, 141, s, s, floor=s); b.loft([(141, bevel(x0 + .6, y0 + .6, x1 - .6, y1 - .6, 4.3)), (153, bevel(x0 + 4, y0 + 3.6, x1 - 4, y1 - 3.6, 3)), (159, bevel(x0 + 6.4, y0 + 5.4, x1 - 6.4, y1 - 5.4, 2))], copper, copper)
    for u in (-8.5, 0, 8.5): [(b.box(u, y, 3, 2.4, 141, 147.6, s, s), arched(b, u, y + o * 1.25, 142, 1.8, 5, solid('39444a', .3, .09))) for y, o in ((y0 + 1.6, -1), (y1 - 1.6, 1))]
    return b


def carlyle():
    """Buff brick with paler lines, and a small pyramid of green and gold on a narrow head."""
    b = tower('The Carlyle'); drop(b, lambda p: p[:, 2].min() > 111 and p[:, 2].max() > 113); s = solid(dull('b3a589')); w = look('carlyle head', wall=dull('b3a589'), glass='3c4448', bay=2.5, floor=7, x=(.3, .7), y=(.1, .8), gloss=.5, deep=.4); green = solid('66786a', .15, .02); x0, y0, x1, y1 = -16.6, -6.6, -4, 6.1; mx, my = (x0 + x1) / 2, (y0 + y1) / 2; b.prism(bevel(x0, y0, x1, y1, 2.2), 108, 119, w, s); b.prism(bevel(x0 + 1.4, y0 + 1.4, x1 - 1.4, y1 - 1.4, 2), 119, 123, s, s); b.loft([(123, bevel(x0 + 1.6, y0 + 1.6, x1 - 1.6, y1 - 1.6, 2)), (131, bevel(mx - 1.4, my - 1.4, mx + 1.4, my + 1.4, .7))], green, green); b.prism(circle(mx, my, 1.1, 8), 131, 134, solid('b59a55', .3, .05), solid('b59a55', .3, .05)); return b


def lexington_750():
    """Helmut Jahn's glass drum with rings and a stepped cone on top, behind a block of grey granite squares."""
    b = Building('750 Lexington Avenue (International Plaza)', -1544.3, 3629.6, GRID); out, c = lot(1075639); d = (np.array(c) - (b.x, b.y)) @ b.R.T; out = out + d; base = look('intl base', wall='77777a', glass='4d6a85', sill='9a9894', bay=5.2, floor=3.9, x=(.14, .86), y=(.26, .9), gloss=.85, deep=.25, shine=.1); glass = look('intl glass', wall='6f8a94', glass='4d779c', bay=1.6, floor=3.9, x=(.05, .95), y=(.08, .92), sill='9aa0a2', gloss=.95, shine=.3, vary=.2); slab = look('intl slab', wall='8b8c8e', glass='53789a', bay=7, floor=3.9, x=(.03, .97), y=(.2, .97), gloss=.95, shine=.2, vary=.2); ring = look('intl ring', wall='8f8f90', glass='3d4a58', bay=2.4, floor=4.2, x=(.18, .82), y=(.05, .62), gloss=.3); g = solid('86888a', .1, .04); cx, cy = -.9, -.2
    b.prism(out, 0, 39, base, None); b.prism(box(-16.1, -21, 14, 20.5), 39, 51, base, None); b.prism(bevel(-14.6, -19.5, 11, 19, 2.5), 51, 105, slab, None); b.prism(circle(cx, cy, 13.7, 28), 51, 113, glass, g)
    for z0, z1, r in ((113, 117.2, 13.9), (117.2, 121.4, 11.6), (121.4, 125.6, 9.4)): b.prism(circle(cx, cy, r, 24), z0, z1, ring, g)
    for i in range(6): b.prism(circle(cx, cy, 7.6 - i * 1.2, 16), 125.6 + i * 1.9, 127.5 + i * 1.9, solid('53789a', .3, .09), g)
    ball(b, cx, cy, 139.6, 1.7, solid('55595c', .4, .05), 8, 5); return b


def trump_palace():
    def extra(b): w = balconies(dull('9a8468'), '3b4042', 3.05, .36, 'palace '); [bay(b, way, at, 3.6, 1.3, 36, h, w, solid(dull('9a8468'))) for way, at, h in (('s', .47, 148), ('s', .93, 125), ('e', .52, 148), ('e', .95, 125), ('n', .1, 148), ('n', .93, 148), ('w', .52, 148), ('w', .95, 148))]
    return tower('Trump Palace', extra, simple=dict(tol=1.2, small=30, gap=4))


def hospital():
    """Pale brick piers that end in pointed arches."""
    b = tower('NewYork-Presbyterian Weill Cornell', simple=dict(tol=1.2, small=30, gap=4)); dark = solid('4b5154', .2, .07)
    for way in 'ns':
        u0, v, _, s = side(b, way, .2, 106); u1 = side(b, way, .8, 106)[0]; e = (u1 - u0) / .6; m = (u0 + u1) / 2; n = 9; [arched(b, m + (i - (n - 1) / 2) * e * .9 / n, v + s * .12, 92, e * .9 / n * .5, 15, dark, (1, 0), 1.9) for i in range(n)]
    return b


def cancer_hospital():
    """The red castle of 1887 with its cone roofs, and the brick tower behind it. The model has the round towers flat; that their cones start at 22 m is a guess."""
    castle, tall, slate = look('455 castle', wall=dull('96503f', .7), glass='3d4348', sill='7c5144', bay=3.6, floor=5.4, x=(.3, .7), y=(.2, .78), gloss=.5, deep=.35), look('455 tower', wall=dull('9c6856', .65), glass='4a555b', bay=3.6, floor=3., x=(.2, .8), y=(.3, .82), gloss=.6), solid('5b6166', .05, .02); b = modelled('455 Central Park West (New York Cancer Hospital)', 1081578, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .5 else tall if hi > 34 else castle, least=1.6)
    for i, p in b.faces:
        if p[:, 2].max() < 30: p[:, 2] = np.minimum(p[:, 2], 22)
    for x, y in ((5.3, 24.7), (25.7, -3.8), (-.6, -23.6), (25.4, 24.8)):
        ring = circle(x, y, 7, 16)
        for (ax, ay), (bx, by) in zip(ring, np.roll(ring, -1, axis=0)): b.face([(ax, ay, 22), (bx, by, 22), (x, y, 34)], slate)
    return b


SPECIAL = {'The Sherry-Netherland': sherry, 'The Pierre': pierre, 'The Carlyle': carlyle, 'Trump Palace': trump_palace, 'NewYork-Presbyterian Weill Cornell': hospital,
           '55 Central Park West': lambda: faded('55 Central Park West', ((0, '74504a'), (22, '95705a'), (42, 'b39a70'), (60, 'cbbd97')), 7, .85)}


def buildings(): return [lexington_750(), cancer_hospital()]
