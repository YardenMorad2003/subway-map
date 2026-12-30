"""Finds the plain houses that are really platforms or bridges of elevated stations and writes tools/icons/platforms.json, outlines which clear.py takes out of site/data.

The city's list of buildings has some platforms as buildings, 4 to 10 m wide and up to 160 m long, and some of the houses that hang under or stand over the tracks. Seen from the street they were houses with walls, windows and shops, standing in the road.
usage: python3 tools/icons/platforms.py site/data      once, when d/ is new; what is on the list already stays on it. Needs numpy, shapely.
"""
import glob
import json
import os
import sys

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../windows', HERE + '/..']
from facts import houses
from tight import unpack

CELL, RAISED, REACH = 2000, 3., 13.   # metres: a square, how high a line must lie, how far from it a platform reaches
SHARE, RULES = .9, ((30., 5.5, 65., 13.), (22., 4.4, 170., 8.))   # so much of it beside the line; and either of these: at least so long, so many times longer than wide, so near a station's middle, its own middle so near the tracks

INTO, ALONG, CROSSED = 2.25, 8., 950.   # or: it reaches higher than so far below the rails, which cross it (or pass within 3 m) for so long, and is no larger than this
# Outlines that no rule finds, each looked up in the city's aerial photo of 2024, by a point inside: the deck of Riverside Drive West near 158th Street; one across highway and railway at 130th Street;
# the ground under Smith-9 Sts station with 9th Street in it; one across both elevated lines at Atlantic Avenue in East New York; two on the closed upper level of Myrtle Avenue station.
ACROSS = [(148, 11891), (-811, 10001), (-3976, -6176), (3987, -6047), (1276, -3661), (1213, -3671)]


def raised(net):
    """The lines that lie high, the ground beside them as shapes, and the middles of all stations."""
    n = np.array(net['nodes'], float).reshape(-1, 3) / 10; line = [shapely.LineString([a[:2], b[:2]]) for s in net['shapes'] for a, b in zip(n[s[1]], n[s[1]][1:]) if min(a[2], b[2]) > RAISED]
    high = np.array([min(a[2], b[2]) for s in net['shapes'] for a, b in zip(n[s[1]], n[s[1]][1:]) if min(a[2], b[2]) > RAISED]); each = shapely.STRtree(line); line = shapely.unary_union(line); return each, high, line, shapely.get_parts(shapely.buffer(line, REACH)), np.array([s[2:4] for s in net['stations']], float) / 10


def platforms(site):
    each, high, line, parts, stops = raised(json.load(open(f'{site}/network.json'))); tree = shapely.STRtree(parts); found = []
    for f in sorted(glob.glob(f'{site}/d/*.json')):
        for k, v in json.load(open(f)).items():
            at = np.array([int(q) * CELL for q in k.split('_')])
            if not tree.query(shapely.box(*at, *(at + CELL))).size and not any((np.array(q) // CELL * CELL == at).all() for q in ACROSS): continue
            facts, rings = houses(np.frombuffer(unpack(v), np.uint8)); rings = [r / 10 + at for r in rings]; shape = shapely.make_valid(np.array([shapely.Polygon(r) if len(r) > 2 else shapely.Point(r[0]) for r in rings], object)); box = shapely.get_coordinates(shapely.oriented_envelope(shape[shapely.area(shape) > 20])).reshape(-1, 5, 2)
            for i, e in zip(np.flatnonzero(shapely.area(shape) > 20), box):
                w, l = sorted((np.hypot(*(e[1] - e[0])), np.hypot(*(e[2] - e[1])))); m = e[:4].mean(0)
                stop = np.hypot(*(stops - m).T).min(); off = shapely.distance(line, shapely.Point(m))
                if shapely.intersects_xy(shape[i], *np.array(ACROSS).T).any(): found.append(np.round(rings[i], 1).tolist()); continue
                rails = each.query(shapely.buffer(shape[i], 3), predicate='intersects'); over = len(rails) and facts['high'][i] > high[rails].min() - INTO and shapely.area(shape[i]) < CROSSED and stop <= 170 and shapely.length(shapely.intersection(shapely.buffer(shape[i], 3), line)) > ALONG
                if not over and not any(l >= long_ and l >= w * slim and stop <= near and off <= mid for long_, slim, near, mid in RULES): continue
                if shapely.area(shapely.intersection(shape[i], shapely.unary_union(parts[tree.query(shape[i])]))) > SHARE * shapely.area(shape[i]): found.append(np.round(rings[i], 1).tolist())
    return found


if __name__ == '__main__':
    out = HERE + '/platforms.json'; old = json.load(open(out)) if os.path.exists(out) else []; new = [r for r in platforms(sys.argv[1]) if r not in old]; json.dump(old + new, open(out, 'w'), separators=(',', ':')); print(len(new), 'platforms and bridges of stations that stood as houses,', len(old), 'known before')
