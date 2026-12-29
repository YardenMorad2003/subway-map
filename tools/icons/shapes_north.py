"""Crowns that make a skyline known at once, for buildings above 59th Street whose walls come from the city's model (job 147).

The city's model ends every tower in a plain box. One row per crown in TOPS: (kind, x, y, low, size), x and y in metres east and north of the building's middle, `low` the height where the
crown starts; both are read from the model's own roofs. What the crown looks like is by eye from the landmark reports' photographs: nothing in it is measured, and its colours are guesses.
    python3 tools/icons/build.py site/data        calls shaped() after the fronts."""
import numpy as np
from kit import circle, style

STONE, COPPER, DARK, BRICK = (style('crown ' + n, c, kind='solid', night=q) for n, c, q in (('stone', 'b9af9c', .12), ('copper', '6f8f80', .1), ('dark', '2e3234', .0), ('brick', 'a59783', .1)))

TOPS = {
    'The San Remo': [('temple', 16.6, 9.0, 106.7, 4.3), ('temple', 1.0, -18.4, 107.3, 4.3)],      # two round temples with a lantern each
    'The Beresford': [('lantern', 27.1, 9.6, 96.4, 4.9), ('lantern', 6.4, -27.9, 95.8, 4.9), ('lantern', -27.4, -9.3, 95.5, 4.9)],      # three eight-sided towers under copper lanterns
    'The Century': [('fins', 31.2, 1.5, 106.8, 6.5), ('fins', 14.5, -27.3, 106.5, 6.5)],      # upright fins on both towers
    'The Majestic': [('fins', 9.6, -24.4, 110.2, 7.5), ('fins', 25.8, 6.3, 109.3, 7.5)],
}


def temple(b, x, y, z, r):
    """A ring of ten columns round a drum, a ledge, a low dome and a lantern with a finial: 16 m in all."""
    b.faces = [(s, p) for s, p in b.faces if not (p[:, 2].min() > z - .5 and np.hypot(*(p[:, :2].mean(0) - (x, y))) < r)]      # the model's box in its place
    b.prism(circle(x, y, r + .5, 16), z, z + .8, STONE, STONE); b.prism(circle(x, y, r - 1.4, 12), z + .8, z + 9, DARK, False)
    for q in np.arange(10) / 10 * 2 * np.pi: b.prism(circle(x + (r - .35) * np.cos(q), y + (r - .35) * np.sin(q), .42, 6), z + .8, z + 9, STONE, False)
    b.prism(circle(x, y, r + .3, 16), z + 9, z + 10.2, STONE, STONE, floor=STONE); b.loft([(z + 10.2, circle(x, y, r - .6, 16)), (z + 11.6, circle(x, y, r - 1.6, 16)), (z + 12.4, circle(x, y, 1.5, 16))], COPPER, COPPER)
    b.prism(circle(x, y, 1.1, 8), z + 12.4, z + 14.6, STONE, False); b.loft([(z + 14.6, circle(x, y, 1.4, 8)), (z + 15.6, circle(x, y, .5, 8)), (z + 17.2, circle(x, y, .12, 8))], COPPER, COPPER)


def lantern(b, x, y, z, r):
    """An eight-sided roof on the tower, and on it a small open lantern of copper."""
    b.loft([(z, circle(x, y, r, 8, 22.5)), (z + 5.5, circle(x, y, 2., 8, 22.5))], COPPER, COPPER); b.prism(circle(x, y, 1.5, 8, 22.5), z + 5.5, z + 8.2, DARK, False)
    for q in np.arange(8) / 8 * 2 * np.pi + np.pi / 8: b.prism(circle(x + 1.6 * np.cos(q), y + 1.6 * np.sin(q), .3, 4), z + 5.5, z + 8.2, COPPER, False)
    b.loft([(z + 8.2, circle(x, y, 2.1, 8, 22.5)), (z + 9.6, circle(x, y, .8, 8, 22.5)), (z + 12, circle(x, y, .1, 8, 22.5))], COPPER, COPPER)


def fins(b, x, y, z, r):
    """Art Deco: upright slabs of brick that stand out of the tower's top, the middle ones higher."""
    a = np.radians(-29.24); u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    for k, h in ((-1, 4.2), (-.5, 6.2), (0, 7.6), (.5, 6.2), (1, 4.2)):
        c = np.array([x, y]) + u * k * r * .8; p = [c - u * .5 - v * r * .62, c + u * .5 - v * r * .62, c + u * .5 + v * r * .62, c - u * .5 + v * r * .62]; b.prism(p, z, z + h, BRICK, BRICK)
    c = np.array([x, y]); b.prism([c - u * r * .55 - v * r * .5, c + u * r * .55 - v * r * .5, c + u * r * .55 + v * r * .5, c - u * r * .55 + v * r * .5], z, z + 3.2, DARK, BRICK)


def shaped(buildings):
    """Puts the crowns of TOPS on their buildings. Returns how many."""
    n = 0
    for b in buildings:
        if b.name not in TOPS: continue
        turn, b.R = b.R, np.eye(2)      # the rows are in map directions, as the model's roofs are
        for kind, *q in TOPS[b.name]: globals()[kind](b, *q); n += 1
        b.R = turn
    return n
