"""Copy the city data into site/data, leaving out buildings that sit on top of the drawn tracks.

usage: python3 tools/clear_tracks.py RAW_CITY_DIR SITE_DATA_DIR      (needs shapely)
"""
import glob, json, os, shutil, sys
from multiprocessing import Pool
from shapely import STRtree
from shapely.geometry import LineString, Polygon

src, dst = sys.argv[1:3]
net = json.load(open(os.path.join(dst, 'network.json')))
N = net['nodes']; strips, tops = [], []
for lanes, _, ids in net['tracks']:
    half = 8.6 if lanes == 4 else 4.4
    for a, b in zip(ids, ids[1:]):
        h = min(N[a * 3 + 2], N[b * 3 + 2]) / 10
        strips.append(LineString([(N[a * 3] / 10, N[a * 3 + 1] / 10), (N[b * 3] / 10, N[b * 3 + 1] / 10)]).buffer(half + (1 if h > .4 else .3), cap_style='flat'))
        tops.append(h)
tree = STRtree(strips)

FAMOUS = {n: n for n in ['Central Park Tower', 'One World Trade Center', 'One Vanderbilt', '432 Park Avenue', '30 Hudson Yards', 'Empire State Building', 'The Brooklyn Tower', 'One57',
          'Chrysler Building', 'Citigroup Center', 'Bank of America Tower', '8 Spruce Street', 'Trump World Tower', '30 Rockefeller Plaza', 'Woolworth Building', 'New York Times Building',
          'Statue of Liberty', 'One Court Square', 'One Manhattan Square', '40 Wall Street', '70 Pine Street', '270 Park Avenue', 'Flatiron Building', 'MetLife Building']}
FAMOUS['111 West 57th Street (Steinway Tower)'] = 'Steinway Tower'
sky = os.path.join(src, 'skyline')
marks = json.load(open(sky + '/landmarks.json')) if os.path.exists(sky) else []
marks = marks['landmarks'] if isinstance(marks, dict) else marks
swapped = {(c, i) for m in marks for c, i in m.get('replaces') or []} | {('tall', i) for m in marks for i in m.get('replaces_tall') or []}

def clear(f):
    keep, cut, name = [], 0, os.path.basename(f)[:-5]
    for k, b in enumerate(json.load(open(f))):
        if (name, k) in swapped: continue                   # a detailed model stands here instead
        x = y = 0; r = []
        for i in range(2, len(b), 2): x += b[i]; y += b[i + 1]; r.append((x / 10, y / 10))
        if len(r) < 3: continue
        p = Polygon(r)
        if not p.is_valid: p = p.buffer(0)
        if any(b[0] / 10 > tops[i] - 3 for i in tree.query(p, predicate='intersects')): cut += 1
        else: keep.append(b)
    return os.path.basename(f)[:-5], keep, cut

if __name__ == '__main__':
    files = glob.glob(src + '/b/*.json') + glob.glob(src + '/tall.json')
    with Pool() as pool: done = pool.map(clear, files, chunksize=2)
    write = lambda name, v: json.dump(v, open(os.path.join(dst, name), 'w'), separators=(',', ':'))
    os.makedirs(os.path.join(dst, 'b'), exist_ok=True)
    for f in glob.glob(dst + '/b/*.json'): os.remove(f)
    packs = {}                                   # 3 x 3 squares to a file, so there are fewer files to serve
    for name, keep, _ in done:
        if name == 'tall': write('tall.json', keep)
        elif keep: x, y = map(int, name.split('_')); packs.setdefault(f'{x // 3}_{y // 3}', {})[name] = keep
    for name, cells in packs.items(): write(f'b/{name}.json', cells)
    write('streets.json', {os.path.basename(f)[:-5]: json.load(open(f)) for f in sorted(glob.glob(src + '/s/*.json'))})
    write('index.json', {'b': sorted(k for c in packs.values() for k in c)})
    shutil.copyfile(src + '/base.json', os.path.join(dst, 'base.json'))
    if marks:
        slim = lambda m: {'name': m['name'], 'x': m['x'], 'y': m['y'], 'h': m['h'], 'v': m['v'], 'i': m['i']}
        write('landmarks.json', [slim(m) for m in marks])
        b = json.load(open(sky + '/bridges.json'))
        well_known = [m for m in marks if m['name'] in FAMOUS]
        write('landmark-names.json', [[FAMOUS[m['name']], round(m['x'] / 10), round(m['y'] / 10), m['h']] for m in well_known])
        write('bridges.json', [slim(m) for m in (b['bridges'] if isinstance(b, dict) else b)]); shutil.copyfile(sky + '/tall_nj.json', os.path.join(dst, 'tall_nj.json'))
    print('kept', sum(len(k) for _, k, _ in done), 'left out', sum(c for *_, c in done), 'files', len(packs))
