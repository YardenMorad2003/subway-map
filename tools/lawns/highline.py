"""Lays out the High Line, the park on an old railway above Chelsea, for site/js/highline.js.

usage: python3 tools/lawns/highline.py WORK site/data      (needs numpy, scipy and shapely; WORK is filled by fetch.sh)

site/data/highline.json = {"high": metres above the street, "lines": [[x, y, left, right, posts, ...]]}: a line along the middle, a place every 2 m in steps of 10 cm (the first from the map's middle, each
other from the one before), how far the deck reaches to the left and right of it, and whether posts may stand there, which they do not in a road.
Measured (OpenStreetMap): the outline. Worked out: the middle, and where the roads are free. Made up: the height, the same all along, and in highline.js where the path winds, the beds, plants, benches, rails and posts.
"""
import json
import os
import sys

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import Voronoi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from read import overture, streets

HIGH, STEP = 8.8, 2.


def middle(shape):
    """The line along the middle of a long shape, and its side arms: the longest ways through the points that are as far from one side as from the other."""
    edge = shapely.segmentize(shapely.simplify(shape, .4).exterior, 1.5); v = Voronoi(shapely.get_coordinates(edge)[:-1]); inner = shape.buffer(-1.2); shapely.prepare(inner)
    inside = shapely.contains_xy(inner, v.vertices); r = np.array([p for p in v.ridge_vertices if p[0] >= 0 and p[1] >= 0 and inside[p[0]] and inside[p[1]]]); long = np.hypot(*(v.vertices[r[:, 0]] - v.vertices[r[:, 1]]).T); n = len(v.vertices)
    net = coo_matrix((np.r_[long, long] + 1e-9, (np.r_[r[:, 0], r[:, 1]], np.r_[r[:, 1], r[:, 0]])), (n, n)).tocsr(); used, out = None, []; part = connected_components(net)[1]; nodes = np.nonzero(part == np.bincount(part[r[:, 0]]).argmax())[0]
    while True:
        if used is None: a = nodes[0]; d = dijkstra(net, indices=a)[nodes]; a = nodes[d.argmax()]; d, back = dijkstra(net, indices=a, return_predecessors=True); q = nodes[d[nodes].argmax()]
        else: d, back, _ = dijkstra(net, indices=used, return_predecessors=True, min_only=True); q = nodes[d[nodes].argmax()]
        if d[q] < 45: return out
        way = [q]
        while back[way[-1]] >= 0: way.append(back[way[-1]])
        out.append(shapely.LineString(v.vertices[way])); used = np.array(way) if used is None else np.r_[used, way]


def main(work, site):
    use = overture(work, 'use'); shape = max((g for g, p in zip(use.g, use.p) if p.get('tag_bridge') == 'viaduct' and p['class'] == 'park'), key=lambda g: g.area); shape = shapely.buffer(shapely.buffer(shape, 1.), -1.)
    drive = streets(site).where(lambda k: k == 0); lines = []
    for l in (l for part in shapely.get_parts(shape) if part.area > 400 for l in middle(part)):
        l = shapely.LineString(np.array([shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(max(0, s - 7), min(l.length, s + 7), 9))).mean(0) for s in np.arange(0, l.length + STEP, STEP)]))
        at = shapely.get_coordinates(shapely.line_interpolate_point(l, np.arange(0, l.length, STEP))); way = np.gradient(at, axis=0); way /= np.hypot(*way.T)[:, None]; side = np.c_[-way[:, 1], way[:, 0]]; wide = []
        for s in (1, -1):
            d = shapely.length([min(shapely.get_parts(shapely.intersection(shapely.LineString([p, p + s * n * 16]), shape)), key=lambda g: g.distance(shapely.Point(p)), default=shapely.LineString()) for p, n in zip(at, side)]); d = np.clip(d, 2.2, 13)
            wide.append(np.array([np.median(d[max(0, i - 2):i + 3]) for i in range(len(d))]))
        free = ~drive.near(shapely.points(at), 6); q = np.round(at * 10).astype(int); q = np.r_[q[:1], np.diff(q, axis=0)]; lines.append(np.c_[q, np.round(np.array(wide).T * 10).astype(int), free].ravel().tolist())
    f = site + '/highline.json'; json.dump({'high': HIGH, 'lines': lines}, open(f, 'w'), separators=(',', ':')); print([len(l) // 5 * STEP for l in lines], 'm', os.path.getsize(f) // 1000, 'KB')


if __name__ == '__main__': main(*sys.argv[1:3])
