"""Downloads runways, taxiways, gates and aprons of the three big airports from Overture Maps (OpenStreetMap data).

usage: python3 tools/planes/fetch_airports.py OUT_JSON      (needs pyarrow and shapely; about half a minute)
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import io
import pyarrow.parquet as pq
import shapely

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'metro'))
from fetch_buildings import HOST, RELEASE, Remote, read

BOXES = {'JFK': (-73.84, 40.61, -73.74, 40.67), 'LGA': (-73.895, 40.763, -73.85, 40.79), 'EWR': (-74.20, 40.66, -74.14, 40.715)}   # west, south, east, north
AREA = (-74.20, 40.61, -73.74, 40.79)


def look(file):
    """The parts of one file that touch the area."""
    key, size = file[0], int(file[1]); meta = pq.read_metadata(io.BufferedReader(Remote(key, size), 1 << 16)); at = {meta.row_group(0).column(i).path_in_schema: i for i in range(meta.num_columns)}; found = []
    for g in range(meta.num_row_groups):
        edge = lambda c: meta.row_group(g).column(at['bbox.' + c]).statistics
        if edge('xmin').min < AREA[2] and edge('xmax').max > AREA[0] and edge('ymin').min < AREA[3] and edge('ymax').max > AREA[1]: found.append((key, size, g))
    return found


def pick(group):
    res = []
    for r in read(group, ['geometry', 'bbox', 'subtype', 'class', 'source_tags']).to_pylist():
        if r['subtype'] != 'airport': continue
        b = r['bbox']
        for airport, (w, s, e, n) in BOXES.items():
            if b['xmin'] < e and b['xmax'] > w and b['ymin'] < n and b['ymax'] > s:
                res.append(dict(airport=airport, cls=r['class'], tags=dict(r['source_tags'] or []), geo=json.loads(shapely.to_geojson(shapely.from_wkb(r['geometry'])))))
    return res


if __name__ == '__main__':
    listing = urllib.request.urlopen(HOST + '?list-type=2&prefix=' + urllib.parse.quote(f'release/{RELEASE}/theme=base/type=infrastructure/')).read().decode()
    with ThreadPoolExecutor(24) as pool: groups = [g for found in pool.map(look, re.findall(r'<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>', listing)) for g in found]
    with ProcessPoolExecutor(4) as pool: res = [x for part in pool.map(pick, groups) for x in part]
    json.dump(res, open(sys.argv[1], 'w')); print(len(res), 'pieces from', len(groups), 'parts')
