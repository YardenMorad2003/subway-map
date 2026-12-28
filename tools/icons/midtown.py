"""Midtown towers that keep the city's own shape and get their own walls."""
import numpy as np

from kit import circle, modelled, plain, rect, style


def metlife():
    c = '969086'; wall = style('metlife', c, '1f2326', '898278', bay=1.75, floor=3.72, x=(.2, .8), y=(.26, .94), gloss=.6, vary=.8, deep=.45); belt = style('metlife belt', '8c867b', '151516', '151518', bay=5.2, floor=9, x=(.16, .84), y=(0, 1), gloss=.1, deep=1.5); foot = style('metlife foot', c, '1f2326', '827c72', bay=3.2, floor=4.6, x=(.14, .86), y=(.2, .9), deep=.5); top = style('metlife top', c, kind='solid')
    return modelled('MetLife Building', 1085630, plain((43, foot), (88, wall), (97, belt), (187, wall), (196, belt), (234, wall), (999, top)), cuts=[43, 88, 97, 187, 196, 234])


def seagram():
    wall = style('seagram', '3a2a1b', '261d16', '44301e', bay=1.41, floor=3.66, x=(.1, .9), y=(.24, 1), shine=.12, gloss=.8, vary=.5, deep=.25); top = style('seagram top', '3a2a1b', '241a15', bay=1.41, floor=1.2, x=(.12, .88), y=(.1, .8), gloss=.1); foot = style('seagram foot', '3a2a1b', '443c31', bay=8.4, floor=8, x=(.1, .9), y=(0, .92), gloss=.6, deep=2., night=.05)
    return modelled('Seagram Building', 1036465, plain((8, foot), (147, wall), (999, top)), cuts=[8, 147])


def lever():
    wall = style('lever', '8f9999', '3e5d62', '2a5f5b', bay=1.42, floor=3.55, x=(.05, .95), y=(.36, .98), shine=.25, gloss=.95, vary=.4); return modelled('Lever House', 1035732, plain(wall))


def cbs():
    wall = style('cbs', '34312f', '151516', '191a1b', bay=3.05, floor=3.75, x=(.26, .74), y=(.2, .92), gloss=.7, vary=.3, deep=.9); return modelled('CBS Building', 1081406, plain(wall))


def general_motors():
    wall = style('gm', 'cdcbc5', '181d21', '1d2226', bay=3.1, floor=3.95, x=(.27, .73), y=(.2, 1), gloss=.85, vary=.3, deep=.2); return modelled('General Motors Building', 1036082, plain(wall))


def trump():
    wall = style('trump', '271e17', '403224', '36291b', bay=1.55, floor=3.5, x=(.05, .95), y=(.18, 1), shine=.2, gloss=1, vary=.4); return modelled('Trump Tower', 1035794, plain(wall))


def madison550():
    c = '977f74'; wall = style('madison', c, '1e2124', '7b655a', bay=2.45, floor=3.95, x=(.28, .72), y=(.3, 1), gloss=.6, deep=.6); foot = style('madison foot', c, '252628', bay=8.6, floor=34, x=(.2, .8), y=(0, .92), gloss=.4, deep=2.); top = style('madison top', c, kind='solid')
    b = modelled('550 Madison Avenue', 1035769, lambda z, n, c, lo, hi, a: False if z > 176 else None if abs(n[2]) > .6 else foot if z < 34 and c[0] > -2 else wall, cuts=[34, 176]); x0, x1, y = -1.7, 29., 30.7   # its broken pediment, as the laser scan of 2017 shows it
    a = np.radians(np.linspace(55, -90, 9)); arc = np.c_[4.7 * np.cos(a), 190.6 + 4.7 * np.sin(a)]
    for t in (1, -1):
        side = [(t * u, v) for u, v in [(0, 176), (y, 176), (y, 187), (3.2, 198.6), (2.7, 197.4), *arc]]
        for x in (x0, x1): b.face([(x, *q) for q in side], top)
        for p, q in zip(side[1:], side[2:]): b.face([(x0, *p), (x1, *p), (x1, *q), (x0, *q)], top)
    round_ = circle(0, 0, 3.4, 20)
    for i in range(20): b.face([(x1 + .1, round_[i][0], 30 + round_[i][1]), (x1 + .1, round_[(i + 1) % 20][0], 30 + round_[(i + 1) % 20][1]), (x1 + .1, 0, 30)], style('madison eye', '1f2326', kind='solid', shine=.4) if i == 0 else 'madison eye')
    return b


def rockefeller():
    c = 'a9a18f'; wall = style('rock', c, '222528', '777165', bay=2.75, floor=3.75, x=(.3, .7), y=(.3, .95), gloss=.6, deep=.4); return modelled('30 Rockefeller Plaza', 1076262, plain(wall, steep=.7))


def lincoln(): return modelled('Lincoln Building', 1035335, plain(style('lincoln', '9c917c', '252729', bay=2.6, floor=3.6, x=(.28, .72), y=(.25, .78), deep=.3)))
def paramount(): return modelled('Paramount Building', 1024706, plain(style('paramount', '9a8871', '252729', bay=2.6, floor=3.6, x=(.28, .72), y=(.25, .78), deep=.3)))


def helmsley():
    c = 'a49983'; wall = style('helmsley', c, '252829', '8b806a', bay=2.7, floor=3.6, x=(.3, .7), y=(.25, .85), deep=.35); copper = style('helmsley roof', '4b6854', '74663f', '4b6854', bay=4.4, floor=7, x=(.42, .58), y=(.15, .5), gloss=.1, night=.15); gold = style('helmsley gold', 'bb9844', kind='solid', shine=.3, night=.6); stone = style('helmsley top', 'a49983', '252829', bay=2.4, floor=8, x=(.28, .72), y=(.1, .8), deep=.5, night=.4)
    b = modelled('Helmsley Building', 1036185, lambda z, n, c, lo, hi, a: False if z > 125.5 else None if abs(n[2]) > .6 else wall, cuts=[125.2]); x, y = 6.4, 2.25; r = lambda w, d: rect(x, y, w, d)
    b.prism(r(39.4, 44.4), 123.5, 126.5, stone, copper); b.loft([(126.5, r(37.5, 42.5)), (133, r(34, 38)), (141.5, r(12, 12))], copper); b.prism(r(11, 11), 139, 150, stone, copper); b.prism(circle(x, y, 4, 8), 150, 158, stone); b.loft([(158, circle(x, y, 4.4, 8)), (162, circle(x, y, 3, 8)), (165, circle(x, y, 1.2, 8)), (172, circle(x, y, .15, 8))], gold); return b


def waldorf():
    c = '9f9789'; wall = style('waldorf', c, '252729', '837b6e', bay=2.7, floor=3.5, x=(.3, .7), y=(.25, .82), deep=.35); dome = style('waldorf dome', '6b8171', kind='solid', shine=.1)
    return modelled('Waldorf Astoria', 1084771, plain((176, wall), (999, dome), slope=dome), cuts=[176])


def chanin(): c = '978263'; return modelled('Chanin Building', 1036152, plain((165, style('chanin', c, '252526', '7a664b', bay=2.5, floor=3.5, x=(.3, .7), y=(.25, .85), deep=.35)), (999, style('chanin top', c, '252526', '60503b', bay=3.4, floor=16, x=(.25, .75), y=(0, .9), deep=1.4, night=.3))))


def radiator():
    black, gold = style('radiator', '282320', '3d362e', '1e1b18', bay=2.1, floor=3.4, x=(.28, .72), y=(.25, .85), deep=.4), style('radiator gold', 'bb903b', '362916', '99752f', bay=2.1, floor=3.4, x=(.3, .7), y=(.1, .8), shine=.25, night=.7, deep=.5)
    return modelled('American Radiator Building', 1080745, plain((72, black), (999, gold), roof=gold), cuts=[72])


def plaza():
    wall = style('plaza', 'c6c1b7', '272a2c', bay=2.6, floor=3.7, x=(.3, .7), y=(.22, .78), deep=.35); roof = style('plaza roof', '6a8276', '272a2c', bay=4.2, floor=4.2, x=(.34, .66), y=(.2, .75), gloss=.3); return modelled('Plaza Hotel', 1035253, plain(wall, slope=roof, steep=.9))


def new_york_life():
    wall = style('nylife', 'a79f91', '252729', bay=2.6, floor=3.7, x=(.28, .72), y=(.25, .8), deep=.35); gold = style('nylife roof', 'a08546', '756031', 'a08546', bay=2.6, floor=8, x=(.42, .58), y=(.2, .45), shine=.25, gloss=.3, night=.6); stone = style('nylife top', 'a79f91', '252729', bay=2.4, floor=5, x=(.3, .7), y=(.1, .8), deep=.6, night=.35)
    b = modelled('New York Life Building', 1016880, lambda z, n, c, lo, hi, a: False if z > 141.8 else None if abs(n[2]) > .6 else wall); o = lambda r: circle(-.4, 0, r * 1.05, 8, 22.5)
    b.prism(o(12.5), 141, 146, stone, gold); b.loft([(146, o(12.3)), (156, o(9.2)), (167, o(5.4)), (174, o(3.4))], gold); b.prism(o(2.6), 174, 181, stone); b.loft([(181, o(3)), (184, o(1.3)), (190, o(.1))], gold)
    for x, y in ((-14, -14), (13.4, -14), (13.4, 14), (-14, 14)): b.prism(rect(x, y, 3, 3), 141, 146, stone, False); b.loft([(146, rect(x, y, 3, 3)), (152, rect(x, y, .2, .2))], stone)
    return b


def metropolitan_life():
    c = 'c1bcb1'; wall = style('metlife tower', c, '272a2c', bay=2.7, floor=3.8, x=(.28, .72), y=(.24, .78), deep=.4); arches = style('metlife arches', c, '1f2326', bay=4.4, floor=15, x=(.2, .8), y=(.1, .85), deep=1.4, night=.35); stone = style('metlife tower stone', c, '31363a', bay=3., floor=6., x=(.4, .6), y=(.35, .7), gloss=.3, night=.4); gold = style('metlife tower gold', 'bb9943', kind='solid', shine=.3, night=1.); plain_ = style('metlife band', c, kind='solid', night=.1)
    b = modelled('Metropolitan Life Tower', 1016741, lambda z, n, c, lo, hi, a: False if z > 98 else None if abs(n[2]) > .6 else wall, cuts=[98]); b.x, b.y = b.x, b.y; r = lambda w, d: rect(0, 0, w, d)
    b.prism(r(26.4, 21.9), 98, 113, wall, False); b.prism(r(27.4, 22.9), 113, 115, plain_, plain_, floor=plain_); b.prism(r(25.4, 20.9), 115, 130, arches, False); b.prism(r(28, 23.5), 130, 132, plain_, plain_, floor=plain_); b.prism(r(24.6, 20.2), 132, 139, wall, plain_)
    b.loft([(139, r(24, 19.6)), (170, r(9.6, 8.4))], stone); b.prism(r(10.6, 9.4), 170, 171.2, plain_, plain_); o = lambda q: circle(0, 0, q, 8, 22.5); b.prism(o(4.4), 171, 183, arches, plain_); b.prism(o(3.2), 183, 192, stone, plain_); b.loft([(192, o(3.6)), (196, o(2.7)), (199, o(1.4)), (205, o(1.)), (213, o(.1))], gold)
    face, rim, hand = style('clock face', 'd5d3cb', kind='solid', night=.9), style('clock rim', '77694f', kind='solid'), style('clock hand', '1c1c1e', kind='solid')
    for k, (d, w) in enumerate(((13.2, 0), (10.95, 90), (13.2, 180), (10.95, 270))): clock(b, d, w, 105.6, 4.05, face, rim, hand)
    return b


def clock(b, out, way, z, r, face, rim, hand, at=(0, 0)):
    """A round clock on a wall `out` metres from the middle, facing `way` degrees. It shows ten past ten."""
    a = np.radians(way); n, t = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); p = lambda u, v, e: (*(np.array(at) + n * (out + e) + t * u), z + v)
    for q, look, e in ((r * 1.12, rim, .12), (r, face, .2)): c = circle(0, 0, q, 28); b.face([p(u, v, e) for u, v in c], look)
    for turn, long_ in ((60, .55), (-60 + 360, .8)):   # degrees clockwise from twelve, as seen from outside
        g = np.radians(90 - turn); d, s = np.array([np.cos(g), np.sin(g)]), np.array([-np.sin(g), np.cos(g)]) * .07 * r; b.face([p(*(v), .3) for v in (s, -s, d * r * long_ - s * .5, d * r * long_ + s * .5)], hand)
    for h in range(12): g = h * np.pi / 6; d, s = np.array([np.cos(g), np.sin(g)]), np.array([-np.sin(g), np.cos(g)]) * .035 * r; b.face([p(*v, .3) for v in (d * r * .8 + s, d * r * .8 - s, d * r * .95 - s, d * r * .95 + s)], hand)


def flatiron(): return modelled('Flatiron Building', 1016278, plain(style('flatiron', 'a9a293', '252728', '978f80', bay=2.25, floor=4.05, x=(.24, .76), y=(.22, .82), deep=.4)))


def worldwide():
    wall = style('worldwide', '967863', '26292b', 'a39787', bay=2.9, floor=3.95, x=(.24, .76), y=(.28, .82), deep=.3); copper = style('worldwide roof', '6a897a', kind='solid', shine=.06, night=.25); return modelled('One Worldwide Plaza', 1076203, plain((197, wall), (999, copper), slope=copper), cuts=[197])


def buildings():
    out = []
    for f in (metlife, seagram, lever, cbs, general_motors, trump, madison550, rockefeller, lincoln, paramount, helmsley, waldorf, chanin, radiator, plaza, new_york_life, metropolitan_life, flatiron, worldwide): b = f(); out.append(b[0] if isinstance(b, tuple) else b)
    return out
