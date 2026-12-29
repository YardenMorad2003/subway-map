"""What New Jersey's tax maps say about the houses of Hudson County and Newark: brick or wood, how old, how many homes, and whether there is a shop downstairs. site/js/street-walls.js gives them their fronts by it.

usage: python3 tools/metro/fronts.py read WORK           from the state's free service (NJ Office of GIS, parcels with the tax list joined, public); 200,000 lots, about two minutes
       python3 tools/metro/fronts.py pack WORK site/data   writes site/data/fronts-nj.json; tools/icons/clear.py keeps it in step with the houses after that

Only what the building is made of is asked for: no owners, no addresses, no prices. site/data/fronts-nj.json holds for each square, and with an f behind its name for the large houses of f/, the base64 of deflated bytes,
one for each house in the order of blocks() in shapes.js: two bits for the wall (0 not known, 1 brick, 2 boards on a wooden frame, 3 blocks, concrete or stucco), one for a shop, two for the age (0 not known, 1 before 1946, 2 before 1985, 3 later), two for the homes in it (0 not known, 1 up to four, 2 up to nine, 3 more), one for a half storey, under a pitched roof.
Needs numpy and shapely.
"""
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../photo']
from fit import packed
from roofs import houses

URL = 'https://maps.nj.gov/arcgis/rest/services/Framework/Cadastral/MapServer/0/query'
TOWNS = '0901 0902 0903 0904 0905 0906 0907 0908 0909 0910 0911 0912 0714'.split()   # Bayonne, East Newark, Guttenberg, Harrison, Hoboken, Jersey City, Kearny, North Bergen, Secaucus, Union City, Weehawken, West New York; Newark
FIELDS = ['PROP_CLASS', 'BLDG_DESC', 'YR_CONSTR', 'DWELL', 'COMM_DWELL']


def ask(**k):
    a = ['curl', '-sG', '--max-time', '60', URL]
    for x, y in k.items(): a += ['--data-urlencode', f'{x}={y}']
    for t in range(4):
        try:
            j = json.loads(subprocess.run(a, capture_output=True).stdout)
            if 'error' not in j: return j
        except ValueError: pass
        time.sleep(1 + t * 2)
    raise SystemExit('no answer from ' + URL)


def read(work):
    os.makedirs(work, exist_ok=True)
    for m in TOWNS:
        f = f'{work}/{m}.json'
        if os.path.exists(f): continue
        ids = sorted(ask(where=f"PCL_MUN='{m}'", returnIdsOnly='true', f='json')['objectIds'])
        def part(i):
            j = ask(where=f"PCL_MUN='{m}' AND OBJECTID>={ids[i]} AND OBJECTID<={ids[min(i + 999, len(ids) - 1)]}", outFields=','.join(FIELDS), returnGeometry='true', outSR='4326', geometryPrecision='6', maxAllowableOffset='0.000004', f='json')
            return [[r['attributes'][k] for k in FIELDS] + [r.get('geometry', {}).get('rings')] for r in j['features']]
        with ThreadPoolExecutor(4) as pool: rows = [r for l in pool.map(part, range(0, len(ids), 1000)) for r in l]
        json.dump(rows, open(f, 'w')); print(m, len(rows), flush=True)


WALL = re.compile(r'^\W*(\d+(?:\.\d+|\s*1/2)?)(?:[,&+]\d+)*[\s.\-]*(?:STY|STORY|ST|S)?[\s.\-]*(?:(?:BT|BA|D|\d+U)[\s.\-]+)*(B\s*\+\s*F|F\s*\+\s*B|C\.?B|RC|AL|B(?!R|E|D|L|A(?!G))|F(?!A(?!G))|M(?![A-Z])|(?<=\dS)S(?!F)|(?<=\dS[-. ])S(?![A-Z]))')
SHOP = re.compile(r'(?:^|[-\s+/&])(?:\d*C|COMM?|COMMERCIAL|\d*\s?STORES?|\d*ST|RETAIL)(?=$|[-\s+/&(.])')
MATERIAL = {'B': 1, 'B+F': 1, 'F+B': 1, 'F': 2, 'AL': 2, 'CB': 3, 'RC': 3, 'M': 3, 'S': 3}


def said(rows):
    """One byte about a house from the records of its lot, more than one where it is divided into flats."""
    wall, half, shop, homes = Counter(), 0, 0, 0; years = [int(r[2]) for r in rows if r[2] and 1700 < int(r[2]) < 2030]
    for kind, text, _, dwell, stores, _ in rows:
        t = (text or '').upper().strip(); m = WALL.match(t); homes = max(homes, int(dwell or 0)); u = re.search(r'(\d+)\s*U(?!G)', t); homes = max(homes, int(u[1]) if u else 0)
        if m: wall[MATERIAL[re.sub(r'[\s.]', '', m[2])]] += 1; half |= '.5' in m[1] or '/2' in m[1]
        if kind == '4A' or stores and int(stores) > 0 or kind in ('2', '4C') and m and SHOP.search(t[m.end():]): shop = 1
    flats = sum(1 for r in rows if r[0] == '2' and not WALL.match((r[1] or '').upper())); homes = max(homes, flats if flats > 1 else 0)
    if not years and not wall and not homes and not shop: return 0
    year = min(years) if years else 0; age = 0 if not year else 1 if year < 1946 else 2 if year < 1985 else 3
    return (wall.most_common(1)[0][0] if wall else 0) | shop << 2 | age << 3 | (0 if not homes else 1 if homes < 5 else 2 if homes < 10 else 3) << 5 | (half and 1) << 7


def pack(work, site):
    lots = {}
    for m in TOWNS:
        for r in json.load(open(f'{work}/{m}.json')):
            if r[5]: lots.setdefault(json.dumps(r[5][0][:6]), []).append(r)
    rows = list(lots.values()); shape = lambda rings: shapely.make_valid(shapely.Polygon((np.array(rings[0]) + (73.95, -40.73)) * (84478, 111049), [(np.array(q) + (73.95, -40.73)) * (84478, 111049) for q in rings[1:] if len(q) > 3])) if len(rings[0]) > 3 else shapely.Point(0, 0)
    ground = np.array([shape(r[0][5]) for r in rows], object); tree = shapely.STRtree(ground); size = shapely.area(ground); x0, y0, x1, y1 = shapely.total_bounds(ground); out, count, many = {}, Counter(), 0
    for kind, side in (('m', 6), ('f', 12)):
        for i in range(int(x0 // 2000), int(x1 // 2000) + 1):
            for j in range(int(y0 // 2000), int(y1 // 2000) + 1):
                f = f'{site}/{kind}/{i // side}_{j // side}.json'; text = json.load(open(f)).get(f'{i}_{j}') if os.path.exists(f) else None
                if not text: continue
                boxes, shapes = houses(text); at = np.array([(b[0], b[1]) for b in boxes] + [shapely.Polygon(s).representative_point().coords[0] if len(s) > 2 else tuple(s[0]) for s in shapes]) + (i * 2000, j * 2000)
                a, b = tree.query(shapely.points(at), 'within'); own = [[] for _ in at]
                for q, l in zip(a, b): own[q].append(l)
                v = np.array([said([r for l in sorted(o, key=lambda l: size[l])[:3] for r in rows[l]]) if o else 0 for o in own], np.uint8); many += len(v) if kind == 'm' else 0
                if not v.any(): continue
                out[f'{i}_{j}' + ('f' if kind == 'f' else '')] = packed(v.tobytes())
                if kind == 'm': count.update(zip(('wall ' + str(w) for w in v & 3))); count['shop'] += int((v >> 2 & 1).sum()); count['age'] += int((v >> 3 & 3 > 0).sum()); count['homes'] += int((v >> 5 & 3 > 0).sum()); count['half'] += int((v >> 7).sum())
    json.dump(out, open(f'{site}/fronts-nj.json', 'w'), separators=(',', ':')); print(len(out), 'lists,', many, 'houses,', os.path.getsize(f'{site}/fronts-nj.json') // 1000, 'KB,', dict(count))


if __name__ == '__main__': read(sys.argv[2]) if sys.argv[1] == 'read' else pack(sys.argv[2], sys.argv[3])
