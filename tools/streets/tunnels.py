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
# Under the Battery the Brooklyn-Battery Tunnel and the underpass of the FDR Drive run below the park, and their roadways lay across its lawns and the East Coast Memorial: there they go on land too.
# The four lines are OpenStreetMap's (tunnel=yes), the outline is the park's, drawn in by 6 m.
UNDER = [[(-5533, -2809), (-5541, -2837), (-5550, -2889), (-5557, -2954), (-5559, -2998), (-5557, -3051), (-5550, -3110), (-5532, -3199)], [(-5510, -3221), (-5532, -3128), (-5542, -3050), (-5544, -3014), (-5542, -2956), (-5535, -2891), (-5526, -2841), (-5518, -2811)],
         [(-5642, -2838), (-5629, -2906), (-5588, -3044), (-5574, -3083), (-5538, -3136), (-5525, -3149), (-5487, -3178)], [(-5482, -3170), (-5519, -3142), (-5530, -3129), (-5555, -3094), (-5569, -3068), (-5619, -2903), (-5629, -2856), (-5632, -2812)]]
BATTERY = [(-5705, -2876), (-5657, -2863), (-5635, -2812), (-5513, -2810), (-5444, -2833), (-5456, -2985), (-5439, -3028), (-5402, -3075), (-5402, -3090), (-5417, -3107), (-5419, -3181), (-5443, -3179), (-5446, -3159), (-5473, -3149), (-5489, -3182), (-5483, -3194), (-5504, -3227), (-5544, -3186), (-5614, -3103), (-5696, -2978), (-5710, -2929)]
under = unary_union([LineString(v).buffer(16) for v in UNDER]).intersection(Polygon(BATTERY))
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
