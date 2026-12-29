"""Ellis Island: the great hall of 1900 with its four towers, the kitchens, power house, water tower and ferry house; the brick hospital of 1902 to 1909 along the slip; the hospital for contagious diseases of 1907 to 1909 on the south shore;
the covered walks between them, the sea wall, the bridge to New Jersey, the dock, two ferries and the wall of names; and the old railroad terminal on the shore opposite.

Measured: outlines, heights and the slope of every roof, from the laser scans of 2014 and 2017 (see scan_tops.py) and the city's photo of 2024, in axes along the hall: u runs south-east, v north-east, metres. The ground there lies 2.2 m, at the hall 2.7 m, above the scans' zero.
Roofs show that photo: tools/icons/ellis_data.py lays it over the one of 2016 there, in which roofs lean by up to 4 m.
Known: materials, floors, quoins, bases and trim, from the National Park Service's Historic Structures Report of 1978 (public domain): red brick with limestone on the main island and the first hospital, grey stucco with corners and base of red brick on the second, tiles everywhere.
By eye or made up: how windows are divided, the mouldings, the eagles, everything on the ferries, and all colours.
"""
import numpy as np

import kit
from kit import Building, circle, rect

AT, TURN = (-7560, -3440), -44.4   # where u and v are 0, and how the axes lie on the map
G = 2.2   # the ground in the scans


def tone(*c): return ''.join(f'{round(255 * v ** (1 / 2.2)):02x}' for v in c)   # how much light it gives back, as the colour kit.py wants


def looks():
    """The styles of this file; a roof without one shows the photo from above."""
    brick, stone, stucco, glass, white = tone(.195, .092, .066), tone(.42, .385, .32), tone(.33, .30, .255), tone(.035, .042, .05), tone(.55, .55, .53)
    s = lambda n, wall, g=glass, sill=None, **k: kit.style('ellis ' + n, wall, g, sill, **{**dict(kind='strips', gloss=.6, vary=.5), **k})
    solid = dict(tile=tone(.30, .125, .08), brick=tone(.255, .102, .066), stone=stone, stucco=stucco, copper=tone(.17, .30, .245), white=white, dark=tone(.05, .05, .05), glass=glass, soot=tone(.28, .22, .17), grey=tone(.25, .25, .24), granite=tone(.30, .285, .26), eaves=tone(.075, .07, .06), gutter=tone(.22, .30, .26), asphalt=tone(.10, .10, .10), steel=tone(.12, .17, .155), lead=tone(.20, .21, .21), deck=tone(.33, .31, .28), blue=tone(.03, .07, .17), timber=tone(.12, .095, .07))
    L = {k: kit.style('ellis ' + k, v, kind='solid') for k, v in solid.items()}
    dim = tone(.185, .086, .061); L['hall'] = s('hall', brick, sill=dim, bay=4.4, floor=5.6, x=(.22, .78), y=(.16, .76), deep=.4, start=.8); L['kitchens'] = s('kitchens', brick, sill=dim, bay=4.2, floor=5.2, x=(.24, .76), y=(.2, .78), deep=.35, start=.6)
    L['ward'] = s('ward', stucco, sill=tone(.30, .275, .235), bay=2.7, floor=4.2, x=(.27, .73), y=(.18, .74), deep=.14, start=.95); L['wing'] = s('wing', brick, sill=dim, bay=3.2, floor=4.5, x=(.29, .71), y=(.18, .76), deep=.14, start=1.5)
    L['ferry'] = s('ferry', brick, sill=dim, bay=5.6, floor=4.4, x=(.14, .86), y=(.2, .86), deep=.2, start=.5); L['works'] = s('works', brick, sill=dim, bay=3.9, floor=4.7, x=(.28, .72), y=(.2, .72), deep=.3, start=.6)
    L['walk'] = s('walk', brick, bay=3.4, floor=3.4, x=(.14, .86), y=(.3, .9), deep=.2)
    L['sash'] = s('sash', tone(.10, .13, .115), bay=1.45, floor=1.55, x=(.06, .94), y=(.06, .94), vary=.35, gloss=.75); L['pane'] = s('pane', tone(.12, .17, .155), tone(.17, .27, .25), bay=1.7, floor=3.4, x=(.05, .95), y=(.03, .97), vary=.12, gloss=.35)
    return L


def kept(): return {n[6:]: n for n in kit.NAMES if n.startswith('ellis ')}


def box(b, u0, v0, u1, v1, low, high, look, roof=None): b.prism([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], low, high, look, roof)


def sides(u0, v0, u1, v1): q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; return list(zip(q, q[1:] + q[:1]))


def house(b, u0, v0, u1, v1, eave, look, base=None, foot=0., corner=None, wide=.75, trim='ellis eaves', edge=.4, skip=()):
    """Four walls: a base of another stone, the wall with its windows, corner stones that stand out a little, and the shade under the eaves or a cornice. skip: sides that run into another house (0 to v0, 1 to u1, 2 to v1, 3 to u0)."""
    for k, (p, q) in enumerate(sides(u0, v0, u1, v1)):
        if k in skip: continue
        p, q = np.array(p, float), np.array(q, float); d = (q - p) / np.hypot(*(q - p)); n = np.array([d[1], -d[0]]) * .06
        if foot: b.wall(p + n - d * .06, q + n + d * .06, 0, foot, base)
        b.wall(p, q, foot, eave - edge, look); b.wall(p + n, q + n, eave - edge, eave, trim)
        if corner: b.wall(p + n - d * .06, p + n + d * wide, foot, eave - edge, corner); b.wall(q + n - d * wide, q + n + d * .06, foot, eave - edge, corner)


def hip(b, u0, v0, u1, v1, eave, top, ends=(1, 1), edge='ellis gutter', shelf=.22):
    """A roof that slopes on all sides, from its edge to its ridge. ends: 1 slopes, 0 runs into another roof or a gable, at the lower and the higher end of the long side."""
    long_ = u1 - u0 >= v1 - v0; at = (lambda p, q, z: (p, q, z)) if long_ else (lambda p, q, z: (q, p, z)); a0, a1, c0, c1 = (u0, u1, v0, v1) if long_ else (v0, v1, u0, u1); w, m = (c1 - c0) / 2, (c0 + c1) / 2; s, t = a0 + w * ends[0], a1 - w * ends[1]
    if s > t: s = t = (s + t) / 2
    face = lambda l: b.face(l if long_ else l[::-1], None); face([at(a0, c0, eave), at(a1, c0, eave), at(t, m, top), at(s, m, top)]); face([at(a1, c1, eave), at(a0, c1, eave), at(s, m, top), at(t, m, top)])
    if ends[0]: face([at(a0, c1, eave), at(a0, c0, eave), at(s, m, top)])
    if ends[1]: face([at(a1, c0, eave), at(a1, c1, eave), at(t, m, top)])
    if edge:
        for k, (p, q) in enumerate(sides(u0, v0, u1, v1)):
            if long_ and (k == 3 and not ends[0] or k == 1 and not ends[1]) or not long_ and (k == 0 and not ends[0] or k == 2 and not ends[1]): continue
            b.wall(p, q, eave - shelf, eave, edge)


def gable(b, u, v, w, low, eave, top, back, wall, face, glass='ellis glass', roof=None):
    """A dormer with its front at (u, v), `back` metres deep: towards +v if positive, -v if negative. Its window is w - .8 wide."""
    s = 1 if back > 0 else -1; h = w / 2; f = lambda l, k: b.face(l if s > 0 else l[::-1], k); v1 = v + back
    f([(u - h, v, low), (u + h, v, low), (u + h, v, eave), (u, v, top), (u - h, v, eave)], face); f([(u - h + .4, v - s * .08, low + .4), (u + h - .4, v - s * .08, low + .4), (u + h - .4, v - s * .08, eave), (u - h + .4, v - s * .08, eave)], glass)
    f([(u + h, v, low), (u + h, v1, eave), (u + h, v, eave)], wall); f([(u - h, v, low), (u - h, v, eave), (u - h, v1, eave)], wall); f([(u + h + .15, v - s * .2, eave - .1), (u + h + .15, v1, eave - .1), (u, v1 + s * .8, top), (u, v - s * .2, top)], roof); f([(u - h - .15, v1, eave - .1), (u - h - .15, v - s * .2, eave - .1), (u, v - s * .2, top), (u, v1 + s * .8, top)], roof)


def arch(b, u, v, wide, low, high, look, out=.12, n=10, way=-1, along=True):
    """A window with a round top on a wall that looks towards -v (way -1) or +v; along=False: on one that looks towards -u or +u, with (v, u) for (u, v)."""
    r = wide / 2; a = np.linspace(0, np.pi, n + 1); l = [(u - r, low), (u + r, low), *[(u + r * np.cos(t), high - r + r * np.sin(t)) for t in a]]; w = v + way * out; l = [(p, w, z) if along else (w, p, z) for p, z in l]; b.face(l if (way < 0) == along else l[::-1], look)


def cap(b, u, v, r, low, high, look='ellis copper', n=5): b.loft([(low, circle(u, v, r * .75, n)), (low + (high - low) * .45, circle(u, v, r, n)), (high, circle(u, v, .04, n))], look, False)


def walk(b, path, wide, eave, top, wall, ends=(1, 1), foot=0., roof=None):
    """A covered walk under a gable roof along a path."""
    p = np.array(path, float); d = np.diff(p, axis=0); d /= np.hypot(*d.T)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]; m = np.array([n[0], *((n[:-1] + n[1:]) / (1 + (n[:-1] * n[1:]).sum(1))[:, None]), n[-1]]); h = wide / 2; q = lambda k, o, z: (*(p[k] + m[k] * o), z)
    for k in range(len(d)):
        b.face([q(k, -h, foot), q(k + 1, -h, foot), q(k + 1, -h, eave), q(k, -h, eave)], wall); b.face([q(k + 1, h, foot), q(k, h, foot), q(k, h, eave), q(k + 1, h, eave)], wall)
        o = h + .3; b.face([q(k, -o, eave - .1), q(k + 1, -o, eave - .1), q(k + 1, 0, top), q(k, 0, top)], roof); b.face([q(k + 1, o, eave - .1), q(k, o, eave - .1), q(k, 0, top), q(k + 1, 0, top)], roof)
    if ends[0]: b.face([q(0, h, foot), q(0, -h, foot), q(0, -h, eave), q(0, 0, top), q(0, h, eave)], 'ellis brick')
    if ends[1]: b.face([q(-1, -h, foot), q(-1, h, foot), q(-1, h, eave), q(-1, 0, top), q(-1, -h, eave)], 'ellis brick')


def bend(u, v, r, a, z, n=5): return [(u + r * np.cos(np.radians(t)), v + r * np.sin(np.radians(t))) for t in np.linspace(a, z, n)]


def tower(b, L, u, v):
    """One of the four towers of the hall: stone bands below, brick between corner stones above, a cornice at the height of the roofs, two stages with pediments and tall screened arches, four small caps and a dome of copper."""
    S, B = L['stone'], L['brick']; w = 4.1; [box(b, u - w - .05, v - w - .05, u + w + .05, v + w + .05, z, z + .55, S, False) for z in (.1, 1.4, 2.7, 4.0, 5.3)]; house(b, u - w, v - w, u + w, v + w, 18.2, B, corner=S, wide=1.1, trim=S, edge=.9)
    for z in (7.2, 12.2): [b.face([(u + p[0], v + p[1], h) for p, h in zip(q, (z, z, z + 3, z + 3))], L['glass']) for q in ([(-.7, -w - .1), (.7, -w - .1), (.7, -w - .1), (-.7, -w - .1)], [(w + .1, -.7), (w + .1, .7), (w + .1, .7), (w + .1, -.7)], [(.7, w + .1), (-.7, w + .1), (-.7, w + .1), (.7, w + .1)], [(-w - .1, .7), (-w - .1, -.7), (-w - .1, -.7), (-w - .1, .7)])]
    box(b, u - 4.5, v - 4.5, u + 4.5, v + 4.5, 17.8, 18.6, S, S); k = 3.6; house(b, u - k, v - k, u + k, v + k, 22.2, B, corner=S, wide=.9, trim=S, edge=.5); b.flat(rect(u, v, 7.4, 7.4), 22.2, S)
    for way in (-1, 1):
        for along in (True, False): p, q = (u, v) if along else (v, u); arch(b, p, q + way * k, 2.3, 18.6, 21.7, L['dark'], .1, 6, way, along); arch(b, p, q + way * 3.0, 2.6, 23.2, 28.2, L['soot'], .1, 6, way, along); l = [(p - 2.6, q + way * 3.75, 22.2), (p + 2.6, q + way * 3.75, 22.2), (p, q + way * 3.75, 24.0)]; l = [(a, c, z) if along else (c, a, z) for a, c, z in l]; b.face(l if (way < 0) == along else l[::-1], S)
    house(b, u - 3, v - 3, u + 3, v + 3, 29.2, B, corner=S, wide=.8, trim=S, edge=.8); box(b, u - 3.3, v - 3.3, u + 3.3, v + 3.3, 28.9, 29.4, S, S)
    for p in (-2.7, 2.7):
        for q in (-2.7, 2.7): cap(b, u + p, v + q, .62, 29.4, 31.9, L['copper'], 4)
    ring = lambda z, r: (z, circle(u, v, r, 12)); b.loft([ring(29.4, 2.55), ring(30.6, 2.6)], S, False); b.loft([ring(30.6, 2.75), ring(31.8, 2.8), ring(33.1, 2.35), ring(34.1, 1.5), ring(34.7, .6), ring(36.1, .5), ring(36.4, .3), ring(38.6, .04)], L['copper'], False)


def hall():
    """The main building: a hall two floors high between four towers, two wings with skylights, the ticket office behind and the glass roof on the way from the ferry."""
    L = looks(); L.update({k: kit.style(f'ellis {k} at night', c, kind='solid', night=.06) for k, c in dict(brick=tone(.255, .102, .066), stone=tone(.42, .385, .32), copper=tone(.17, .30, .245)).items()})   # softly lit after dark
    b = Building('Ellis Island Immigration Museum', *AT, TURN); W, S, B, T = L['hall'], L['stone'], L['brick'], None
    for u0, u1, s in ((-69, -37.4, 1), (18.6, 50.3, 3)):   # the wings: limestone corners, a belt over each floor
        house(b, u0, -20, u1, 30.6, 17.9, W, L['granite'], .8, S, 1.4, S, .9, skip=(s,)); box(b, u0 - .45, -20.45, u1 + .45, 31.05, 17.4, 18, S)
        for z in (5.7, 11.7): box(b, u0 - .16, -20.16, u1 + .16, 30.76, z, z + .55, S, False)
    box(b, -37.4, -12.8, 18.6, 23, 0, 17.6, B); box(b, -37.4, -13.1, 18.6, 23.3, 17.3, 18.4, S); box(b, -30, -13.2, 11, -12.4, 18.4, 20.2, B, S); box(b, -30, 22.6, 11, 23.4, 18.4, 20.2, B, S)
    for u in (-24.5, -9.3, 5.9):   # three arched windows in front and behind, a pier with a shield on either side of each
        for way, v in ((-1, -12.8), (1, 23)): arch(b, u, v, 12.4, 1.2 if way < 0 else 7.6, 16.8, S, .25, 14, way); arch(b, u, v, 10.0, 1.6 if way < 0 else 8, 15.6, L['sash'], .4, 14, way)
    for u in (-32.6, -16.9, -1.7, 14): box(b, u - .9, -13.7, u + .9, -12.8, 0, 17.4, S, S)
    u0, u1, v0, v1, e, r, m = -37.8, 19.6, -4.6, 14.4, 23.7, 27.9, 4.9   # the hall above the roofs around it: brick, and a tiled roof between two gables
    for v, way in ((v0, -1), (v1, 1)):
        q = [(u0, v), (u1, v)] if way < 0 else [(u1, v), (u0, v)]; b.wall(*q, 17.6, e, B)
        for u in (-24, -9.4, 5.2):
            arch(b, u, v, 10.8, 18.3, 23.5, S, .15, 12, way); arch(b, u, v, 9.6, 18.5, 23.0, L['sash'], .25, 12, way); l = [(u - 5.6, v + way * .5, e - .1), (u + 5.6, v + way * .5, e - .1), (u, v + way * .5, 26.4)]; b.face(l if way < 0 else l[::-1], S); d = (u, v - way * 6.0, 26.4)
            for f in ([l[1], d, l[2]], [d, l[0], l[2]]): b.face(f if way < 0 else f[::-1], T)
    b.face([(u0, v0 - .5, e), (u1, v0 - .5, e), (u1, m, r), (u0, m, r)], T); b.face([(u1, v1 + .5, e), (u0, v1 + .5, e), (u0, m, r), (u1, m, r)], T)
    for u, way in ((u0, -1), (u1, 1)):
        l = [(u, v1 + .4, 17.6), (u, v0 - .4, 17.6), (u, v0 - .4, e + .4), (u, m, r + .5), (u, v1 + .4, e + .4)]; b.face(l if way < 0 else l[::-1], B); arch(b, m, u, 13, 18.2, 24.8, S, .1, 12, way, False); arch(b, m, u, 11.2, 18.4, 23.9, L['sash'], .2, 12, way, False)
    for u in (-40.2, 15.6):
        for v in (-9.8, 14.4): box(b, u, v, u + 5.8, v + 5.4, 17.6, 20.8, B)
    for r_ in ((-60, -10.8, -40.5, -1.6), (-60, 12.4, -40.5, 21.6)): glazed(b, L, *r_, 18.1, 19.4)   # skylights
    glazed(b, L, 21.8, -8.7, 38.6, -2, 18.1, 19.2); glazed(b, L, 21.8, 12.2, 38.6, 19, 18.1, 19.2); glazed(b, L, 31.8, -2, 38.6, 12.2, 18.1, 19.2)
    for u, v in ((-33, -16), (14.3, -16), (-32.6, 25.8), (14.6, 26)): tower(b, L, u, v)
    house(b, -27.6, 23, 9.7, 46.2, 6.6, L['kitchens'], L['granite'], .6, S, .8, S, .5, skip=(0,)); q = [-27.6, -19.5, -8.9, 1.7, 9.7]   # the ticket office with its three gables
    for a, c in zip(q[:-1], q[1:]): t = 7.8 if q.index(a) % 2 else 6.6; o = 6.6 if q.index(a) % 2 else 7.8; m = (a + c) / 2; b.face([(a, 23, 6.6), (m, 23, 7.8), (m, 46.2, 7.8), (a, 46.2, 6.6)], None); b.face([(m, 23, 7.8), (c, 23, 6.6), (c, 46.2, 6.6), (m, 46.2, 7.8)], None); b.face([(c, 46.2, 6.6), (a, 46.2, 6.6), (m, 46.2, 7.8)], L['white'])
    box(b, -38.5, 32.6, -27.6, 44, 0, 7.4, L['kitchens'])
    a, c, m, v0, v1 = -13.3, -5.5, -9.4, -47.4, -13.6; b.face([(a, v1, 6.6), (a, v0, 6.6), (m, v0, 8.3), (m, v1, 8.3)], L['pane']); b.face([(c, v0, 6.6), (c, v1, 6.6), (m, v1, 8.3), (m, v0, 8.3)], L['pane'])   # the glass roof on slender posts, seen from below as well
    b.face([(a, v0, 6.55), (a, v1, 6.55), (m, v1, 8.25), (m, v0, 8.25)], L['pane']); b.face([(c, v1, 6.55), (c, v0, 6.55), (m, v0, 8.25), (m, v1, 8.25)], L['pane'])
    for v in np.linspace(v0 + .3, v1 - 1.5, 6):
        for u, s in ((a + .5, 1), (c - .5, -1)): b.box(u, v, .28, .28, 0, 6.6, L['steel'], False); b.beam((u, v, 6.4), (m, v, 8.0), .2, L['steel'])
    for u in (a, c, m): b.beam((u, v0, 6.6 if u != m else 8.3), (u, v1, 6.6 if u != m else 8.3), .22, L['steel'])
    shrubs = kit.style('ellis shrubs', tone(.05, .115, .03), kind='solid')
    for u in (-21.4, 2.6):   # six square beds of shrubs beside it, green on top too: the photo is from before the leaves
        for v in (-27.7, -38.6, -49.6): box(b, u - 1.95, v - 1.95, u + 1.95, v + 1.95, 0, .7, shrubs, shrubs)
    return b


def glazed(b, L, u0, v0, u1, v1, low, high):
    """A hipped roof of glass over a light court."""
    w = min(u1 - u0, v1 - v0) / 2; s = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; p, q = ((u0 + w, (v0 + v1) / 2), (u1 - w, (v0 + v1) / 2)) if u1 - u0 >= v1 - v0 else (((u0 + u1) / 2, v0 + w), ((u0 + u1) / 2, v1 - w)); f = lambda *l: b.face([(*k, z) for k, z in l], None)
    if u1 - u0 >= v1 - v0: f((s[0], low), (s[1], low), (q, high), (p, high)); f((s[2], low), (s[3], low), (p, high), (q, high)); f((s[1], low), (s[2], low), (q, high)); f((s[3], low), (s[0], low), (p, high))
    else: f((s[1], low), (s[2], low), (q, high), (p, high)); f((s[3], low), (s[0], low), (p, high), (q, high)); f((s[0], low), (s[1], low), (p, high)); f((s[2], low), (s[3], low), (q, high))


def works():
    """Kitchens, dormitory, bakery, power house with its chimney, water tower, the immigration building of 1934, the ferry house and the covered walks between them."""
    L = kept(); b = Building('Ellis Island kitchens, power house and water tower', *AT, TURN); K, S, B, X = L['kitchens'], L['stone'], L['brick'], L['granite']
    for r in ((-104, 43.6, -31.6, 90, 0, 17.9), (-103.5, 90, -33, 106, 0, 11.9)): house(b, *r[:4], r[5], K, X, .6, S, 1.0, S, .8); b.flat([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])], r[5])
    box(b, -83, 61, -50, 73, 17.9, 21.2, L['grey']); box(b, -84, 21, -79, 43.6, 0, 17.9, K); box(b, -84.5, 3, -69, 7.6, 0, 11.4, K)
    house(b, -136.6, -10.8, -126.6, 3.6, 11.7, K, X, .6, S, .8); hip(b, -137.2, -11.4, -126, 4.2, 11.8, 14.0, (1, 1)); house(b, -126.6, -7.2, -104, 3.6, 11.7, K, X, .6, skip=(1, 3)); hip(b, -130, -7.8, -98, 4.2, 11.8, 14.1, (0, 0)); house(b, -104.4, -10.6, -84.2, 21, 11.8, K, X, .6, S, .8); hip(b, -105, -11.2, -83.6, 21.6, 11.9, 16.6); box(b, -138.4, 6.6, -109.6, 14.6, 0, 6.8, K)
    for v in (-2, 13): cap(b, -94.3, v, .8, 16, 18)
    # the power house: a pavilion with three dormers at each end, skylights between them, and the chimney
    house(b, -145.4, 40.4, -126.4, 67.2, 8.2, L['works'], X, .6, S, .8, skip=(0, 2)); hip(b, -146, 39, -125.8, 68.6, 8.3, 12.5, (0, 0))
    for v0, v1 in ((26, 40.4), (67.2, 81.8)): house(b, -147.2, v0, -123, v1, 9.9, L['works'], X, .6, S, .9); hip(b, -147.8, v0 - .6, -122.4, v1 + .6, 10, 12.6)
    for u in (-141.4, -135.1, -128.8): gable(b, u, 27, 2.6, 10.4, 11.8, 13, 3.2, B, S); gable(b, u, 80.8, 2.6, 10.4, 11.8, 13, -3.2, B, S)
    b.loft([(0, circle(-134.9, 53.8, 2.0, 10)), (29.6, circle(-134.9, 53.8, 1.35, 10))], L['soot'], False); b.prism(circle(-134.9, 53.8, 1.6, 10), 29.6, 30.6, L['soot'], L['dark'])
    house(b, -159.6, -4.6, -147, 27, 10, K, X, .6, S, .8, S, .5); b.flat([(-159.6, -4.6), (-147, -4.6), (-147, 27), (-159.6, 27)], 10); box(b, -159.6, -11, -147, -4.6, 0, 3.2, K); b.prism([(-118, 77.5), (-106.4, 77.5), (-106.4, 94), (-118, 94)], 0, 5.0, L['white'], False); b.face([(-118, 77.5, 5), (-112.2, 77.5, 6.2), (-112.2, 94, 6.2), (-118, 94, 5)], None); b.face([(-112.2, 77.5, 6.2), (-106.4, 77.5, 5), (-106.4, 94, 5), (-112.2, 94, 6.2)], None)
    u, v, W = -114, 42.6, L['white']; ring = lambda z, r: (z, circle(u, v, r, 16)); b.loft([ring(21.5, 1.1), ring(23.6, 4.2), ring(24.8, 5.4), ring(35.6, 5.4), ring(37.6, 4.0), ring(39, 1.5), ring(39.5, .3)], W, False); b.prism(circle(u, v, .8, 6), 0, 22, W, False)   # the scan has the tank's top and width; where its floor hangs is a guess
    b.loft([ring(24.6, 6.1), ring(25.6, 6.1)], W, False)
    for p, q in zip(circle(u, v, 6.6, 6), circle(u, v, 5.1, 6)): b.beam((*p, 0), (*q, 25), .5, W)
    for z, r in ((8, 6.1), (16, 5.6)): c = circle(u, v, r, 6); [b.beam((*p, z), (*q, z), .26, W) for p, q in zip(c, np.roll(c, -1, 0))]
    for z0, z1, r0, r1 in ((.5, 8, 6.5, 6.1), (8, 16, 6.1, 5.6), (16, 24, 5.6, 5.2)): p, q = circle(u, v, r0, 6), circle(u, v, r1, 6); [b.beam((*p[i], z0), (*q[(i + 1) % 6], z1), .12, W) for i in range(6)]
    # the ferry house of 1936: brick with pale trim, a hall with large windows, and a small tower sheathed in lead
    for v0, v1, s in ((-122.4, -100.8, 2), (-84.4, -62.6, 0)): house(b, -157.4, v0, -149.4, v1, 5.9, L['ferry'], S, .8, S, .5, S, .7, skip=(s,)); b.flat([(-157.4, v0), (-149.4, v0), (-149.4, v1), (-157.4, v1)], 5.9)
    house(b, -158, -100.8, -148.6, -84.4, 9.8, L['ferry'], S, .8, S, .8, S, .8); b.flat([(-158, -100.8), (-148.6, -100.8), (-148.6, -84.4), (-158, -84.4)], 9.8); box(b, -156.9, -97, -149.9, -88.2, 9.8, 13, L['ferry'], L['white']); box(b, -157.1, -97.2, -149.7, -88, 12.6, 13.2, S, L['white']); b.face([(-148.4, -96, .4), (-148.4, -89.2, .4), (-148.4, -89.2, 8), (-148.4, -96, 8)], L['sash']); box(b, -148.6, -96.6, -146.2, -88.6, 3.2, 3.7, L['grey'], L['grey'])
    u, v = -153.4, -92.6; box(b, u - 1.8, v - 1.8, u + 1.8, v + 1.8, 13, 16.6, L['lead']); b.loft([(16.6, circle(u, v, 1.7, 8)), (18.4, circle(u, v, 1.5, 8)), (18.5, circle(u, v, 1.1, 8)), (19.8, circle(u, v, .9, 8)), (21.9, circle(u, v, .05, 8))], L['copper'], False); [b.box(u + p, v + q, .5, .5, 16.6, 17.7, S, S) for p in (-1.5, 1.5) for q in (-1.5, 1.5)]
    for r in ((-204.6, -121.6, -169.6, -113), (-204.6, -71, -169.6, -62.4), (-196.2, -107.4, -178, -78)): house(b, *r, 5.2, K, S, .6, None, .5, S, .4); b.flat([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])], 5.2)
    for r in ((-193.6, -113, -181, -107.4), (-193.6, -78, -181, -71)): box(b, *r, 0, 5.2, K)
    # the walks: from the kitchens to the ferry house, past the power house, and to the immigration building
    k = (3.7, 4.8, L['walk']); walk(b, [(-143.8, -11), (-143.8, -33.5), *bend(-146.4, -50, 14, 80, 172, 5), (-160.3, -58), (-160.3, -138)], 4.2, *k); walk(b, [(-145.5, 20.6), (-114, 20.6), *bend(-113.6, 33.4, 12.8, -80, 0, 5), (-100.8, 44)], 3.6, *k); walk(b, [(-178, -92.4), (-162.2, -92.4)], 4.2, *k)
    for u, v in ((-143.8, -34.2), (-160.3, -52.6), (-160.3, -137)): box(b, u - 2.7, v - 2.7, u + 2.7, v + 2.7, 0, 4.6, B, False); hip(b, u - 3.1, v - 3.1, u + 3.1, v + 3.1, 4.6, 6.0)
    return b


def first():
    """The hospital of 1902 to 1909 along the slip: brick and limestone on a granite base, tiled roofs with tall chimneys and copper gutters; behind it laundry, psychiatric ward and the recreation hall of 1936."""
    L = kept(); b = Building('Ellis Island hospital', *AT, TURN); W, S, B, X, D = L['wing'], L['stone'], L['brick'], L['granite'], L['asphalt']; big = dict(look=W, base=X, foot=1.5, corner=S, wide=.9, trim=S, edge=.6)
    f = lambda u0, v0, u1, v1, high, low=0., look=W: box(b, u0, v0, u1, v1, low, high, look); stack = lambda u, v, w, d, top: (b.box(u, v, w, d, 11, top - .5, B, False), b.box(u, v, w + .3, d + .3, top - .5, top, S, D))
    for r, eave, top in (((-119.3, -171.2, -109.8, -143.8), 10.6, 13.7), ((-80.8, -172.2, -71.2, -144.7), 10.8, 14.0), ((-39.0, -173.4, -29.4, -145.9), 11.5, 14.8), ((-.4, -174.4, 9.6, -147.2), 11.4, 14.8)):   # four wings, each with a kitchen court under a flat roof beside it
        house(b, r[0] + .45, r[1] + .45, r[2] - .45, r[3] - .45, eave, **big); hip(b, *r, eave, top)
    for r, z in (((-114.4, -159, -105.4, -149), 14.0), ((-84.4, -160, -76, -149.4), 14.0), ((-34, -162, -25, -151), 14.8), ((-3.6, -162.4, 4.4, -152.2), 14.8), ((-109.6, -153.6, -105.8, -146.6), 15.2), ((-28.6, -154.2, -25.4, -148), 16.0), ((-3.4, -154, -.6, -148.6), 16.0), ((-73.4, -154, -66.8, -150.6), 13.8), ((-42, -153.6, -34, -150), 15.9)): f(*r, z)
    walk(b, [(-73, -155.6), (-67, -155.6)], 3.6, 11.4, 13.2, W, (0, 0)); walk(b, [(-42, -155.6), (-33.6, -155.6)], 3.6, 11.4, 13.4, W, (0, 0))
    for r, eave, top, ch in (((-106, -160, -83.8, -144.5), 13.9, 19.6, ((-101.5, -152.4), (-88.9, -152.6))), ((-25.2, -162.7, -3.4, -146.4), 14.8, 20.0, ((-20.8, -154.5), (-8.2, -155)))):   # the two hospital buildings
        house(b, r[0] + .45, r[1] + .45, r[2] - .45, r[3] - .45, eave, **big); hip(b, *r, eave, top); m = (r[0] + r[2]) / 2
        for u, v in ch: stack(u, v, 1.5, 3.4, 21.5 if m < -50 else 22.6)
        for v, s in ((r[1] + .6, 1), (r[3] - .6, -1)): gable(b, m, v, 2.8, eave, eave + 3, eave + 4.4, 5 * s, B, S)
        b.box(m, r[3] + 2.4, 4, 5, 0, 1.5, X, X); b.box(m, r[3] + .1, 2.4, .5, 1.5, 5, S, S)
        for z in (5.6, 10.2): box(b, r[0] + .33, r[1] + .33, r[2] - .33, r[3] - .33, z, z + .4, S, False)
    box(b, -24.6, -165.2, -4.6, -162.4, 0, 11, L['walk'], L['white']); box(b, -119, -174.8, -110, -171, 0, 5.7, L['walk'], D); box(b, -80.6, -175.6, -71.4, -172, 0, 5.7, L['walk'], D)
    r = (-67.6, -161.2, -41.8, -144.4); house(b, r[0] + .45, r[1] + .45, r[2] - .45, r[3] - .45, 16.1, **big); hip(b, *r, 16.1, 22.4)   # the administration building between them, a floor higher
    for u0, u1 in ((-67.6, -58.7), (-51.4, -41.8)): house(b, u0 + .45, -164, u1 - .45, -160, 16.1, **big, skip=(2,)); hip(b, u0, -164.5, u1, -152.5, 16.1, 19.4, (1, 0))
    stack(-61.8, -152.8, 1.5, 3.6, 24.9); stack(-47.6, -153, 1.5, 3.6, 24.8); b.box(-54.7, -142, 4.4, 5, 0, 1.5, X, X); [box(b, -67.27, -160.9, -42.13, -144.73, z, z + .4, S, False) for z in (5.6, 10.2)]
    for v, s in ((-160.4, 1), (-145.2, -1)): gable(b, -54.7, v, 3.6, 16.1, 18.6, 20.2, 5.5 * s, L['white'], L['white'], roof=L['white']); [gable(b, u, v, 2, 16.1, 18.1, 19, 3.6 * s, L['white'], L['white'], roof=L['white']) for u in (-58, -51.4)]
    # behind them
    house(b, -159.4, -170.8, -141.2, -154.8, 6.7, L['works'], X, .6, B); hip(b, -160.2, -171.6, -140.4, -154, 6.8, 9.6); box(b, -151.4, -163.6, -149.6, -161.8, 8, 12.4, B, D)
    for u in (-155.8, -150.3, -144.8): gable(b, u, -170.6, 2.6, 7.2, 8.4, 9.6, 3.6, B, S); gable(b, u, -155, 2.6, 7.2, 8.4, 9.6, -3.6, B, S)
    f(-173, -169.4, -159.4, -156.6, 4.9, look=L['walk']); house(b, -138.3, -172.4, -127.8, -153.6, 9.4, W, X, .6, S, .7, S, .6); b.flat([(-138.3, -172.4), (-127.8, -172.4), (-127.8, -153.6), (-138.3, -153.6)], 9.1)
    house(b, -165.2, -230, -148.8, -204, 8.3, L['works'], S, .6, None, .7, S, .4); hip(b, -165.6, -230, -148.4, -204, 8.4, 12.2, (0, 0)); [b.face(l, B) for l in ([(-165.2, -230, 8.3), (-148.8, -230, 8.3), (-157, -230, 12.1)], [(-148.8, -204, 8.3), (-165.2, -204, 8.3), (-157, -204, 12.1)])]; f(-164, -235, -149.6, -230, 6.8, look=L['walk']); f(-164, -204, -149.6, -199.4, 6.8, look=L['walk']); f(-172.4, -224.6, -165.2, -209, 4.1, look=L['walk']); box(b, -148.8, -219, -147, -215.4, 0, 14, B, D)
    for u in (-132, -127.4): [b.box(u, v, .5, .5, 0, 3.4, B, False) for v in (-228.8, -222.6, -216.4, -210.4, -204.6)]
    box(b, -132.4, -229.4, -127, -204, 3.4, 3.8, L['white'])
    k = (3.7, 4.7, L['walk']); walk(b, [(-160.3, -138), *bend(-173.6 + 13.3, -150.5, 11.5, 100, 172, 4), (-173.7, -153), (-173.7, -178.5)], 4.4, *k, (0, 1)); walk(b, [(-160.3, -138), *bend(-160.3, -150.5, 11.5, 80, 20, 4), (-146, -149.4), (-124.6, -149.4)], 3.8, *k, (0, 1)); walk(b, [(-173.7, -182.6), (-173.7, -290.4)], 4.6, *k)
    return b


def second():
    """The hospital for contagious diseases on the south shore: wards two floors high on both sides of one long corridor, kitchen, offices, laboratory, power house, three isolation wards and the staff house. Stucco with corners and base of red brick."""
    L = kept(); b = Building('Ellis Island contagious disease hospital', *AT, TURN); W, B, X, D = L['ward'], L['brick'], L['granite'], L['asphalt']; o = .65; k = dict(look=W, base=B, foot=.95, corner=B, wide=.7)

    def one(u0, v0, u1, v1, eave, top, ends=(1, 1), skip=()): house(b, u0 + o * (3 not in skip), v0 + o * (0 not in skip), u1 - o * (1 not in skip), v1 - o * (2 not in skip), eave, **k, skip=skip); hip(b, u0, v0, u1, v1, eave, top, ends, 'ellis eaves')
    for u in (-139.7, -111, -37, -8.8): one(u - 5.7, -276, u + 5.7, -258, 9.4, 11.7, (0, 1), (0,)); one(u - 6.6, -289.6, u + 6.6, -275.4, 9.5, 11.7, (0, 0), (0,)); cap(b, u, -284, .95, 11.3, 13.2); b.box(u, -257.6, 3, 2, 0, 1.2, X, X)   # the wards to the north and to the south, wider beside the corridor
    for u in (-125.7, -98, -52.2, -23.6): one(u - 5.7, -319.6, u + 5.7, -302, 9.4, 11.7, (1, 0), (2,)); one(u - 6.6, -302.6, u + 6.6, -289, 9.5, 11.7, (0, 0), (2,)); cap(b, u, -294.8, .95, 11.3, 13.2); b.box(u, -320.6, 3, 2, 0, 1.2, X, X)
    for u0, u1 in ((-147, -90), (-59.4, -2.2)): house(b, u0, -291.6, u1, -286.8, 9.5, **{**k, 'corner': None}); hip(b, u0, -292.1, u1, -286.2, 9.6, 10.8, (0, 0), None)
    one(-90, -289.6, -58.6, -271.2, 12.3, 15.9); box(b, -90, -292.6, -58.6, -289, 0, 5.4, W, D)
    for u in (-80, -74.3, -68.6): cap(b, u, -276, .7, 14, 15.6, n=6); cap(b, u, -285, .7, 14, 15.6, n=6)
    one(-79.8, -306, -69.4, -292.6, 6.0, 7.6, (1, 0), (2,)); cap(b, -74.6, -299.4, .8, 7.2, 9, n=4)
    one(-170.4, -319.2, -136.6, -303.4, 9.4, 11.8); one(-170.4, -304, -150.4, -287.4, 9.4, 11.8, (1, 1), (0,)); cap(b, -160, -293.4, 1, 11.2, 13.4); box(b, -170, -288.4, -145.6, -285.8, 0, 5.3, W, L['white']); box(b, -163.8, -286, -160.4, -270, 0, 5.3, W, L['white']); one(-157.6, -284.4, -152, -278.4, 4.7, 6)
    b.loft([(0, circle(-150, -293.4, 1.5, 8)), (3, circle(-150, -293.4, 1.3, 8)), (23.1, circle(-150, -293.4, .95, 8))], L['soot'], L['dark'])
    one(-168, -270.2, -154.8, -257, 8.3, 11); cap(b, -161.4, -258.8, .6, 9, 11)
    for r, eave, top, u in (((-10.2, -320.8, 21, -303.6), 7.4, 10.3, 5.6), ((29.4, -321.6, 60, -304.6), 7.4, 10.3, 44.6), ((6.6, -279, 37.6, -261.2), 7.4, 10.5, 22)):   # isolation wards, with a small walk in a half circle at the back of two
        one(*r, eave, top); [cap(b, u + s, (r[1] + r[3]) / 2, .8, top - .4, top + 1.5) for s in (-4.8, 4.8)]; [gable(b, u + s, v, 2.4, eave + .1, eave + 1.2, eave + 2.4, d, B, L['stone']) for s in (-3, 3) for v, d in ((r[1] + 1.4, 3.6), (r[3] - 1.4, -3.6))]
    for u in (6.4, 45.4): walk(b, [(u + 6, -304.4), *bend(u, -302.6, 6, 0, 180, 9), (u - 6, -304.4)], 3, 3.8, 4.7, W, (0, 0)); walk(b, [(u, -297.6), (u, -292.6)], 3, 3.8, 4.7, W, (0, 0))
    one(46.6, -284, 60.6, -261.8, 8.7, 11.7); [gable(b, 53.6 + s, v, 1.8, 9.6, 10.4, 11.4, d, B, L['stone']) for s in (-2.6, 2.6) for v, d in ((-282.4, 3), (-263.4, -3))]
    walk(b, [(-2.4, -291.4), (47.4, -291.4)], 3.4, 3.9, 4.8, W, (0, 1)); walk(b, [(42.2, -290), (42.2, -272.4), (47, -272.4)], 3.2, 3.9, 4.8, W, (0, 0)); return b


# The outer edge of the sea wall, from the city's photo of 2016: from the north corner on, clockwise. ellis_data.py gives the island on the map the same edge.
SHORE = [(82.2, 130.2), (81.8, 84.6), (126.2, 23.7), (79.6, -21.3), (78.8, -63.0), (-147, -62), (-147.2, -123.6), (75.6, -128.5), (69.8, -252), (67.8, -331.5), (-176.4, -326.3), (-176.6, -321), (-178.8, -321), (-178.8, -206.3), (-208.8, -206.3), (-211.7, 21.5), (-175.5, 21.3), (-173.4, 122.6)]


def shore():
    """The wall of granite all around, with its pale coping, and the wall of names on the lawn beside the hall: a ring of steel plates about a metre high; the flagpole at the eastern point."""
    L = kept(); b = Building('Ellis Island sea wall', *AT, TURN); p = np.array(SHORE, float); q = np.roll(p, -1, 0); d = (q - p) / np.hypot(*(q - p).T)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]   # p runs clockwise, so n points to the water
    before = np.roll(n, 1, 0); m = (before + n) / (1 + (before * n).sum(1))[:, None]; inner = p - 1.1 * m; far = np.roll(inner, -1, 0)
    for k in range(len(p)):
        for s, t in ((0, 1),) if k != 14 else ((0, .9), (.947, 1)):   # a gap where the bridge arrives
            o, e, i, j = (x + (y - x) * r for x, y, r in ((p[k], q[k], s), (p[k], q[k], t), (inner[k], far[k], s), (inner[k], far[k], t))); b.wall(e, o, -2.6, .32, L['granite']); b.face([(*e, .32), (*j, .32), (*i, .32), (*o, .32)], L['stone']); b.wall(i, j, -.1, .32, L['stone'])
    flag(b, 117.5, 20, 33, 200); a = np.radians(np.arange(-28, 303, 12.)); r = np.c_[37.5 + 37.2 * np.cos(a), 84 + 37.2 * np.sin(a)]; s = np.c_[37.5 + 36.4 * np.cos(a), 84 + 36.4 * np.sin(a)]
    for k in range(len(a) - 1): b.wall(r[k], r[k + 1], 0, 1.15, L['lead']); b.wall(s[k + 1], s[k], 0, 1.15, L['lead']); b.face([(*r[k], 1.15), (*r[k + 1], 1.15), (*s[k + 1], 1.15), (*s[k], 1.15)], L['white'])
    return b


def bridge():
    """The low service bridge to Liberty State Park, for staff only: its line and width from the photos, its rise from the scan as far as that goes, 350 m from the hall; the rest of it and what it stands on are guesses."""
    L = kept(); a, z = np.array([-7706.8, -3290.]), np.array([-8041.2, -3046.]); d = z - a; l = np.hypot(*d); b = Building('Ellis Island service bridge', *((a + z) / 2).round(1), np.degrees(np.arctan2(d[1], d[0]))); at = lambda t: t - l / 2; w = 4.4
    path = [(0, .1), (9, 1.0), (60, 1.75), (130, 2.6), (175, 3.0), (300, 3.0), (l - 12, 1.2), (l, .1)]
    for (s, h), (t, k) in zip(path, path[1:]):
        s, t = at(s), at(t); b.face([(s, -w, h), (t, -w, k), (t, 2.6, k), (s, 2.6, h)], L['grey']); b.face([(s, 2.6, h + .15), (t, 2.6, k + .15), (t, w, k + .15), (s, w, h + .15)], L['brick'])   # the road, and a footway of red boards
        for v, look in ((-w, 'grey'), (w, 'grey')): q = [(s, v, h - .9), (t, v, k - .9), (t, v, k + .1), (s, v, h + .1)]; b.face(q if v < 0 else q[::-1], L[look]); b.beam((s, v, h + 1.1), (t, v, k + 1.1), .12, L['steel'])
    up = lambda t: np.interp(t, *zip(*path))
    for t in np.arange(13.4, l - 8, 13.4): [b.wall(*(p if v else p[::-1]), up(t) - 1.7, up(t) - .8, L['grey']) for v in (0, 1) for p in ([(at(t) - .5 + v, -w - .3), (at(t) - .5 + v, w + .3)],)]; [b.prism(circle(at(t), v, .36, 3), -2.4, up(t) - 1.6, L['grey'], False) for v in (-3.4, 0, 3.4)]
    for n, t in enumerate(np.arange(13.4, l - 8, 26.8)): v = -w - .2; b.box(at(t), v, .16, .16, up(t), up(t) + 6.4, L['steel'], False); b.beam((at(t), v, up(t) + 6.4), (at(t), v + 1.6, up(t) + 6.7), .18, L['steel'])
    return b


def boat(b, u, v, turn, long_, wide, low, hull, house, decks, blunt=False, rail=None):
    """A boat with its bow toward `turn` degrees from u: a pointed hull and its cabins, given as (from, to, half width, bottom, top, look of the walls, look of the roof)."""
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn)); at = lambda x, y, z: (u + x * c - y * s, v + x * s + y * c, z); h, w = long_ / 2, wide / 2; o = [(-h, -w * .92), (h * .45, -w), (h * .8, -w * .55), (h, 0), (h * .8, w * .55), (h * .45, w), (-h, w * .92)] if not blunt else [(-h, -w), (h, -w), (h, w), (-h, w)]
    for (x, y), (p, q) in zip(o, o[1:] + o[:1]): b.face([at(x * .97, y * .9, -2), at(p * .97, q * .9, -2), at(p, q, low + max(0, p - h * .4) * .06), at(x, y, low + max(0, x - h * .4) * .06)], hull)
    b.face([at(x, y, low - .05 + max(0, x - h * .4) * .06) for x, y in o], house)
    for x0, x1, y, z0, z1, wall, roof in decks:
        q = [(x0, -y), (x1, -y), (x1, y), (x0, y)]
        for (x, k), (p, m) in zip(q, q[1:] + q[:1]): b.face([at(x, k, z0), at(p, m, z0), at(p, m, z1), at(x, k, z1)], wall)
        b.face([at(x, k, z1) for x, k in q], roof)


def harbour():
    """What floats in the slip: the dock with its two sheds and gangway, a work barge and three boats beside it, and two ferries of the kind that bring the visitors. Places and lengths are those of the photo of 2024; heights, hulls and cabins are made up."""
    L = kept(); b = Building('Ellis Island ferry slip', *AT, TURN); W, D, S, G = L['white'], L['dark'], L['grey'], L['glass']; f = lambda u0, v0, u1, v1, z0, z1, look, roof: box(b, u0, v0, u1, v1, z0, z1, look, roof)
    f(-138.7, -98, -102, -87, -2.2, .12, L['soot'], W); f(-137.7, -97, -103, -88, .1, .2, S, S); f(-136, -93.4, -102, -91.5, .2, .3, D, L['asphalt']); [f(-120, *q, .2, 2.9, W, W) for q in ((-90.4, -113.8, -87.8), (-97, -113.8, -94.4))]
    b.beam((-147, -92.5, .5), (-135.5, -92.5, .5), 1.9, W); [b.beam((-147, v, 1.5), (-135.5, v, 1.5), .12, L['steel']) for v in (-93.4, -91.6)]
    for u in (-138.4, -120, -102.4): [b.box(u, v, .5, .5, -2.4, 3, L['timber'], L['white']) for v in (-98.4, -86.6)]   # the piles that hold it
    boat(b, -130.5, -82.8, 0, 21, 6.4, -.5, L['timber'], L['tile'], [(4, 7.4, 2.6, -.5, 2.4, W, W), (7.6, 10, 2.8, -.5, 1.8, L['blue'], L['blue'])], True); boat(b, -107.7, -84.4, 0, 13.4, 4.2, -.4, S, S, [(-3, 2.6, 1.5, -.4, 1.6, G, W), (-1.4, 1.4, 1.1, 1.6, 2.5, G, S)])
    boat(b, -133, -101.2, 0, 13, 4.2, -.4, L['lead'], L['lead'], [(-3.4, 2.4, 1.4, -.4, 1.7, G, L['lead'])]); boat(b, -111.2, -102.5, 180, 22.6, 7.2, .1, L['blue'], S, [(-6, 5, 2.6, .1, 2.5, W, W), (1, 5, 2, 2.5, 4.4, G, W)])
    deck = kit.style('ellis ferry deck', tone(.55, .55, .53), tone(.035, .042, .05), bay=1.7, floor=2.6, x=(.12, .88), y=(.35, .85), gloss=.7, vary=.2)
    for u, v, turn, l, w in ((-41.6, -68.4, 180, 39.4, 8.2), (36.8, -70, 166.8, 38, 8.6)):   # three decks: cabin, cabin, and seats in the open, one with a roof over half of them
        roofed = u < 0; h = l / 2; boat(b, u, v, turn, l, w, .3, L['blue'], S, [(-h + .6, h * .55, w / 2 - .25, .3, 2.9, deck, S), (-h + 1.2, h * .5, w / 2 - .5, 2.9, 5.5, deck, S), (h * .3, h * .5, 1.7, 5.5, 7.9, G, W), *([(-h * .22, h * .3, w / 2 - .5, 7.7, 7.9, W, W)] if roofed else [])])
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn)); at = lambda x, y, z: (u + x * c - y * s, v + x * s + y * c, z)
        for y in (-w / 2 + .5, w / 2 - .5): b.beam(at(-h + 1.2, y, 6.5), at(h * .3, y, 6.5), .1, W); [b.beam(at(x, y, 5.5), at(x, y, 7.8 if roofed and x > -h * .3 else 6.5), .1, W) for x in np.linspace(-h + 1.2, h * .3, 7)]
        for x in np.arange(-h + 2.4, h * .26 if not roofed else -h * .25, 1.7): [b.face([at(x, y, 5.95), at(x + .5, y, 5.95), at(x + .5, y + 2.6, 5.95), at(x, y + 2.6, 5.95)], L['blue']) for y in (-w / 2 + .9, w / 2 - 3.5)]
    return b


def flag(b, u, v, high, turn):
    """A flagpole with the stars and stripes, about 9 m long."""
    b.box(u, v, .36, .36, 0, high, 'ellis white', False); c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn)); L = kept(); L['red'] = kit.style('ellis red', tone(.42, .035, .05), kind='solid'); h = 5.1 / 13
    for look, l, z, w, o in (('red', 9., high - 5.6, 5.1, 0), *(('white', 9., high - 5.6 + h * (2 * k + 1), h, .03) for k in range(6)), ('blue', 3.8, high - 5.6 + h * 6, h * 7, .06)):
        for k in (-1, 1): p, q = (u + s * o * k, v - c * o * k), (u + l * c + s * o * k, v + l * s - c * o * k); b.wall(*((p, q) if k > 0 else (q, p)), z, z + w, L[look])


def liberty():
    """Liberty Island's museum of 2019, younger than the scans: its outline is the photo's of 2024, its heights come from the length of its shadow there beside the statue's, to about 2 m; the terrace on its roof with the broad steps, and the pavilion with a green roof where visitors are checked. Where walls are glass is a guess."""
    L = kept(); b = Building('Statue of Liberty Museum', -8130, -4350); f = lambda *p: [(-86 + .1 * x, 40 - .1 * y, z) for x, y, z in p]   # places in the picture of 10 cm that they were read from
    glass = kit.style('liberty museum', tone(.40, .36, .31), tone(.05, .07, .075), bay=3.1, floor=16, x=(.05, .95), y=(.03, .86), gloss=.9, vary=.12); wing = [(520, 212, 8.8), (585, 237, 8.8), (468, 352, 8.8), (485, 385, 8.8), (610, 632, 8.8), (497, 697, 8.8), (412, 562, 8.8), (455, 528, 8.8), (382, 408, 8.8)]
    green = [(585, 237, 11), (650, 163, 13), (800, 187, 13), (918, 125, 14), (905, 170, 13), (850, 232, 10.4), (795, 340, 8.4), (960, 465, 3.4), (835, 520, 3.4), (765, 595, 5), (610, 632, 9), (485, 385, 9.4), (468, 352, 9.6)]; mid = (700, 380, 9.4)
    walls = lambda p, look, round_=True: [b.face([(*e[:2], 0), (*a[:2], 0), a, e], look) for a, e in list(zip(f(*p), f(*p[1:], p[0])))[:None if round_ else -1]]; lid = lambda p: b.flat([q[:2] for q in f(*p)][::-1], p[0][2])   # the picture's y runs down, so its corners run clockwise
    walls(wing, L['white']); lid(wing); walls(green, glass); [b.face(f(e, a, mid), None) for a, e in zip(green, green[1:] + green[:1])]
    top = [(850, 232, 8.4), (960, 180, 8.4), (1195, 222, 8.4), (1045, 368, 8.4), (860, 275, 8.4), (795, 340, 8.4)]; rail = [(*p[:2], 9.5) for p in top]; walls(rail[:4], L['stone'], False); lid(top); steps = [(860, 275, 8.4), (1045, 368, 8.4), (1152, 415, .1), (1035, 580, .1), (960, 465, 3.4), (795, 340, 8.4)]
    b.face(f(steps[1], steps[0], steps[5], steps[4]), None); b.face(f(steps[2], steps[1], steps[4], steps[3]), None); walls(steps[1:3], L['stone'], False); low = [(960, 465, 3.4), (1035, 580, .1), (920, 545, .1), (775, 590, .1), (835, 520, 3.4)]; b.face(f(*low)[::-1], None)
    peak = [(918, 125, 14), (955, 112, 15.5), (1005, 190, 9.5), (925, 185, 13)]; walls(peak, L['stone']); b.face(f(*peak)[::-1], L['stone'])
    q = [(-7979.3 + 8130, -4458.4 + 4350), (-7950.3 + 8130, -4464.6 + 4350), (-7951.7 + 8130, -4480.1 + 4350), (-7982.2 + 8130, -4474 + 4350)]; b.prism(q[::-1], 0, 4.7, L['ward'], None); flag(b, -8083.4 + 8130, -4376 + 4350, 35, 35)
    return b


def terminal():
    """The Central Railroad of New Jersey's terminal in Liberty State Park, 1889, across the water from the island: brick under steep slate roofs, dormers, a clock in the gable toward the river and a slender lantern above it.
    Here u runs up the river and v away from it; walls and roofs come from the scan of 2014, windows and ornament from photographs."""
    red = tone(.205, .09, .062); glass = tone(.035, .05, .05); S = lambda n, **k: kit.style('jersey central ' + n, red, glass, tone(.25, .1, .06), kind='strips', gloss=.6, vary=.5, **k); L = kept(); copper, dark, brick = L['copper'], L['dark'], kit.style('jersey central brick', red, kind='solid')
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
    """All were drawn from one point; each goes on record with the middle of its own."""
    v = np.concatenate([p for _, p in b.faces])[:, :2]; m = np.round((v.min(0) + v.max(0)) / 2, 1); b.x, b.y = round(b.x + m[0], 1), round(b.y + m[1], 1); b.faces = [(s, p - (*m, 0)) for s, p in b.faces]; b.tops, b.foot = True, False; return b


def buildings(): return [centred(b) for b in (hall(), works(), first(), second(), shore(), harbour(), bridge(), liberty())] + [terminal()]
