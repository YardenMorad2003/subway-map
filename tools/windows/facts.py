"""What is on record about every building in site/data/d/: gathers it in one table for styles.py.

usage: python3 tools/windows/facts.py WORK site/data        (tools/windows/fetch.sh fills WORK)
Writes WORK/facts.pkl, a row for each building of d/, in the order of the files.
"""
import base64, glob, json, os, sys, zlib

import numpy as np
import pandas as pd
import shapely

CELL, KX, KY = 2000, 84478, 111049   # metres on the map's grid, see tools/shapes/model.py


def zigzag(v): return np.where(v & 1, -(v + 1 >> 1), v >> 1)


def houses(b, every=False):
    """Unpacks one square, see tools/shapes/pack.py: for each building its corners (of the largest roof), its height, how long its longest wall on a street is, and its two colours. Lengths in 0.1 m. With `every`, the corners of all roofs, not only of each house's largest."""
    B, R, C, S, F, T, _ = np.frombuffer(b[:28].tobytes(), '<u4').astype(int); at = 28
    def one(n): nonlocal at; at += n; return b[at - n:at]
    def two(n): lo = one(n).astype(np.int64); return lo | one(n).astype(np.int64) << 8
    roofs, wall, face, _, small = (one(B) for _ in range(5)); n, top = two(R), two(R); one(R); d = np.stack([zigzag(two(C)), zigzag(two(C))], 1); edge = np.repeat(one(-(-C // 4)), 4)[:C] >> np.tile([0, 2, 4, 6], -(-C // 4))[:C] & 3
    first = np.r_[0, np.cumsum(n)[:-1]]; of = np.repeat(np.arange(B), roofs); lead = np.r_[0, np.cumsum(roofs)[:-1]]; four = first[n == 4]; d[four + 3] -= d[four + 1]; start = np.cumsum(d[first[lead]], 0); step = d.copy()
    begin = start[of] + np.where(np.isin(np.arange(R), lead)[:, None], 0, d[first]); step[first] = 0; run = np.cumsum(step, 0); roof = np.repeat(np.arange(R), n); p = run - run[first][roof] + begin[roof]
    after = np.arange(C) + 1; after[first + n - 1] = first; q = p[after]; area = np.bincount(roof, p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1], R) / 2; long_ = np.hypot(*(q - p).T); street = np.zeros(B); np.maximum.at(street, of[roof], np.where(edge == 3, long_, 0))
    sums = np.bincount(of, np.abs(area), B); high = np.zeros(B); np.maximum.at(high, of, top); main = np.lexsort((-np.abs(area), of))[lead]; many = np.zeros(B); np.add.at(many, of[roof], (edge == 3) & (long_ > 30))
    rings = [p[first[r]:first[r] + n[r]] for r in (range(R) if every else main)]; return dict(x=start[:, 0], y=start[:, 1], high=high / 10, front=street / 10, fronts=many, area=sums / 100, wall=wall, face=face, small=small), rings


if __name__ == '__main__':
    W, site = sys.argv[1:3]; feet = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(glob.glob(f'{W}/raw/foot.*.csv'))], ignore_index=True); feet = feet[feet.the_geom.notna()].drop_duplicates('the_geom').reset_index(drop=True); g = shapely.from_wkt(feet.the_geom.values)
    g = shapely.transform(g, lambda p: (p - (-73.95, 40.73)) * (KX, KY)); tree = shapely.STRtree(g); print(len(g), 'footprints', flush=True); out = []
    for f in sorted(glob.glob(f'{site}/d/*.json')):
        for k, v in json.load(open(f)).items():
            i, j = map(int, k.split('_')); d, rings = houses(np.frombuffer(zlib.decompress(base64.b64decode(v), -15), np.uint8)); D = pd.DataFrame(d); D['cell'] = k; D['x'] += i * CELL * 10; D['y'] += j * CELL * 10
            poly = shapely.make_valid(np.array([shapely.Polygon(r / 10 + (i * CELL, j * CELL)) if len(r) > 2 else shapely.Point(r[0] / 10 + (i * CELL, j * CELL)) for r in rings], object)); mid = shapely.point_on_surface(poly); at = np.full(len(D), -1); a, b = tree.query(mid, predicate='within'); at[a] = b
            miss = np.flatnonzero(at < 0); a, b = tree.query_nearest(mid[miss], max_distance=5, all_matches=False); at[miss[a]] = b; c = shapely.centroid(poly); D['mx'], D['my'], D['foot'] = shapely.get_x(c), shapely.get_y(c), at; out.append(D)
    D = pd.concat(out, ignore_index=True); known = D.foot.values >= 0; f = np.maximum(D.foot.values, 0); text = lambda c: np.where(known, feet[c].fillna('').str.split('.').str[0].values[f], ''); D['bin'], D['bbl'] = text('bin'), text('base_bbl'); year = pd.to_numeric(pd.Series(text('construction_year')), errors='coerce').fillna(0).astype(int).values
    lot = pd.read_csv(f'{W}/raw/pluto.csv', dtype=str); lot['bbl'] = lot.bbl.str.split('.').str[0]; lot = lot.drop_duplicates('bbl').set_index('bbl').reindex(D.bbl.values)
    for c in ('bldgclass', 'histdist'): D[c] = lot[c].fillna('').values
    for c in ('numfloors', 'unitsres', 'unitstotal', 'yearbuilt'): D[c] = pd.to_numeric(lot[c], errors='coerce').fillna(0).values
    D['year'] = np.where(year > 1700, year, D.yearbuilt).astype(int); l = pd.read_csv(f'{W}/lpc.csv', dtype=str).drop_duplicates('bin').set_index('bin').reindex(D.bin.values)
    for c in ('style_prim', 'style_sec', 'mat_prim', 'date_low', 'arch_build', 'build_type', 'use_orig', 'altered'): D['l_' + c] = l[c].fillna('').values
    D.drop(columns='foot').to_pickle(f'{W}/facts.pkl'); print(len(D), 'buildings;', int(known.sum()), 'in the city\'s files;', int((D.l_style_prim != '').sum()), 'in historic districts;', int((D.bldgclass != '').sum()), 'with a use')
