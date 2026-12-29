"""Museum ships that lie at Manhattan's piers all year, and what stands beside them. The city's lists have them as buildings, so without this file they stood there as brick houses on the water.

Place, length, width, height of the decks, masts and yards: measured in the laser scan of 2017 and the city's aerial photo of 2024. Colours of the decks as in that photo; everything below the rail, and what the deckhouses look like from the side, is by eye.
Heights are above the pier (the river lies about two and a half metres lower).
"""
import numpy as np

from kit import Building, rect
from lower import solid
from ornament import lean

DEEP = -2.9


def hull(b, half, wide, deck, bow, stern, look, floor, rail=None, foot=None, boot=.7):
    """A hull with its bow to the west: height of the rail amidships, at the bow and at the stern, a deck one metre lower, a band of another colour at the waterline."""
    at = np.array([1, .95, .86, .72, .5, .2, -.2, -.5, -.74, -.9, -.98]) * half; w = np.array([.02, .3, .6, .84, .97, 1, 1, .98, .9, .68, .4]) * wide / 2; up = np.interp(at / half, [-1, -.5, .1, .6, 1], [stern, deck + (stern - deck) * .3, deck, deck + (bow - deck) * .35, bow]); n = len(at)
    side = lambda s, k, z: np.c_[-at, s * w * k, np.broadcast_to(z, n)]; low = DEEP + boot
    for s in (1, -1):
        rings = [side(s, .9, DEEP), side(s, .94, low), side(s, 1, up - .45), side(s, 1, up), side(s, .95, up), side(s, .95, up - 1.)]
        for r, (p, q) in enumerate(zip(rings, rings[1:])):
            for i in range(n - 1): f = [p[i], p[i + 1], q[i + 1], q[i]]; b.face([f[0], f[1], f[2]], [foot or look, look, rail or look, rail or look, rail or look][r]); b.face([f[0], f[2], f[3]], [foot or look, look, rail or look, rail or look, rail or look][r])
    a, c = side(1, .95, up - 1.), side(-1, .95, up - 1.)
    for i in range(n - 1): b.face([a[i], c[i], c[i + 1]], floor); b.face([a[i], c[i + 1], a[i + 1]], floor)
    z, y = up[-1], w[-1]; b.face([(-at[-1], y * .9, DEEP), (-at[-1], -y * .9, DEEP), (-at[-1], -y, z), (-at[-1], y, z)], look); return b


def mast(b, x, y, foot, top, thick, look, rake=0.): m = foot + (top - foot) * .55; b.beam((x, y, foot), (x + rake * .55, y, m), thick, look, (1, 0, 0)); b.beam((x + rake * .55, y, m), (x + rake, y, top), thick * .5, look, (1, 0, 0))


def wavertree():
    """The Wavertree of 1885, a full-rigged ship of iron at Pier 16: three masts with fourteen yards."""
    b = Building('Wavertree (museum ship)', -4479.9, -2746.5, -48.6); pale, rail, deck, tan, spar, house, boot = solid('c9ccc8'), solid('e9e8e2'), solid('c4b188'), solid('cdbd98'), solid('d9d3c1'), solid('e2dfd4'), solid('7b3f35')
    hull(b, 42.4, 12.6, 5.2, 8.4, 7.4, pale, deck, rail, boot)
    b.prism([(-41.5, -.6), (-38.5, -3), (-33, -4.7), (-33, 4.7), (-38.5, 3), (-41.5, .6)], 5, 7.7, rail, solid('a9aea6')); b.prism([(23, -5.5), (33, -5.1), (38.5, -3.8), (40.8, -2.2), (40.8, 2.2), (38.5, 3.8), (33, 5.1), (23, 5.5)], 4, 7, rail, solid('cfb9ae'))   # forecastle; awning over the poop
    for x, w, d, z in ((-17, 11, 4.6, 6.6), (-29.5, 3.4, 3, 6), (-5.5, 5, 3.4, 5.8), (9.5, 3, 2.2, 5.4)): b.box(x, 0, w, d, 3.8, z, house, tan)
    b.box(16.5, 0, 6.5, 2.2, 3.8, 5.8, solid('8a4a3c'), solid('8a4a3c'))
    for x, top, yards in ((-25.5, 43.5, ((14.5, 27), (20, 24), (24.6, 21.5), (34, 17), (37.5, 13))), (1, 46, ((14.5, 27), (20.5, 24), (25.2, 21.5), (34.5, 17), (38, 13))), (26.5, 36.7, ((15.5, 21), (19.5, 18.5), (23.4, 16), (29, 12)))):
        mast(b, x, 0, 4, top, .8, spar, 1.2)
        for z, l in yards: b.beam((x - .7 + z * .026, -l / 2, z), (x - .7 + z * .026, l / 2, z), .42, spar)
    b.beam((-41, 0, 7.6), (-53, 0, 11.4), .6, spar); b.beam((27, 0, 9), (39, 0, 12.5), .3, spar); return b


def lightship(name, x, y, turn, houses, masts, floor, half=19.6, wide=8.8, red='b0382f'):
    """A lightship: red all over below the rail, two lantern masts, small houses on a flush deck."""
    b = Building(name, x, y, turn); red, white, buff, dark = solid(red), solid('e6e4dc'), solid('c9a35e'), solid('3a3b3c'); hull(b, half, wide, 2.9, 5.4, 3.4, red, solid(floor), white, solid('5d2d2a'), .5)
    for x0, x1, d, z, roof in houses: b.box((x0 + x1) / 2, 0, x1 - x0, d, 1.6, z, white, solid(roof))
    for x0, top in masts: mast(b, x0, 0, 1.8, top, .5, buff); b.box(x0, 0, 1.5, 1.5, top - 1.6, top, dark)
    b.prism([(1.4, -.8), (2.9, -.8), (2.9, .8), (1.4, .8)], 2, 8.4, buff, dark); return b


def harvey():
    """The John J. Harvey, a fireboat of 1931, beside the Frying Pan at Pier 66."""
    b = Building('John J. Harvey (fireboat)', -5052.6, 2481.6, -26); red, white, deck = solid('a43a32'), solid('e6e4dc'), solid('94463d'); hull(b, 19.6, 8.6, 1.9, 3.6, 2.2, red, deck, white, solid('2c2c2d'), .8)
    b.box(-1, 0, 17, 4.2, .9, 3.6, red, deck); b.box(-6.5, 0, 4.4, 3.6, 3.6, 6.4, white, deck); b.box(0, 0, 2.2, 2.2, 3.6, 7.6, solid('c9a35e'), solid('3a3b3c')); b.box(6.8, 0, 2, 2, 3.6, 5.6, red, deck); mast(b, -3.6, 0, 3.6, 13.5, .35, white)
    for x in (-10.5, 3.6, 9.5): b.box(x, 0, 1, 1, .9, 3.8 if x < 0 else 4.8, white, white)
    return b


def lilac():
    """The Lilac, a lighthouse tender of 1933, at Pier 25."""
    b = Building('Lilac (lighthouse tender)', -5408.8, -1052, -10); black, white, deck, buff = solid('2b2c2e'), solid('e8e6df'), solid('ad9c83'), solid('c9a35e'); hull(b, 26, 9.6, 2.6, 4.8, 3.4, black, deck, white, solid('5d2d2a'), .5)
    b.prism([(-24.6, -.5), (-22.5, -2.2), (-18.8, -3.4), (-18.8, 3.4), (-22.5, 2.2), (-24.6, .5)], 2, 4.4, black, solid('9b9a94')); b.box(-1.5, 0, 9.4, 8.4, 1.4, 4, white, white); b.box(-1.6, 0, 6.6, 6.6, 4, 6.6, white, white); b.box(18, 0, 8.4, 6.6, 1.6, 5.4, white, white); b.box(8.8, 0, 7.2, 4, 1.4, 3.6, white, deck)
    b.prism([(3.4, -1), (5.4, -1), (5.4, 1), (3.4, 1)], 3.6, 10.4, buff, solid('3a3b3c')); mast(b, -10.5, 0, 1.6, 17.5, .5, buff); mast(b, 12.6, 0, 3, 14.5, .35, buff); b.beam((-10.5, 0, 4), (-17.5, 0, 9.5), .3, buff); return b


def barge():
    """The barge between those two at Pier 66: a long low shed and two white tents. Heights are by eye."""
    b = Building('Pier 66 barge', -5035.2, 2486, -26); white, post, grey = solid('eceae2'), solid('8d8f8e'), solid('a9aeb0')
    b.prism([(-44, -5), (-14, -5), (-14, 0), (-44, 0)], 0, 4.6, post, grey); b.prism([(-41, 0), (-14, 0), (-14, 4.6), (-41, 4.6)], 0, 4, post, solid('5b8fb4')); b.prism(rect(-43, 2.6, 4.6, 4.6), 0, 6, post, solid('5b8fb4'))
    for x in (0, 13.6):
        for u, v in ((-5.6, -4.6), (5.6, -4.6), (5.6, 4.6), (-5.6, 4.6)): b.box(x + u, v, .3, .3, 0, 3, post)
        b.loft([(2.8, rect(x, 0, 12, 10)), (3.2, rect(x, 0, 12, 10)), (4.6, rect(x, 0, 7, 5)), (5.4, rect(x, 0, 6, 4))], white, white)
    return b


def house():
    """The small house on Pier 25 beside the Lilac, with its roofs of grey metal, which only the photo of 2024 shows as they are; what it is clad with is a guess."""
    b = Building('Pier 25 house', -5412, -1092, -12); wall, roof = solid('8b7d6c'), solid('7c8992')
    for p, a, c in (([(-15.6, 1.2), (2, -.6), (2, 9), (-11.6, 8.4), (-11.6, 6.6), (-15.6, 6.4)], 4.6, 6), ([(2, 2.6), (9.6, 3.4), (9.6, 10), (2, 9.4)], 3.6, 3)):
        z = [a + (c - a) * (x - min(q[0] for q in p)) / (max(q[0] for q in p) - min(q[0] for q in p)) for x, _ in p]; b.face([(*q, h) for q, h in zip(p, z)], roof)
        for i in range(len(p)): j = (i + 1) % len(p); b.face([(*p[i], 0), (*p[j], 0), (*p[j], z[j]), (*p[i], z[i])], wall)
    return b


@lean
def buildings():
    return [wavertree(), lightship('Ambrose (lightship)', -4431.2, -2740.6, -49.3, ((-11, -2.2, 4.4, 5.3, 'c3c8c0'), (3.4, 8, 3, 3.6, 'c5a570'), (9, 13.4, 3.8, 5.1, 'b9beb8')), ((-4.4, 20.2), (9, 23.4)), 'b3b8ad'),
            lightship('Frying Pan (lightship)', -5009.4, 2456.4, -31.7, ((-9.5, -5.5, 4, 5, '596463'), (-1, 6, 5, 4.4, 'c5bfae'), (10, 15.5, 4.6, 3.9, '7d8d88')), ((-6.8, 18.5), (8.2, 19.5)), '8b9890'), harvey(), barge(), lilac(), house()]
