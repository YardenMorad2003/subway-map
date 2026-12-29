"""Heights of drawn buildings after the city's laser scan of 2017. The city's 3-D model and OpenStreetMap are a few metres off for some towers, now and then 10 to 20.

heights.json holds for such a building pairs [height as drawn, height in the scan] of its flat roofs. settled() moves everything between them along, and what stands on the highest one with it; the ground floor keeps its height.
build.py calls it last, after what rims.py and tops.py put on the roofs, because those are measured from the heights as drawn. For the same reason TOPS=0, with which scan_tops.py wants its buildings, leaves the heights alone too.

usage: python3 tools/icons/heights.py lower wallst village midrise      measures the buildings of these files anew; needs scan_tops.py with what that needs, and tall-models.pkl as build.py does. About 6 minutes for 600
       python3 tools/icons/heights.py tops lower wallst village midrise    looks for the machine floors of all buildings that move and of those in DRAWN, writes machines-lower.json for tops.py; after the other one. A minute
A pair is written only where most of a roof agrees with it, and a building only if it fits the scan clearly better afterwards. Buildings younger than the scan are left as they are.
"""
import importlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); FILE = HERE + '/heights.json'
# read off the scan by eye, because their roofs are too uneven for the rule; the two at the World Trade Center are the heights their owners give
HAND = {'33 Beekman Street': [[117.3, 105]], '99 Washington Street': [[149, 140]], '65 Broadway (American Express)': [[16.2, 17.5], [77, 90.5], [85, 99.5]], '2 Rector Street': [[18, 12], [97, 109], [104, 114]], '21 West Street': [[34, 38.5], [54, 58], [71, 77.5], [88, 95], [101, 109.5], [108, 115], [111, 120]], '32 Broadway': [[55.8, 12], [73.4, 74.5]], 'The Rollins (145 Clinton Street)': [[7.2, 10.5], [25.2, 25.2], [39.6, 37.8], [48.8, 50.5]],
        'The Dominick': [[25.2, 17.6], [138.4, 143.5]],
        '3 World Trade Center': [[75, 62.8], [220, 219], [281, 284], [352, 329]], '4 World Trade Center': [[25, 23], [220, 218], [310, 297.5]]}
# drawn from the scan already, or changed since 2017
LEAVE = {'111 Murray Street', '44 Union Square (Tammany Hall)', '25 Water Street', 'Battery Maritime Building', 'Paulson Center', 'W Union Square (Guardian Life)', 'Stuyvesant High School'}

DRAWN = ('One Police Plaza', 'New York County Courthouse', 'Daniel Patrick Moynihan Courthouse', '225 Broadway (Transportation Building)', '101 Warren Street', "Hugh O'Neill Building", '280 Broadway (Sun Building)', 'B. Altman', 'Cammeyer', 'Hotel Indigo', 'Murry Bergtraum', 'Seward Park Campus',
         'The Standard East Village', 'Jefferson Market Library', "O'Toole", 'One Jackson Square', '160 Leroy', '200 Rector Place')   # by hand from the scan, with what stands on their roofs


def moved(pairs, z):
    """Where the height z goes."""
    low = min(10, .45 * pairs[0][0], .9 * pairs[0][1]); a = [0, low, *(p[0] for p in pairs)]; b = [0, low, *(p[1] for p in pairs)]; return np.where(z > a[-1], z + b[-1] - a[-1], np.interp(z, a, b))


def settled(all_):
    held = {k: v for f in (FILE, HERE + '/heights-jersey.json') if os.path.exists(f) and os.environ.get('TOPS') != '0' for k, v in json.load(open(f)).items()}; n = 0   # the second one from jersey_scan.py
    for b in all_:
        pairs = held.get(b.name)
        if not pairs: continue
        roofs = {(round(float(p[:, 2].min()), 1), round(float(p[:, 2].max()), 1)) for _, p in b.faces if np.ptp(p[:, 2]) < .5 * np.ptp(p[:, :2], axis=0).min()}
        if not all(any(low - .6 < z < high + .6 for low, high in roofs) for z, _ in pairs): continue   # someone has drawn it anew since
        n += 1; b.faces = [(i, np.c_[p[:, :2], moved(pairs, p[:, 2])]) for i, p in b.faces]
    print(n, 'buildings moved to the heights of the laser scan')


def compare(b, threads):
    """Heights as drawn and in the scan above the street, on a grid of half metres, for the roofs of a building."""
    import scan_tops as S
    from scipy import ndimage
    f = [p for _, p in b.faces]; u = np.concatenate(f); x0, y0 = np.floor(u[:, :2].min(0)) - 9; w, h = ((np.ceil(u[:, :2].max(0)) + 9 - (x0, y0)) * 2).astype(int); X, Y = np.meshgrid(x0 + (np.arange(w) + .5) / 2, y0 + (np.arange(h) + .5) / 2)
    D, _ = S.drawn(f, X, Y); L = S.heights(threads, x0 + b.x, y0 + b.y, w, h)
    for _ in range(2): L = np.where(L < -90, ndimage.grey_dilation(L, 3), L)
    stands = D > 3; around = ~ndimage.binary_dilation(stands, iterations=2) & (L > -90); core = ndimage.binary_erosion(stands, iterations=2) & (L > -90)
    if around.sum() < 50 or core.sum() < 60: return None
    street = np.percentile(L[around], 12); count = lambda v: np.histogram(v, np.arange(-60, 60, 1.))[0].max(); i, j = max(((i, j) for i in range(-4, 5) for j in range(-4, 5)), key=lambda q: count((np.roll(L, (q[1], q[0]), (0, 1)) - D)[core]) - 3 * (abs(q[0]) + abs(q[1])))
    return D, np.roll(L, (j, i), (0, 1)) - street, core


def measure(b, threads, far=22):
    """The pairs of a building, or None if it is right, too different or not there yet."""
    from scipy import ndimage
    c = compare(b, threads)
    if c is None: return None
    D, L, core = c; off, levels = L - D, {}
    for k in np.unique(np.round(D / .5).astype(int)[core]):
        level = np.abs(D - k * .5) < .3; m = ndimage.binary_erosion(level, iterations=2) & core
        if m.sum() < 100: continue
        o = off[m]; n, e = np.histogram(o, np.arange(o.min() - 1, o.max() + 2, .5)); at = e[np.convolve(n, [1, 1, 1, 1], 'same').argmax()]; d = float(np.median(o[np.abs(o - at) < 1.2])); one = float(np.median(D[m])), d, float((np.abs(o - d) < 1.5).mean()), m.sum() / 4, float(np.median(o))
        near = next((z for z in levels if abs(z - one[0]) < .8), None)
        if near is None or one[3] > levels[near][3]: levels.pop(near, None); levels[one[0]] = one   # height, how far off, share of the roof that agrees, m2, middle
    l = [levels[z] for z in sorted(levels)]; all_ = sum(q[3] for q in l)
    if not l or any(q[1] < -far and q[2] > .3 and q[3] > .12 * all_ for q in l): return None
    main = max((q for q in l if q[0] > .35 * l[-1][0]), key=lambda q: q[2] * q[3])[1]
    good = [q for q in l if q[0] >= 8 and abs(q[1]) < far and (q[2] >= .55 or q[2] >= .33 and abs(q[4] - q[1]) < 2.5) and q[1] > -.38 * q[0] and (q[1] - main < 1.5 or q[2] >= .75)]   # a part of a roof that stands higher is a machine floor, which tops.py adds
    if not any(abs(q[1]) >= 3.2 and q[3] >= max(80, .07 * all_) for q in good): return None
    pairs = []
    for z, d, *_ in good:
        if not pairs or z + d > pairs[-1][1] + .3: pairs.append([round(z, 1), round(z + d, 1)])
    fits = lambda z: (np.minimum(np.abs(L - z), 15)[core].mean(), (np.abs(L - z) < 1.5)[core].mean()); (far, share), (far_, share_) = fits(D), fits(moved(pairs, D)); return pairs if far_ < .75 * far or far_ < far and share_ > share + .2 else None


def machines(all_):
    """What stands on the roofs of those that move, and of those drawn anew: scan_tops.py finds nothing on a roof that is not where it was drawn. Heights are written as tops.py wants them, before settled() moves them along."""
    import scan_tops as S
    from concurrent.futures import ThreadPoolExecutor
    held = json.load(open(FILE)); threads = ThreadPoolExecutor(16); all_ = [b for b in all_ if b.name in held or any(b.name.startswith(n) for n in DRAWN)]
    def one(b):
        pairs = held.get(b.name); f = [np.c_[p[:, :2], moved(pairs, p[:, 2])] if pairs else p for _, p in b.faces]; r = S.tops(threads, f, (b.x, b.y), 9306) or {}; high = lambda q: q[5] - q[4]; boxes = [q for q in r.get('boxes', ()) if S.large(q) and high(q) < 25 and (min(q[2:4]) > 6 or high(q) < 12) and (min(q[2:4]) > 4.5 or high(q) < 6) and not (b.name.startswith('101 Warren') and q[4] < 20)]   # taller and thinner ones are the next building's edge, and on 101 Warren Street stand pines
        if pairs: z = np.arange(0, 420, .05); to = moved(pairs, z); boxes = [[*q[:4], *(round(float(np.interp(v, to, z)), 2) for v in q[4:6]), q[6]] for q in boxes]
        print(f"{b.name[:44]:44s} fits {r.get('share', 0):.0%} of the roof,", len(boxes), 'boxes', '' if 'boxes' in r else '(not as drawn)', flush=True); return b.name, dict(at=[b.x, b.y], turn=r.get('turn', 0), boxes=boxes)
    with ThreadPoolExecutor(5) as work: out = dict(work.map(one, all_))
    json.dump(dict(sorted(out.items())), open(HERE + '/machines-lower.json', 'w'), separators=(',', ':'), ensure_ascii=False); print(len(out), 'buildings,', sum(len(v['boxes']) for v in out.values()), 'boxes')


if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    if sys.argv[1] == 'tops': machines([b for m in sys.argv[2:] for b in importlib.import_module(m).buildings()]); sys.exit()
    old = json.load(open(FILE)) if os.path.exists(FILE) else {}; all_ = [b for m in sys.argv[1:] for b in importlib.import_module(m).buildings()]; threads = ThreadPoolExecutor(16)
    with ThreadPoolExecutor(6) as work: found = dict(zip([b.name for b in all_], work.map(lambda b: None if b.name in HAND or b.name in LEAVE else measure(b, threads), all_)))
    old = {k: v for k, v in old.items() if k not in found}; old.update({k: v for k, v in found.items() if v}); old.update(HAND); json.dump(dict(sorted(old.items())), open(FILE, 'w'), separators=(',', ':'), ensure_ascii=False)
    print(len(old), 'buildings'); [print(f'{k[:44]:44s}', '  '.join(f'{a:g} to {b:g}' for a, b in v)) for k, v in old.items() if k in found or k in HAND]
