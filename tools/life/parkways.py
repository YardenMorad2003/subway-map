"""Which highways are parkways, where trucks and vans may not drive: site/data/parkways.json, read by js/bridge-traffic.js.

    python3 tools/life/parkways.py FOLDER... site/data

FOLDER holds the federal road files of the counties (tl_2023_COUNTY_roads.zip from www2.census.gov/geo/tiger/TIGER2023/ROADS/, public domain).
New York State and City let only passenger cars onto their parkways and the FDR and Harlem River Drives; the Garden State Parkway in New Jersey has no trucks north of exit 105, but vans and buses.
Out come lines in metres of the map, [x, y, dx, dy, ...]: `cars` for the first kind, `vans` for the Garden State Parkway."""
import sys, re, zipfile, struct, glob, json
from shapely.geometry import LineString

CARS = re.compile(r'(Belt|Shore|Cross Island|Laurelton|Southern|Grand Central|Interborough|Jackie Robinson|Henry Hudson|Bronx River|Hutchinson River|Korean War Veterans|Palisades Interstate|Merritt|Cross County|Saw Mill River|Sprain Brook|Bear Mountain State|Lake Welch|Loop|Bay|Central Westchester|Briarcliff[ -]Peekskill|[A-Za-z ]+ State) Pkwy( Lp)?$|(Franklin D Roosevelt|F D R|FDR|Harlem River) Dr$')
JONES = re.compile(r'Ocean( State)? Pkwy$')   # along the beaches of Long Island; the one in Brooklyn is a street


def lines(path):
    z = zipfile.ZipFile(path); names = z.namelist(); d = z.read(next(n for n in names if n.endswith('.dbf'))); s = z.read(next(n for n in names if n.endswith('.shp')))
    n, h, r = struct.unpack('<IHH', d[4:12]); fields, o = [], 32
    while d[o] != 13: fields.append((d[o:o + 11].split(b'\0')[0].decode(), d[o + 16])); o += 32
    at = 100
    for i in range(n):
        row, p, v = d[h + i * r + 1:h + (i + 1) * r], 0, {}
        for k, w in fields: v[k] = row[p:p + w].decode('utf8', 'ignore').strip(); p += w
        size = struct.unpack('>I', s[at + 4:at + 8])[0] * 2; b = s[at + 8:at + 8 + size]; at += 8 + size
        if struct.unpack('<I', b[:4])[0] != 3: continue
        parts, points = struct.unpack('<II', b[36:44]); cut = [*struct.unpack(f'<{parts}I', b[44:44 + 4 * parts]), points]; xy = struct.unpack(f'<{2 * points}d', b[44 + 4 * parts:44 + 4 * parts + 16 * points])
        for a, e in zip(cut, cut[1:]): yield v['FULLNAME'], v['MTFCC'], [((xy[2 * k] + 73.95) * 84478, (xy[2 * k + 1] - 40.73) * 111049) for k in range(a, e)]


def main(*folders, data):
    out, far, count = {'cars': [], 'vans': []}, json.load(open(f'{data}/highways.json')), {}
    near = {(int(k.split('_')[0]) + i, int(k.split('_')[1]) + j) for k in far if '_' in k for i in (-1, 0, 1) for j in (-1, 0, 1)}
    for f in sorted({g.split('/')[-1]: g for d in folders for g in glob.glob(f'{d}/tl_*_roads.zip')}.values()):
        county = re.search(r'_(\d{5})_', f)[1]
        for name, kind, p in lines(f):
            to = 'vans' if name == 'Garden State Pkwy' else 'cars' if kind in ('S1100', 'S1200') and (CARS.match(name) or county in ('36059', '36103') and JONES.match(name)) else None
            if not to or name == 'Bay Pkwy' and county != '36059' or len(p) < 2: continue
            q = [(round(x), round(y)) for x, y in LineString(p).simplify(6).coords]
            if not any((x // 2000, y // 2000) in near for x, y in q): continue
            out[to].append([*q[0], *[v for a, b in zip(q, q[1:]) for v in (b[0] - a[0], b[1] - a[1])]]); count[name] = count.get(name, 0) + round(LineString(p).length / 1000, 1)
    json.dump(out, open(f'{data}/parkways.json', 'w'), separators=(',', ':')); print(len(out['cars']), 'and', len(out['vans']), 'lines;', {k: round(v) for k, v in sorted(count.items())})


if __name__ == '__main__': main(*sys.argv[1:-1], data=sys.argv[-1])
