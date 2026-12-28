#!/usr/bin/env python3
"""Builds the famous squares and what stands in them, and writes squares.json.

usage: python3 tools/places/build.py site/data/squares.json [MODULE ...]      (needs numpy, scipy, scikit-image, trimesh, embreex, fast_simplification and mapbox_earcut, deflate, and shapely)
With modules (statues, monuments, squares, rides, times, signs) only those are built, to try them: give another file then, and look at it with look.mjs.
"""
import hashlib
import importlib
import json
import multiprocessing
import os
import pickle
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit

MODULES = ['statues', 'monuments', 'squares', 'rides', 'times', 'signs']

HERE = os.path.dirname(os.path.abspath(__file__)); KEPT = os.path.join(tempfile.gettempdir(), 'places-kept')


def made(name):
    """What one module makes, by a process of its own; kept until the module or one it leans on changes."""
    text = b''.join(open(os.path.join(HERE, f), 'rb').read() for f in sorted({name + '.py', 'kit.py', 'clay.py', 'land.json'} | ({'statues.py'} if name == 'monuments' else set()))); file = os.path.join(KEPT, name + '-' + hashlib.sha1(text).hexdigest()[:16])
    if os.path.exists(file): return pickle.load(open(file, 'rb'))
    kit.TONES.clear(); kit._index.clear(); module = importlib.import_module(name)
    for l in (kit.PARTS, kit.PUT, kit.SCREENS): l.clear()
    module.build(); out = kit.TONES, kit.PARTS, kit.PUT, kit.SCREENS, getattr(module, 'GONE', []); os.makedirs(KEPT, exist_ok=True); pickle.dump(out, open(file, 'wb')); return out


if __name__ == '__main__':
    out, *only = sys.argv[1:]; gone = []
    with multiprocessing.get_context('spawn').Pool(3, maxtasksperchild=1) as pool: all_ = pool.map(made, only or MODULES, chunksize=1)
    for tones, parts, puts, screens, g in all_:   # each counted its tones from 0
        used = {int(t) for _, l in parts for m, _ in l for t in np.unique(m.t)}; [kit.TONES.append(tones[i]) for i in sorted(used) if tones[i] not in kit.TONES]; new = np.array([kit.TONES.index(t) if i in used else 0 for i, t in enumerate(tones)] or [0]); seen = set()
        for _, l in parts:
            for m, _ in l:
                if id(m) not in seen: seen.add(id(m)); m.t = new[m.t]
        kit.PARTS += parts; kit.PUT += puts; kit.SCREENS += screens; gone += g
    kit.save(out); sys.path.insert(0, os.path.dirname(HERE)); from squeeze import text; small = text(json.load(open(out))); boards = os.path.join(HERE, 'boards.json')
    if os.path.exists(boards): small['boards'] = json.load(open(boards))   # large advertising signs all over the city, from boards.mjs
    json.dump(small, open(out, 'w'), separators=(',', ':'), ensure_ascii=False)
    if only: sys.exit()
    # what makes room, for clear.mjs and clear_trees.py: plain buildings, and trees on the ground that the larger things cover (x, y, half width, half depth, turn)
    half = {n: np.abs(l[0][0].v[:, :2]).max(0) + .9 for n, l in kit.PARTS}; room = [[round(float(v), 1) for v in (x, y, *half[n], t)] for n, x, y, z, t, k, e in kit.PUT if z < 1 and half[n].min() > 1.5 and not n.startswith(('chairs', 'umbrella', 'water', 'flag', 'lincoln center paving', 'bryant lawn'))]
    json.dump(dict(buildings=[[round(v, 1) for v in g] for g in gone], trees=room), open(os.path.join(HERE, 'gone.json'), 'w'), separators=(',', ':'))
