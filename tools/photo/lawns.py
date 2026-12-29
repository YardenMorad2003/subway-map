"""Paints a few lawns by hand that the city's photos, taken before the grass is green, show brown or black: those on Riverside State Park, and the one on the roof of Fordham's halls beside Lincoln Center, which lies in the shade in every photo.

usage: python3 tools/photo/lawns.py site/data      after newer.py, pools.mjs, sites.py and gone.py; safe to run again. The outlines are read off the city's photo of 2024
"""
import json
import math
import sys

from shapely.geometry import Polygon, box

C = 500   # side of a cell of p/new.json; its shapes end with the same corner twice, as those of gone.py do, so that they can be told from others
LAWNS = [(98, [(-541, 10862), (-485, 10842), (-472, 10808), (-484, 10776), (-512, 10760), (-552, 10753), (-568, 10790)]), (98, [(-507, 10749), (-465, 10759), (-481, 10723), (-497, 10731)]), (98, [(-544, 10677), (-523, 10667), (-537, 10636), (-558, 10647)]),
         (98, [(-712, 10538), (-684, 10526), (-677, 10500), (-678, 10470), (-692, 10470), (-700, 10497), (-716, 10514)]), (98, [(-660, 10449), (-620, 10446), (-592, 10452), (-582, 10436), (-600, 10413), (-634, 10428)]),
         (97, [(-3017, 4588), (-3003, 4595), (-2967, 4573), (-2971, 4563), (-2944, 4545), (-2942, 4528), (-2950, 4521), (-2982, 4534), (-2990, 4547), (-3021, 4549), (-3028, 4569)])]

file = sys.argv[1] + '/p/new.json'; new = {k: [s for s in v if not (s[0] in (97, 98) and s[-1] == s[-3] and s[-2] == s[-4])] for k, v in json.load(open(file)).items()}
for code, ring in LAWNS:
    g = Polygon(ring); a, b, c, d = g.bounds
    for i in range(math.floor(a / C), math.floor(c / C) + 1):
        for j in range(math.floor(-d / C), math.floor(-b / C) + 1):
            part = g.intersection(box(i * C, -(j + 1) * C, (i + 1) * C, -j * C))
            for p in getattr(part, 'geoms', [part]):
                if p.geom_type == 'Polygon' and p.area > 4: q = [round(v) for x, y in p.exterior.coords[:-1] for v in (x - i * C, -y - j * C)]; new.setdefault(f'{i}_{j}', []).append([code, *q, *q[-2:]])
json.dump({k: v for k, v in new.items() if v}, open(file, 'w'), separators=(',', ':')); print(len(LAWNS), 'lawns')
