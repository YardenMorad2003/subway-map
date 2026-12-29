"""More wooden water tanks. The laser scan of 2017 shows a tank only where enough of its points hit it, and on most old lofts it found a box at best, although nearly every house of that age and height has one.

usage: python3 tools/shapes/tanks.py site/data                         puts the tanks of tanks.json into tops.json, after on_roofs.py; may run again at any time
       python3 tools/shapes/tanks.py site/data --make NAMES.json       looks for places on the buildings named there and writes tanks.json: {name: [[x, y, foot, radius, height], ...]}, metres

Known: which houses are old enough (built before 1945, 28 m or higher), and that such houses have tanks because the city's water pressure ends at about the sixth floor.
Made up: which of them (three in four), where on the roof (on the lift house if there is room, otherwise beside it), their size. A tank that the scan did find stays, and its house gets no other.
"""
import base64
import json
import os
import sys
import zlib

import numpy as np
import shapely
import shapely.affinity

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'icons')); CELL = 2000; WOOD = (112, 88, 66)


def read(v):
    b = zlib.decompress(base64.b64decode(v), -15); n = int(np.frombuffer(b[:4], '<u4')[0]); a = np.frombuffer(b[4:], np.uint8).reshape(13, n).astype(int)
    return np.stack([a[0] | a[1] << 8, a[2] | a[3] << 8, a[4] | a[5] << 8, *a[6:]], 1)   # height of the roof, x, y, half width, half depth, turn, height, red, green, blue


def write(t):
    two = lambda v: np.stack([v & 255, v >> 8]).astype(np.uint8).tobytes(); z = zlib.compressobj(9, zlib.DEFLATED, -15)
    raw = np.uint32(len(t)).tobytes() + b''.join(two(t[:, i]) for i in range(3)) + b''.join(t[:, i].astype(np.uint8).tobytes() for i in range(3, t.shape[1])); return base64.b64encode(z.compress(raw) + z.flush()).decode()


def things(tops):
    """All of them on the map, in metres: x, y, height of the roof, half width, half depth, height, turn."""
    out = []
    for k, v in tops.items(): i, j = map(int, k.split('_')); t = read(v); out.append(np.stack([t[:, 1] / 10 + i * CELL, t[:, 2] / 10 + j * CELL, t[:, 0] / 10, t[:, 3] * .2, t[:, 4] * .2, t[:, 6] / 10, t[:, 5] * np.pi / 256], 1))
    return np.concatenate(out)


def places(faces, near, r, many):
    """Where on these level roofs [(height, shape)] a tank of radius r finds room: on the highest small roof, else beside whatever stands on the main one."""
    boxes = [shapely.affinity.translate(shapely.affinity.rotate(shapely.box(-w, -d, w, d), a, (0, 0), use_radians=True), x, y) for x, y, z, w, d, h, a in near]; top = max(z for z, _ in faces); above = shapely.Polygon(); seen = []
    for z, g in sorted(faces, key=lambda f: -f[0]):
        if z < top - 16: break
        seen.append((z, shapely.make_valid(g - above))); above = above | g.buffer(.05)
    on = [(z + h, q) for (x, y, z, w, d, h, a), q in zip(near, boxes) if min(w, d) > r + .1 and 2 < h < 9 and w * d < 60]; roofs = [(z, g, True) for z, g in on] + [(z, g, False) for z, g in seen if g.area > 18]
    roofs.sort(key=lambda f: -f[0]); core = shapely.union_all([g for z, g, _ in roofs if g.area < 160] or boxes or [roofs[0][1].centroid if roofs else shapely.Point(0, 0)])
    for z, g, box in roofs:
        room = g.buffer(-r - (.1 if box else .6))
        if not box: room = room - shapely.union_all([q.buffer(r + .3) for q, n in zip(boxes, near) if n[2] + n[5] > z + .3])
        if room.is_empty or room.area < .05: continue
        x0, y0, x1, y1 = room.bounds; X, Y = (v.ravel() for v in np.meshgrid(np.arange(x0, x1 + .01, .5), np.arange(y0, y1 + .01, .5))); p = shapely.points(np.r_[X, room.centroid.x], np.r_[Y, room.centroid.y]); p = p[shapely.dwithin(room, p, .02)]
        if not len(p): continue
        goal = g.centroid if g.area < 160 else core; p = p[np.argsort(shapely.distance(p, goal))]; first = p[0]; out = [first]
        if many > 1 and (q := p[(shapely.distance(p, first) > 2 * r + .5) & (shapely.distance(p, first) < 2 * r + 3)]).size: out.append(q[0])
        return [(q.x, q.y, z) for q in out]
    return []


def make(site, names):
    from fold import unfolded
    d = json.load(open(f'{site}/icons.json')); v = unfolded(d).astype(float); T = things(json.load(open(f'{site}/tops.json'))); tree = shapely.STRtree(shapely.points(T[:, :2])); at = 0; out = {}; had = 0
    for name, ox, oy, high, count in d['list']:
        level = []
        for _ in range(count):
            n = int(v[at + 1])
            if name in names:
                p = v[at + 2:at + 2 + 3 * n].reshape(-1, 3) / 20 + (ox, oy, 0)
                if np.ptp(p[:, 2]) < .2 and p[0, 2] > 9 and (g := shapely.make_valid(shapely.Polygon(p[:, :2]))).area > .5: level.append((p[:, 2].max(), g))
            at += 2 + 3 * n
        if not level or max(z for z, _ in level) < 28: continue
        shape = shapely.union_all([g for _, g in level]); near = T[tree.query(shape.buffer(.5), predicate='contains')]; k = zlib.crc32(name.encode())
        if (near[:, 4] == 0).any(): had += 1; continue
        if k % 100 >= 78: continue
        flat = {}; [flat.setdefault(round(z * 2) / 2, []).append(g) for z, g in level]; r = 1.75 + k // 100 % 7 * .1; h = 5.6 + k // 700 % 9 * .25
        for x, y, z in places([(z, shapely.union_all(g)) for z, g in flat.items()], near, r, 2 if shape.area > 1300 and k % 3 else 1): out.setdefault(name, []).append([round(x, 1), round(y, 1), round(z, 1), round(r, 1), round(h, 1)])
    json.dump(out, open(f'{HERE}/tanks.json', 'w'), separators=(',', ':')); print(len(names), 'old houses,', had, 'with a tank in the scan,', len(out), 'get', sum(map(len, out.values())))


if __name__ == '__main__':
    site = sys.argv[1]
    if '--make' in sys.argv: make(site, set(json.load(open(sys.argv[-1]))))
    tops = json.load(open(f'{site}/tops.json')); T = things(tops); tree = shapely.STRtree(shapely.points(T[:, :2])); more = {}; put = 0
    for x, y, z, r, h in (t for l in json.load(open(f'{HERE}/tanks.json')).values() for t in l):
        if any(T[i, 4] == 0 for i in tree.query(shapely.Point(x, y), predicate='dwithin', distance=2.)): continue
        i, j = int(x // CELL), int(y // CELL); more.setdefault(f'{i}_{j}', []).append([round(z * 10), round((x - i * CELL) * 10), round((y - j * CELL) * 10), round(r / .2), 0, (put * 37) % 256, round(h * 10), *WOOD]); put += 1
    for k, l in more.items(): t = np.array(l); tops[k] = write(np.concatenate([read(tops[k]), t]) if k in tops else t)
    json.dump(dict(sorted(tops.items())), open(f'{site}/tops.json', 'w'), separators=(',', ':')); print(put, 'more water tanks')
