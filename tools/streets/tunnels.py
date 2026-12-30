"""Takes the roadways of the four road tunnels off the rivers: the city's drawing of its roads runs on under the water, and under the Battery.      usage: python3 tools/streets/tunnels.py site/data      (once after tools/streets/pack.py)"""
import base64
import glob
import json
import sys
import zlib

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

LINES = [[(-4990, 3660), (-4490, 3340)], [(-6330, -300), (-5400, -400)], [(-5560, -3250), (-5010, -4830)], [(-1320, 1790), (-880, 1400)]]   # Lincoln, Holland, Brooklyn-Battery, Queens-Midtown; roughly, in metres
# Under the Battery the Brooklyn-Battery Tunnel and the underpass of the FDR Drive run below the park, and their roadways lay across its lawns, Castle Clinton and the East Coast Memorial: there they go on land too.
# No road runs inside the park, so all asphalt goes. The outline is the park's (OpenStreetMap), drawn in by 6 m on the side of the streets and out over the water on the other; street-shapes.js has the same one for curbs and paint.
BATTERY = [(-5712, -2868), (-5657, -2863), (-5655, -2813), (-5513, -2810), (-5444, -2833), (-5456, -2985), (-5439, -3028), (-5402, -3075), (-5402, -3090), (-5417, -3107), (-5419, -3181), (-5443, -3179), (-5446, -3159), (-5473, -3149), (-5489, -3182), (-5483, -3194), (-5500, -3250), (-5540, -3240), (-5570, -3205), (-5645, -3118), (-5730, -2990), (-5745, -2925)]
under = Polygon(BATTERY)
data = sys.argv[1]; near = [LineString(v).buffer(140) for v in LINES]; wet = unary_union(near); near.append(under); land = []
for rings in json.load(open(data + '/base.json'))['land']:
    p = [np.cumsum(np.array(r, float).reshape(-1, 2), 0) / 10 for r in rings]
    if len(p[0]) > 3 and any(Polygon(p[0]).buffer(0).intersects(n) for n in near): land.append(Polygon(p[0], [q for q in p[1:] if len(q) > 3]).buffer(0))
land = unary_union([v.intersection(wet) for v in land]).buffer(1.5); total = 0
for f in sorted(glob.glob(data + '/g/*.json')):
    d = json.load(open(f)); hit = 0
    for key, v in d.items():
        if not isinstance(v, str): continue
        i, j = map(int, key.split('_')); box = Polygon([(i * 2000, j * 2000), (i * 2000 + 2000, j * 2000), (i * 2000 + 2000, j * 2000 + 2000), (i * 2000, j * 2000 + 2000)])
        if not any(n.intersects(box) for n in near): continue
        raw = zlib.decompress(base64.b64decode(v), -15); size = int(np.frombuffer(raw[:4], '<u4')[0]); b = raw[8:8 + size]; at = 0; out = bytearray(); cut = 0
        def signed():
            global at
            n = k = 0
            while True:
                c = b[at]; at += 1; n |= (c & 127) << k; k += 7
                if c < 128: break
            return -(n + 1) // 2 if n & 1 else n // 2
        def put(n):
            n = -2 * n - 1 if n < 0 else 2 * n
            while n > 127: out.append(n & 127 | 128); n >>= 7
            out.append(n)
        for t in range(16):
            ox, oy = i * 2000 + t % 4 * 500, j * 2000 + t // 4 * 500; list_ = []
            for _ in range(signed()):
                kind, way = signed(), signed(); rings = []
                for _ in range(signed()): n = signed(); rings.append(np.cumsum([(signed(), signed()) for _ in range(n)], 0) if n else np.zeros((0, 2), int))
                p = Polygon(rings[0] / 10 + (ox, oy), [r / 10 + (ox, oy) for r in rings[1:] if len(r) > 2]).buffer(0) if len(rings) and len(rings[0]) > 2 else None
                if kind == 0 and p is not None and any(n.intersects(p) for n in near):
                    off = unary_union([p.intersection(wet).difference(land), p.intersection(under)]); off = unary_union([g for g in getattr(off, 'geoms', [off]) if g.area > 40])
                    if off.area > 40:
                        cut += off.area; rest = p.difference(off.buffer(.02))
                        for g in getattr(rest, 'geoms', [rest]):
                            if g.geom_type == 'Polygon' and g.area > 4: list_.append((kind, way, [np.round((np.array(r.coords)[:-1] - (ox, oy)) * 10).astype(int) for r in [g.exterior, *g.interiors]]))
                        continue
                list_.append((kind, way, rings))
            put(len(list_))
            for kind, way, rings in list_:
                put(kind); put(way); put(len(rings))
                for r in rings:
                    put(len(r)); last = (0, 0)
                    for x, y in r: put(int(x - last[0])); put(int(y - last[1])); last = (x, y)
        if cut: z = zlib.compressobj(9, zlib.DEFLATED, -15); d[key] = base64.b64encode(z.compress(np.array([len(out), *np.frombuffer(raw[4:8], '<u4')], '<u4').tobytes() + bytes(out) + raw[8 + size:]) + z.flush()).decode(); hit += cut
    if hit: json.dump(d, open(f, 'w'), separators=(',', ':')); print(f, round(hit), 'square metres'); total += hit
print(round(total), 'square metres of road taken off the water and the Battery')

# highways.json has the lanes of roads for through traffic, with cars and tall lamps: one led out of the tunnel through the castle and the memorial.
f = data + '/highways.json'; d = json.load(open(f)); gone = 0
for key, rows in d.items():
    i, j = map(int, key.split('_')); keep = []
    for w in rows:
        p = np.cumsum(np.array(w[2:], float).reshape(-1, 2), 0) / 10 + (i * 2000, j * 2000); line = LineString(p) if len(p) > 1 else None
        if line is None or not line.intersects(under): keep.append(w); continue
        gone += line.intersection(under).length
        for g in getattr(line.difference(under), 'geoms', [line.difference(under)]):
            if g.length > 15: q = np.round((np.array(g.coords) - (i * 2000, j * 2000)) * 10).astype(int); keep.append([*w[:2], *q[0].tolist(), *np.diff(q, axis=0).ravel().tolist()])
    d[key] = keep
if gone: json.dump(d, open(f, 'w'), separators=(',', ':'))
print(round(gone), 'metres of lanes taken out of the Battery')
