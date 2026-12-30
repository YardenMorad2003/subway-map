"""Building sites: houses in their last months of work get a board fence, netting round the top floors, a hoist and, the tall ones, a tower crane.

usage: python3 tools/sites/build.py site/data       reads d/, icons.json and tools/sites/list.json, writes site/data/sites.json
       python3 tools/sites/build.py --fetch         renews tools/sites/list.json from the city's Building Footprints (NYC Open Data, set 5zhs-2jue)

Run it after everything that changes d/ or icons.json. Needs numpy and shapely.

Real: which houses (those the city's list of footprints dates 2026 or later, or marks for construction, 12 m and higher), their outline and height as the map has them.
Made up: that they are all still sites today, and everything that stands there: where the fence, the hoist and the crane are, how the crane is turned, its size and colour.
site/js/sites.js draws it.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../signs', HERE + '/../icons', HERE + '/../windows', HERE + '/..']
LIST = HERE + '/list.json'
FINISHED = {(40.77265, -73.98039), (40.68969, -73.98183), (40.7088, -74.01391)}   # 50 West 66th Street, The Brook, 8 Carlisle Street: stand finished, from memory
LOW, CRANE = 12., 24.   # metres: lower houses are left alone; from here up a tower crane
SINCE = 2024            # houses that the list dates earlier count as finished


def place(lat, lon): return (lon + 73.95) * 84478, (lat - 40.73) * 111049


def fetch():
    import urllib.parse, urllib.request
    import shapely
    q = {'$select': 'bin,construction_year,last_status_type,height_roof,the_geom', '$where': "construction_year>=2026 or last_status_type in('Marked for Construction','Initialization','Investigate Construction')", '$limit': 5000, '$order': 'bin'}
    rows = json.load(urllib.request.urlopen('https://data.cityofnewyork.us/resource/5zhs-2jue.json?' + urllib.parse.urlencode(q), timeout=180)); out = []
    for r in rows:
        h = float(r.get('height_roof') or 0) * .3048
        if h < LOW or 'the_geom' not in r: continue
        c = shapely.geometry.shape(r['the_geom']).representative_point(); out.append([round(c.y, 5), round(c.x, 5), round(h, 1), int(r.get('construction_year') or 0)])
    json.dump(dict(source="NYC Building Footprints (NYC Open Data, set 5zhs-2jue): footprints dated 2026 or later or marked for construction, 12 m and higher: latitude and longitude of a point inside, height of the roof in metres, year", list=out), open(LIST, 'w'), separators=(',', ':')); print(len(out), 'sites')


def main(a):
    if a[:1] == ['--fetch']: return fetch()
    import shapely
    import fronts_south
    from public import squares
    site = a[0]; rows = json.load(open(LIST))['list']; all_, _ = fronts_south.read(os.path.join(site, 'icons.json')); hulls = np.array([shapely.MultiPoint(np.vstack([p[:, :2] for s, p in b.faces]) + (b.x, b.y)).convex_hull for b in all_], object); drawn = shapely.STRtree(hulls)
    houses = squares(site); rings = np.array([shapely.Polygon(r) for r, _, _ in houses], object); tree = shapely.STRtree(rings); out = []; lost = 0; used = set()
    for lat, lon, high, year in rows:
        if (lat, lon) in FINISHED: continue
        if 0 < year < SINCE: continue   # still marked for construction in the list, but dated years ago: most stand finished today (One Clinton in Brooklyn Heights, 2019, had an orange net)
        x, y = place(lat, lon); pt = shapely.Point(x, y); i = tree.query(pt, predicate='intersects'); ring = street = None
        if len(i):
            k = int(i[0])
            if ('h', k) in used: continue
            used.add(('h', k)); ring, street, h = houses[k]; high = max(h, LOW) if h > 6 else high
        else:
            i = [k for k in drawn.query(pt, predicate='intersects') if hulls[k].area < 20000]
            if i and ('d', int(i[0])) not in used: k = int(i[0]); used.add(('d', k)); ring = np.array(hulls[k].exterior.coords)[:-1]; street = np.ones(len(ring), bool); high = max(float(p[:, 2].max()) for s, p in all_[k].faces)
        if ring is None or len(ring) < 3 or shapely.Polygon(ring).area < 60: lost += 1; continue
        if (ring[:, 0] * np.roll(ring[:, 1], -1) - np.roll(ring[:, 0], -1) * ring[:, 1]).sum() < 0: ring = ring[::-1]; street = np.roll(street[::-1], -1)   # against the clock, so that outside is to the right of each wall
        c = shapely.Polygon(ring).representative_point(); cx, cy = c.x, c.y
        out.append([round(cx, 1), round(cy, 1), round(float(high), 1), int(high >= CRANE), [int(round(v * 10)) for v in (ring - (cx, cy)).ravel()], ''.join('1' if s else '0' for s in street)])
    about = 'Building sites (tools/sites/build.py): [x, y of a point inside, height in metres, 1 if a tower crane stands there, the outline against the clock in 0.1 m from that point, for each wall 1 if it stands on a street]. Which houses: the city\'s list of footprints. All that stands there is made up.'
    json.dump(dict(about=about, list=out), open(os.path.join(site, 'sites.json'), 'w'), separators=(',', ':')); print(len(out), 'building sites,', sum(r[3] for r in out), 'with a crane;', lost, 'not on the map')


if __name__ == '__main__': main(sys.argv[1:])
