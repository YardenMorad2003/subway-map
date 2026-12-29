#!/usr/bin/env python3
"""Takes the trees out of site/data/t/ that stand on railway tracks: the land cover of 2017 sees the crowns that hang over them, and put trunks below.

usage: python3 tools/trees/tracks.py WORK site/data      (after new trees and after tools/trains/banks.py, which leaves the city's map of all tracks in WORK; needs numpy and shapely; safe to run again)

A tree goes when its trunk stands within 2.5 m of the middle of a track on the city's map ("Railroad Line", NYC Open Data; tunnels are not on it), or below or in one of our raised lines, in the city or outside, or in an open cut between its rims (site/data/cuts.json, so run this after tools/trains/cuts.py)."""
import json
import os
import sys

import numpy as np
import shapely
from shapely.geometry import shape

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from tight import felled, trees  # noqa: E402

work, site = sys.argv[1:3]; KX, KY, CELL = 84478, 111049, 2000; land = [shapely.transform(shape(f['geometry']), lambda c: (c - (-73.95, 40.73)) * (KX, KY)).buffer(2.5, cap_style='flat') for f in json.load(open(f'{work}/lines.geojson'))['features']]; count = 0
for name in ('network', 'rail'):
    net = json.load(open(f'{site}/{name}.json')); N = np.array(net['nodes']).reshape(-1, 3) / 10
    for lanes, _, ids in net['tracks']:
        ids = np.array(ids); a, b = ids[:-1], ids[1:]; up = (np.maximum(N[a, 2], N[b, 2]) >= .4) & (a != b)
        land += list(shapely.buffer(shapely.linestrings(np.stack([N[a[up], :2], N[b[up], :2]], 1)), 8.9 if lanes == 4 else 4.7, cap_style='flat'))
if os.path.exists(f'{site}/cuts.json'):   # open cuts (tools/trains/cuts.py): from rim to rim, where a trunk would hang in the air
    for half, v, *_ in json.load(open(f'{site}/cuts.json'))['runs']:
        p = np.array(v).reshape(-1, 9) / 10; t = np.gradient(p[:, :2], axis=0); t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-9)[:, None]; left = np.stack([-t[:, 1], t[:, 0]], 1); l = np.where(p[:, 4] > 0, p[:, 4], p[:, 3]) + 1.2; r = np.where(p[:, 6] > 0, p[:, 6], p[:, 5]) + 1.2
        land.append(shapely.Polygon(np.concatenate([p[:, :2] + left * l[:, None], (p[:, :2] - left * r[:, None])[::-1]])).buffer(0))
land = shapely.STRtree(land)
for name in sorted(os.listdir(f'{site}/t')):
    all_ = json.load(open(f'{site}/t/{name}')); new = False
    for k in all_:
        i, j = map(int, k.split('_')); a, b, kind = felled(all_[k]); on = np.unique(land.query(shapely.points(i * CELL + a * CELL / 4096, j * CELL + b * CELL / 4096), predicate='within')[0])
        if len(on): count += len(on); stay = np.ones(len(a), bool); stay[on] = False; all_[k] = trees(a[stay], b[stay], kind[stay]); new = True
    if new: json.dump(all_, open(f'{site}/t/{name}', 'w'), separators=(',', ':'))
print(count, 'trees left the tracks')
