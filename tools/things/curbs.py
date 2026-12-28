"""The curbs of New York City, from the city's roadbed polygons.   curbs.py RAW OUT.pkl

RAW holds rb0.geojson, rb1.geojson ... (i36f-5ih7, "Roadbed", NYC Open Data), half a gigabyte, so they are read in pieces.
OUT.pkl gets the polygons in map metres, straightened to 10 cm.
"""
import glob, json, pickle, sys
import numpy as np, shapely
KX, KY, LON0, LAT0 = 84478, 111049, -73.95, 40.73


def features(path, size=1 << 24):
    """The features of a GeoJSON file one by one, without holding all of it."""
    mark, left, read = '{"type":"Feature",', '', json.JSONDecoder().raw_decode
    with open(path, encoding='utf8') as f:
        for more in iter(lambda: f.read(size), ''):
            parts = (left + more).split(mark)
            for p in parts[1:-1]: yield read(mark + p)[0]
            left = mark + parts[-1] if len(parts) > 1 else parts[0]
    for p in left.split(mark)[1:]: yield read(mark + p)[0]


def roads(raw):
    out, seen = [], set()
    for path in sorted(glob.glob(raw + '/rb[0-9].geojson')):
        for f in features(path):
            g = f['geometry']; who = f['properties'].get('source_id')
            if not g or who in seen and who not in (None, '0.0', '0'): continue
            seen.add(who)
            for rings in g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]:
                rings = [(np.array(r, float)[:, :2] - (LON0, LAT0)) * (KX, KY) for r in rings if len(r) > 3]
                if rings: out.append(shapely.Polygon(rings[0], rings[1:]))
    return shapely.make_valid(shapely.simplify(np.array(out), .1))


if __name__ == '__main__':
    all = roads(sys.argv[1]); pickle.dump(all, open(sys.argv[2], 'wb')); print(len(all), 'roadbeds,', round(shapely.area(all).sum() / 1e6, 1), 'square km')
