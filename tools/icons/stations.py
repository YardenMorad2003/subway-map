"""Two stations of New Jersey that the map left out because trains run through them: Newark's Pennsylvania Station of 1935 and Secaucus Junction.

Outlines are OpenStreetMap's; what is the hall and what the roof over the tracks is read off New Jersey's aerial photo of 2020. Heights are by eye: the tracks lie 8 and 10 metres up on this map, and trains have to fit below the roofs. Walls after photographs.
"""
import numpy as np

from boroughs import W, bare
from kit import Building, circle


def shell(b, ring, open_, low, high, look, wall, trim, roof=None):
    """Walls round an outline up to the roof; the edges in open_ (their number) end below the tracks, so that trains can drive in. The roof is as thick as its edge."""
    for i, (p, q) in enumerate(zip(ring, np.roll(ring, -1, 0))): b.wall(p, q, 0, low if i in open_ else high - 1.1, wall if i in open_ else look)
    b.prism(ring, high - 1.1, high, trim, roof, trim)


def newark():
    c = np.array([-18105., 455.]); at = lambda *p: np.array(p) - c; stone = W('cdc5b2', '39424a', 'b9b09c', bay=8.4, floor=12.6, x=(.24, .76), y=(.16, .78), gloss=.6, deep=.5); hall = W('d2cab8', '3c464e', 'bdb4a0', bay=7.2, floor=18, x=(.27, .73), y=(.2, .74), gloss=.6, deep=.6); trim, bare_ = bare('d6cfbf'), bare('b8b09f'); b = Building('Newark Penn Station', *c, 0)
    shed = at((-17955.7, 555.4), (-18001.2, 610.7), (-18078.8, 545.7), (-18144.2, 481.1), (-18189.7, 432.3), (-18255.8, 348.3), (-18212, 311.3), (-18175.2, 353.3), (-18131.4, 393.1), (-18084.9, 437.6), (-18020.9, 495.8)); shell(b, shed, (0, 5), 7.4, 14.6, stone, bare_, trim)
    front = at((-18093.7, 562.2), (-18161.2, 499.5), (-18144.2, 481.1), (-18078.8, 545.7)); b.prism(front, 0, 18, hall, False); b.prism(front, 18, 20.4, trim, bare('8f8b82'))   # the photo shows a neighbour's shadow there
    d = np.array(front[1]) - front[0]; d /= np.hypot(*d); m = np.mean(front, 0); n = np.array([d[1], -d[0]]); b.prism([m + d * s * 14 + n * t * 6 for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 20.4, 23.5, trim, bare('8f8b82')); return b


def secaucus():
    c = np.array([-10560., 3515.]); at = lambda *p: np.array(p) - c; sand, trim, glass = W('cbbd9f', '46525a', 'b8a98a', bay=4.8, floor=6.2, x=(.08, .92), y=(.3, .8), gloss=.8), bare('d8ceb6'), W('d5dad8', '7f9499', 'b9c2c2', bay=2.4, floor=3, x=(.06, .94), y=(.06, .94), gloss=1, shine=.4); b = Building('Secaucus Junction', *c, 0)
    b.prism(at((-10668.6, 3512.6), (-10659, 3496.9), (-10667.3, 3487.8), (-10672.6, 3477.4), (-10648.5, 3436.6), (-10625.6, 3446.4), (-10604.5, 3413), (-10558.7, 3442.1), (-10586.8, 3467.8), (-10583.8, 3476), (-10608.2, 3516), (-10622.1, 3518), (-10632.4, 3534.7)), 0, 19, sand, None)
    shell(b, at((-10583.8, 3476), (-10402.5, 3584), (-10425.5, 3622.9), (-10608.2, 3516)), (1, 3), 9, 17.2, sand, trim, trim)
    x, y = -10616 - c[0], 3489 - c[1]; r = lambda q: circle(x, y, q, 8, 8); b.loft([(19, r(21)), (24, r(20))], glass); b.loft([(24, r(20.6)), (24.8, r(20.6))], trim); b.loft([(24.8, r(20)), (30.5, r(7))], glass); b.loft([(30.5, r(7)), (33, r(5))], glass, trim); return b


def buildings():
    out = [newark(), secaucus()]
    for b in out: b.thrifty = True   # they may share rows of the table of walls, see build.py
    return out
