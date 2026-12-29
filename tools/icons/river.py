"""What stands or lies in the rivers and is no house: the lift bridge of the Triborough, the Wards Island footbridge, the steel of ten smaller bridges (Willis, Third, Madison and Park Avenue, 145th Street, Macombs Dam, University Heights, Broadway, Spuyten Duyvil, Roosevelt Island), whose roads are in bridges.json, and at Pier 86 the Intrepid, the submarine Growler and the Concorde.
The city's lists have some of them as buildings, so without this file they stood there as brick houses on the water; the others were missing.

Place, length and width: the city's aerial photo of 2024. Heights: the lift towers from the city's building model, decks from the laser scan of 2017 (tools/bridges); the rest from published sizes and the length of the shadows in that photo.
By eye: which bars the trusses and towers have, everything on the sides of the ships, all colours but those of the decks. Heights are above the streets nearby (the rivers lie about two and a half metres lower).
"""
import numpy as np

from kit import Building, circle, rect
from lower import solid
from ornament import lean

DEEP = -2.9


def tube(b, spine, look, sides=8):
    """A round body along the building's x axis: [(x, y, z, half width, half height), ...] from end to end."""
    a = np.arange(sides) / sides * 2 * np.pi; rings = [np.c_[np.full(sides, x), y + w * np.cos(a), z + h * np.sin(a)] for x, y, z, w, h in spine]
    for p, q in zip(rings, rings[1:]):
        for i in range(sides): j = (i + 1) % sides; b.face([p[i], p[j], q[j]], look); b.face([p[i], q[j], q[i]], look)
    b.face(rings[0], look); b.face(rings[-1], look)


def lift_tower(b, u, look, roof, stone):
    """One tower of the Triborough's lift bridge: four legs astride the road, braced above it, the machine house on top."""
    b.prism([(u - 6, -19), (u, -23.5), (u + 6, -19), (u + 6, 19), (u, 23.5), (u - 6, 19)], DEEP, 6, stone, stone); w, l = 15.2, 3.2
    for s in (-1, 1):
        for t in (-1, 1): b.beam((u + s * l, t * w, 6), (u + s * l, t * w, 62), 1.9, look, (1, 0, 0))
        for lo, hi in ((6, 16), (32, 42), (42, 52), (52, 62)):   # across the road, open where the cars pass
            b.beam((u + s * l, -w, lo), (u + s * l, 0, hi), .9, look); b.beam((u + s * l, w, lo), (u + s * l, 0, hi), .9, look); b.beam((u + s * l, -w, hi), (u + s * l, w, hi), 1.3, look)
        b.beam((u + s * l, -w, 32), (u + s * l, w, 32), 1.6, look)
        for lo in range(6, 62, 8): b.beam((u - l, s * w, lo), (u + l, s * w, lo + 7), .6, look); b.beam((u + l, s * w, lo), (u - l, s * w, lo + 7), .6, look); b.beam((u - l, s * w, lo + 7), (u + l, s * w, lo + 7), .6, look)
    b.box(u, 0, 8.6, 34.5, 61.6, 65.6, look, roof); b.box(u, 9.5, 8, 11, 65.6, 68.2, look, roof); b.box(u, -9.5, 8, 11, 65.6, 68.2, look, roof)


def truss(b, a, c, panels, look, half=10.9, low=18.6, high=29.6, walls=None, net=True):
    """The two walls of bars of one span, and the net of bars above the road. `high` may be a function: the height along the span, from 0 at one end to 1 at the other."""
    x = np.linspace(a, c, panels + 1); up = [high((v - a) / (c - a)) if callable(high) else high for v in x]; walls = walls or (-half, half)
    for y in walls:
        b.beam((a, y, low), (c, y, low), (.8, 1.5), look); b.beam((a, y, low), (x[1], y, up[1]), .8, look); b.beam((c, y, low), (x[-2], y, up[-2]), .8, look)
        for k in range(1, panels):
            b.beam((x[k], y, low), (x[k], y, up[k]), .45, look)
            if k < panels - 1: q = (k < panels / 2) if callable(high) else k % 2 > 0; b.beam((x[k], y, up[k] if q else low), (x[k + 1], y, low if q else up[k + 1]), .55, look); b.beam((x[k], y, up[k]), (x[k + 1], y, up[k + 1]), (.8, .9), look)
    for y, z in zip(walls[::2], walls[1::2]):
        for k in range(1, panels):
            b.beam((x[k], y, up[k]), (x[k], z, up[k]), .55, look)
            if net and k < panels - 1: b.beam((x[k], y, up[k]), (x[k + 1], z, up[k + 1]), .35, look); b.beam((x[k], z, up[k]), (x[k + 1], y, up[k + 1]), .35, look)


def triborough():
    b = Building('Triborough Bridge, Harlem River lift span', 1844, 7828, -28.95); steel, roof, stone = solid('8c9da3'), solid('a9bcc2'), solid('a8a294')
    for u in (-51.3, 51.3): lift_tower(b, u, steel, roof, stone)
    truss(b, -47, 47, 12, steel); truss(b, -99, -55.5, 5, steel); truss(b, 55.5, 126, 8, steel); return b


def footbridge():
    """The Wards Island Bridge of 1951: people cross on it from 103rd Street. Its first piece turns back along the highway."""
    b = Building('Wards Island Bridge', 1030, 6259, 0); green, deck, rail, stone = solid('6f918c'), solid('8f8a80'), solid('93a8a2'), solid('a8a294'); o = np.array([1030., 6259.])
    way = np.array([(922.9, 6308, 0), (902, 6274, 4.6), (929.4, 6252.5, 6.4), (960.2, 6304.3, 11.4), (1030, 6259, 15.2), (1115.8, 6209.6, 15.2), (1205, 6161, 9.4), (1241, 6139.5, 4.4), (1262, 6127, .1)]); way[:, :2] -= o
    d = np.diff(way[:, :2], axis=0); d /= np.hypot(*d.T)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]; m = np.vstack([n[:1], (n[:-1] + n[1:]) / (1 + (n[:-1] * n[1:]).sum(1))[:, None], n[-1:]]); side = lambda w, z: np.c_[way[:, :2] + m * w, way[:, 2] + z]
    for k in range(len(way) - 1):
        q = lambda w, z: side(w, z)[[k, k + 1]]; deep = [.6, .9, .9, 2., 2., 2., 2., 1.2][k]; f = lambda a, c, look: (b.face([a[0], a[1], c[1]], look), b.face([a[0], c[1], c[0]], look)); f(q(-1.9, 0), q(1.9, 0), deck); f(q(-1.7, -.5), q(1.7, -.5), green)
        for s in (-1, 1): f(q(s * 2.15, -deep), q(s * 2.15, 1.25), rail); f(q(s * 1.9, 0), q(s * 1.9, 1.25), rail); f(q(s * 2.15, 1.25), q(s * 1.9, 1.25), rail); f(q(s * 1.7, -deep), q(s * 2.15, -deep), green)
    turn = np.degrees(np.arctan2(*d[4][::-1]))
    for k in (4, 5):
        x, y = way[k, :2]; r = np.radians(turn); at = lambda u, v: (x + u * np.cos(r) - v * np.sin(r), y + u * np.sin(r) + v * np.cos(r)); b.prism([at(-2.6, -9), at(0, -12.5), at(2.6, -9), at(2.6, 9), at(0, 12.5), at(-2.6, 9)], DEEP, 2.4, stone, stone)
        for v in (-3.3, 3.3):
            for u in (-1.5, 1.5): b.beam((*at(u, v), 2.4), (*at(u, v), 46), .8, green, (1, 0, 0))
            for z in range(3, 45, 6): b.beam((*at(-1.5, v), z), (*at(1.5, v), z + 5.5), .3, green)
        for z in (12.6, 24, 34, 44):
            for u in (-1.5, 1.5): b.beam((*at(u, -3.3), z), (*at(u, 3.3), z), .6, green)
        for z in (24, 34): b.beam((*at(0, -3.3), z), (*at(0, 3.3), z + 10), .35, green); b.beam((*at(0, 3.3), z), (*at(0, -3.3), z + 10), .35, green)
        b.box(*at(0, 0), 5, 8.6, 46, 49.4, green, solid('9dbdb4'), turn=turn)
    for x, y, z in ((902, 6274, 4), (929.4, 6252.5, 5.6), (945, 6278.6, 8), (960.2, 6304.3, 9.6), (1205, 6161, 7.6), (1224, 6149.6, 5.4)): b.prism(circle(x - o[0], y - o[1], 1.1, 8), DEEP, z, stone, False)
    return b


def between(name, a, c, shift=0.):
    """A building whose x axis runs from a to c on the map, and half its length. shift: metres to the left of that line."""
    a, c = np.array(a, float), np.array(c, float); d = (c - a) / np.hypot(*(c - a)); m = (a + c) / 2 + np.array([-d[1], d[0]]) * shift; return Building(name, *m, np.degrees(np.arctan2(d[1], d[0]))), np.hypot(*(c - a)) / 2


def fender(b, tips, wide, wood, dark, stone, bars=6.):
    """The long pointed raft of timber on which the span rests when it is turned open; tips in map metres."""
    p, q = [np.array(b.R @ (np.array(t) - (b.x, b.y))) for t in tips]; l = np.hypot(*(q - p)); d = (q - p) / l; n = np.array([-d[1], d[0]]) * wide / 2; e = d * wide * .45; o = [p, p + e + n, q - e + n, q, q - e - n, p + e - n]; b.prism(o, DEEP, .3, dark, dark)
    for u, v in zip(o, o[1:] + o[:1]): b.beam((*u, .5), (*v, .5), (1.2, 1.), wood)
    if bars < 9: b.beam((*p, .4), (*q, .4), (1., .8), wood)
    for t in np.arange(wide * .5, l - wide * .45, bars): u = p + d * t; b.beam((*(u - n), .4), (*(u + n), .4), .6, wood)
    b.prism(circle(*(p + q) / 2, 7.5, 12), DEEP, 7.4, stone, stone)


SWING = [   # ends of the truss as in the photo, how far the road lies beside that line, its height, half the width between the trusses, height of the truss at its ends and in the middle, panels, colour, the raft: its tips, width, metres from beam to beam, and colours
    ('Willis Avenue Bridge', (1734, 8134.7), (1814, 8184.8), -2.2, 11.2, 9.4, 8, 14, 10, 'b3ada0', ((1751, 8221.6), (1797, 8097.8), 21, 40, 'aaa597', '545c5a')),
    ('Third Avenue Bridge', (1434.7, 8588.6), (1519.9, 8639.4), -1, 10.9, 10, 7, 12, 12, 'a9b4b8', ((1444.4, 8673.7), (1509, 8557.5), 26, 6, '857c6e', '514b41')),
    ('Madison Avenue Bridge', (1384.1, 9343), (1463.5, 9343), -.5, 9.7, 10, 6, 12.5, 10, '93a3ab', ((1426.9, 9413.8), (1421.7, 9284.4), 25, 6, '857c6e', '514b41')),
    ('145th Street Bridge', (1385.9, 9940.9), (1473.1, 9940.9), -1.7, 10.7, 10, 5.4, 12, 10, '94a7b1', ((1423.1, 10002.7), (1429.1, 9877.5), 26, 6, '857c6e', '514b41')),
    ('Macombs Dam Bridge', (1309, 10890), (1420.4, 10901), -2.2, 10.9, 6.6, 6, 13, 14, 'c8bfa9', ((1354, 10969.4), (1374.4, 10819), 21, 400, '9a917f', '6e6758')),
    ('University Heights Bridge', (2937.2, 14760.5), (2999.3, 14726.2), -1.5, 10, 7, 6, 9.5, 8, '9fb0a2', ((2994.5, 14782.7), (2941, 14704), 21, 6, '857c6e', '514b41'))]


def swing(name, a, c, shift, z, half, ends, mid, panels, colour, raft):
    b, l = between(name, a, c, shift); steel = solid(colour); truss(b, -l, l, panels, steel, half, z - .6, lambda t: z + ends + (mid - ends) * (1 - min(1, abs(t - .5) / .42)) ** 1.25)
    fender(b, raft[:2], raft[2], solid(raft[4]), solid(raft[5]), solid('a8a294'), raft[3])
    if name.startswith('Macombs'):   # its pointed frame over the turning point, and four small houses of stone at the ends
        for s in (-1, 1):
            for x in (-8, 8): b.beam((x, s * half, z + 11.5), (x * .55, s * half * .7, z + 18.5), .7, steel)
            b.beam((-4.4, s * half * .7, z + 18.5), (4.4, s * half * .7, z + 18.5), .7, steel)
        for x in (-4.4, 4.4): b.beam((x, -half * .7, z + 18.5), (x, half * .7, z + 18.5), .7, steel)
        for x in (-l - 5, l + 5):
            for y in (-11, 11): b.box(x, y, 3.6, 3.6, DEEP, z + 3.4, solid('b5ab98'), solid('b5ab98')); b.loft([(z + 3.4, rect(x, y, 4.2, 4.2)), (z + 6.4, rect(x, y, .2, .2))], solid('84473a'))
    return b


def lift(name, a, c, shift, z, half, top, deep, wide, panels, high, colour, roof, walls=None, base=6.):
    """A lift bridge: a and c are the middles of its two towers; deep and wide the size of a tower."""
    b, l = between(name, a, c, shift); steel, cap, stone = solid(colour), solid(roof), solid('a29c8e'); w, d = wide / 2 - .8, deep / 2 - .8
    for x in (-l, l):
        b.prism([(x - d - 2, -w - 1), (x, -w - 4), (x + d + 2, -w - 1), (x + d + 2, w + 1), (x, w + 4), (x - d - 2, w + 1)], DEEP, base, stone, stone); b.box(x, 0, deep, wide, top - 5, top, steel, cap)
        for s in (-1, 1):
            for t in (-1, 1): b.beam((x + s * d, t * w, base), (x + s * d * .8, t * w, top - 5), 1.4, steel, (1, 0, 0))
            for lo, hi in zip(*(lambda q: (q, q[1:]))(np.linspace(z + 9, top - 5, 4))): b.beam((x + s * d * .9, -w, lo), (x + s * d * .9, 0, hi), .6, steel); b.beam((x + s * d * .9, w, lo), (x + s * d * .9, 0, hi), .6, steel); b.beam((x + s * d * .9, -w, lo), (x + s * d * .9, w, lo), .9, steel)
            n = max(4, round((top - 11) / 7)); q = np.linspace(base, top - 5, n)
            for lo, hi in zip(q, q[1:]): b.beam((x - d * .95, s * w, lo), (x + d * .9, s * w, hi), .5, steel); b.beam((x + d * .95, s * w, lo), (x - d * .9, s * w, hi), .5, steel)
    truss(b, -l + deep / 2 + .5, l - deep / 2 - .5, panels, steel, half, z - .8, high, walls); return b


def spuyten():
    """The Spuyten Duyvil Bridge of 1900, on which trains cross just above the water: a span that turns, between two that don't."""
    b, l = between('Spuyten Duyvil Bridge', (2001, 16401.8), (2120, 16541.9)); steel, floor, stone = solid('4b4f52'), solid('4a443d'), solid('8f897c'); m = 8.; b.box(0, 0, 2 * l, 9, .1, .75, steel, floor)
    truss(b, m - 44, m + 44, 10, steel, 4.7, .6, lambda t: 8.5 + 7 * (1 - min(1, abs(t - .5) / .42)) ** 1.2, net=False); truss(b, -l, m - 45.5, 6, steel, 4.7, .6, 8.6, net=False); truss(b, m + 45.5, l, 4, steel, 4.7, .6, 8.6, net=False)
    for x in (-l + 1, m - 44.7, m + 44.7, l - 1): b.box(x, 0, 4, 12, DEEP, .1, stone, stone)
    b.prism(circle(m, 0, 6.5, 12), DEEP, .1, stone, stone); return b


JETS = [(-34, 10.5, 200, 1), (-23.5, 10, 200, .9), (-14.5, 8.5, 200, 1), (-5, 6.5, 195, 1), (37.5, 13.5, 250, .6), (43, 12.6, 250, .6), (49, 11.8, 250, .6), (56, 11, 250, .6), (36, -12.5, 60, .8), (44, -13, 60, .8), (51.5, -13.6, 60, .8), (78, 8.6, 215, 1), (85.5, 6.4, 215, 1), (98, 5.4, 205, 1.3),
        (83, -13, 70, .8), (91.5, -12, 70, .9), (102, -10.4, 70, 1), (113, -8, 65, 1.1)]   # aircraft on the deck, as they stood in 2024: along the ship, to port, way they face, size


def intrepid():
    """The aircraft carrier Intrepid of 1943, bow to the city: deck from the photo above, island on the starboard side, the hall of the space shuttle at the stern."""
    b = Building('Intrepid (museum ship)', -4295.7, 3858.7, -28.05); grey, side, dark, white, tan, foot = solid('7f878b'), solid('8d9599'), solid('4a4f52'), solid('dcdcd6'), solid('b9b8b0'), solid('5c3430')
    port = [(-131, 13.5), (-122, 17.5), (-100, 16.6), (-60, 17), (-50, 21.5), (0, 23), (18, 23.6), (34, 19), (60, 16), (90, 15.2), (112, 13.6), (129, 11.6), (131.5, 9)]; star = [(-131, -14.6), (-118, -17), (-90, -18.6), (-60, -18.4), (-40, -17.6), (0, -19), (18, -19.4), (40, -18.6), (60, -18.2), (90, -17.6), (112, -15.4), (129, -13), (131.5, -11)]
    u = np.array([-131, -122, -108, -90, -60, -40, -10, 18, 40, 60, 80, 98, 112, 122, 129, 131.5]); p, s = np.interp(u, *zip(*port)), np.interp(u, *zip(*star)); low = np.interp(u, [-131, -122, -108, -85, -40, 45, 75, 98, 112, 122, 131.5], [7, 10, 13, 15, 15.6, 15.6, 13, 8.4, 4.6, 1.6, .3]); back = np.interp(u, [-131, -122, 98, 131.5], [5, 1.5, 0, -6.5]); n = len(u); top, d = 16.6, 14.6
    for y, k in ((p, 1), (s, -1)):
        rings = [np.c_[u + back, k * low * .96, np.full(n, DEEP)], np.c_[u + back, k * low, np.full(n, -1.6)], np.c_[u + back * .5, k * np.maximum(low * 1.04, np.interp(u, [90, 131.5], [0, 3])), np.full(n, 8.5)], np.c_[u, k * np.maximum(np.abs(y) - 2.4, 1), np.full(n, d - 1.2)], np.c_[u, y, np.full(n, d)], np.c_[u, y, np.full(n, top)]]
        for r, (a, c) in enumerate(zip(rings, rings[1:])):
            look = [foot, side, side, grey, side][r]
            for i in range(n - 1): b.face([a[i], a[i + 1], c[i + 1]], look); b.face([a[i], c[i + 1], c[i]], look)
        if k > 0: left = rings
        else:
            for i in (0, -1):
                for a, c, e, f in zip(left, left[1:], rings[1:], rings): b.face([a[i], c[i], e[i]], side); b.face([a[i], e[i], f[i]], side)
    b.tops = True; b.flat(np.r_[np.c_[u, s], np.c_[u, p][::-1]], top, solid('6d7477'))
    for x0, y0, x1, y1, w, look in ((-54, 0, 128, 1, .7, 'c9c7bb'), (-58, 13.5, 36, 13, .5, 'c9c7bb'), (-58, 13.5, 20, 21, .5, 'b9a35c'), (20, -9, 128, -8, .5, 'c9c7bb')): b.beam((x0, y0, top), (x1, y1, top), (w, .12), solid(look))   # lines on the deck
    for x in range(62, 128, 13): b.beam((x, -7, top), (x + 9, -7, top), (.5, .1), solid('565c5f'))
    for x in range(-90, 100, 22):   # openings of the hangar deck
        for y, k in ((p, 1), (s, -1)): w = np.interp(x, u, low) * 1.04; b.box(x, k * (w + .5), 9, 1.4, 5.4, 10.4, dark, side)
    hall = lambda x, y, l, w, wall, ridge, look, turn=0.: b.loft([(top, rect(x, y, l, w, turn)), (top + wall, rect(x, y, l, w, turn)), (top + ridge * .85, rect(x, y, l, w * .55, turn)), (top + ridge, rect(x, y, l, w * .08, turn))], look, look)
    hall(-93, .8, 71, 28, 9, 14.5, white); hall(-37.5, -6.6, 34, 14.5, 5.5, 8, white); b.box(-4, 15, 17, 14, top, top + 5, solid('5b463e'), solid('5b463e'))
    for x, y, w, l, lo, hi, look in ((14, -15.4, 44, 7.4, 0, 7, side), (12, -15.6, 32, 8.4, 7, 10.4, side), (10, -15.4, 21, 7, 10.4, 14.6, side), (4.6, -15.4, 9, 5.4, 14.6, 19.6, side), (15.4, -15.4, 6, 5, 14.6, 17.6, side), (-13, -15.6, 7, 5, 0, 4.6, grey), (40.5, -15.6, 7, 5, 0, 4.6, grey)): b.box(x, y, w, l, top + lo, top + hi, look, grey)
    b.box(12, -15.5, 21.4, 7.6, top + 11.8, top + 13.4, dark, grey); b.prism(circle(4.6, -15.4, 2.3, 8), top + 19.6, top + 24, grey, dark); b.beam((8.4, -15.4, top + 14.6), (8.4, -15.4, top + 38), .9, grey, (1, 0, 0)); b.beam((8.4, -20.5, top + 28), (8.4, -10.3, top + 28), .5, grey); b.beam((8.4, -18.5, top + 32.5), (8.4, -12.3, top + 32.5), .4, grey); b.box(8.4, -15.4, 1.4, 6, top + 25, top + 27.6, dark, dark); b.prism(circle(15.4, -15.4, 2, 8), top + 17.6, top + 21, white, white)
    for x in (131.5,):   # the two horns at the bow
        for y in (-9, 7): b.beam((x - 1, y, top - .5), (x + 8.5, y, top - .5), (1.6, .5), side)
    for k, (x, y, way, size) in enumerate(JETS): jet(b, x, y, top, way, size, [solid('c9ccca'), solid('8f979a'), solid('d8d6cc'), solid('6d7a80')][k % 4])
    return b


def jet(b, x, y, z, way, size, look):
    """A small naval jet, wings swept, seen from afar: body, wings, tail."""
    a = np.radians(way); c, s = np.cos(a), np.sin(a); at = lambda u, v, h: (x + (u * c - v * s) * size, y + (u * s + v * c) * size, z + h * size)
    b.beam(at(-7, 0, 2), at(5, 0, 2), 1.7 * size, look); b.face([at(5, -.8, 1.2), at(8.4, 0, 1.8), at(5, .8, 1.2)], look); b.face([at(5, -.8, 2.8), at(8.4, 0, 1.8), at(5, .8, 2.8)], look); b.face([at(3, 0, 2), at(-3, 5.6, 2), at(-5, 5.6, 2), at(-4, 0, 2), at(-5, -5.6, 2), at(-3, -5.6, 2)], look)
    b.face([at(-4.6, 0, 2.6), at(-7.4, 0, 5.4), at(-8.6, 0, 5.4), at(-7.4, 0, 2.6)], look); b.face([at(-5.6, 0, 2.6), at(-8, 2.8, 2.6), at(-8.6, 0, 2.6), at(-8, -2.8, 2.6)], look)


def growler():
    """The submarine Growler of 1958 on the other side of the pier, with the hangars for its missiles on the foredeck."""
    b = Building('Growler (submarine)', -4210.7, 3891.5, -28.4); black, deck = solid('2f3436'), solid('454b4d')
    tube(b, [(-47, 0, -1.6, .3, .6), (-40, 0, -1.7, 1.6, 1.5), (-25, 0, -1.6, 3.4, 2.9), (-8, 0, -1.5, 4.1, 3.3), (18, 0, -1.5, 4.1, 3.3), (34, 0, -1.4, 3.1, 3.2), (43, 0, -.8, 1.5, 2.8), (47.5, 0, 0, .3, 1.6)], black)
    b.prism([(-42, -.6), (-20, -1.9), (30, -1.9), (45, -.7), (45, .7), (30, 1.9), (-20, 1.9), (-42, .6)], .5, 2.2, black, deck); b.prism([(-7, -.5), (-4, -1.1), (3, -1.1), (6.5, 0), (3, 1.1), (-4, 1.1), (-7, .5)], 2, 8.6, black, deck); b.beam((-1, 0, 8.6), (-1, 0, 13), .4, black, (1, 0, 0)); b.beam((1.6, 0, 8.6), (1.6, 0, 11.4), .3, black, (1, 0, 0))
    for y in (-1.7, 1.7): tube(b, [(14, y, 2.4, .7, .7), (17, y, 2.6, 1.7, 1.7), (31, y, 2.6, 1.7, 1.7), (34, y, 2.4, 1, 1)], black)
    b.beam((-46, 0, -.4), (-46, 0, 3), (.4, 2.6), black, (1, 0, 0)); b.faces = [(s, np.maximum(p, (-1e9, -1e9, -2.9))) for s, p in b.faces]; return b   # nobody sees how deep it lies in the water


def concorde():
    """British Airways' Concorde G-BOAD at the end of the pier: 61.7 m long, wings 25.6 m wide."""
    b = Building('Concorde', -4376.2, 3960.9, -18.9); white, dark, blue = solid('e4e5e2'), solid('43474a'), solid('2b3c63')
    tube(b, [(-31, 0, 5.4, .1, .15), (-22, 0, 5.3, 1, 1.1), (-10, 0, 5, 1.45, 1.65), (18, 0, 5, 1.45, 1.65), (24, 0, 4.9, 1.1, 1.25), (30.8, 0, 4.2, .08, .1)], white)
    wing = [(17, .9), (9, 2.6), (1, 4.6), (-7, 7.8), (-14, 11.4), (-18, 12.8), (-20.6, 12.6), (-20, 5), (-20, .5)]
    for s in (-1, 1): b.face([(x, s * y, 4.4 - .02 * y) for x, y in wing], white); b.face([(x, s * y, 4.1 - .02 * y) for x, y in wing], white); b.box(-15.5, s * 6.2, 10.5, 2.6, 2.3, 4.2, white, white); b.beam((-10.5, s * 3.9, 0), (-10.5, s * 3.9, 4.2), .8, dark, (1, 0, 0))
    b.beam((13, 0, 0), (13, 0, 4), .5, dark, (1, 0, 0))
    for y in (-.2, .2): b.face([(-14, y, 6.4), (-22, y, 12), (-25.4, y, 12), (-26, y, 6)], blue if y else white)
    return b


@lean
def buildings():
    bow = lambda lo, hi: lambda t: lo + (hi - lo) * np.sin(np.pi * t)
    return [triborough(), footbridge(), intrepid(), growler(), concorde(), *[swing(*v) for v in SWING], spuyten(),
            lift('Park Avenue railroad lift bridge', (1349.6, 8988), (1456, 9041), 0, 10.5, 10.4, 66, 14, 22, 12, bow(19.5, 22.5), '9aa7ab', 'b9c0c0', (-10.4, -1.1, 1.1, 10.4)),
            lift('Broadway Bridge', (3245.5, 15910.9), (3324.5, 15990), -1.2, 9.4, 12.4, 54, 11, 26, 10, 27., '8b9aa3', 'b4bfc6'),
            lift('Roosevelt Island Bridge', (293, 3756.4), (407.6, 3680), 0, 13.8, 7.2, 49, 11, 15.5, 14, bow(20, 25.5), '7d4b40', 'a8705e')]
