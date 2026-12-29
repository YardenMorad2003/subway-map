"""St. George on Staten Island: the ferry terminal, which the map did not have at all, the bus platforms behind it, the courthouse of 2015, and two houses that stood there as plain blocks over their whole lots.

staten.json has the outline of the terminal (OpenStreetMap by way of Overture Maps) and the bus deck as site/js/bridge-shapes.js lays it (from bridges.json). Plans of roofs, canopies and steps are read off the city's aerial
photo of 2024, right to about a metre. Heights: 18.5 m for the terminal, the city's for the courthouse and for the tops of the two houses; those of all lower parts, and every wall, are by eye after photographs.
"""
import json
import os

import numpy as np
import shapely

from boroughs import W, bare, brick, largest, panes, piers
from kit import Building

DATA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'staten.json')))
quad = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def terminal():
    """The terminal as rebuilt in 2005: ferry slips in brick from the building before, glass galleries between them, a waiting hall under a flat roof that reaches out on all sides, and a white slatted arch over the way in."""
    b = Building('St. George Ferry Terminal', -10373.4, -9529.4, -25.5); red, slip, glass, clear, rim, dark = W('8a4a39', '3a3d3e', bay=9, floor=7, x=(.44, .56), y=(.3, .55), deep=.3), W('8a4a39', '1b1e20', 'c39a4a', bay=23, floor=15, x=(.16, .84), y=(.02, .6), deep=2.), panes('9aaaa7', '4f6b69', floor=4.2, bay=2.6), panes('b9c1c1', '6d8284', floor=6, bay=2.4), bare('cfd2d1'), bare('6b6f70')
    lot = shapely.Polygon(DATA['terminal']); green = shapely.Polygon([(-92, 8.9), (-104, -53), (-76, -59), (-66, -13)]); b.prism(shapely.get_coordinates(largest(lot.difference(green)))[:-1], 0, 12.8, glass); b.prism(shapely.get_coordinates(largest(lot.intersection(green)))[:-1], 0, 11.5, brick('8d5a49', '3f474c', floor=5.5, bay=5))
    for p in ([(-42.5, 44), (-20, 40), (-13.4, 67.2), (-35.8, 71.4)], [(18.5, 49), (38.5, 36), (46.9, 50.1), (27, 61.8)], [(57, 26), (74, 9.5), (85.1, 20.1), (67.8, 35.2)], [(105, -29), (117.9, -15.9), (103.6, 2.1), (90, -7)]):   # the last one ends at the side of the wing
        k = [2, 2, 2, 1][[(-42.5, 44), (18.5, 49), (57, 26), (105, -29)].index(p[0])]; m = np.mean(p, 0); b.prism([tuple(m + (np.array(q) - m) * 1.012) for q in p], 0, 15, [slip if i == k else red for i in range(4)], False); wide = [tuple(m + (np.array(q) - m) * 1.05) for q in p]; b.prism(wide, 15, 15.6, rim, floor=dark)
    hall = [(-8.5, 0), (41, -32.5), (62, 0), (11.5, 35.5)]; m = np.mean(hall, 0); b.prism([tuple(m + (np.array(q) - m) * .9) for q in hall], 12.8, 18, clear, False); b.prism(hall, 18, 18.6, rim, floor=dark); b.prism([(49.1, -52.1), (59.6, -58.1), (68.4, -43.1), (57.5, -36.5)], 12.8, 16.5, rim)
    slats, white = W('e4e6e6', '8b959b', bay=1.1, floor=3, x=(.3, .9), y=(.06, .94), gloss=.1, vary=0.), bare('e4e6e6'); t = np.linspace(0, 1, 13); x, y, z = -112 + 97 * t, 20 + 10 * np.sin(np.pi * t) - 11 * t, 14.6 + 9.4 * np.sin(np.pi * t) ** .8   # GUESS: how high the arch rises
    low = np.c_[x, y - 3, z]; high = np.c_[x, y + 3, z + 1.2]
    for i in range(12): b.face([low[i], low[i + 1], high[i + 1], high[i]], slats); b.face([high[i], high[i + 1], low[i + 1], low[i]], slats)
    for i in (2, 4, 6, 8, 10): b.beam((x[i], y[i] - 6, 12.8), (x[i], y[i] - 1, z[i] + .1), .55, white)
    return b


def platforms():
    """The bus ramps between the terminal and Richmond Terrace: the deck as the bridges' file has it, with the photo on it, and the long canopies, dark over the platforms and light at their ends. On the flat map the deck climbs from the street to the terminal, and the canopies with it."""
    b = Building('St. George bus platforms', -10450, -9640, 0); p = np.array(DATA['deck']); tri = np.reshape(DATA['triangles'], (-1, 3)); edge, post = bare('5c5f61'), bare('8d9292')
    for t in tri: b.face(p[t] + (0, 0, .07), None)
    def high(x, y):
        for t in tri:
            a, c, d = p[t]; m = np.array([c[:2] - a[:2], d[:2] - a[:2]]).T
            if abs(np.linalg.det(m)) > 1e-6:
                u, v = np.linalg.solve(m, np.array([x, y]) - a[:2])
                if min(u, v, 1 - u - v) > -1e-6: return a[2] + u * (c[2] - a[2]) + v * (d[2] - a[2])
        return 0.
    def canopy(c, up=4.3, thick=.45, posts=5):
        """c: lower left, lower right, upper right, upper left; the two ends each lie level."""
        c = np.array(c, float); ends = [high(*(c[0] + c[3]) / 2) + up, high(*(c[1] + c[2]) / 2) + up]; mid = (c[0] + c[3]) / 2, (c[1] + c[2]) / 2
        ends[0] += max(0, max(high(*(mid[0] * (1 - s) + mid[1] * s)) + up - .8 - ends[0] * (1 - s) - ends[1] * s for s in (.25, .5, .75))); z = [ends[0], ends[1], ends[1], ends[0]]; top = np.c_[c, z]; low = top - (0, 0, thick)
        b.face(top, None); b.face(low[::-1], edge)
        for i in range(4): j = (i + 1) % 4; b.face([low[i], low[j], top[j], top[i]], edge)
        for s in np.linspace(.06, .94, posts): q = mid[0] * (1 - s) + mid[1] * s; b.beam((*q, high(*q)), (*q, ends[0] * (1 - s) + ends[1] * s - thick), .4, post)
    for dark, light in (([(-65.6, 5.6), (30, 55.6), (26, 61.6), (-69, 15)], [(30, 55.6), (57, 70), (51, 75), (26.6, 62)]), ([(-59.6, -6.8), (40, 41), (36, 47.6), (-64, 2)], [(40, 41), (65, 55), (60, 60), (36, 48)]),
                        ([(-53, -20.4), (48.6, 26), (44.4, 34), (-57.6, -12)], [(49, 26), (74, 40), (69, 46), (45, 34)]), ([(-47, -33), (58, 11), (55, 19.4), (-51.4, -24)], [(58, 11), (81, 22), (77, 30), (55, 19.4)])): canopy(dark, posts=7); canopy(light, 4.1, .35, 3)
    canopy([(-56, 30.4), (18, 75.6), (10, 81), (-60, 37)], 4.6, posts=6); canopy([(18, 75.6), (37, 89), (29, 100), (10, 87)], 5.2, posts=2); canopy([(38, 89), (54, 100), (50, 107), (33, 97)], 5, posts=2); return b


def courthouse():
    """Ennead's courthouse of 2015: courtrooms as copper boxes on top of a glass front, a tower of limestone before it, a glass hall with a planted roof towards the street."""
    b = Building('Staten Island Courthouse', -10751.5, -9907, -79.2); lime, glass, lobby, copper, back = bare('c9bca4'), panes('a9b0ab', '5d7471', floor=4.3, bay=1.6), panes('8c5a42', '46555a', floor=6, bay=3.2, y=(.06, .8)), bare('b4603c', .35), W('c3b69f', '4b565c', bay=5.2, floor=4.3, x=(.2, .8), y=(.3, .78), deep=.4)
    b.prism([(-41, 9), (33, 9), (33, 2), (40.5, 3), (41, 30), (34, 32.5), (28, 32), (-4, 27.5), (-5, 25), (-41, 21)], 0, 14, lobby); b.prism(quad(33.8, -27, 42, -14), 0, 9.2, back); b.prism(quad(-44, -27, 34, -18.5), 0, 13.7, back)
    b.prism([(-44, -18.5), (32, -18.5), (32, 9.5), (-40, 9.5), (-40, 4), (-44, 4)], 0, 30.7, lambda d: back if 180 < d < 350 or d < 10 or d > 350 else glass); b.prism(quad(31.9, 1, 34, 10.2), 0, 31.5, copper); b.prism(quad(-26, -12, 21, 2.5), 30.7, 40.6, lime)
    for x0, x1, z in ((-37.5, -26.5, 36), (-18, -6.5, 41.3), (1, 13, 41.3), (20.5, 32.2, 41.3)): b.prism(quad(x0, -12.4, x1, 6), 30.7, z, copper)
    b.prism(quad(-26.8, 9, -18, 15), 0, 38, lime); return b


def houses():
    """Lighthouse Point (2025) by the ferry, and The Pearl (2024) in Stapleton."""
    a = Building('Lighthouse Point (5 Bay Street)', -10553.8, -9831.8, -33.2); coal, green, roof, brick, pale = W('64666a', '2c3338', bay=5.2, floor=3.15, x=(.03, .8), y=(.3, .97), sill='8f9294', deep=.15, vary=.7), panes('6f7d7d', '3d5254', floor=4, bay=1.8), bare('3c3a3a'), W('7d4a3a', '3a4247', bay=3.4, floor=3.6, x=(.32, .68), y=(.25, .75), deep=.3), W('c5c1b8', '4a5156', bay=6, floor=3.4, x=(.04, .96), y=(.42, .85), deep=.8)
    high = [(-36, -24.5), (.3, -1.7), (-5.2, 16.3), (-35.6, -3), (-32, -9.5), (-41, -15.8)]; high[2] = (-9, 13.6); a.prism([(-47, -38), (0, -8), (.5, 0), (-2, 9), (-25, 56), (-32, 52), (-45, 25), (-49, 0)], 0, 15.5, green); a.prism(high, 15.5, 47, coal); a.prism([(-29, -6.5), (-24.5, -13.5), (-6, -2), (-10.5, 5)], 47, 52.7, roof)
    a.prism([(25.8, 2.6), (30, -20), (44.7, -40), (56, -23), (39.5, 13.7)], 0, 7.5, pale); a.prism([(13, 13), (23, 4), (36, 10), (29, 22)], 0, 7, brick)
    p = Building('The Pearl (475 Bay Street)', -10656, -11072.5, -12.8); white, tan, umber = piers('d3cec3', '39434b', '7d7a74', floor=3.1, bay=3.4, x=(.3, .74), y=(.06, .94), deep=.35), W('a78a66', '4a5359', bay=3.6, floor=3.1, x=(.2, .8), y=(.2, .84), deep=.3), W('6d5443', '4a5359', bay=3.6, floor=3.1, x=(.2, .8), y=(.2, .84), deep=.3)
    p.prism([(-32.5, -20), (-29, -27), (-15.5, -27), (-15.5, -11), (-25, -11), (-25, 18), (-4.5, 18), (-4.5, 26), (-32.5, 26)], 0, 22, white); p.prism(quad(-25, -11, -15.5, 18), 0, 40, umber); p.prism(quad(-15.5, 1, 21.5, 17.5), 0, 40, white); p.prism(quad(21.5, -11, 38, 17.3), 0, 40, tan); p.prism(quad(21.5, -27, 38, -11), 0, 22, white)
    p.prism(quad(-15.5, -27, -9, 1), 0, 5, white); p.prism(quad(-15.4, 9.5, -6, 17.4), 40, 43.9, white); p.prism(quad(22, 1, 28, 11), 40, 43, umber); return [a, p]


def buildings(): return [terminal(), platforms(), courthouse()] + houses()
