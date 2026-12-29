"""What one knows the town centres around the city by: two city halls, a county courthouse with a dome, two churches with spires, a water tower, and two buildings of Stamford.

MEASURED: outlines, eaves, ridges, towers, domes and spires, in the same laser scans as towns.py. SEEN: the two of Stamford and Paterson's church in free street photos (KartaView, for looking only); the others only in the states' photos from the air,
so colours, windows, columns, clocks and everything smaller on them is GUESSED, after what such buildings of their years have.
"""
import numpy as np

import kit
from boroughs import W, bare
from churches import Church
from kit import Building, circle, rect
from ornament import Front, grown, ledge, spire


def ring(u0, v0, u1, v1): return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def hip(b, r, low, high, look, deep):
    """A roof that slopes to all four sides, `deep` metres in from the edge."""
    u0, v0, u1, v1 = r; deep = min(deep, (u1 - u0) / 2 - .05, (v1 - v0) / 2 - .05); b.loft([(low, ring(u0 - .4, v0 - .4, u1 + .4, v1 + .4)), (high, ring(u0 + deep, v0 + deep, u1 - deep, v1 - deep))], look, look)


def yonkers():
    """City Hall of 1911 on its terrace: two wings and a middle under hipped roofs of slate, and a clock tower to the west."""
    b = Building('Yonkers City Hall', 4402, 22444, -7.8); g = 'd3c7ae'; stone, slate, white = bare(g), bare('54575c'), bare('dfdacb'); front = W(g, '3b4448', bay=3.3, floor=4.7, x=(.3, .7), y=(.2, .78), gloss=.6, vary=.5, deep=.4)
    for r in ((-16.8, 9.8, 16.8, 27.6), (-16.8, -27.2, 16.8, -9.5), (-9.9, -9.5, 10.7, 9.8)): b.prism(ring(*r), 0, 19.2, front, slate); ledge(b, ring(*r), 18.6, .8, .7, stone); hip(b, r, 19.4, 24.2, slate, 7.5)
    c = -5.6, .2; o = rect(*c, 9.4, 9.4); b.prism(o, 0, 37, stone, white); ledge(b, o, 36.2, .9, .8, white)
    for a, e in zip(o, np.roll(o, -1, 0)):
        f = Front(b, a, e); f.arches(3, .6, 27, 34.4, bare('3a4146'), 1.2, 8.2, steps=4); f.panel([(4.7 + 1.5 * np.cos(t), 24 + 1.5 * np.sin(t)) for t in np.arange(12) * np.pi / 6], white, .1)
    o = rect(*c, 6.6, 6.6); b.prism(o, 37, 43, white, white); ledge(b, o, 42.6, .5, .4, white); p = circle(*c, 2.7, 10); b.loft([(43, p), (47, p), (48.6, circle(*c, 1.9, 10)), (50, circle(*c, .2, 10))], bare('8fae9f'), bare('8fae9f')); return b


def paterson():
    """City Hall of 1896: white stone, a steep front in the French manner, a clock tower with a lantern in its middle."""
    b = Building('Paterson City Hall', -18752, 20772, -2.2); g = 'd9d3c4'; stone, slate, dark = bare(g), bare('6d7378'), bare('3a4146'); front = W(g, '3b4448', bay=3.4, floor=5.2, x=(.28, .72), y=(.18, .8), gloss=.6, vary=.5, deep=.45)
    out = [(-19.6, -12.5), (30.4, -12.5), (30.4, 13.7), (20.4, 13.7), (20.4, 9.7), (-9.6, 9.7), (-9.6, 13.7), (-19.6, 13.7)]; b.prism(out, 0, 19.6, front, bare('a3a19b')); ledge(b, out, 18.8, .9, .8, stone); b.loft([(19.7, grown(out, .3)), (21, grown(out, .3)), (21, grown(out, -.5)), (19.7, grown(out, -.5))], stone)
    for u in (-14.6, 25.4): hip(b, (u - 4.8, -12.3, u + 4.8, -2.7), 20.6, 25.4, slate, 3.4)
    c = 5.4, -7.7; o = rect(*c, 9.6, 9.8); b.prism(o, 0, 36.6, stone, stone); ledge(b, o, 24.6, .7, .6, stone); ledge(b, o, 35.8, .9, .8, stone)
    for a, e in zip(o, np.roll(o, -1, 0)):
        f = Front(b, a, e); m = f.width / 2; f.arches(1, .3, 21.2, 34.4, dark, m - 4, m + 4, steps=4) if 0 else f.arch(m, 2.6, 26.4, 30, dark); f.panel([(m + 1.7 * np.cos(t), 33 + 1.7 * np.sin(t)) for t in np.arange(12) * np.pi / 6], bare('efece2'), .12)
    b.pins(o, 36.8, 3.4) if hasattr(b, 'pins') else None; o = rect(*c, 7, 7); b.loft([(36.7, o), (40.6, rect(*c, 5.6, 5.6))], slate, slate); p = circle(*c, 2.3, 8, 22.5)
    b.loft([(40.6, p), (45.6, p), (46.2, circle(*c, 2.8, 8, 22.5)), (46.6, circle(*c, 2.6, 8, 22.5)), (49, circle(*c, 1.1, 8, 22.5)), (51.6, circle(*c, .08, 8, 22.5))], stone, slate); return b


def passaic():
    """The county's courthouse of 1903: a cross of white marble with a pediment on each arm, a drum with columns and a dome."""
    b = Church('Passaic County Court House', -18683, 20422, 18.6, 'dcd7ca', 'b9bab6', 'e2ddd0'); c = 4.6, -.2; front = W('dcd7ca', '3b4448', bay=3.8, floor=8.9, x=(.32, .68), y=(.12, .84), gloss=.6, vary=.4, deep=.6)
    b.hall(-24.5, -11.4, 33.7, 10.9, 18, 21.6, side=front); b.hall(-12.3, -24.7, 21.5, 24.3, 18, 21.4, 'y', side=front)
    for r in ((-24.5, -11.4, 33.7, 10.9), (-12.3, -24.7, 21.5, 24.3)): ledge(b, ring(*r), 17.3, .7, .6, b.trim)
    Front(b, (-24.5, 10.9), (-24.5, -11.4)).columns(6, 3, 19.3, .62, 4, 17, 2.2, b.trim); b.box(-27.4, -.2, 5.6, 17.6, 17, 18, b.trim, b.trim); b.box(-28, -.2, 7, 19, 0, 3.6, b.trim, b.trim)
    p = circle(*c, 8.6, 24); b.prism(p, 20, 25, b.stone, b.trim); d = circle(*c, 7, 24); b.prism(d, 25, 32.6, W('dcd7ca', '4a5256', bay=1.83, floor=7.6, x=(.28, .72), y=(.12, .84), gloss=.5, vary=.3, deep=.5, start=25), b.trim)
    for u, v in circle(*c, 7.9, 12): b.prism(circle(u, v, .42, 6), 25, 32, b.trim, False)
    q = circle(*c, 8.4, 24); b.loft([(32, q), (32.9, q), (32.9, circle(*c, 6.6, 24))], b.trim); t = np.linspace(0, 1.42, 7); b.loft([(32.9 + 6.2 * np.sin(a), circle(*c, 6.4 * np.cos(a) + .1, 24)) for a in t], bare('8d6a52'), bare('8d6a52'))
    b.loft([(38.8, circle(*c, 1.2, 8)), (40.6, circle(*c, 1.2, 8)), (41.8, circle(*c, .1, 8))], b.trim); return b


def john():
    """Cathedral of Saint John the Baptist: brown stone of 1870, a high nave, the tower with its spire beside it."""
    b = Church('Cathedral of Saint John the Baptist, Paterson', -18783, 20309, 18.5, '7d695a', '737b78', '9a8776'); side = b.tall(15, 5); b.hall(-28.2, -21, 20.7, 5.2, 15.6, 27, side=side); b.hall(20.7, -16.4, 28.2, .4, 12.6, 22, side=side)
    for u in (-23, -13, 12, 20): [b.box(u, v, 1, 1.6, 0, 13.4, b.stone, b.trim) for v in (-21.6, 5.8)]
    c = -3.2, -25.4; o = b.tower(*c, 8.8, 33, bells=9.5, open_=(.34, 2)); ledge(b, o, 21.4, .5, .3, b.trim); b.pins(o, 33, 8.5, 1.7, b.stone); s = circle(*c, 3.9, 8, 22.5); spire(b, s, 33, 58.5, bare('85715f'))
    for a, e in list(zip(s, np.roll(s, -1, 0)))[::2]: f = Front(b, a, e); f.arch(f.width / 2, 1.3, 34, 38, b.dark, steps=4)
    b.rose((-28.2, 5.2), (-28.2, -21), 15.5, 2.6); b.doors((-28.2, 5.2), (-28.2, -21), 3, .22, 5.4); Front(b, o[0], o[1]).arch(4.4, 2.4, .4, 6, b.dark); return b


def incarnation():
    """Cathedral of the Incarnation in Garden City, 1885: brown stone, a cross with aisles, and a spire far above the trees."""
    b = Church('Cathedral of the Incarnation, Garden City', 25998, -982, 16.1, '8f7564', '6f6f70', 'a89080'); high = W('8f7564', '444b4f', bay=4.4, floor=18, x=(.34, .66), y=(.7, .9), gloss=.5, vary=.3, deep=.3)
    b.hall(-24.5, -4, 17.8, 4, 17.4, 23.4, side=high); b.hall(-3.6, -15.4, 4, 13.6, 17.4, 23, 'y', side=b.tall(17, 4))
    for u0, u1 in ((-17.2, -3.6), (4, 17)): b.aisle(u0, 4, u1, 11, 9.4, 13, 'S', b.tall(9, 4.4)); b.aisle(u0, -11.4, u1, -4, 9.4, 13, 'N', b.tall(9, 4.4))
    for u in (-16.6, -10.4, 9.8, 16): [spire(b, rect(u, v, 1.1, 1.1), 0, 17, b.trim, point=.5) for v in (-11.9, 11.5)]
    c = 21.4, 0; o = b.tower(*c, 8.8, 31, bells=10, open_=(.32, 2)); ledge(b, o, 19.6, .5, .3, b.trim); b.pins(o, 31, 9, 1.5, b.trim); spire(b, circle(*c, 4, 8, 22.5), 31, 63, bare('9b8371')); Front(b, (25.8, -4.4), (25.8, 4.4)).arch(4.4, 3, .4, 7.4, b.dark)
    for v in (-15.4, 13.6): a, e = ((-3.6, v), (4, v)) if v < 0 else ((4, v), (-3.6, v)); Front(b, a, e).arch(3.8, 3.4, 5, 15.6, b.dark)
    return b


def tank():
    """Mineola's water tower: a white ball, wider than high, on a stem that opens to a bell at the ground."""
    b = Building('Water tower, Mineola', 25648, 818.7, 0); white = bare('e3e4e2', .1); r = [(0, 6.2), (2.5, 4.6), (6, 3.3), (10, 2.6), (30, 2.6), (32.5, 3.6)] + [(40.4 - 8 * np.cos(a), 12 * np.sin(a) ** .8) for a in np.linspace(.55, np.pi - .04, 11)]
    b.loft([(z, circle(0, 0, w, 24)) for z, w in r], white, white); return b


def forum():
    """One Stamford Forum, 1973: bands of blue glass two floors high with dark floors set back between them, on a wide deck."""
    b = Building('One Stamford Forum', 34856.1, 35583.1, 25.9); glass = W('8db2cc', '5d8bb0', bay=1.55, floor=6.1, x=(.03, .97), y=(.02, .98), gloss=1, vary=.18, shine=.3); dark = W('3a4754', '27323d', bay=3.1, floor=1.9, x=(.04, .96), y=(.1, .9), gloss=.8, vary=.3); pale = bare('b9c0c4')
    b.box(0, 0, 60, 60, 9.4, 10.4, dark, False)
    for z, half in ((10.4, 34.6), (18.4, 34.6), (26.4, 34.6), (34.4, 34.6), (42.4, 31.4)): b.box(0, 0, 2 * half - 4, 2 * half - 4, z, z + 1.9, dark, False); o = rect(0, 0, 2 * half, 2 * half); b.flat(o[::-1], z + 1.9, pale); b.prism(o, z + 1.9, z + 8, glass, pale)
    b.box(0, 0, 52, 52, 50.4, 55, W('c9cdce', '4a5a66', bay=5.2, floor=4.6, x=(.1, .5), y=(.3, .8), gloss=.7, vary=.4), pale); b.box(8, -14, 9, 9, 55, 58.4, pale, pale); return b


def marriott():
    """The top of Stamford's hotel tower: eight sides, two floors, wider than the shaft below. The tower itself is in towns.py."""
    b = Building('Tower restaurant, Stamford', 35055.6, 35612.7, -57.5); pale, glass = bare('d6d3c8'), W('d6d3c8', '3a4650', bay=2.6, floor=3.4, x=(.06, .94), y=(.2, .94), gloss=.9, vary=.3)
    o = lambda r: circle(0, 0, r, 8, 22.5); b.loft([(49.6, o(9.6)), (53, o(13)), (54.6, o(13))], pale); b.prism(o(12.8), 54.6, 58, glass, False); b.loft([(58, o(13.2)), (59.6, o(13.2)), (59.6, o(12.2))], pale); b.flat(o(12.6), 59.5, bare('b9b8b2')); b.prism(circle(0, 0, 5, 12), 59.5, 65.4, pale, pale); return b


def buildings(): return [yonkers(), paterson(), passaic(), john(), incarnation(), tank(), forum(), marriott()]
