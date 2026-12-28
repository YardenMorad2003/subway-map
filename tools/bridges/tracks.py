#!/usr/bin/env python3
"""Lets the rails follow the decks of the great bridges: puts new corners into the lines, on the straight way between the old ones, at the height of the deck.

usage: python3 tools/bridges/tracks.py site/data      (run it again after tools/build_network.py or tools/build_rail.py; lines done already are left alone)
"""
import json
import math
import sys

LIFT = .5   # metres: the foot of the rails above the deck

site = sys.argv[1]; great = [b for b in json.load(open(f'{site}/bridges.json'))['great'] if b['name'] in ('Manhattan', 'Williamsburg', 'Hell Gate')]
for f in ('network', 'rail'):
    net = json.load(open(f'{site}/{f}.json')); N = net['nodes']; more = {}

    def split(a, b):
        """The new corners between two, or none."""
        if (b, a) in more: return more[b, a][::-1]
        if (a, b) in more: return more[a, b]
        out = []; p, q = ([N[i * 3 + k] / 10 for k in range(3)] for i in (a, b)); long = math.hypot(q[0] - p[0], q[1] - p[1])
        for g in great if long > 100 and max(p[2], q[2]) > 0 else []:
            (x, y), (u, v), (s0, s1) = g['at'], g['way'], g['s']; along = lambda c: (c[0] - x) * u + (c[1] - y) * v; off = lambda c: (c[1] - y) * u - (c[0] - x) * v; sp, sq = along(p), along(q)
            cut = [(s - sp) / (sq - sp) for s in range(s0, s1 + 1, 20)] if abs(sq - sp) > 1 else []; cut = sorted(t for t in cut if 0 < t < 1)
            if len(cut) < 4 or max(abs(off(p) + (off(q) - off(p)) * t) for t in cut) > g['half']: continue
            for t in cut:
                s = (sp + (sq - sp) * t - s0) / 20; i = min(int(s), len(g['high']) - 2); h = g['high'][i] + (g['high'][i + 1] - g['high'][i]) * (s - i) + LIFT
                out.append(len(N) // 3); N.extend(round(c * 10) for c in (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, h))
            print(f, g['name'], len(cut), 'corners,', round(p[2], 1), 'm to', round(q[2], 1), 'm')
        more[a, b] = out; return out

    def through(ids): return [ids[0], *(k for a, b in zip(ids, ids[1:]) for k in (*split(a, b), b))]

    for s in net['shapes']: s[1] = through(s[1])
    for t in net['tracks']: t[2] = through(t[2])
    if any(more.values()): json.dump(net, open(f'{site}/{f}.json', 'w'), separators=(',', ':'), ensure_ascii=False)
