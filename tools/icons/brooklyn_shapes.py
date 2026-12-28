"""Cuts the buildings of brooklyn.py out of the city's 3-D model of 2014 and writes brooklyn.json. Only needed when buildings are added; build.py reads the file.

usage: PHOTO_WORK=... python3 tools/icons/brooklyn_shapes.py $(cut -d' ' -f1 LIST)     LIST has a building number (BIN) in each line; needs shapes/ (model.py), foot.pkl (footprints.py) and raw/pluto.csv (tools/photo/fetch.sh) there, and numpy shapely pandas

For every face it says what it is: 0 level, 1 a wall that looks onto a street or open ground, 2 one that looks onto a yard, 3 one on the edge of the lot, with a neighbour against its lower part (such walls have hardly a window),
4 a slope, 5 the wall of a stair house, a tank house or a machine floor. Measured: all shapes, heights and distances. Newer buildings that the model lacks are their outline of today, drawn up to the height the city gives.
A row of the list: number, middle, [turn, height of the main roof, storeys after the tax records or 0], how many faces.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import shapely

import kit
from fold import folded
from uptown_kit import simpler

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'brooklyn.json'); YARD = 14.   # metres to the next house from which a wall counts as looking onto a street


def newell(p): return np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2


def turn_of(g):
    """How far the longest walls are turned, within 45 degrees of east."""
    d = np.diff(np.array(g.exterior.coords)[:, :2], axis=0); a = np.arctan2(d[:, 1], d[:, 0]); return float(np.degrees(np.angle((np.hypot(*d.T) * np.exp(4j * a)).sum())) / 4)


def drawn_up(g, high):
    p = kit.ccw(np.array(shapely.simplify(g, .3).exterior.coords)[:-1]); q = np.roll(p, -1, 0); g = shapely.Polygon(p)
    return [np.array([(*a, 0), (*b, 0), (*b, high), (*a, high)]) for a, b in zip(p, q)] + [np.c_[np.array(t.exterior.coords)[:3], [high] * 3] for t in shapely.get_parts(shapely.constrained_delaunay_triangles(g))]


def cut(bin_, F, G, tree, by):
    faces, g, _ = kit.Model.read(bin_); g = max(shapely.get_parts(g), key=lambda q: q.area); i = by[bin_]; high = float(F.high.values[i])
    if not faces: faces = drawn_up(g, high)
    turn = turn_of(g); a = np.radians(turn); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); count = lambda l: sum(len(p) - 2 for p in l)
    faces = [p for p in faces if len(p) > 2 and p[:, 2].max() > .3 and np.linalg.norm(newell(p)) > .4]
    if count(faces) > 330: faces = simpler(faces, turn=turn, tol=.8, small=9., gap=1.2)
    if count(faces) > 520: faces = simpler(faces, turn=turn, tol=1.4, small=25., gap=2.)
    mid = np.array(shapely.minimum_rotated_rectangle(g).centroid.coords[0]).round(1); level, out = [], []
    for p in faces:
        n = newell(p); s = np.linalg.norm(n)
        if abs(n[2]) > .5 * s: level.append((p[:, 2].min(), shapely.make_valid(shapely.Polygon(p[:, :2]))))
    z = np.array([v[0] for v in level]); size = np.array([v[1].area for v in level]); main = max(set(z.round()), key=lambda h: size[np.abs(z - h) < 1.2].sum() * (h if h > .3 * z.max() else 0)); main = float(np.median(z[np.abs(z - main) < 1.2]))
    solid = [shapely.STRtree([v[1] for v in level]), z]
    def within(at, h): k = solid[0].query(shapely.Point(at), predicate='within'); return bool(len(k)) and solid[1][k].max() > h + .2
    for p in faces:
        n = newell(p); s = np.linalg.norm(n)
        if s < .2: continue
        n = n / s; low, top = p[:, 2].min(), p[:, 2].max()
        if abs(n[2]) > .97: kind = 0
        elif abs(n[2]) > .3: kind = 4
        else:
            c, d = p.mean(0), n[:2] / np.hypot(*n[:2]); h = low + .5 * (top - low); d = -d if within(c[:2] + d * .6, h) and not within(c[:2] - d * .6, h) else d
            u = np.array([-d[1], d[0]]); w = (p[:, :2] - c[:2]) @ u; ways = [c[:2] + u * t for t in (w.min() * .7, 0, w.max() * .7)]
            def hit(r): return sum(any(k != i and G[k].area > 25 and F.high.values[k] > 3 for k in tree.query(shapely.Point(*(q + d * r)), predicate='within')) for q in ways)
            if low > main - 1.5 and top - low < 14: kind = 5
            elif hit(1.1) > 1: kind = 3
            elif any(hit(r) > 1 for r in (4, 8, 12, YARD)) or within(c[:2] + d * 8, h): kind = 2
            else: kind = 1
        q = np.c_[(p[:, :2] - mid) @ R.T, p[:, 2]]; keep = np.abs(np.round(q * 20) - np.round(np.roll(q, 1, 0) * 20)).max(1) > .5; q = q[keep]
        if len(q) > 2: out.append((kind, q))
    return mid, turn, main, out


if __name__ == '__main__':
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shapes')); import model
    F = pd.read_pickle(f'{model.RAW}/foot.pkl'); G = shapely.make_valid(shapely.from_wkb(F.g.values)); F['high'] = pd.to_numeric(F.height_roof, errors='coerce').fillna(0) * .3048; tree = shapely.STRtree(G); by = {b: i for i, b in enumerate(F.bin.values)}
    lots = pd.read_csv(f'{model.RAW}/raw/pluto.csv', dtype=str, usecols=['bbl', 'numfloors']); lots = pd.to_numeric(lots.numfloors, errors='coerce').groupby(lots.bbl.str.split('.').str[0]).max().to_dict(); storeys = lambda b: round(v, 1) if (v := lots.get(F.base_bbl.values[by[b]], 0)) == v else 0
    rows, v = [], []
    for b in sorted(set(sys.argv[1:])):
        if b not in by: print(b, 'is not in the list'); continue
        mid, turn, main, out = cut(b, F, G, tree, by); rows.append([b, float(mid[0]), float(mid[1]), [round(turn, 2), round(main, 1), storeys(b)], len(out)])
        for k, p in out: v.append(np.r_[k, len(p), np.round(p * 20).astype(int).ravel()])
    text = folded(np.concatenate(v), rows); json.dump(dict(list=rows, faces=text), open(FILE, 'w'), separators=(',', ':')); print(len(rows), 'buildings,', sum(r[-1] for r in rows), 'faces,', len(text) // 1000, 'KB')
