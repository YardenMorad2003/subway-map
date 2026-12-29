"""The ferry terminal at St George on Staten Island, which the map left out because the railroad runs below it, and the long roofs over its bus stops.

Outlines are the city's footprint (building 5141706) or read off the city's aerial photo of 2016 to about a metre; the height of the great hall is the city's, 18.5 m. How high the lower halls, the gangways' towers and
the bus roofs are, and how the glass is divided, are guesses by eye. The deck below the roofs comes down to the ground in the west, because this map has no hills (see OVER in site/js/bridge-shapes.js), and they come down with it.
"""
import numpy as np

from boroughs import W, bare
from kit import Building

X, Y = -10380., -9545.   # the middle, in map metres
HALL = [(-10379, -9525), (-10350, -9506), (-10319, -9557), (-10349, -9575)]
WINGS = [   # the waiting halls above the slips, and the white towers that carry the gangways
    ([(-10391, -9475), (-10378, -9457), (-10356, -9474), (-10370, -9490)], [(-10378, -9457), (-10372.5, -9453), (-10353.5, -9467), (-10359, -9473)]),
    ([(-10345, -9502), (-10327, -9492), (-10312, -9513), (-10329, -9523)], [(-10327, -9490), (-10319.5, -9487), (-10307, -9508), (-10314, -9512.5)]),
    ([(-10319, -9541), (-10302, -9533), (-10292, -9556), (-10310, -9563)], [(-10303, -9533), (-10294, -9531), (-10285, -9551.5), (-10293, -9555.5)]),
    ([(-10312, -9579), (-10286, -9577), (-10279, -9602), (-10307, -9608)], [(-10285, -9577), (-10277, -9576), (-10271, -9598.5), (-10279, -9601)])]
JOINS = [[(-10397, -9484), (-10391, -9475), (-10370, -9490), (-10363, -9504), (-10350, -9506), (-10379, -9525)], [(-10350, -9506), (-10345, -9502), (-10329, -9523), (-10319, -9541), (-10310, -9563), (-10319, -9557)], [(-10349, -9575), (-10319, -9557), (-10310, -9563), (-10312, -9579), (-10337, -9586)]]
BUSES = [((-10518, -9624.5), (-10425, -9580)), ((-10511.5, -9638), (-10418, -9593)), ((-10505, -9651), (-10409.5, -9608)), ((-10498.5, -9664), (-10397, -9621))]   # the middle of each roof's two ends


def deck(x): return float(np.interp(x, [-10530, -10495, -10450, -10410, -10380, -10340], [4.5, 6.5, 9.5, 11.6, 12.3, 12.4]))


def terminal():
    glass, white, dark = W('d9dedf', '4d6470', 'c3cbcd', bay=3.6, floor=5.6, x=(.05, .95), y=(.12, .9), gloss=1, shine=.35), bare('efece2', .15, .6), bare('5b6063'); b = Building('St. George Ferry Terminal', X, Y, 0); at = lambda l: np.subtract(l, (X, Y))
    b.prism(at(HALL), 0, 17.3, glass, False); b.prism(at(HALL), 17.3, 18.5, white)
    for hall, tower in WINGS: b.prism(at(hall), 0, 14.4, glass, False); b.prism(at(hall), 14.4, 15.2, white); b.prism(at(tower), 0, 19.5, white)
    for j in JOINS: b.prism(at(j), 0, 14.6, glass)
    b.prism(at([(-10350, -9600), (-10333, -9588), (-10328, -9600), (-10342, -9610)]), 0, 16.8, glass)   # the way in from the street
    b.beam((-10335 - X, -9606 - Y, 15.2), (-10281 - X, -9620 - Y, 12), (4.6, 3.4), white)   # and the footbridge to the pier beside it

    def roof(a, c, wide, up, thick):
        """A roof from a to c on posts, following the deck."""
        a, c = np.asarray(a, float), np.asarray(c, float); d = (c - a) / np.hypot(*(c - a)); n = np.array([-d[1], d[0]]) * wide / 2; q = [(*(p - (X, Y)), deck(p[0]) + up) for p in (a - n, c - n, c + n, a + n)]; low = [(x, y, z - thick) for x, y, z in q]
        b.face(q, None); [b.face([low[i], low[(i + 1) % 4], q[(i + 1) % 4], q[i]], dark) for i in range(4)]; b.face(low[::-1], dark)
        for t in np.linspace(.04, .96, 9): p = a + (c - a) * t; b.beam((*(p - (X, Y)), deck(p[0]) - .6), (*(p - (X, Y)), deck(p[0]) + up - thick), .35, dark)
    for r in BUSES: roof(*r, 7.6, 4.6, .5)
    roof((-10506, -9602), (-10437, -9563.5), 11.5, 5, .6); roof((-10460, -9464), (-10386, -9514), 6, 5.5, .4)   # the covered way from the houses on the hill, and the lattice over the one from the ball park
    e = at([(-10436.2, -9556.7), (-10418.8, -9545), (-10413.3, -9553.4), (-10430.6, -9564.3)]); b.prism(e, 6, 16.6, glass)
    return b


def buildings():
    out = [terminal()]
    for b in out: b.thrifty = True   # they may share rows of the table of walls, see build.py
    return out
