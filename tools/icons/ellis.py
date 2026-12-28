"""Ellis Island: the great hall of 1900 with its four towers, the kitchens, power house, water tower and ferry house, and the hospital under its tiled roofs; and the old railroad terminal on the shore opposite.

Outlines, heights and the slope of every roof are read from the laser scans of 2014 and 2017 (see scan_tops.py), in axes along the hall: u runs south-east, v north-east, metres. Colours, windows and ornament follow
descriptions by the National Park Service and photographs; how the windows are divided is a guess on all houses but the hall.
"""
import numpy as np

import kit
from kit import Building, circle, rect

AT, TURN = (-7560, -3440), -44.4   # where u and v are 0, and how the axes lie on the map


def tone(*c): return ''.join(f'{round(255 * v ** (1 / 2.2)):02x}' for v in c)   # how much light it gives back, as the colour kit.py wants


def looks():
    """The styles of this file; `tile` is clay from the outside and the same in the hall."""
    brick, stone, stucco, glass, white = tone(.195, .092, .066), tone(.42, .385, .32), tone(.40, .375, .335), tone(.035, .042, .05), tone(.55, .55, .53)
    s = lambda n, wall, g=glass, sill=None, **k: kit.style('ellis ' + n, wall, g, sill, **{**dict(kind='strips', gloss=.6, vary=.5), **k})
    solid = dict(tile=tone(.36, .15, .085), brick=brick, stone=stone, stucco=stucco, copper=tone(.17, .30, .245), white=white, dark=tone(.05, .05, .05), glass=glass, soot=tone(.28, .22, .17), grey=tone(.25, .25, .24))
    L = {k: kit.style('ellis ' + k, v, kind='solid') for k, v in solid.items()}
    L['hall'] = s('hall', brick, bay=4.4, floor=5.6, x=(.2, .8), y=(.14, .76), deep=.4); L['kitchens'] = s('kitchens', brick, bay=4.2, floor=5.2, x=(.22, .78), y=(.2, .78), deep=.35)
    L['ward'] = s('ward', stucco, bay=3.1, floor=4.1, x=(.3, .68), y=(.22, .74), deep=.25); L['ferry'] = s('ferry', white, bay=3.6, floor=5.6, x=(.18, .82), y=(.18, .7), deep=.2); L['works'] = s('works', brick, bay=5, floor=8, x=(.25, .75), y=(.15, .7), deep=.3)
    L['band'] = s('band', brick, stone, bay=1.8, floor=1.8, x=(0, 1), y=(.62, 1), gloss=.1, vary=.05, kind='bands'); return L


def hip(b, u0, v0, u1, v1, eave, wall, tile, rise=.5, over=.7, low=0., vents=0, ends=(1, 1)):
    """A house with a tiled roof that slopes on all sides; the roof stands out over the walls. ends: 1 slopes, 0 runs into another roof or a gable, at the lower and the higher end of the long side."""
    long_ = u1 - u0 >= v1 - v0; at = (lambda p, q, z: (p, q, z)) if long_ else (lambda p, q, z: (q, p, z)); a0, a1, c0, c1 = (u0, u1, v0, v1) if long_ else (v0, v1, u0, u1); w = (c1 - c0) / 2 + over; top = eave + w * rise - over * rise * .5; m = (c0 + c1) / 2
    for i, j in zip(q := [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], q[1:] + q[:1]): b.wall(i, j, low, eave, wall)
    e = eave - over * rise * .5; p, r = a0 - over * ends[0], a1 + over * ends[1]; s, t = p + w * ends[0], r - w * ends[1]; face = lambda l: b.face(l if long_ else l[::-1], tile)
    if s > t: s = t = (s + t) / 2
    face([at(p, c0 - over, e), at(r, c0 - over, e), at(t, m, top), at(s, m, top)]); face([at(r, c1 + over, e), at(p, c1 + over, e), at(s, m, top), at(t, m, top)])
    face([at(p, c1 + over, e), at(p, c0 - over, e), at(s, m, top)]); face([at(r, c0 - over, e), at(r, c1 + over, e), at(t, m, top)])
    for k in range(vents): x = s + (t - s) * (k + .5) / vents; b.prism([at(*q, 0)[:2] for q in ((x - .5, m - .9), (x + .5, m - .9), (x + .5, m + .9), (x - .5, m + .9))], top - .8, top + 1.1, 'ellis brick', 'ellis dark')
    return top


def arch(b, u, v, wide, low, high, look, out=-.12, n=8):
    """A window with a round top on a wall that looks towards -v."""
    r = wide / 2; a = np.linspace(0, np.pi, n + 1); b.face([(u - r, v + out, low), (u + r, v + out, low), *[(u + r * np.cos(t), v + out, high - r + r * np.sin(t)) for t in a]], look)


def hall():
    """The main building: brick with bands of limestone, a hall two floors high in the middle between four towers with copper domes."""
    L = looks(); b = Building('Ellis Island Immigration Museum', *AT, TURN); W, S = L['hall'], L['stone']; f = lambda u0, v0, u1, v1, low, high, look, roof=None: b.prism([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], low, high, look, roof)
    f(-68.5, -20.5, -37, 30.5, 0, 17.9, W); f(19, -20.5, 51, 30.5, 0, 17.9, W); f(-37, -13, 19, 23, 0, 18.8, W)
    for u0, u1 in ((-68.5, -37), (19, 51)): f(u0 - .5, -21, u1 + .5, 31, 17.2, 18.5, S)
    f(-37, -13.4, 19, 23.4, 17.6, 19.3, S); f(-39, -5.5, 21.5, 14.5, 18.8, 24.6, L['brick'], False); hipped = [(-39.6, -6.2, 24.4), (22.1, -6.2, 24.4), (22.1, 15.2, 24.4), (-39.6, 15.2, 24.4)]; r = [(-37, 4.5, 28.2), (19.5, 4.5, 28.2)]; T = L['tile']
    b.face([hipped[0], hipped[1], r[1], r[0]], T); b.face([hipped[2], hipped[3], r[0], r[1]], T); b.face([hipped[1], hipped[2], r[1]], T); b.face([hipped[3], hipped[0], r[0]], T)
    for u in (-24.5, -9, 6.5):   # the three great arched windows of the front, and those of the hall above them with a small gable over each
        arch(b, u, -13, 11.4, 3.2, 17.0, S, -.35); arch(b, u, -13, 9.0, 3.6, 15.8, L['glass'], -.5); arch(b, u, -5.5, 11.5, 18.9, 24.3, L['glass'], -.3)
        for p, q in ((-6.6, -1), (15.6, 1)): z = [(u - 5.5, p, 24.5), (u + 5.5, p, 24.5), (u, p, 26.9)]; m = (u, p - q * 4.6, 26.9); z = z if q < 0 else [z[1], z[0], z[2]]; b.face(z, S); b.face([z[1], m, z[2]], T); b.face([m, z[0], z[2]], T)
    for u, v in ((-33, -16.5), (14.7, -16.5), (-32.6, 26.8), (14.9, 26.8)):
        f(u - 4.2, v - 4.2, u + 4.2, v + 4.2, 0, 26.4, L['band'], S); f(u - 4.6, v - 4.6, u + 4.6, v + 4.6, 25.4, 26.6, S, S); b.prism(circle(u, v, 3.3, 8, 22.5), 26.6, 30.4, S, False)
        for k in range(4): a = np.pi / 2 * k + np.pi / 4; b.loft([(z, circle(u + 4.1 * 2 ** .5 * .82 * np.cos(a), v + 4.1 * 2 ** .5 * .82 * np.sin(a), max(d, .02), 6)) for z, d in ((26.6, .75), (28.2, .75), (29.3, .02))], L['copper'], False)
        b.loft([(z, circle(u, v, d, 8, 22.5)) for z, d in ((30.4, 3.6), (32, 3.4), (33.6, 2.4), (34.5, .9), (36.2, .1))], L['copper'], False)
    f(-27, 23, 9.5, 46, 0, 7.4, L['white']); glass = L['grey']; b.prism(rect(-8.8, -30, 7.4, 34), 4.6, 5.6, L['dark'], False); b.face([(-12.6, -47, 5.6), (-8.8, -47, 7.7), (-8.8, -13, 7.7), (-12.6, -13, 5.6)][::-1], glass); b.face([(-5, -47, 5.6), (-5, -13, 5.6), (-8.8, -13, 7.7), (-8.8, -47, 7.7)][::-1], glass)
    for v in (-46, -35, -24): b.box(-8.8, v, 7, .3, 0, 4.7, L['dark'], False)
    return b


def works():
    """Kitchens, laundry, bakery, power house with its chimney, water tower, and the passages between them."""
    L = looks_kept(); b = Building('Ellis Island kitchens, power house and water tower', *AT, TURN); K = L['kitchens']; f = lambda u0, v0, u1, v1, high, look, roof=None, low=0.: b.prism([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], low, high, look, roof)
    f(-103.5, 43.5, -32, 89.5, 17.9, K); f(-103.5, 89.5, -33, 105.5, 11.9, K); f(-83, 60.5, -50, 72.5, 20.4, L['grey'], None, 17.9); f(-84.2, 21, -79.8, 43.5, 17.9, K); f(-84, 2, -68.5, 7, 11.6, K)
    hip(b, -137.3, -9.5, -103, 4, 11.2, K, L['tile'], ends=(1, 0)); hip(b, -104.5, -11.2, -84, 21.2, 12, K, L['tile'], vents=2); hip(b, -147.5, 25.5, -123, 81.5, 8.6, L['works'], L['tile'], .36, vents=2); f(-159, -11.2, -141.4, 27, 9.8, K)
    b.loft([(0, circle(-134.6, 53.2, 1.9, 8)), (29.6, circle(-134.6, 53.2, 1.35, 8))], L['soot'], False); b.prism(circle(-134.6, 53.2, 1.6, 8), 29.6, 30.6, L['soot'], L['dark']); f(-142, 18.8, -109, 22, 4.2, L['kitchens']); f(-148.5, -37, -141.2, -11, 4.3, L['grey']); f(-162.5, -122, -158, -38, 4.4, L['grey'])
    u, v, W = -113.7, 42.3, L['white']; ring = lambda z, r: (z, circle(u, v, r, 14)); b.loft([ring(21.5, 1.2), ring(24, 5.3), ring(37, 5.3), ring(38.6, 4.4), ring(40.3, 1.6), ring(41, .3)], W, False); b.prism(circle(u, v, .8, 6), 0, 22, W, False)   # the scan has the tank's top and width; where its floor hangs is a guess
    for p, q in zip(circle(u, v, 6.6, 6), circle(u, v, 4.9, 6)): b.beam((*p, 0), (*q, 25), .55, W)
    for z, r in ((8, 6.1), (16, 5.5)): c = circle(u, v, r, 6); [b.beam((*p, z), (*q, z), .3, W) for p, q in zip(c, np.roll(c, -1, 0))]
    f(-157.3, -121.5, -149.7, -98.5, 5.8, L['ferry']); f(-157.3, -89.5, -149.7, -63, 5.8, L['ferry']); f(-158, -98.5, -149, -89.5, 12.6, L['ferry']); f(-155.8, -96.2, -151.2, -91.8, 16.4, L['white'], None, 12.6); b.loft([(16.4, circle(-153.5, -94, 2.1, 8)), (18.4, circle(-153.5, -94, 1.8, 8)), (21.9, circle(-153.5, -94, .1, 8))], L['copper'], False)
    for r in ((-205, -122, -169, -113.5), (-205, -71, -169, -62), (-205, -113.5, -178, -71)): f(*r, 5, L['kitchens'])
    return b


def looks_kept(): return {n[6:]: n for n in kit.NAMES if n.startswith('ellis ')}


def hospital():
    """The hospital's houses on the south side: grey stucco with corners of brick, two floors, tiled roofs with vents, joined by one long corridor."""
    L = looks_kept(); b = Building('Ellis Island hospital', *AT, TURN); w, t = L['ward'], L['tile']; h = lambda r, eave, **k: hip(b, *r, eave, w, t, **k)
    for r, e, v in (((-119, -160.5, -70, -144.5), 12.8, 3), ((-67.5, -165, -41, -145.5), 15.4, 2), ((-39, -163.5, 10, -146.5), 13.2, 3), ((-160, -172, -140.5, -156), 6.8, 1), ((-168, -270.5, -155, -258), 7.8, 0), ((-145.5, -286, -133.5, -258.5), 8.9, 2), ((-117, -286, -105, -259), 8.9, 2), ((-90, -291, -58.5, -272.5), 11.4, 2),
                    ((-43, -288, -31, -261), 8.8, 2), ((-15, -288, -2.5, -261.5), 8.8, 2), ((7, -280, 37, -262), 6.1, 2), ((47, -284.5, 61, -263), 8.0, 1), ((-10, -321.5, 21, -304.5), 6.3, 3), ((29.5, -323, 60, -306), 6.3, 3), ((-132, -318.5, -119.5, -291), 8.9, 2), ((-104, -319, -92, -291), 8.9, 2), ((-58, -320, -46.5, -293), 9.1, 2),
                    ((-29.5, -321, -17.5, -293), 8.9, 2), ((-170, -320, -136, -304), 7.6, 1), ((-80, -307, -69.5, -292), 5.4, 0), ((-164.5, -230, -149, -205), 8.2, 0)): h(r, e, vents=v)
    for r in ((-119, -175, -109, -158), (-81.5, -175.5, -70.5, -158), (-39, -174, -29, -158), (-1, -175, 10, -158)): h(r, 10.4, ends=(1, 0))
    h((-169.8, -306, -150.5, -290), 7.6, ends=(0, 1)); h((-177, -291, -172, -183), 3.4, rise=.3)
    for r in ((-172, -291, -133, -286.6), (-133, -292, -90, -286), (-58.5, -293, -2.5, -288)): h(r, 8.6 if r[0] > -140 else 4, rise=.3, ends=(0, 0))
    h((-2.5, -294, 47, -290), 3.8, rise=.3, ends=(0, 0)); h((3, -305, 10, -294), 3.8, rise=.3, ends=(0, 0)); h((42.5, -306, 49, -294), 3.8, rise=.3, ends=(0, 0)); h((40, -290, 44, -272), 3.8, rise=.3, ends=(0, 0))
    for r, z in (((-138.5, -173, -128, -154.5), 9.1), ((-164.5, -236, -149, -230), 6.6), ((-164.5, -205, -149, -199.5), 6.6), ((-132, -230, -127, -205), 3.4)): b.prism([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])], 0, z, L['ward'] if z > 4 else L['brick'])
    b.loft([(0, circle(-149.5, -296.4, 1.3, 8)), (23.1, circle(-149.5, -296.4, .95, 8))], L['stone'], L['dark']); return b


def terminal():
    """The Central Railroad of New Jersey's terminal in Liberty State Park, 1889, across the water from the island: brick under steep slate roofs, dormers, a clock in the gable toward the river and a slender lantern above it.
    Here u runs up the river and v away from it; walls and roofs come from the scan of 2014, windows and ornament from photographs."""
    red = tone(.205, .09, .062); glass = tone(.035, .05, .05); S = lambda n, **k: kit.style('jersey central ' + n, red, glass, tone(.25, .1, .06), kind='strips', gloss=.6, vary=.5, **k); L = looks_kept(); copper, dark, brick = L['copper'], L['dark'], kit.style('jersey central brick', red, kind='solid')
    front, low, slate, face = S('front', bay=4.4, floor=5.25, x=(.27, .73), y=(.2, .82), deep=.4), S('low', bay=5, floor=8.4, x=(.2, .8), y=(.12, .72), deep=.4), kit.style('slate', tone(.105, .12, .125), kind='solid'), kit.style('clock face', tone(.6, .6, .56), kind='solid')
    b = Building('Central Railroad of New Jersey Terminal', -7198, -2529, 81.36); f = lambda u0, v0, u1, v1, z0, z1, look, roof=None: b.prism([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, look, roof); m = 3.5

    def steep(u0, v0, u1, v1, eave, r0, r1, v, top):   # a roof whose ridge runs from r0 to r1 along u at v
        a, c, d, e, p, q = (u0, v0, eave), (u1, v0, eave), (u1, v1, eave), (u0, v1, eave), (r0, v, top), (r1, v, top); [b.face(k, slate) for k in ((a, c, q, p), (d, e, p, q), (c, d, q), (e, a, p))]

    def dormer(u, w, foot, eave, top, v, slope):   # a gable on the roof toward the river; slope: how far the roof runs back for each metre up
        back = lambda z: v + (z - foot) * slope; b.face([(u - w, v, foot), (u + w, v, foot), (u + w, v, eave), (u, v, top), (u - w, v, eave)], slate); b.face([(u - w * .6, v - .1, foot + .5), (u + w * .6, v - .1, foot + .5), (u + w * .6, v - .1, eave), (u - w * .6, v - .1, eave)], glazed)
        for k in (-1, 1): e, r = (u + k * (w + .3), v - .3, eave - .3), (u, v - .3, top); q = [e, (u + k * (w + .3), back(eave), eave - .3), (u, back(top), top), r]; b.face(q if k > 0 else q[::-1], slate); q = [(u + k * w, v, foot), (u + k * w, back(eave), eave), (u + k * w, v, eave)]; b.face(q if k > 0 else q[::-1], slate)

    glazed = L['glass']; f(-29.6, -32.6, 36.6, -20.5, 0, 10.5, front, slate); steep(-24, -33.1, 31, -20, 10.4, -23.9, 30.9, -26.3, 17.2)
    for u in (-24.9, 31.9):   # the two ends, higher and with a roof of their own
        a, c, r = u - 5.2, u + 5.2, 20.3; q = [(a, -33.1, 10.4), (c, -33.1, 10.4), (c, -20, 10.4), (a, -20, 10.4)]; p = [(u - .4, -28.6, r), (u + .4, -28.6, r), (u + .4, -24.4, r), (u - .4, -24.4, r)]; [b.face([q[i], q[(i + 1) % 4], p[(i + 1) % 4], p[i]], slate) for i in range(4)]; b.box(u, -26.5, 1.4, 5, r - .5, r + .4, copper); dormer(u, 1.7, 11, 14.4, 17.4, -32.2, .45)
    for u in (-17.6, -13.2, -8.8, 15.8, 20.2, 24.6): dormer(u, 1.35, 11.2, 14, 16.5, -32.1, .92)
    f(-6.5, -33.2, 13.5, -20, 0, 15.8, front, slate); steep(-7, -33.7, 14, -19.5, 15.7, -.8, 7.8, -26.3, 27.6); f(-.6, -33.8, 7.6, -27, 0, 23, brick, slate)
    for q in (((-.6, -33.8, 23), (7.6, -33.8, 23), (m, -33.8, 27.8)),): b.face(q, brick)
    b.face([(7.9, -33.8, 22.8), (7.9, -26.3, 22.8), (m, -26.3, 27.9), (m, -33.8, 27.9)], slate); b.face([(-.9, -26.3, 22.8), (-.9, -33.8, 22.8), (m, -33.8, 27.9), (m, -26.3, 27.9)], slate)
    for r, k, o in ((2.4, dark, .1), (2.15, face, .2)): b.face([(m + r * np.cos(t), -33.8 - o, 20.4 + r * np.sin(t)) for t in np.arange(16) / 8 * np.pi], k)
    for t, l in ((150, 1.1), (30, 1.7)): c, s = np.cos(np.radians(t)), np.sin(np.radians(t)); b.face([(m + x * c - y * s, -34.1, 20.4 + x * s + y * c) for x, y in ((0, -.13), (l, -.13), (l, .13), (0, .13))], dark)
    for u in (.4, 6.6): b.box(u, -33.4, .9, .9, 22.5, 25.4, brick)
    for u in (1.2, m, 5.8): b.face([(u - .8, -33.95, 11.6), (u + .8, -33.95, 11.6), (u + .8, -33.95, 15.2), (u - .8, -33.95, 15.2)], glazed)
    arch(b, m, -33.8, 5.4, 0, 6.4, glazed)
    o = lambda z, r, n=8: (z, circle(m, -26.2, r, n, 22.5)); b.loft([o(26.5, 2.3), o(29.9, 2.3)], slate, False); b.loft([o(29.9, 2.7), o(30.5, 2.7)], copper, copper); b.loft([o(30.5, 1.8), o(33.2, 1.8)], dark, False)
    for u, v in circle(m, -26.2, 2.25, 8, 22.5): b.beam((u, v, 30.4), (u, v, 33.2), .5, copper)
    b.loft([o(33.2, 2.7), o(33.9, 2.6), o(34.3, 1.7)], copper, False); b.loft([o(34.3, 1.65), o(36.6, 1.05), o(39.2, .8)], slate, False); b.loft([o(39.2, 1.05), o(39.7, 1.05), o(39.75, .6), o(41.2, .6), o(41.25, 1.), o(41.8, .8), o(42.6, .05)], copper, False)
    # the waiting room behind, a high roof with louvred dormers between two flat ones, and the concourse across its end
    f(-17, -20.6, 23.6, 7.5, 0, 10.2, brick, False); b.face([(-17, -20.6, 10.1), (-5.5, -20.6, 12.3), (-5.5, 7.5, 12.3), (-17, 7.5, 10.1)], None); b.face([(12.5, -20.6, 12.3), (23.6, -20.6, 10.1), (23.6, 7.5, 10.1), (12.5, 7.5, 12.3)], None)
    b.face([(-5.6, -26, 12.2), (m, -26, 22), (m, 7.9, 22), (-5.6, 7.9, 12.2)][::-1], slate); b.face([(12.6, -26, 12.2), (12.6, 7.9, 12.2), (m, 7.9, 22), (m, -26, 22)], slate); b.face([(12.5, 7.5, 12.2), (-5.5, 7.5, 12.2), (m, 7.5, 21.9)], brick); b.face([(23.6, 7.5, 10.1), (-17, 7.5, 10.1), (-5.5, 7.5, 12.3), (12.5, 7.5, 12.3)], brick)
    for v in (-15.5, -9.2, -2.9, 3.4): b.box(m, v, 13.2, 2.6, 14, 19.4, dark, slate)
    f(-30, -20.5, -17, 8, 0, 6.7, low); f(23.6, -20.5, 36.5, 8, 0, 7.6, low); f(-62, 9, 52, 26, 0, 9.2, low, False); b.face([(-62, 9, 9.2), (52, 9, 9.2), (52, 16.4, 11.2), (-62, 16.4, 11.2)], None); b.face([(-62, 16.4, 11.2), (52, 16.4, 11.2), (52, 26, 9.2), (-62, 26, 9.2)], None)
    b.face([(-62, 26, 9.2), (-62, 9, 9.2), (-62, 16.4, 11.2)], brick); b.face([(52, 9, 9.2), (52, 26, 9.2), (52, 16.4, 11.2)], brick); return b


def centred(b):
    """All three were drawn from one point; each goes on record with the middle of its own."""
    v = np.concatenate([p for _, p in b.faces])[:, :2]; m = np.round((v.min(0) + v.max(0)) / 2, 1); b.x, b.y = round(b.x + m[0], 1), round(b.y + m[1], 1); b.faces = [(s, p - (*m, 0)) for s, p in b.faces]; return b


def buildings(): return [centred(b) for b in (hall(), works(), hospital())] + [terminal()]
