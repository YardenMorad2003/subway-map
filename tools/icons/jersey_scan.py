"""Heights and machine floors of the drawn buildings of New Jersey, from the government's laser scan of 2014 (USGS 3DEP, "NJ_SdL5_2014", public domain; one to two hits per square metre).

The two scans of scan_tops.py cover New York City and a strip of Jersey City; this one covers everything from Newark and Elizabeth to Fort Lee. It writes
  heights-jersey.json     pairs [height as drawn, height in the scan], which heights.py applies as it does those of heights.json
  machines-jersey.json    what stands on the roofs, which tops.py draws
Buildings younger than the scan (the ground was empty or something lower stood there) stay as they were drawn.

usage: python3 tools/icons/jersey_scan.py            both, about two minutes; needs what scan_tops.py and build.py need
"""
import importlib
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pyproj

import heights
import scan_tops as S

HERE = os.path.dirname(os.path.abspath(__file__)); SCAN = 'USGS_Lidar_Point_Cloud_NJ_SdL5_2014_LAS_2015'; MODULES = ('jersey', 'jersey_more', 'newark', 'hudson', 'boroughs', 'tracks', 'ellis')
# the rule can't read these: a cliff, a hill or a railroad cut beside them, a roof that is not flat, or still being built in 2014
LEAVE = {'Prudential Center', 'Cathedral Basilica of the Sacred Heart', 'New Jersey Performing Arts Center', 'Secaucus Junction', 'Newark Airport control tower', 'Weehawken Water Tower', 'Hoboken Terminal', 'Central Railroad of New Jersey Terminal', 'Ellis Island hospital', 'Summit House', 'Jones Hall',
         'Loew’s Jersey Theatre', 'House of 13 floors, Guttenberg', 'Prudential Tower', 'PATH workshops, Harrison'} | {f'The Beacon, {n}' for n in ('Tower', 'Capitol', 'Orpheum', 'Mercury', 'Paramount', 'Hialeah', 'Criterion', 'Margaret Hague hospital', 'Margaret Hague hospital east')}
HAND = {'2 Journal Square Plaza': [[36, 43.5]], 'Galaxy Towers II': [[128, 117.9]]}   # read off the scan by eye


def get(scan, path, was=S.get):
    """scan_tops.py reads NOAA's files; those of the Geological Survey lie elsewhere."""
    if scan != SCAN: return was(scan, path)
    f = f'{S.KEEP}/{scan}/{path}'
    if os.path.exists(f): return open(f, 'rb').read()
    r = S.pool.request('GET', f'https://usgs-lidar-public.s3.amazonaws.com/{scan}/{path}'); assert r.status == 200, (r.status, path); os.makedirs(os.path.dirname(f), exist_ok=True); part = f'{f}.{threading.get_ident()}'; open(part, 'wb').write(r.data); os.replace(part, f); return r.data


def turn_to_jersey(read=S.heights):
    """From here on scan_tops.py reads the scan of New Jersey."""
    S.get = get; S.SCANS[SCAN] = None; S.UTM = pyproj.Transformer.from_crs(4326, 3857, always_xy=True); S.heights = lambda threads, x0, y0, w, h, scan=None: read(threads, x0, y0, w, h, scan=SCAN)


def jersey(b): return b.y > -9500 and b.x < -5900 + max(0, (b.y + 500)) * .44 and not (b.x < -7500 and b.y < -9200)


def machines(b, pairs, threads):
    """What stands on the roof, written in the heights as drawn (see heights.machines)."""
    r = S.tops(threads, [np.c_[p[:, :2], heights.moved(pairs, p[:, 2])] if pairs else p for _, p in b.faces], (b.x, b.y), SCAN) or {}; high = lambda q: q[5] - q[4]
    boxes = [q for q in r.get('boxes', ()) if S.large(q) and high(q) < 25 and (min(q[2:4]) > 6 or high(q) < 12) and (min(q[2:4]) > 4.5 or high(q) < 6)]
    if pairs: z = np.arange(0, 420, .05); to = heights.moved(pairs, z); boxes = [[*q[:4], *(round(float(np.interp(v, to, z)), 2) for v in q[4:6]), q[6]] for q in boxes]
    return r.get('share', 0), dict(at=[b.x, b.y], turn=r.get('turn', 0), boxes=boxes)


if __name__ == '__main__':
    turn_to_jersey(); threads = ThreadPoolExecutor(24); all_ = [b for m in MODULES for b in importlib.import_module(m).buildings() if jersey(b)]; write = lambda name, d: json.dump(dict(sorted(d.items())), open(f'{HERE}/{name}', 'w'), separators=(',', ':'), ensure_ascii=False)
    with ThreadPoolExecutor(6) as work: pairs = {b.name: p for b, p in zip(all_, work.map(lambda b: HAND.get(b.name) or None if b.name in LEAVE or b.name in HAND else heights.measure(b, threads, 60), all_)) if p}
    write('heights-jersey.json', pairs); print(len(pairs), 'of', len(all_), 'buildings move'); [print(f'{k[:44]:44s}', '  '.join(f'{a:g} to {z:g}' for a, z in v)) for k, v in pairs.items()]
    there = json.load(open(HERE + '/tops.json')); out = {}
    with ThreadPoolExecutor(5) as work:
        for b, (share, m) in zip(all_, work.map(lambda b: machines(b, pairs.get(b.name), threads), all_)):
            if m['boxes'] and (b.name in pairs or b.name not in there): out[b.name] = m
    write('machines-jersey.json', out); print(len(out), 'buildings get', sum(len(v['boxes']) for v in out.values()), 'boxes')
