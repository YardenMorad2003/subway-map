"""Takes the trees out of site/data/t/ that would stand in a fountain, an arch or a pedestal: python3 tools/places/clear_trees.py site/data [LIST.json]

LIST.json: another list than gone.json, such as tools/grounds/trees-gone.json for what tools/grounds draws in parks.
Run it after build.py, which says in gone.json how much ground everything takes, and again after a new set of trees. Needs numpy; safe to run again.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from tight import felled, trees

site = sys.argv[1]; index = json.load(open(f'{site}/index.json')); CELL = 2000; cells = {}; count = 0
for x, y, w, d, turn in json.load(open(sys.argv[2] if len(sys.argv) > 2 else f'{HERE}/gone.json'))['trees']:
    r = np.hypot(w, d); [cells.setdefault(f'{i}_{j}', set()).add((x, y, w, d, turn)) for i in {int((x + e) // CELL) for e in (-r, r)} for j in {int((y + e) // CELL) for e in (-r, r)}]
for name in sorted(os.listdir(f'{site}/t')):
    all_ = json.load(open(f'{site}/t/{name}')); new = False
    for k in cells.keys() & all_.keys():
        i, j = map(int, k.split('_')); a, b, kind = felled(all_[k]); X, Y = i * CELL + a * CELL / 4096, j * CELL + b * CELL / 4096; stay = np.ones(len(a), bool)
        for x, y, w, d, turn in cells[k]: c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn)); u, v = (X - x) * c + (Y - y) * s, (Y - y) * c - (X - x) * s; stay &= (np.abs(u) > w) | (np.abs(v) > d)
        if not stay.all(): count += int((~stay).sum()); all_[k] = trees(a[stay], b[stay], kind[stay]); new = True
    if new: json.dump(all_, open(f'{site}/t/{name}', 'w'), separators=(',', ':'))
print(count, 'trees make room')
