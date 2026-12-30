"""Outside the city: takes the measured trees (site/data/z/) off the water, as ashore.py does inside it.   usage: python3 tools/trees/afloat.py site      after crowns.py put-outside and beside.mjs; safe to run again

The laser scans know the shore better than the map's land does, so along rivers and round small islands some trees stood where the map draws water: 16,300 of 6.5 million, most of them within 10 m of the shore. Up to 2 m is left as it is."""
import glob, json, os, subprocess, sys, tempfile

import numpy as np, shapely

HERE = os.path.dirname(os.path.abspath(__file__)); site = sys.argv[1]; sys.argv = ['ashore.py', site, '']; sys.path.insert(0, HERE)
import ashore as A

base = json.load(open(A.own('base.json'))); land = [*A.outlines(base['land']), *A.outlines(base['parks']), *A.outlines(json.load(open(A.own('wide.json')))['land']), *A.piers(), *A.hills()]; cells, places = [], []
for f in glob.glob(A.own('z/*.json')):
    for k, text in json.load(open(f)).items(): i, j = (int(v) * A.CELL for v in k.split('_')); x, y, _ = A.felled(text); cells.append((i, j)); places.append(np.c_[i + x * A.STEP, j + y * A.STEP])
P = np.concatenate(places); ground = A.pieces(land, np.array(cells)); p = shapely.points(P); wet = np.ones(len(P), bool); wet[ground.query(p, 'intersects')[0]] = False; wet = np.flatnonzero(wet); far = ground.query_nearest(p[wet], return_distance=True, all_matches=False)[1]; out = P[wet[far > 2]]
with tempfile.NamedTemporaryFile('w', suffix='.json') as f: json.dump({'trees': [[x, y, .1, .1, 0] for x, y in out.tolist()]}, f); f.flush(); subprocess.run(['node', HERE + '/out.mjs', A.own(''), f.name], check=True)
