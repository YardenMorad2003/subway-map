"""Midtown towers that keep the city's own shape and get their own walls."""
import numpy as np

from kit import NAMES, circle, modelled, plain, rect, style
from rhythm import grouped, ruled


def metlife():
    c = '969086'; wall = style('metlife', c, '23282c', '898278', bay=1.75, floor=3.72, x=(.2, .8), y=(.26, .94), gloss=.6, vary=.8, deep=.45); belt = style('metlife belt', '8c867b', '15171a', '151518', bay=5.2, floor=9, x=(.16, .84), y=(0, 1), gloss=.1, deep=1.5); foot = style('metlife foot', c, '23282c', '827c72', bay=3.2, floor=4.6, x=(.14, .86), y=(.2, .9), deep=.5); top = style('metlife top', c, kind='solid')
    return modelled('MetLife Building', 1085630, plain((43, foot), (88, wall), (97, belt), (187, wall), (196, belt), (234, wall), (999, top)), cuts=[43, 88, 97, 187, 196, 234])


def seagram():
    """Bronze that has gone nearly black, and pinkish grey glass from floor to ceiling (landmark report LP-1664); how dark they are is by eye."""
    wall = style('seagram', '302b27', '2c2826', '37312c', bay=1.41, floor=3.66, x=(.1, .9), y=(.24, 1), shine=.3, gloss=.8, vary=.4, deep=.25); top = style('seagram top', '302b27', '241f1c', bay=1.41, floor=1.2, x=(.12, .88), y=(.1, .8), shine=.3, gloss=.1); foot = style('seagram foot', '302b27', '3a3530', bay=8.4, floor=8, x=(.1, .9), y=(0, .92), shine=.3, gloss=.6, deep=2., night=.05)
    return modelled('Seagram Building', 1036465, plain((8, foot), (147, wall), (999, top)), cuts=[8, 147])


def lever():
    wall = style('lever', '8b9696', '324b4f', '224e4a', bay=1.42, floor=3.55, x=(.05, .95), y=(.36, .98), shine=.25, gloss=.95, vary=.4); return modelled('Lever House', 1035732, plain(wall))


def cbs():
    wall = style('cbs', '34312f', '15171a', '191a1b', bay=3.05, floor=3.75, x=(.26, .74), y=(.2, .92), gloss=.7, vary=.3, deep=.9); return modelled('CBS Building', 1081406, plain(wall))


def general_motors():
    wall = style('gm', 'bfbdb7', '1c2125', '1d2226', bay=3.1, floor=3.95, x=(.27, .73), y=(.2, 1), gloss=.85, vary=.3, deep=.2); return modelled('General Motors Building', 1036082, plain(wall))


def trump():
    wall = style('trump', '1f1712', '413325', '2a2015', bay=1.55, floor=3.5, x=(.05, .95), y=(.18, 1), shine=.2, gloss=1, vary=.4); return modelled('Trump Tower', 1035794, plain(wall))


def madison550():
    """550 Madison Avenue, Philip Johnson and John Burgee, 1984. The rhythm of its fronts is that of the landmark report (LP-2600) and its photographs: on Madison Avenue a single wide window at each solid corner, three groups of four and eight in the middle; on the side
    streets four groups of three; 28 floors of them, and three-storey ones under the pediment. How wide each is, is by eye from those photographs; 647 feet, the arch of 116 by 50 by 20 feet and the openings of 60 feet are the report's."""
    c, sill, glass = 'a0958f', '91837c', '262c33'; g = dict(floor=3.95, y=(.34, .94), gloss=1, deep=.55, vary=.45, start=1.95); stone = style('madison top', c, kind='solid'); one, two = style('madison one', c, glass, sill, bay=5.5, x=(.385, .705), **g), style('madison one right', c, glass, sill, bay=5.5, x=(.295, .615), **g)
    left, right = style('madison left', c, glass, sill, bay=1.6, x=(.5, .93), **g), style('madison right', c, glass, sill, bay=1.6, x=(.07, .5), **g); pair, eight = style('madison pair', c, glass, sill, bay=1.54, x=(.07, .93), **g), style('madison eight', c, glass, sill, bay=1.475, x=(.07, .93), **g)
    h = dict(floor=3.83, y=(.3, .985), gloss=1, vary=.4, start=2.35); dark = '31343a'; tall, tall2 = style('madison tall', c, glass, dark, bay=5.5, x=(.385, .705), deep=.8, **h), style('madison tall right', c, glass, dark, bay=5.5, x=(.295, .615), deep=.8, **h)
    grand, middle, side = style('madison grand', c, glass, dark, bay=1.12, x=(.05, .95), every=5, thick=.2, deep=1.2, **h), style('madison middle', c, glass, dark, bay=1.475, x=(.09, .91), deep=.5, **h), style('madison side', c, glass, dark, bay=.92, x=(.06, .94), every=6, thick=.36, deep=.5, **h)
    hall, coffer, net = style('madison hall', '241f1b', '171b1e', bay=1.15, floor=1.55, x=(.05, .95), y=(.05, .95), gloss=1, vary=.3), style('madison coffer', '7d736e', '1d1a19', bay=1.25, floor=1.25, kind='bands', x=(.12, .88), y=(.12, .88), gloss=.1, vary=.1), style('madison net', 'a69b95', kind='solid')
    b = modelled('550 Madison Avenue', 1035769, lambda z, n, c, lo, hi, a: False if z > 176 else None if abs(n[2]) > .6 else stone if c[0] > -2 else one, cuts=[176]); x0, x1, y = -1.7, 29., 30.7   # its broken pediment, as the laser scan of 2017 shows it
    four, three = [(1.55, left), (3.08, pair), (1.55, right)], [(1.8, left), (1.93, pair), (1.8, right)]; front = [(5.5, one), *four * 3, (.96, stone), (11.8, eight), (.96, stone), *four * 3, (5.5, two)]; flank = [(5.36, one), *three * 4, (5.36, two)]
    crown, brow = [(5.5, tall), (16.8, grand), (2.5, stone), (11.8, middle), (2.5, stone), (16.8, grand), (5.5, tall2)], [(5.0, tall), (22.8, side), (5.0, tall2)]
    ruled(b, lambda way, s: s == 'madison top' and min(way % 180, 180 - way % 180) < 20, [(49.4, stone), (160, front), (163.7, stone), (175.2, crown), (999, stone)]); ruled(b, lambda way, s: s == 'madison top' and abs(way % 180 - 90) < 20, [(49.4, stone), (160, flank), (163.7, stone), (173.5, brow), (999, stone)])
    b.faces = [(s, p) for s, p in b.faces if not (p[:, 2].max() < 49.6 and s == NAMES[stone] and np.ptp((p[:, :2] @ b.R.T)[:, 0]) < .3 and (p[:, :2] @ b.R.T)[:, 0].min() > 27)]   # the foot on the avenue, drawn again with its arch
    r, high, deep = 7.62, 35.4, 6.1; bend = [(r * np.cos(a), high - r + r * np.sin(a)) for a in np.radians(np.linspace(180, 0, 13))]; bays = [9.6 + 5.65 * k for k in range(3)]; open_ = [(-u - 4.5, -u) for u in bays[::-1]], [(u, u + 4.5) for u in bays]
    notch = lambda l: [q for a, z in l for q in ((a, 0), (a, 18.3), (z, 18.3), (z, 0))]; edge = [(-y, 0), *notch(open_[0]), (-r, 0), *bend, (r, 0), *notch(open_[1]), (y, 0), (y, 49.4), (-y, 49.4)]; b.face([(x1, *q) for q in edge][::-1], stone)
    for a, z in [*open_[0], *open_[1]]:
        for q in ([(x1, a), (x1 - 1.2, a), 0, 18.3], [(x1 - 1.2, z), (x1, z), 0, 18.3]): b.wall(*q, stone)
        b.wall((x1 - 1.2, a), (x1 - 1.2, z), 0, 18.3, hall); b.face([(x1, a, 18.3), (x1 - 1.2, a, 18.3), (x1 - 1.2, z, 18.3), (x1, z, 18.3)], stone)
    way = [(-r, 0), *bend, (r, 0)]
    for k, (p, q) in enumerate(zip(way, way[1:])): b.face([(x1, *p), (x1 - deep, *p), (x1 - deep, *q), (x1, *q)], stone if k in (0, len(way) - 2) else coffer)
    s = 4.3; door = [(-s, 0), *[(s * np.cos(a), 12.4 + s * np.sin(a)) for a in np.radians(np.linspace(180, 0, 11))], (s, 0)]; b.face([(x1 - deep, *q) for q in way], net); b.face([(x1 - deep + .15, *q) for q in door], hall); b.face([(x1 - deep + .15, v, z) for v, z in circle(0, 25.6, 4.2, 20)[::-1]], hall)
    for t in (1, -1):   # on the side streets: tall slots, round windows and openings, one above the other
        out = lambda v, z: (v, t * (y + .12), z); at = [x0 + 15.35 + 5.18 * k for k in (-1.5, -.5, .5, 1.5)]
        for v in at: b.face([out(v - t * 1.1, 25), out(v - t * -1.1, 25), out(v - t * -1.1, 33), out(v - t * 1.1, 33)][::1], hall)
        for v in (at[0] + 2.6, at[1] + 2.6, at[2] + 2.6): b.face([out(v - t * q, z) for q, z in circle(0, 11.1, 1.8, 14)], hall); b.face([out(v - t * 2.4, 0), out(v + t * 2.4, 0), out(v + t * 2.4, 7.6), out(v - t * 2.4, 7.6)], hall)
    a = np.radians(np.linspace(55, -90, 9)); arc = np.c_[4.7 * np.cos(a), 190.6 + 4.7 * np.sin(a)]
    for t in (1, -1):
        side_ = [(t * u, v) for u, v in [(0, 176), (y, 176), (y, 187), (3.2, 198.6), (2.7, 197.4), *arc]]
        for x in (x0, x1): b.face([(x, *q) for q in side_], stone)
        for p, q in zip(side_[1:], side_[2:]): b.face([(x0, *p), (x1, *p), (x1, *q), (x0, *q)], stone)
    return b


def rockefeller():
    """The slab has the same upright strips all round. The lower building on Sixth Avenue has them in twos and threes: three pairs, a group of three, three pairs, and groups of three on the side streets (landmark report LP-1446)."""
    c = 'a9a18f'; more = dict(floor=3.75, y=(.3, .95), gloss=.6, deep=.4); wall = style('rock', c, '272b2e', '777165', bay=2.75, x=(.3, .7), **more); b = modelled('30 Rockefeller Plaza', 1076262, plain(wall, steep=.7))
    more = dict(glass='272b2e', sill='777165', **more); west = style('rock west', c, bay=2.75, x=(.3, .7), **more); two, three, side = grouped('rock two', 7.2, 2, 1.7, .75, c, **more), grouped('rock three', 9.9, 3, 1.7, .75, c, **more), grouped('rock side', 10.6, 3, 1.7, .75, c, **more)
    for k, (s, p) in enumerate(b.faces):
        if (p[:, :2] @ b.R[0]).min() < -56 and p[:, 2].max() < 64 and s == NAMES[wall]: b.faces[k] = NAMES[west], p
    return ruled(ruled(b, lambda d, n: n == west and abs(d - 180) < 20, [(999, [(7.2, two)] * 3 + [(9.9, three)] + [(7.2, two)] * 3)], 40.), lambda d, n: n == west and abs(d % 180 - 90) < 20, [(999, lambda w: [(10.6, side)] * max(1, round(w / 10.6)) if w > 9 else west)])


def lincoln(): return modelled('Lincoln Building', 1035335, plain(style('lincoln', '9b917e', '2a2d2f', bay=2.6, floor=3.6, x=(.28, .72), y=(.25, .78), deep=.3)))
def paramount(): return modelled('Paramount Building', 1024706, plain(style('paramount', '978976', '2a2d2f', bay=2.6, floor=3.6, x=(.28, .72), y=(.25, .78), deep=.3)))


def helmsley():
    c = 'a39985'; wall = style('helmsley', c, '2a2e30', '8a806e', bay=2.7, floor=3.6, x=(.3, .7), y=(.25, .85), deep=.35); copper = style('helmsley roof', '4f6656', '5a4f30', '4f6656', bay=4.4, floor=7, x=(.42, .58), y=(.15, .5), gloss=.1, night=.15); gold = style('helmsley gold', 'bb9844', kind='solid', shine=.3, night=.6); stone = style('helmsley top', 'a39985', '2a2e30', bay=2.4, floor=8, x=(.28, .72), y=(.1, .8), deep=.5, night=.4)
    b = modelled('Helmsley Building', 1036185, lambda z, n, c, lo, hi, a: False if z > 125.5 else None if abs(n[2]) > .6 else wall, cuts=[125.2]); x, y = 6.4, 2.25; r = lambda w, d: rect(x, y, w, d)
    b.prism(r(39.4, 44.4), 123.5, 126.5, stone, copper); b.loft([(126.5, r(37.5, 42.5)), (133, r(34, 38)), (141.5, r(12, 12))], copper); b.prism(r(11, 11), 139, 150, stone, copper); b.prism(circle(x, y, 4, 8), 150, 158, stone); b.loft([(158, circle(x, y, 4.4, 8)), (162, circle(x, y, 3, 8)), (165, circle(x, y, 1.2, 8)), (172, circle(x, y, .15, 8))], gold); return b


def waldorf():
    c = '9f9789'; wall = style('waldorf', c, '2a2d30', '837b6e', bay=2.7, floor=3.5, x=(.3, .7), y=(.25, .82), deep=.35); dome = style('waldorf dome', '6c8171', kind='solid', shine=.1)
    return modelled('Waldorf Astoria', 1084771, plain((176, wall), (999, dome), slope=dome), cuts=[176])


def chanin(): c = '928370'; return modelled('Chanin Building', 1036152, plain((165, style('chanin', c, '2a2b2c', '756857', bay=2.5, floor=3.5, x=(.3, .7), y=(.25, .85), deep=.35)), (999, style('chanin top', c, '2a2b2c', '5c5144', bay=3.4, floor=16, x=(.25, .75), y=(0, .9), deep=1.4, night=.3))))


def radiator():
    """The American Radiator Building, Raymond Hood, 1924: black brick all the way up; gold are the cornices and stepped blocks at the edge of every setback, and the pinnacled crown (landmark report LP-0878). How high each gold edge is, is by eye."""
    black, gold, trim = style('radiator', '282321', '3d362e', '1e1b18', bay=2.1, floor=3.4, x=(.28, .72), y=(.25, .85), deep=.4), style('radiator gold', '9c7d45', '2b2217', '7c6234', bay=1.5, floor=5.5, x=(.3, .7), y=(.08, .72), shine=.2, night=.6, deep=.5), style('radiator trim', '94773f', kind='solid', shine=.15, night=.35)
    steps = (29., 35.2, 43.5, 62.3, 66., 78.2, 83.5, 92.5); return modelled('American Radiator Building', 1080745, lambda z, n, c, lo, hi, a: gold if lo > 92 else None if abs(n[2]) > .9 else trim if hi - lo < 2.4 and min(abs(hi - v) for v in steps) < .4 else black, cuts=[v - 2.1 for v in steps] + [92.6])


def plaza():
    wall = style('plaza', 'c6c1b7', '2c3033', bay=2.6, floor=3.7, x=(.3, .7), y=(.22, .78), deep=.35); roof = style('plaza roof', '6b8276', '2c3033', bay=4.2, floor=4.2, x=(.34, .66), y=(.2, .75), gloss=.3); return modelled('Plaza Hotel', 1035253, plain(wall, slope=roof, steep=.9))


def new_york_life():
    wall = style('nylife', 'a79f91', '2a2d30', bay=2.6, floor=3.7, x=(.28, .72), y=(.25, .8), deep=.35); gold = style('nylife roof', '978668', '5b4b26', '978668', bay=2.6, floor=8, x=(.42, .58), y=(.2, .45), shine=.25, gloss=.3, night=.6); stone = style('nylife top', 'a79f91', '2a2d30', bay=2.4, floor=5, x=(.3, .7), y=(.1, .8), deep=.6, night=.35)
    b = modelled('New York Life Building', 1016880, lambda z, n, c, lo, hi, a: False if z > 141.8 else None if abs(n[2]) > .6 else wall); o = lambda r: circle(-.4, 0, r * 1.05, 8, 22.5)
    b.prism(o(12.5), 141, 146, stone, gold); b.loft([(146, o(12.3)), (156, o(9.2)), (167, o(5.4)), (174, o(3.4))], gold); b.prism(o(2.6), 174, 181, stone); b.loft([(181, o(3)), (184, o(1.3)), (190, o(.1))], gold)
    for x, y in ((-14, -14), (13.4, -14), (13.4, 14), (-14, 14)): b.prism(rect(x, y, 3, 3), 141, 146, stone, False); b.loft([(146, rect(x, y, 3, 3)), (152, rect(x, y, .2, .2))], stone)
    return b


def metropolitan_life():
    """Every side of the shaft has three bays of three windows, as the landmark report says (LP-1530); their width is by eye."""
    c = 'b6b1a6'; wall = style('metlife tower', c, '2c3033', bay=2.7, floor=3.8, x=(.24, .76), y=(.24, .78), deep=.4, every=-4, thick=.55); arches = style('metlife arches', c, '23282c', bay=4.4, floor=15, x=(.2, .8), y=(.1, .85), deep=1.4, night=.35); stone = style('metlife tower stone', c, '33383c', bay=3., floor=6., x=(.4, .6), y=(.35, .7), gloss=.3, night=.4); gold = style('metlife tower gold', 'bb9943', kind='solid', shine=.3, night=1.); plain_ = style('metlife band', c, kind='solid', night=.1)
    b = modelled('Metropolitan Life Tower', 1016741, lambda z, n, c, lo, hi, a: False if z > 98 else None if abs(n[2]) > .6 else wall, cuts=[98]); b.x, b.y = b.x, b.y; r = lambda w, d: rect(0, 0, w, d)
    b.prism(r(26.4, 21.9), 98, 113, wall, False); b.prism(r(27.4, 22.9), 113, 115, plain_, plain_, floor=plain_); b.prism(r(25.4, 20.9), 115, 130, arches, False); b.prism(r(28, 23.5), 130, 132, plain_, plain_, floor=plain_); b.prism(r(24.6, 20.2), 132, 139, wall, plain_)
    b.loft([(139, r(24, 19.6)), (170, r(9.6, 8.4))], stone); b.prism(r(10.6, 9.4), 170, 171.2, plain_, plain_); o = lambda q: circle(0, 0, q, 8, 22.5); b.prism(o(4.4), 171, 183, arches, plain_); b.prism(o(3.2), 183, 192, stone, plain_); b.loft([(192, o(3.6)), (196, o(2.7)), (199, o(1.4)), (205, o(1.)), (213, o(.1))], gold)
    face, rim, hand = style('clock face', 'd5d3cb', kind='solid', night=.9), style('clock rim', '746a58', kind='solid'), style('clock hand', '1c1c1e', kind='solid')
    for k, (d, w) in enumerate(((13.2, 0), (10.95, 90), (13.2, 180), (10.95, 270))): clock(b, d, w, 105.6, 4.05, face, rim, hand)
    return b


def clock(b, out, way, z, r, face, rim, hand, at=(0, 0)):
    """A round clock on a wall `out` metres from the middle, facing `way` degrees. It shows ten past ten."""
    a = np.radians(way); n, t = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); p = lambda u, v, e: (*(np.array(at) + n * (out + e) + t * u), z + v)
    for q, look, e in ((r * 1.12, rim, .12), (r, face, .2)): c = circle(0, 0, q, 28); b.face([p(u, v, e) for u, v in c], look)
    for turn, long_ in ((60, .55), (-60 + 360, .8)):   # degrees clockwise from twelve, as seen from outside
        g = np.radians(90 - turn); d, s = np.array([np.cos(g), np.sin(g)]), np.array([-np.sin(g), np.cos(g)]) * .07 * r; b.face([p(*(v), .3) for v in (s, -s, d * r * long_ - s * .5, d * r * long_ + s * .5)], hand)
    for h in range(12): g = h * np.pi / 6; d, s = np.array([np.cos(g), np.sin(g)]), np.array([-np.sin(g), np.cos(g)]) * .035 * r; b.face([p(*v, .3) for v in (d * r * .8 + s, d * r * .8 - s, d * r * .95 - s, d * r * .95 + s)], hand)


def flatiron(): return modelled('Flatiron Building', 1016278, plain(style('flatiron', '968d7e', '2b2d2e', '857b6c', bay=2.25, floor=4.05, x=(.24, .76), y=(.22, .82), deep=.4)))


def worldwide():
    wall = style('worldwide', '907a6d', '2b2f32', 'a29788', bay=2.9, floor=3.95, x=(.24, .76), y=(.28, .82), deep=.3); copper = style('worldwide roof', '6d887b', kind='solid', shine=.06, night=.25); return modelled('One Worldwide Plaza', 1076203, plain((197, wall), (999, copper), slope=copper), cuts=[197])


def buildings():
    out = []
    for f in (metlife, seagram, lever, cbs, general_motors, trump, madison550, rockefeller, lincoln, paramount, helmsley, waldorf, chanin, radiator, plaza, new_york_life, metropolitan_life, flatiron, worldwide): b = f(); out.append(b[0] if isinstance(b, tuple) else b)
    return out
