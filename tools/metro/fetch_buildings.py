"""Downloads building outlines and heights for the metro area from Overture Maps and sorts them by county.

usage: python3 tools/metro/fetch_buildings.py <data/metro> SORTED_DIR      (needs numpy, pyarrow and shapely; about 350 MB)

Only the parts of the files that touch the area are read. SORTED_DIR is what buildings.py takes.
"""
import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np
import pyarrow.parquet as pq
import shapely

HOST, RELEASE = 'https://overturemaps-us-west-2.s3.amazonaws.com/', '2026-12-16.0'
METRO, CITY = (-75.4, 39.45, -71.8, 42.05), (-74.27, 40.49, -73.69, 40.92)   # west, south, east, north


def fetch(key, a, b):
    for attempt in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(HOST + urllib.parse.quote(key), headers={'Range': f'bytes={a}-{b}'}), timeout=60).read()
        except OSError as e: error = e
    raise error


class Remote(io.RawIOBase):
    """A file on the server, read piece by piece."""
    def __init__(self, key, size): self.key, self.size, self.at = key, size, 0
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.at
    def seek(self, to, whence=0): self.at = (0, self.at, self.size)[whence] + to; return self.at
    def readinto(self, buffer):
        n = min(len(buffer), self.size - self.at)
        if n <= 0: return 0
        got = fetch(self.key, self.at, self.at + n - 1); buffer[:len(got)] = got; self.at += len(got); return len(got)


def groups(kind, box):
    """The row groups of every file that touch the box."""
    listing = urllib.request.urlopen(HOST + '?list-type=2&prefix=' + urllib.parse.quote(f'release/{RELEASE}/theme=buildings/type={kind}/')).read().decode()
    def look(file):
        key, size = file[0], int(file[1]); meta = pq.read_metadata(io.BufferedReader(Remote(key, size), 1 << 16)); at = {meta.row_group(0).column(i).path_in_schema: i for i in range(meta.num_columns)}; found = []
        for g in range(meta.num_row_groups):
            edge = lambda c: meta.row_group(g).column(at['bbox.' + c]).statistics
            if edge('xmin').min < box[2] and edge('xmax').max > box[0] and edge('ymin').min < box[3] and edge('ymax').max > box[1]: found.append((key, size, g))
        return found
    with ThreadPoolExecutor(24) as pool: return [g for r in pool.map(look, re.findall(r'<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>', listing)) for g in r]


def read(group, columns):
    key, size, g = group; return pq.ParquetFile(io.BufferedReader(Remote(key, size), 1 << 18), pre_buffer=False).read_row_group(g, columns=columns)


def metres(wkb):
    return shapely.transform(shapely.from_wkb(np.array(wkb, object)), lambda a: np.c_[(a[:, 0] + 73.95) * 84478, (a[:, 1] - 40.73) * 111049])


def numbers(table, name):
    return np.array(table[name].cast('float64').fill_null(np.nan), float)


def setup(metro):
    global tree
    rings = lambda p: [np.reshape(r, (-1, 2)).cumsum(0) / 10 for r in p]
    tree = shapely.STRtree([shapely.make_valid(shapely.MultiPolygon([shapely.Polygon(r[0], r[1:]) for r in map(rings, row[7])])) for row in json.load(open(f'{metro}/counties.json'))['rows']])


def sort(job):
    n, group, out = job; t = read(group, ['height', 'min_height', 'is_underground', 'num_floors', 'class', 'geometry', 'sources.list.element.dataset']); g = metres(t['geometry'].to_pylist())
    county = np.full(len(g), -1); i, k = tree.query(shapely.centroid(g), predicate='within'); county[i] = k; ok = (county >= 0) & ~np.array(t['is_underground'].fill_null(False)) & (shapely.area(g) > 25)
    source = np.array([s[0]['dataset'] if s else '' for s in t['sources'].to_pylist()], 'U24')
    np.savez(f'{out}/{n}.npz', h=numbers(t, 'height')[ok], fl=numbers(t, 'num_floors')[ok], mh=numbers(t, 'min_height')[ok], cls=np.array(t['class'].fill_null('').to_pylist(), 'U24')[ok], ds=source[ok], ct=county[ok], area=shapely.area(g[ok]), geom=np.array(shapely.to_wkb(g[ok]), object))


if __name__ == '__main__':
    metro, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    with ProcessPoolExecutor(8, initializer=setup, initargs=(metro,)) as pool: list(pool.map(sort, [(n, g, out) for n, g in enumerate(groups('building', METRO))]))
    parts = [read(g, ['height', 'geometry', 'bbox.xmin', 'bbox.ymin']) for g in groups('building_part', CITY)]; h, wkb = [], []   # towers in New York made of several blocks
    for t in parts:
        for r in t.to_pylist():
            if CITY[0] < r['bbox']['xmin'] < CITY[2] and CITY[1] < r['bbox']['ymin'] < CITY[3]: h.append(np.nan if r['height'] is None else r['height']); wkb.append(r['geometry'])
    np.savez(f'{out}/parts.npz', h=np.array(h, float), geom=np.array(shapely.to_wkb(metres(wkb)), object))
