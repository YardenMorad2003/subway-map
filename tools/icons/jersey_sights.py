"""Buildings of Jersey City that people know by their shape: the old county courthouse, four churches, and the tower at Grove Street with its parking deck.

Measured: outlines, eaves, ridges, towers and spires, in the government's laser scan of 2014 (USGS 3DEP, NJ_SdL5_2014, public domain) and the state's photo from above of 2020. Heights count from the ground at the walls, as the map is flat and the courthouse stands on a mound.
By eye, after photographs of 2021 on Wikimedia Commons (for looking only): colours, windows, columns, doors and everything smaller. Guessed: the sides that those photographs don't show.
"""
import numpy as np
import shapely

import kit
from boroughs import W, bare
from churches import Church
from kit import Building, circle, rect
from lower import S, solid
from ornament import Front, grown, ledge, spire


def courthouse():
    """Hudson County's courthouse of 1910: white granite, a hipped roof of tiles between a parapet and a flat deck, an eight-sided lantern of copper."""
    b = Building('Brennan Courthouse, Jersey City', -9081.3, 179.1, -47); g = 'dfdacb'; stone, tile, copper, dark = bare(g), kit.style('courthouse tiles', '6f6957', kind='solid'), bare('93c4ad'), bare('2f3a3a')
    out = [(-28.3, -20.5), (-10.5, -20.5), (-10.5, -24), (11, -24), (11, -20.5), (27.7, -20.5), (27.7, 20.7), (11, 20.7), (11, 25.3), (-12.5, 25.3), (-12.5, 20.7), (-28.3, 20.7)]
    b.prism(out, 0, 9, W(g, '46504f', bay=4.6, floor=4.5, x=(.31, .69), y=(.2, .7), deep=.4), False); b.prism(out, 9, 17.2, W(g, '46504f', '9ccbb5', bay=4.6, floor=4.1, x=(.29, .71), y=(.1, .84), deep=.5, start=9), False); b.prism(out, 17.2, 20.2, W(g, '46504f', bay=1.53, floor=3, x=(.28, .66), y=(.28, .74), deep=.4, start=17.2), False)
    for z in (4.4, 8.8): ledge(b, out, z, .5, .25, stone)
    ledge(b, out, 20.1, .9, .9, stone); b.loft([(20.9, out), (22.2, out), (22.2, grown(out, -.8)), (21.4, grown(out, -.8))], stone)
    ring = lambda u0, v0, u1, v1: [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    b.loft([(21.6, ring(-27.3, -19.6, 26.8, 19.8)), (29.8, ring(-20.8, -13, 20.4, 13.2))], tile); b.loft([(29.8, ring(-20.8, -13, 20.4, 13.2)), (27.7, ring(-19.2, -11.2, 18.8, 11.4))], bare('8b8f90'), bare('c9cac8'))
    b.loft([(22, ring(-9.6, -23.2, 10.2, -12)), (30, ring(-3.2, -16.8, 3.6, -11.6))], tile, bare('8b8f90'))   # the middle of the long sides steps forward under a roof of its own
    for a, c in (((-11.6, 24.4), (-.7, 24.4)), ((-.7, 24.4), (10.2, 24.4))): z = lambda p: 29.8 if p[0] == -.7 else 23.2; q = [(*a, z(a)), (*c, z(c)), (c[0], 11, z(c)), (a[0], 11, z(a))]; b.face(q[::-1] if np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0]))[2] < 0 else q, tile)
    b.face([(10.2, 24.5, 22), (-11.6, 24.5, 22), (-11.6, 24.5, 23.2), (-.7, 24.5, 29.8), (10.2, 24.5, 23.2)], stone)
    p = circle(0, 0, 6.7, 8, 22.5); b.loft([(27.7, circle(0, 0, 7.3, 8, 22.5)), (29.6, circle(0, 0, 7.3, 8, 22.5)), (29.8, p), (35.6, p), (36, circle(0, 0, 7.4, 8, 22.5)), (36.5, circle(0, 0, 7.4, 8, 22.5))], copper); b.loft([(36.5, circle(0, 0, 7.4, 8, 22.5)), (39.2, circle(0, 0, 2.2, 8, 22.5)), (40.4, circle(0, 0, .5, 8, 22.5)), (42, circle(0, 0, .1, 8, 22.5))], bare('83a992'))
    for a, c in zip(p, np.roll(p, -1, 0)): f = Front(b, a, c); f.arch(f.width / 2, 1.9, 31, 34.6, dark, steps=4)
    for a, c in (((27.7, -20.5), (27.7, 20.7)), ((-28.3, 20.7), (-28.3, -20.5))): Front(b, a, c).columns(6, 9.16, 32.04, .35, 9, 17.3, .5, stone)   # six columns, one between each two windows of the middle
    f = Front(b, (27.7, -20.5), (27.7, 20.7)); f.arch(20.6, 3.4, 4.6, 8.6, dark)
    for k in range(4): b.box(29.2 + 2.6 * k, .1, 3, 7, 0, 4.4 - 1.1 * k, stone, stone)
    for v in (-4.2, 4.4): b.box(33.4, v, 11.4, 1.2, 0, 2.2, stone, stone); b.box(38, v, 2, 2, 0, 3, stone, stone)
    b.box(.2, -30, 5.2, 12, 0, 2.6, stone, stone); return b


def joseph():
    """St. Joseph's: brown stone, a cross-shaped church with a tower that ends in a spire of stone."""
    b = Church("St. Joseph's Church, Jersey City", -9076, 60, -47, '988c7d', '5f6965', 'eee9dc'); side = S('93887c', '3b444b', bay=3.9, floor=12., x=(.32, .68), y=(.22, .7), gloss=.6, vary=.35, deep=.45); b.hall(-14, -8, 22.6, 3.6, 19.6, 25.7, side=S('93887c', '3b444b', bay=3.9, floor=19.6, x=(.3, .7), y=(.76, .92), gloss=.5, vary=.35)); b.hall(8, -16.6, 18, 13.2, 21.2, 25.7, 'y')
    for u0, u1 in ((-19.5, 8), (18, 22.6)): b.aisle(u0, 3.6, u1, 8.8, 12, 14.2, 'S', side); b.aisle(u0, -12.8, u1, -8, 12, 14.2, 'N', side)
    o = rect(-17.8, -2.2, 8.6, 8.6); b.prism(o, 0, 24.4, b.stone, False); b.prism(o, 24.4, 28.2, b.trim, b.stone); ledge(b, o, 24, .5, .3, b.trim); ledge(b, o, 27.8, .5, .3, b.trim)
    for a, c in zip(o, np.roll(o, -1, 0)): Front(b, a, c).arches(3, .7, 24.8, 27.6, b.dark, 1.1, 7.5, steps=4)
    spire(b, rect(-17.8, -2.2, 7.4, 7.4), 28.3, 42.5, solid('a29d92')); b.pins(o, 28.2, 6, 1.7, b.stone); b.box(-17.8, -2.2, .25, .25, 42, 44, solid('8fb8a2'))
    a, c = (-22.1, 2.1), (-22.1, -6.5); b.doors(a, c, 1, .36, 6.2); f = Front(b, a, c); f.arch(4.3, 2.4, 10, 18, b.dark);
    for a, c in (((8, -16.6), (18, -16.6)), ((18, 13.2), (8, 13.2))): Front(b, a, c).arch(5, 3.6, 6, 17, b.dark)
    house = S('857b70', '3b4246', bay=3.1, floor=4.2, x=(.3, .7), y=(.24, .78), gloss=.6, vary=.6)
    for u0, v0, u1, v1, r in ((18.6, 13.2, 32, 19.8, 3.2), (24.6, -1, 32, 13.2, 3.4)): q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; b.prism(q, 0, 13, house, False); b.loft([(13, grown(q, .3)), (16.2, grown(q, -r))], b.roof, b.roof)
    return b


def mary():
    """St. Mary's: pale brick, a tall nave and transept, aisles, a round choir, all under red tiles."""
    b = Church("St. Mary's Church, Jersey City", -7928, -792, -6, 'd9be8c', 'a8685a', 'e8dcc0'); high = S('d9be8c', '4a4f50', bay=4.4, floor=22.4, x=(.34, .66), y=(.66, .86), gloss=.5, vary=.3, deep=.3); low = b.tall(12, 4.4); arm = S('d9be8c', '4a4f50', bay=6.2, floor=23.2, x=(.38, .62), y=(.5, .82), gloss=.5, vary=.3, deep=.3)
    b.hall(-6.9, -31.2, 8.1, 19, 22.4, 25.8, 'y', side=high); b.hall(-11.9, -1, 13.1, 13.4, 23.2, 25.4, side=arm)
    for v0, v1 in ((-23.3, -1), (13.4, 19.5)): b.aisle(-11.9, v0, -6.9, v1, 11.5, 13.2, 'E', low); b.aisle(8.1, v0, 13, v1, 11.5, 13.2, 'W', low)
    b.aisle(-13.8, -31, -6.9, -23.3, 14.2, 16.5, 'E', b.stone); b.aisle(8.1, -31, 14.8, -23.3, 14.2, 16.5, 'W', b.stone); b.aisle(-14.2, -.8, -11.9, 13, 11.4, 12.4, 'E', low); b.aisle(13.1, -.8, 15.6, 13, 11.4, 12.4, 'W', low)
    t = np.linspace(0, np.pi, 9); p = np.c_[.6 + 7.1 * np.cos(t), 19 + 7.1 * np.sin(t)]; b.prism(p, 0, 18.4, S('d9be8c', '4a4f50', bay=2.7, floor=18.4, x=(.34, .66), y=(.68, .88), gloss=.5, vary=.3), False); b.loft([(18.2, np.r_[p[:1] + (.3, 0), p[1:-1] + (p[1:-1] - (.6, 19)) * .05, p[-1:] - (.3, 0)]), (21.6, [(.6, 19)] * 9)], b.roof)
    b.aisle(-14, 19.5, 16, 28.6, 10.6, 12.2, 'S', S('d9be8c', '3b4246', bay=3.4, floor=3.6, x=(.32, .68), y=(.24, .78), gloss=.6, vary=.6))
    q = [(-7.4, 0), (8.6, 0), (8.6, 23.6), (.6, 27.7), (-7.4, 23.6)]   # the front stands a little higher than the roof behind it
    b.face([(u, -31.7, z) for u, z in q], b.stone); b.face([(u, -31, max(z, 21)) for u, z in q[::-1]], b.stone)
    for (u, z), (u1, z1) in zip(q[1:], q[2:]): b.face([(u, -31.7, z), (u, -31, z), (u1, -31, z1), (u1, -31.7, z1)], b.trim)
    b.face([(-7.4, -31, 0), (-7.4, -31.7, 0), (-7.4, -31.7, 23.6), (-7.4, -31, 23.6)], b.stone); b.box(.6, -31.4, .3, .3, 27.6, 29.6, b.trim)
    a, c = (-7.4, -31.7), (8.6, -31.7); f = Front(b, a, c); f.panel([(8 + 3.2 * np.cos(t), 15 + 3.2 * np.sin(t)) for t in np.arange(16) * np.pi / 8], b.trim, .06); f.panel([(8 + 2.6 * np.cos(t), 15 + 2.6 * np.sin(t)) for t in np.arange(16) * np.pi / 8], b.dark, .12)
    for k in range(8): e = np.pi / 8 * (2 * k + 1); f.panel([(8 + 2.6 * np.cos(e + w), 15 + 2.6 * np.sin(e + w)) for w in (-.05, .05)] + [(8 + .5 * np.cos(e + w), 15 + .5 * np.sin(e + w)) for w in (.05, -.05)], b.trim, .16)
    for z in (9.2, 21): f.box(0, 16, z, z + .35, b.trim, .2)
    f.box(3.2, 12.8, 0, 6.4, b.stone, 2, roof=b.roof); f.arches(3, .62, .3, 5, b.dark, 3.4, 12.6, v=2.1); return b


def towers():
    """A church of red brick with two square towers, turned into homes since."""
    b = Church('Church with two towers, First Street, Jersey City', -8050, -882, -6, 'a5604a', 'b7b3a6', '7c4c40'); b.hall(-6.5, -8.4, 6.7, 21, 11.3, 14.8, 'y', side=b.tall(12, 3.6)); b.low(-11, 17, -6.5, 21.5, 10.1); b.low(6.7, 17, 10.6, 21.5, 10.1)
    for u in (-5.2, 5.1):
        o = b.tower(u, -6.9, 4.6, 24.6, bells=6.6, open_=(.5, 1), roof=solid('5f554c')); ledge(b, o, 16.4, .5, .25, b.trim)
        Front(b, o[0], o[1]).arch(2.3, 1.3, 3.4, 8.2, b.dark)
    q = [(-2.9, 0), (2.8, 0), (2.8, 13.4), (-.05, 15.2), (-2.9, 13.4)]; b.face([(u, -8.7, z) for u, z in q], b.stone); a, c = (-2.9, -8.7), (2.8, -8.7); b.rose(a, c, 9.6, 1.35); b.doors(a, c, 1, .42, 4.2)
    f = Front(b, a, c); f.panel([(-.3, 13.2), (2.85, 15), (6, 13.2), (6, 13.7), (2.85, 15.6), (-.3, 13.7)], b.trim, .12); return b


def rosary():
    """Holy Rosary: a pink front, a wide roof."""
    b = Church('Holy Rosary Church, Jersey City', -8032, -714, -6, 'c98d82', '8b9388', 'dccfc4'); b.hall(-9.6, -18.4, 9.4, 11.6, 11.2, 17, 'y', side=b.tall(12, 4)); b.prism([(-4, 11.6), (4.2, 11.6), (3, 14.6), (-2.8, 14.6)], 0, 10, b.stone, b.roof); b.low(-17.5, -17.5, -9.6, -11.5, 11); b.low(9.4, -18.4, 11.2, -10.4, 10.8)
    q = [(-9.9, 0), (9.7, 0), (9.7, 11.6), (-.1, 18), (-9.9, 11.6)]; b.face([(u, -18.8, z) for u, z in q], b.stone); b.face([(u, -18.3, max(z, 10.5)) for u, z in q[::-1]], b.stone)
    for (u, z), (u1, z1) in zip(q[1:-1], q[2:]): b.face([(u, -18.8, z), (u, -18.3, z), (u1, -18.3, z1), (u1, -18.8, z1)], b.trim)
    a, c = (-9.9, -18.8), (9.7, -18.8); f = Front(b, a, c); f.arch(9.8, 1.8, 6.2, 13.2, b.dark); [f.arch(u, 1.5, 6.2, 11.6, b.dark) for u in (7.4, 12.2)]; b.doors(a, c, 3, .3, 4.2)
    for u in (-5.7, 5.5): b.box(u, -18.5, 1.3, 1.3, 0, 15.6, b.stone); spire(b, rect(u, -18.5, 1.3, 1.3), 15.6, 18, b.trim)
    return b


def columbus():
    """95 Christopher Columbus Drive of 1989: pale panels, wide windows, small square ones in the lowest floors, deep openings at the top; its lower half to the north; and the parking deck beside it."""
    b = Building('International Financial Center', -7790, -1230, -28); c = 'e2dccb'; glass = '55636c'
    wide, small, crown, foot = (W(c, glass, bay=7.4, floor=4.05, x=(.1, .9), y=(.34, .74), gloss=.85, vary=.4, deep=.15), W(c, '3d464b', bay=3.2, floor=4.05, x=(.32, .68), y=(.36, .72), gloss=.7), W(c, '8f8a80', bay=7.4, floor=8.6, x=(.14, .86), y=(.3, .74), gloss=.1, vary=.05, deep=1.4, start=83.8), W(c, '39424a', bay=9.6, floor=12, x=(.3, .7), y=(.02, .5), gloss=.4, vary=.3, deep=1.))
    tall = shapely.Polygon([(-18.5, -8), (-15.5, -40), (12, -38), (14, -36.2), (16.6, -37.6), (24.2, -36.6), (48, -8.5), (48, -2.7), (31, -3.6), (12.5, 13), (5.6, 12.6), (6.6, -6.4)]); notch = shapely.Polygon([(-19, -18.4), (7.6, -17.2), (7.2, -5), (-19, -7)]); north = shapely.Polygon([(-12.8, 23.4), (19, 26.2), (24.4, 20.6), (24, 17.6), (28, 18.2), (29.4, 14), (34, 13.6), (50, -1.6), (48, -2.7), (31, -3.6), (12.5, 13), (5.6, 12.6), (6.6, -6.4), (-10, -7.6)])
    roof = bare('d6d5cf'); ring = lambda g: np.array(g.exterior.coords)[:-1]
    for g, top in ((shapely.difference(tall, notch), 92.4), (shapely.intersection(tall, notch), 85.4), (north, 81)):
        for z0, z1, look in ((0, 12.2, foot), (12.2, 32.4, small), (32.4, min(top, 83.8), wide), (83.8, top, crown)):
            if z1 > z0: b.prism(ring(g), z0, z1, look, False)
        b.flat(ring(g), top, roof if top != 85.4 else bare('77797a'))
    b.box(-6, -12.6, 14, 6.6, 85.4, 91, bare('9fa2a1')); b.box(-2, 5, 14, 13, 81, 84.4, bare('a9aba9'))
    d = Building('Parking deck, Christopher Columbus Drive, Jersey City', -7835, -1220, 0); p = [(-7854, -1184), (-7801, -1206), (-7816, -1254), (-7871, -1238)]; p = [(x + 7835, y + 1220) for x, y in p]
    d.prism(p, 0, 3.4, W('c9b5a2', '39424a', bay=6, floor=3.4, x=(.1, .9), y=(.1, .8), gloss=.5, vary=.4), False); d.prism(p, 3.4, 17, W('c9b5a2', '26282a', bay=9, floor=3.4, x=(.03, .97), y=(.42, .86), kind='bands', gloss=.1, vary=.15, deep=.6), None); return [b, d]


def buildings(): return [courthouse(), joseph(), mary(), towers(), rosary(), *columbus()]
