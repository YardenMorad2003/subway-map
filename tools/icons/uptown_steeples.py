"""Small churches of Harlem, Washington Heights and the Bronx whose towers, steeples and domes the map lacked, because the city's 3-D model leaves them out.

SHAPES says where each part of a church stands, read off a picture of the city's laser scan of 2017 in the church's own axes (metres from the middle of its outline):
  g  gabled roof on (x0, y0, x1, y1), ridge along x or y          v  the same with a break half way up
  h  hipped roof                                                  f  level roof, on a rectangle or on corners
  t  tower: middle, width, sides, top (s spire, d dome, f level)  c  round roof: middle, radii from the eaves to the top
  l  roof in steps: rectangles from the eaves to the top          m  curved roof: rows of points, each with the height that the scan has there
How high they are is measured by `python3 uptown_steeples.py SCAN_DIR` and stands in uptown-steeples.json: the ground, then the heights of each part. The scan can miss the thin tip of a spire, so real ones may be a little higher; one height is by eye from its shadow (a seventh value).
Walls and windows are guesses, roofs have the city's photo of 2024.
"""
import json
import os
import sys

import numpy as np
import shapely

from kit import circle, rect
from uptown_campus import LOTS, hip, lot, solid
from uptown_kit import across
from uptown_landmarks import of
from uptown_quads import sloped
from uptown_roofs import vault
from uptown_spires import SLATE, pitch

FILE = f'{os.path.dirname(os.path.abspath(__file__))}/uptown-steeples.json'; COPPER = '7f9a86'
SHAPES = {   # building number: name, wall, color of steep roofs, parts
    2013260: ('Church at 980 East 180th Street', 'gray', SLATE, [('g', (-5.5, -12, 6.5, 15), 'y'), ('g', (-10.5, -7, 11.5, 4), 'x'), ('f', (-13, -14, -5, -7)), ('f', (6, -13.4, 13.6, -7)), ('f', (6.5, 4, 8, 15)), ('t', -8.8, 11.2, 6.4, 4, 'f')]),
    2086832: ('Church at 2860 Sedgwick Avenue', 'gray', SLATE, [('g', (-23, -9, 20, 9), 'x'), ('f', (19.5, -6, 24, 7)), ('t', -20.4, -.4, 4.6, 4, 's')]),
    2001407: ('Church at 422 East 156th Street', 'red', SLATE, [('g', (-7, -9, 8, 16), 'y'), ('f', (-11, -14, -3, -9)), ('f', (4, -14, 8, -9)), ('g', (-3, -14, 4, -9), 'y'), ('t', .8, 13.4, 5.4, 8, 'd')]),
    1060723: ('Church at 116 Edgecombe Avenue', 'red', '7a4a3e', [('g', (-12.4, -9, 10, 9), 'x'), ('g', (-10, -9, 10, 9), 'y'), ('f', (10, -11, 12.6, 9)), ('f', (-12.4, -11, -7.4, -6)), ('t', -9.6, 6.2, 5.2, 4, 's'), ('t', 0, -.8, 2, 8, 's')]),
    2009619: ('Church at 1343 Fulton Avenue', 'brown', SLATE, [('g', (-12, -6.4, 15, 6.5), 'x'), ('g', (-10.6, -6.8, -3.4, 6.7), 'y'), ('f', (-17, -2, -12, 6.5)), ('t', 13, -7, 4, 8, 's')]),
    1053677: ('Church at 360 Lenox Avenue', 'buff', SLATE, [('f', (-11.4, -4.8, 11.4, 4.8)), ('t', -7.7, -2.4, 4.8, 4, 's')]),
    2110810: ('Church at 1711 Haight Avenue', 'gray', SLATE, [('g', (-21, -9.4, 23, 6), 'x'), ('g', (-13, -10, -5.4, 10), 'y'), ('g', (16, -10, 23.2, 7), 'y'), ('f', (-20, 6, -10, 14)), ('t', 20, -1.8, 7, 4, 's')]),
    2006036: ('Church at 978 East 167th Street', 'buff', SLATE, [('g', (-5.4, -14.6, 5.4, 17), 'y'), ('f', (-10.4, -14.6, -5.4, 17)), ('f', (5.4, -14.6, 10.4, 17)), ('f', (-10.4, -19, 10.4, -14.6)), ('t', -9, 18.9, 5, 4, 's'), ('t', 8.3, 18.9, 5, 4, 's')]),
    2001605: ('Church at 1201 Washington Avenue', 'red', SLATE, [('g', (-6, -8, 20, 8.6), 'x'), ('f', (-16.4, -14, -6, 14.4)), ('f', (20, -1.4, 26, 2)), ('t', 21.4, .2, 4.4, 4, 's')]),
    2087411: ('Church at 3049 East Tremont Avenue', 'gray', SLATE, [('g', (1, -20, 12.6, 4), 'y'), ('f', (1, 4, 12.6, 14)), ('g', (-17, -4, -4.6, 14), 'y'), ('f', (-4.6, 0, 1, 14)), ('t', -.3, -20, 4.4, 4, 's')]),
    2057529: ('Church at 3749 White Plains Road', 'gray', SLATE, [('f', [(-19, -12), (0, -12), (0, 12), (-13, 12), (-19, 6)]), ('g', (0, -9.6, 19, 9.6), 'x'), ('g', (1.4, -10, 11, 10), 'y'), ('t', 16, 7.6, 5.2, 4, 'f')]),
    2097792: ('Church at 765 Co-op City Boulevard', 'brown', SLATE, [('l', [(-3, -12, 18.4, 8), (1.6, -8.4, 13.4, 3.4), (4.6, -5, 10.4, -.4), (7, -3, 8, -2)]), ('f', [(-23, -6), (-5.4, -6), (-5.4, 12), (-14, 12), (-14, 8), (-17, 8), (-17, 2), (-23, 2)]), ('f', (-11, -12, -3, -6)), ('f', (-5.4, -6, -3, 11))]),
    1084159: ('Church at 341 Convent Avenue', 'gray', SLATE, [('f', (-15, -5.6, 7.6, 3.6)), ('f', (-15, 3.6, -5.6, 6)), ('f', (7.6, -5.6, 15, 6)), ('t', 12.8, 3.4, 5, 4, 'f')]),
    2043532: ('Church at 1856 Hunt Avenue', 'red', SLATE, [('g', (-11.4, 5.6, 6.4, 15), 'x'), ('g', (-12.4, -12, 13, -3.4), 'x'), ('f', (2.6, -3.4, 10, 5.6)), ('t', -9.4, 9.6, 4, 4, 's')]),
    2064836: ('Church at 3920 Paulding Avenue', 'red', SLATE, [('g', (-10.6, .6, 11.4, 15.6), 'x'), ('f', (-10.6, -15.6, 11.4, .6)), ('t', -9.4, 7.8, 4.4, 10, 'd'), ('t', -8.4, -13.6, 4.4, 4, 's')]),
    1060605: ('Church at 43 Macombs Place', 'red', SLATE, [('g', (-9, -21.6, 2.4, 15), 'y'), ('g', (-3, 3.4, 15, 14.6), 'x'), ('t', .4, -19.2, 4.2, 4, 's')]),
    2100403: ('Church at 596 City Island Avenue', 'white', SLATE, [('g', (-7.6, -15.6, 7.4, 15.8), 'y'), ('t', 6, -14.4, 3.8, 4, 's')]),
    2003650: ('Church at 606 East 141st Street', 'red', SLATE, [('g', (-7, -12, 7.6, 11.4), 'y'), ('t', -6, 9.2, 4.6, 4, 'f')]),
    1064384: ('Church at 729 West 181st Street', 'gray', SLATE, [('g', (-2, -17.6, 17, -4), 'x'), ('g', (3.6, -18, 12.4, -3.6), 'y'), ('g', (-20, -1, 9, 10), 'x'), ('g', (-13.6, -4, -6.6, 13), 'y'), ('f', (9, -4, 16.6, 23)), ('f', (-16, -17.6, -2, -3.6)), ('f', (-6.6, 10, 9, 14.6))]),
    2001431: ('Church at 746 Elton Avenue', 'red', SLATE, [('g', (-10, -6.4, 9.6, 6.4), 'x'), ('t', -6.8, -.2, 3.6, 8, 'd')]),
    2058578: ('Church at 821 East 220th Street', 'gray', SLATE, [('g', (-6.2, -13.6, 6.6, 13.4), 'y'), ('t', -4.7, 11.6, 3.6, 4, 's')]),
    1062894: ('Saint Rose of Lima Church', 'gray', '6f7f78', [('g', (-2.4, -15.4, 11, 17), 'y'), ('g', (-10.6, -12.4, 18.4, 1), 'x'), ('f', (-7.4, 1, -2.4, 17)), ('f', (11, 1, 15, 17)), ('f', (-18.6, -4.6, -11, 16)), ('f', (-18.6, -15.4, -10.6, -10)), ('f', (-10.6, -15.4, -2.4, -12.4)), ('f', (11, -15.4, 18.4, -12.4)), ('t', 4.3, -6.2, 2.8, 8, 's')]),
    2007897: ('Church at 1800 Grand Concourse', 'buff', SLATE, [('f', [(1, 12), (-6.5, 4), (-4.4, -4), (1, -8), (12.6, -7), (13, 6), (7, 11)]), ('c', 4.2, .8, [7.6, 5, 2.4, .4]), ('f', [(-17, -8), (-4.4, -8), (-4.4, -4), (-6.5, 3), (-12, 2), (-17, -4)]), ('t', -2, 6, 4.4, 8, 'f')]),
    2010446: ('Church at 1281 Chisholm Street', 'brown', '6d5444', [('g', (-14, -5.6, 4.6, 5.6), 'x'), ('f', (4.6, -5.6, 16, 5)), ('t', -13.4, 5, 4, 4, 's')]),
    2000490: ('Church at 413 East 143rd Street', 'buff', SLATE, [('v', (-10.4, -14.8, 10.4, 15), 'y'), ('t', -8.4, -12.6, 4.4, 4, 's'), ('t', 8.8, -12.6, 4.4, 4, 's'), ('t', 1, 2.2, 5.4, 4, 's')]),
    1081377: ('Saint Ambrose Episcopal Church', 'gray', SLATE, [('g', (-8.4, -17, .8, 14), 'y'), ('g', (-13.6, 1.4, 5.2, 10.4), 'x'), ('f', (-13.6, -17, -8.4, 1.4)), ('f', (.8, -17, 5, 1.4)), ('f', (-13.6, 10.4, -8.4, 14)), ('f', (5.2, -6.6, 16, 14)), ('t', -11.2, -14.6, 4.6, 4, 's')]),
    2026253: ('Church at 1235 Olmstead Avenue', 'red', SLATE, [('h', (-16.6, -10.6, 18, 10.2)), ('t', .8, -8.4, 2.6, 4, 's', 31)]),
    2086849: ('Saint Philip Neri Church', 'gray', SLATE, [('g', (-20, -7.8, 31, 8), 'x'), ('g', (-10, -15, -1, 15), 'y'), ('f', (-20, 8, -10, 15)), ('f', (-20, -15, -10, -7.8)), ('f', (-26, -7.6, -20, 7))]),
    2020480: ('Church at 329 Bolton Avenue', 'red', SLATE, [('g', (-5.6, -5, 13, 8), 'x'), ('f', (-16, -7, -5.6, 0)), ('t', 11.4, 1.2, 3.8, 4, 's')]),
    2004684: ("Saint Anselm's Church and school", 'red', '6f8a80', [('f', (-19, 1, 23, 19)), ('f', [(6, 19), (23, 19), (23, 48), (9, 48)]), ('f', [(-33, -27), (-25, -30), (16, -30), (18, -23), (21, -23), (21, -11), (18, -11), (18, 1), (-19, 1), (-19, -2), (-33, -6)]), ('c', -13.6, -17.2, [8.6, 6.8, 3.6, .5], 180), ('c', 7.6, -17.2, [8.6, 6.8, 3.6, .5], 0), ('c', -3, -17.2, [9, 7.4, 5, 2.6, .5])]),
    2115483: ('Church at 211 East Kingsbridge Road', 'buff', SLATE, [('f', [(-30, 20), (-27, -2), (16, -21), (26, -20), (28, -15), (29, -9), (22, 10), (-9, 11), (-11, 23)]), ('q', [(-13.6, 1.6), (22.6, -22.8), (30, -12.6), (-6.4, 12.6)])]),
    2007277: ('Church at 1358 Morris Avenue', 'red', SLATE, [('f', (-13, 1, 11.6, 17)), ('f', (-13, -16.6, 12, 1)), ('f', (12, -14, 15, -1)), ('t', 4.2, -7.6, 5.2, 8, 's')]),
    2124083: ('Bronx Zoo, house with the round end', 'brown', SLATE, [('g', (-4, -2, 17, 6), 'x'), ('f', (-3, -10, 4.6, -2)), ('c', -9.2, 1.2, [6.6, 4, 1.8, .3])]),
    2062368: ('Church at 2950 Eastchester Road', 'white', SLATE, [('m', [[(-18.4, -4), (-18.4, 3.5), (-18.4, 11)], [(-7, -4), (-7, 3.5), (-7, 11)], [(.8, -4), (.8, 3.5), (.8, 11)], [(8, -4), (8, 3.5), (8, 11)], [(18.6, -4), (18.6, 3.5), (18.6, 11)]]), ('m', [[(-6.6, 11), (.8, 11), (7.4, 11)], [(-6.6, 19), (.8, 19), (7.4, 19)]]), ('m', [[(-7, -17), (.8, -17), (8, -17)], [(-7, -4), (.8, -4), (8, -4)]]),
              ('f', (-24, -2, -18.4, 9)), ('f', (18.6, -1, 25, 8)), ('f', (-6, -24, 6, -17)), ('t', .8, 3.5, 2.2, 4, 's')]),
    2001911: ('Church at 834 Concourse Village East', 'red', SLATE, [('g', (-13, -5, 11.4, 7), 'x'), ('g', (-1, -9, 9.4, .6), 'y'), ('t', -10, .5, 3, 4, 's')]),
    2094709: ('Church at 2703 Reservoir Avenue', 'brown', SLATE, [('g', (-7, -6, 12.4, 6), 'x'), ('f', (-15, -4, -7, 4)), ('t', 10.8, -.4, 3.2, 4, 's')]),
    2100434: ('Hall with a light tower, Fort Schuyler', 'gray', SLATE, [('h', (-12.4, -5, 11, 9.6)), ('f', (11, -4, 22, 9)), ('f', (-23, -16, -12.4, -3)), ('t', 0, -7.2, 4.4, 4, 'd')]),
    2043514: ('Church at 1801 Holland Avenue', 'buff', '8a5647', [('g', (-7.6, -18, 9, 15), 'y'), ('g', (-4.4, 15, 6.2, 22), 'y'), ('f', (-10, 15.6, -4.4, 22)), ('f', (6.2, 15.6, 12, 22)), ('f', (-10, -22, 11, -18)), ('f', (-18, -13, -8, -10)), ('t', 1, -20, 5.4, 4, 'f')]),
    2018139: ("Saint Brendan's Church", 'buff', '8d8a84', [('m', [[(-3, 19.6), (8, 19.8), (18, 19.4)], [(-5.6, 9), (7.4, 10), (20, 12)], [(-8.4, -2), (3.4, -2), (16.6, -2)], [(-10.4, -9), (1.4, -9), (14.6, -9)], [(-9.8, -14), (.6, -14), (13.2, -14)], [(-5.4, -18.4), (4, -17.8), (12.2, -17)]]), ('f', [(0, 20), (17, 20), (21.6, 29), (19.6, 34), (15, 34.6), (10, 28), (1, 26)]), ('f', [(-23, -30), (-4, -27), (-5, -19), (-10.4, -12), (-14, -7), (-26, -9)])]),
    2047231: ('Saint Theresa Church, Pelham Bay', 'buff', SLATE, [('g', (-10, -20, 15, 4.4), 'x'), ('f', (-10, 4.4, 15, 18.6)), ('f', (-4.4, 6, 9.6, 19.6)), ('f', (-22, -5.6, -10, 5)), ('t', 3, -21.8, 3.4, 4, 's')])}


def corners(r):
    return [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])] if np.ndim(r[0]) == 0 else [tuple(p) for p in r]


def measure(scan):
    """Reads the heights off the scan (tools/shapes/scan_tops.py) and writes them down, in metres above the sea."""
    os.environ['SCAN'] = scan; import scan_tops; from concurrent.futures import ThreadPoolExecutor; from scipy import ndimage; out = {}; pool = ThreadPoolExecutor(12)
    for n, (name, _, _, parts) in SHAPES.items():
        b = lot(name, n); R = np.abs(b.lot).max() + 10; w = int(4 * R); L = scan_tops.heights(pool, b.x - R, b.y - R, w, w); L = np.where(L < -90, ndimage.grey_dilation(L, 3), L); k = (np.arange(w) + .5) * .5 - R; a = np.radians(across(shapely.Polygon(LOTS[str(n)])))
        U, V = (q.ravel() for q in np.meshgrid(k, k)); at = lambda u, v: ndimage.map_coordinates(L, [(u * np.sin(a) + v * np.cos(a) + R) / .5 - .5, (u * np.cos(a) - v * np.sin(a) + R) / .5 - .5], order=0, cval=-99); Z = at(U, V); ok = Z > -90; O = shapely.Polygon(b.lot)
        inside = lambda p, d=0.: ok & shapely.contains_xy(shapely.Polygon(p).buffer(d), U, V); ring = ok & shapely.contains_xy(O.buffer(8).difference(O.buffer(2)), U, V); g = float(np.percentile(Z[ring], 20)); towers = np.zeros(len(U), bool); spot = lambda u, v, r=.9: float(np.median(Z[ok & (np.hypot(U - u, V - v) < r)]))
        for q in parts:
            if q[0] == 't': towers |= np.maximum(abs(U - q[1]), abs(V - q[2])) < q[3] / 2 + .8
        over = np.zeros(len(U), bool)   # what stands on a level roof doesn't count for its height
        for q in parts: over |= np.hypot(U - q[1], V - q[2]) < q[3][0] + .6 if q[0] == 'c' else shapely.contains_xy(shapely.Polygon(q[1]).buffer(.6), U, V) if q[0] == 'q' else False
        got = []
        for q in parts:
            if q[0] in 'gvhq':
                p = corners(q[1]); m = inside(p, -.6) & ~towers; c = np.array(p, float); u = (c[1] - c[0]) / np.hypot(*(c[1] - c[0])); s, t = (U - c[0, 0]) * u[0] + (V - c[0, 1]) * u[1], -(U - c[0, 0]) * u[1] + (V - c[0, 1]) * u[0]; W, D = np.hypot(*(c[1] - c[0])), np.hypot(*(c[3] - c[0]))
                e = np.minimum(t, D - t) if q[0] == 'q' or q[-1] == 'x' else np.minimum(s, W - s) if q[-1] == 'y' else np.minimum.reduce([t, D - t, s, W - s]); half = (D if q[0] == 'q' or q[-1] == 'x' else W if q[-1] == 'y' else min(W, D)) / 2; B = np.linspace(.6, half, 9); x = (B[1:] + B[:-1]) / 2
                y = np.array([np.median(Z[m & (e >= i) & (e <= j)]) if (m & (e >= i) & (e <= j)).any() else np.nan for i, j in zip(B, B[1:])]); f = ~np.isnan(y); x, y = x[f], y[f]
                if q[0] == 'v': got.append([round(float(np.interp(v, x, y)), 1) for v in (.6, half / 2, half)])
                else: f = np.polyfit(x, y, 1); f = np.polyfit(*[v[abs(np.polyval(f, x) - y) < 1.2] for v in (x, y)], 1) if (abs(np.polyval(f, x) - y) < 1.2).sum() > 3 else f; got.append([round(float(np.polyval(f, v)), 1) for v in (0, half)])
            elif q[0] == 'f': m = inside(corners(q[1]), -.7) & ~towers & ~over; m = m if m.any() else inside(corners(q[1])); got.append([round(float(np.median(Z[m])), 1)])
            elif q[0] == 't': m = ok & (np.maximum(abs(U - q[1]), abs(V - q[2])) < q[3] / 2 - .2); got.append([round(float(np.percentile(Z[m], v)), 1) for v in ((55,) if q[5] == 'f' else (25, 99))])
            elif q[0] == 'c': d = np.radians(np.arange(0, 360, 15)); d = d if len(q) < 5 else np.radians(q[4] + np.arange(-75, 90, 15)); got.append([round(float(np.median([spot(q[1] + r * np.cos(i), q[2] + r * np.sin(i), .6) for i in d])), 1) for r in q[3]])
            elif q[0] == 'l': got.append([round(float(np.median([spot(*np.add(np.multiply(i, 1 - s), np.multiply(j, s)), .6) for i, j in zip(corners(r), corners(r)[1:] + corners(r)[:1]) for s in (.25, .5, .75)])), 1) for r in q[1]])
            elif q[0] == 'm': c = np.mean([p for r in q[1] for p in r], 0); got.append([[round(spot(*np.add(p, np.subtract(c, p) * min(.9 / max(np.hypot(*np.subtract(c, p)), 1), .5))), 1) for p in r] for r in q[1]])
        out[n] = [round(g, 1), *got]
    open(FILE, 'w').write('{\n' + ',\n'.join(f'"{n}": {json.dumps(v)}' for n, v in out.items()) + '\n}\n'); print(len(out), 'measured')


def church(n, heights):
    name, kind, color, parts = SHAPES[n]; b = lot(name, n); w, t, s = of(kind, True); g = heights[0]; steep = solid(color)
    for q, z in zip(parts, heights[1:]):
        if q[0] == 'm':
            M = [[(*p, v - g) for p, v in zip(r, k)] for r, k in zip(q[1], z)]; ccw = lambda f: f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[2] > 0 else f[::-1]
            for i, j in zip(M, M[1:]):
                for k in range(len(i) - 1): a, c, d, e = i[k], i[k + 1], j[k + 1], j[k]; [b.face(ccw(f), None) for f in ((a, c, d), (a, d, e))]
            rim = M[0] + [r[-1] for r in M[1:-1]] + M[-1][::-1] + [r[0] for r in M[1:-1]][::-1]; rim = rim if shapely.Polygon([p[:2] for p in rim]).exterior.is_ccw else rim[::-1]
            for p, r in zip(rim, rim[1:] + rim[:1]): b.face([(*p[:2], 0), (*r[:2], 0), r, p], w)
            continue
        z = [v - g for v in z]
        if q[0] == 'f': b.prism(corners(q[1]), 0, max(z[0], 2.4), w)
        elif q[0] == 'g': pitch(b, q[1], min(z[0], z[1] - .2), z[1], w, q[2], color)
        elif q[0] == 'v': r = q[1]; half = (r[2] - r[0] if q[2] == 'y' else r[3] - r[1]) / 2; vault(b, r, [(half, z[0]), (half / 2, z[1]), (0, z[2])], 0, w, color, q[2])
        elif q[0] == 'h': b.prism(corners(q[1]), 0, z[0], w, False); hip(b, q[1], z[0], z[1], None)
        elif q[0] == 'q': from uptown_listed import ridged; ridged(b, q[1], z[0], z[1], w)
        elif q[0] == 'l':
            b.prism(corners(q[1][0]), 0, z[0], w, False)
            for i, j, y0, y1 in zip(q[1], q[1][1:], z, z[1:]): i, j = corners(i), corners(j); [b.face([(*i[k], y0), (*i[k - 3], y0), (*j[k - 3], y1), (*j[k], y1)], steep if y1 - y0 > .72 * abs(i[0][0] - j[0][0]) else None) for k in range(4)]
            b.face([(*p, z[-1]) for p in corners(q[1][-1])], steep)
        elif q[0] == 'c': b.prism(circle(q[1], q[2], q[3][0], 16), 0, z[0], w, False); b.loft([(max(v, z[0] + .05 * i), circle(q[1], q[2], r, 16)) for i, (r, v) in enumerate(zip(q[3], np.maximum.accumulate(z)))], steep)
        elif q[0] == 't':
            _, x, y, d, sides, top = q[:6]; at = (lambda k, x=x, y=y, d=d: rect(x, y, d * k, d * k, 0)) if sides == 4 else (lambda k, x=x, y=y, d=d, sides=sides: circle(x, y, d * k / 2, sides)); lo, hi = z[0], q[6] - g if len(q) > 6 else z[-1]
            if top == 'f': b.prism(at(1), 0, lo, w); b.prism(at(1.08), lo - .9, lo - .2, s)
            else:
                hi = max(hi, lo + 1.6); lo = max(lo, hi - .9 * d) if top == 'd' else lo; b.prism(at(1), 0, lo, w); b.prism(at(1.1), lo - .5, lo, s, False)
                b.loft([(lo, at(1.06)), (hi, at(.05))] if top == 's' else [(lo + (hi - lo) * v, at(k)) for v, k in ((0, 1.02), (.45, .92), (.8, .58), (1, .06))], solid(COPPER) if top == 'd' else steep)
    return b


def buildings():
    H = json.load(open(FILE)); return [church(n, H[str(n)]) for n in SHAPES]


if __name__ == '__main__': measure(sys.argv[1])
