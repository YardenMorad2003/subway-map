"""Adds the small streets of New Jersey across from Manhattan to site/data/streets.json, which had only the main ones there: Hudson County, the towns along the river up to Fort Lee, and Newark.

usage: python3 tools/streets/jersey.py site/data FOLDER       (can be repeated; run tools/streets/wet.mjs afterwards)
FOLDER holds tl_2023_34017_roads.zip, ..34013.. and ..34003.. from https://www2.census.gov/geo/tiger/TIGER2023/ROADS/ (US Census Bureau, public domain): the middle lines of all streets, a few metres exact.
"""
import json
import struct
import sys
import zipfile

import numpy as np
import shapely
from shapely.geometry import LineString, box

KX, KY, LON0, LAT0, CELL = 84478, 111049, -73.95, 40.73, 2000   # as in site/js/network.js
WHERE = {'34017': box(-20000, -14000, 0, 20000), '34003': box(-8500, 5000, 3000, 14500), '34013': box(-21500, -3500, -14000, 4500)}
LONG = dict(St='Street', Ave='Avenue', Blvd='Boulevard', Pl='Place', Dr='Drive', Rd='Road', Ct='Court', Ln='Lane', Ter='Terrace', Sq='Square', Pkwy='Parkway', Hwy='Highway', Cir='Circle')
site, folder = sys.argv[1:3]; data = json.load(open(f'{site}/streets.json')); print(sum(map(len, data.values())), 'lines before')
for k, v in data.items(): data[k] = [l for l in v if l[0] != 3]   # those of an earlier run
have = [LineString(np.cumsum(np.reshape(l[2:], (-1, 2)), 0) / 10) for v in data.values() for l in v if len(l) > 5]; tree = shapely.STRtree(have); added = metres = 0
for county, area in WHERE.items():
    z = zipfile.ZipFile(f'{folder}/tl_2023_{county}_roads.zip'); name = f'tl_2023_{county}_roads'; shp, dbf = z.read(name + '.shp'), z.read(name + '.dbf'); count, first, size = struct.unpack('<IHH', dbf[4:12]); fields, at, off = {}, 32, 1
    while dbf[at] != 13: fields[dbf[at:at + 11].split(b'\0')[0].decode()] = (off, dbf[at + 16]); off += dbf[at + 16]; at += 32
    at = 100
    for n in range(count):
        long = struct.unpack('>I', shp[at + 4:at + 8])[0] * 2; rec = shp[at + 8:at + 8 + long]; at += 8 + long; row = dbf[first + n * size:first + (n + 1) * size]; get = lambda f: row[fields[f][0]:sum(fields[f])].decode('latin-1').strip()
        if get('MTFCC') != 'S1400': continue   # neighbourhood streets: no paths, drives, parking lots or motorways
        parts, points = struct.unpack('<II', rec[36:44]); starts = [*struct.unpack(f'<{parts}I', rec[44:44 + 4 * parts]), points]; p = np.frombuffer(rec, '<f8', points * 2, 44 + 4 * parts).reshape(-1, 2); xy = np.stack([(p[:, 0] - LON0) * KX, (p[:, 1] - LAT0) * KY], 1)
        for a, b in zip(starts, starts[1:]):
            if b - a < 2: continue
            line = LineString(xy[a:b])
            if not line.intersects(area): continue
            near = tree.query(line.buffer(9)); line = line.simplify(.6)
            if len(near): line = line.difference(shapely.union_all([have[i].buffer(9) for i in near]))   # already there as a main street
            for part in getattr(line, 'geoms', [line]):
                if part.length < 25: continue
                x0, y0, x1, y1 = (int(v // CELL) for v in part.bounds)
                for i in range(x0, x1 + 1):
                    for j in range(y0, y1 + 1):
                        cut = part.intersection(box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL))
                        for q in getattr(cut, 'geoms', [cut]):
                            if q.geom_type != 'LineString' or q.length < 8: continue
                            c = np.round(np.array(q.coords) * 10).astype(int); data.setdefault(f'{i}_{j}', []).append([3, ' '.join(LONG.get(w, w) for w in get('FULLNAME').split()), *np.diff(c, axis=0, prepend=0).ravel().tolist()]); added += 1; metres += q.length
json.dump(data, open(f'{site}/streets.json', 'w'), separators=(',', ':'), ensure_ascii=False); print(added, 'small streets,', round(metres / 1000), 'km')
