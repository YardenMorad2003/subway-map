"""Closes walls that stand open: where a house stood against its neighbour, the neighbour's wall is not drawn, or only from the first one's roof up. When that house goes (clear.py, ghosts.py, gone.py) or gets lower (heights.py), one
looks into the neighbour, which has no inside.

usage: python3 tools/shapes/close.py site/data      after everything that takes houses out of d/ or changes their height, and before tools/fronts/prune.mjs and tools/roofs/settle.py; needs numpy and shapely; safe to run again

For each wall that is missing or starts above the ground, the roofs of d/ within a metre in front of it are looked up at three places. Where the lowest of them leaves more than a metre open, the wall now reaches down to it, or to the ground.
Beside a building that is drawn by hand (icons.json) it reaches the ground as well: that costs two triangles, and nobody sees it if the drawn one is as high. Where two houses overlap (doubles.py), the wall of the other one counts, and where a drawn one overlaps the house, nothing changes.
"""
import glob
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import shapely

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'icons'))
from clear import drawn
from missing import CELL, Square

SAME = 1.   # metres that a wall may end above the neighbour's roof


def corners(q, corner):
    """Every corner of a square's roofs in map metres, and the roof it belongs to."""
    d = np.c_[q.x, q.y].astype(np.int64); first, n = q.first[:-1], q.n; four = first[n == 4]; d[four + 3] -= d[four + 1]; of = np.repeat(np.arange(len(q.roofs)), q.roofs); begin = q.start[of] + np.where(np.isin(np.arange(len(n)), q.lead)[:, None], 0, d[first]); d[first] = 0
    run = np.cumsum(d, 0); at = np.repeat(np.arange(len(n)), n); return (run - run[first][at] + begin[at]) / 10 + corner, at, of


def reaching(f):
    """The houses that reach beyond the square they belong to: outlines and heights."""
    out = []
    for k, v in json.load(open(f)).items():
        q = Square(v)
        if not len(q.n): continue
        c = np.array([int(a) for a in k.split('_')]) * CELL; S, _ = q.shapes(c); b = shapely.bounds(S); w = (b[:, :2] < c + 1.5).any(1) | (b[:, 2:] > c + CELL - 1.5).any(1); out.append((shapely.to_wkb(S[w]), q.top[q.n > 2][w] / 10))
    return out


def close(job):
    f, marks, others, high_ = job; beyond = shapely.STRtree(others); all_ = json.load(open(f)); found, area = 0, 0.
    for k, v in all_.items():
        q = Square(v)
        if not len(q.n): continue
        corner = np.array([int(a) for a in k.split('_')]) * CELL; p, at, of = corners(q, corner); after = np.arange(len(p)) + 1; after[q.first[1:] - 1] = q.first[:-1]; e = p[after] - p; long_ = np.hypot(*e.T); top = q.top / 10
        foot = np.zeros(len(p)); foot[q.edge == 2] = q.foot / 10; low = np.where(q.edge == 1, top[at], foot); S, _ = q.shapes(corner); ok = np.flatnonzero(q.n > 2); tree = shapely.STRtree(S)
        I = np.flatnonzero(((q.edge == 1) | (q.edge == 2)) & (long_ > 1) & (low > SAME) & (q.n[at] > 2)); out = np.c_[e[I, 1], -e[I, 0]] / long_[I, None]; high = np.full(len(I), np.inf)
        for t in (.12, .5, .88):
            here = np.zeros(len(I))
            for w in (.4, 1.): a, b = tree.query(shapely.points(p[I] + e[I] * t + out * w), predicate='within'); np.maximum.at(here, a, top[ok[b]])
            a, b = tree.query(shapely.points(p[I] + e[I] * t - out * .4), predicate='within'); other = of[ok[b]] != of[at[I[a]]]; np.maximum.at(here, a[other], top[ok[b[other]]])   # another house in the same place has its own wall there
            a, b = beyond.query(shapely.points(p[I] + e[I] * t + out * .4), predicate='within'); np.maximum.at(here, a, high_[b]); high = np.minimum(high, here)
        m = p[I] + e[I] / 2; high[np.unique(marks.query(shapely.points(m - out * .4), predicate='within')[0])] = np.inf
        go = low[I] - high > SAME; J = I[go]; h = high[go]
        if not len(J): continue
        found += len(J); area += float((long_[J] * (low[J] - h)).sum()); up = h > .6; q.edge[J] = np.where(up, 2, 0); foot[J] = np.where(up, h - .3, 0); q.foot = np.round(foot[q.edge == 2] * 10).astype(np.int64); all_[k] = q.text()
    if found: json.dump(all_, open(f, 'w'), separators=(',', ':'))
    return found, area


if __name__ == '__main__':
    files = sorted(glob.glob(f'{sys.argv[1]}/d/*.json')); marks = shapely.STRtree(drawn(sys.argv[1]))
    with Pool(3) as pool:
        far = [r for part in pool.map(reaching, files, 1) for r in part]; others, high = shapely.from_wkb(np.concatenate([a for a, _ in far])), np.concatenate([b for _, b in far]); done = pool.map(close, [(f, marks, others, high) for f in files], 1)
    print(sum(n for n, _ in done), 'walls closed,', round(sum(a for _, a in done) / 1e4, 1), 'ha of them')
