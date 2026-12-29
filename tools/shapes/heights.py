"""Sets right the height of houses that stand far too high or too low. The second source of outlines (Overture) has no height for many of them, so that gas station roofs, containers, sheds and garages stood there with two to six floors.

usage: python3 tools/shapes/heights.py site/data      after tools/icons/ghosts.py, before tools/shapes/steps.py and close.py; needs numpy and shapely; safe to run again

heights.json has a row for each: a point on its roof in map metres, the height the map had, the height above the ground beside it in the city's laser scan of 2017 (the height that 15 % of the points on the roof are above). Listed are the
houses that the city's own list lacks, that the scan shows more than 4 m lower than the map, and that look the same in the city's photos of 2016 and 2024: 174 of 248, looked at one by one. The others were built or rebuilt since the scan, or are gone.
The last 63 rows are parts of 42 houses that are on the city's list: all 809,000 houses there were compared with the map, 1,287 differ by more than 6 m; these are the ones where list and scan agree against the map and the photos show no new building: 34 were too high (two halls of Rockefeller University with 75 m instead of 17 and 38), 8 too low.
"""
import json
import os
import sys

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'icons'))
import clear
import missing
from missing import CELL, Square

if __name__ == '__main__':
    site, rows, files, low = sys.argv[1], json.load(open(f'{HERE}/heights.json')), {}, []
    for r in rows: i, j = int(r[0] // CELL), int(r[1] // CELL); files.setdefault(f'{i // 3}_{j // 3}', {}).setdefault((i, j), []).append(r)
    for name, squares in files.items():
        f = f'{site}/d/{name}.json'; d = json.load(open(f)); n = len(low)
        for (i, j), here in squares.items():
            for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):   # a house belongs to the square of its first corner
                k = f'{i + a}_{j + b}'
                if k not in d: continue
                q = Square(d[k]); S, of = q.shapes(np.array([i + a, j + b]) * CELL); ring = np.flatnonzero(q.n > 2); tree = shapely.STRtree(S); changed = False; roof = np.repeat(np.arange(len(q.n)), q.n); foot = np.zeros(len(roof)); foot[q.edge == 2] = q.foot
                for x, y, had, now in here:
                    for s in tree.query(shapely.Point(x, y), 'within'):
                        if abs(q.top[ring[s]] - had * 10) > 1.5: continue
                        q.top[ring[s]] = round(now * 10); bare = (roof == ring[s]) & (q.edge == 2) & (foot > now * 10 - 3); q.edge[bare] = 1; low.append((S[s], now)); changed = True
                if changed: q.foot = foot[q.edge == 2].astype(np.int64); d[k] = q.text()
        if len(low) > n: json.dump(d, open(f, 'w'), separators=(',', ':'))
    if low:
        gone = clear.far(site, np.array([g.buffer(.5) for g, _ in low]), 'f'); stay = [(g, h) for g, h in low if g.geom_type == 'Polygon' and (h >= missing.TALL or g.area >= missing.WIDE)]; missing.far(site, stay); print(gone, 'out of f/,', len(stay), 'into it again')
    print(len(rows), 'on the list,', len(low), 'set right')
