"""What is written on well-known buildings: names cut into friezes, bronze and steel letters over entrances, big letters on roofs and marquees, painted wall signs.

    python3 tools/signs/lettering.py site/data            writes site/data/lettering.json from the finished site/data/icons.json  (--list prints the table)

The wording is in lettering_rows.py, each line with the place it was read: the city's landmark designation reports, word for word. This tool only finds where
on the drawn building the words go: the wall of the nearest drawn building that looks the way the row says (`faces`, a compass bearing), at the row's height
above the sidewalk, in the middle of the longest unbroken stretch of that wall. Where the drawn front has a band without windows close to that height
(a frieze, a cornice course), the words move onto it. Colours of cut letters follow the wall's own colour, a shade darker, as a shadow in the cut would be.
A row with `roof=True` stands on the roof instead, over the edge of the highest wall that looks that way (`up` is then its height above that edge).
Where the drawn wall has windows at that spot, the words get a plain panel behind them (a stone tablet, a dark metal fascia): the real fronts have a frieze or a tablet there that the drawn ones lack.

Run it after everything that changes the walls of drawn buildings (build.py with its fronts). It needs nothing but icons.json.
site/js/lettering.js draws the file. Not real: heights above the sidewalk, sizes of letters, the typefaces (only what every device has), and the exact spot along the wall.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'icons'))

STYLE = dict(carved=0, bronze=1, steel=2, gilt=3, neon=4, painted=5, roof=6, bulbs=7)   # the order site/js/lettering.js knows
BEARING = dict(N=0, NE=45, E=90, SE=135, S=180, SW=225, W=270, NW=315,
               # Manhattan's grid above Houston Street: "uptown" is 29 degrees east of north
               uptown=29, east=119, downtown=209, west=299)
PANEL = dict(carved=1.06, gilt=1.06, bronze=.22, steel=.2)   # letters of these kinds get a panel behind them where the drawn wall has windows there: so many times as light as the wall (a stone tablet, a dark metal fascia)
SOLID = .03   # a wall pattern with less window than this is a band of stone


def place(lat, lon): return (lon + 73.95) * 84478, (lat - 40.73) * 111049


def hexed(c): return ''.join(f'{int(round(min(max(float(v), 0), 1) ** (1 / 2.2) * 255)):02x}' for v in c)


def planes(b, styles):
    """The upright walls of a building, sorted into planes: [(bearing in degrees, how far out, [(from, to, low, high, style), ...]), ...]. Lengths along the wall run to the left as seen from outside... see `put`."""
    out = []
    for s, p in b.faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); l = np.linalg.norm(n)
        if l < .5 or abs(n[2]) > .05 * l: continue
        n = n[:2] / np.linalg.norm(n[:2]); a = math.degrees(math.atan2(n[1], n[0])); t = np.array([-n[1], n[0]]); d = float(p[:, :2].mean(0) @ n); u = p[:, :2] @ t
        for q in out:
            if abs((q[0] - a + 180) % 360 - 180) < 3 and abs(q[1] - d) < .4: break
        else: q = [a, d, n, []]; out.append(q)
        q[3].append((float(u.min()), float(u.max()), float(p[:, 2].min()), float(p[:, 2].max()), int(s)))
    return out


def runs(parts, z):
    """Unbroken stretches of a plane at height z."""
    spans = sorted((a, b) for a, b, lo, hi, s in parts if lo <= z <= hi and b - a > .05); out = []
    for a, b in spans:
        if out and a <= out[-1][1] + .4: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out


def put(row, all_, styles, centres):
    """Where a row's words go: (x, y, z, turn, width, colour of the wall there) or None with the reason."""
    x, y = place(*row['at']); want = BEARING.get(row['faces'], row['faces']); z = row['up']
    if row.get('on'): near = [b for b in all_ if b.name == row['on']]
    else:
        idx = np.nonzero(np.hypot(centres[:, 0] - x, centres[:, 1] - y) < 260)[0]; best = (1e9, None)
        for i in idx:
            b = all_[i]; q = np.vstack([p[:, :2] for s, p in b.faces]) + (b.x, b.y); d = float(np.hypot(q[:, 0] - x, q[:, 1] - y).min()); inside = q[:, 0].min() <= x <= q[:, 0].max() and q[:, 1].min() <= y <= q[:, 1].max()
            d = min(d, 3.) if inside else d + 3
            if d < best[0]: best = (d, b)
        near = [best[1]] if best[1] is not None and best[0] < 45 else []
    if not near: return None, 'no drawn building there'
    b = near[0]; found = None; peak = max(float(p[:, 2].max()) for s, p in b.faces)
    for a, d, n, parts in planes(b, styles):
        off = abs((90 - a - want + 180) % 360 - 180)   # a is measured from east against the clock, a bearing from north with it
        if off > row.get('within', 50): continue
        top = max(hi for _, _, lo, hi, _ in parts) if row.get('roof') else None   # letters that stand on the roof: over the top of the highest wall that looks that way
        if top is not None and top < peak * .7: continue
        for u0, u1 in runs(parts, z if top is None else top - .3):
            long = u1 - u0
            if long < 3: continue
            enough = long >= min(row['wide'], 8) * .8   # room for the words: then the wall that stands furthest out wins, else the longest
            score = (1000 + d * (1 if row.get('fore', True) else 0) + min(long, row['wide'] * 1.5) * .05 if enough else long) - off * .2
            if top is not None: score += top * 2
            if found is None or score > found[0]: found = (score, a, d, n, parts, u0, u1, top)
    if found is None: return None, f'{b.name}: no wall looks {row["faces"]} at {z} m'
    _, a, d, n, parts, u0, u1, top = found; t = np.array([-n[1], n[0]]); u = (u0 + u1) / 2 + row.get('along', 0); u = min(max(u, u0 + .5), u1 - .5)
    here = [(lo, hi, s) for a_, b_, lo, hi, s in parts if a_ - .1 <= u <= b_ + .1]; note = ''
    band = [(abs((lo + hi) / 2 - z), lo, hi) for lo, hi, s in here if (s == 0 or styles[s][2] == 3 or (styles[s][5] - styles[s][4]) * (styles[s][7] - styles[s][6]) < SOLID) and row['tall'] * 1.15 <= hi - lo <= 5 and abs((lo + hi) / 2 - z) < 3.6 and lo > 3]
    if band and row.get('snap', True): _, lo, hi = min(band); z = (lo + hi) / 2; note = 'on a band'
    wall = next((s for lo, hi, s in here if lo <= z <= hi), 0); colour = styles[wall][8:11] if wall else (.5, .48, .44)
    holes = bool(wall) and styles[wall][2] != 3 and (styles[wall][5] - styles[wall][4]) * (styles[wall][7] - styles[wall][6]) >= SOLID   # windows behind the words: they get a panel
    if os.environ.get('SAY') == '2': note += ' | ' + ' '.join(f"{lo:.1f}-{hi:.1f}{'' if s and styles[s][2] != 3 and (styles[s][5] - styles[s][4]) * (styles[s][7] - styles[s][6]) >= SOLID else '='}" for lo, hi, s in sorted(set(here)))
    if top is not None: z = top + row['up'] + row['tall'] * .5; holes = False; note = f'on the roof edge at {top:.1f} m'   # `up` is then metres from the roof to the letters' feet
    p = n * (d + row.get('out', 0) - (.6 if top is not None else 0)) + t * u + (b.x, b.y); wide = min(row['wide'], u1 - u0 - .8)
    return (round(float(p[0]), 1), round(float(p[1]), 1), round(z, 2), round(a) % 360, round(wide, 1), colour, holes), f'{b.name}, {u1 - u0:.0f} m of wall {note}'


def ink(row, wall):
    """The colour of the letters, as hex."""
    if row.get('colour'): return row['colour']
    w = np.asarray(wall, float); light = float(w @ (.2126, .7152, .0722)); k = row['style']
    if k == 'carved' and row.get('gilt'): return 'c9a24a'
    if k == 'carved': return hexed(w * .26 if light > .11 else np.minimum(w * 2.6 + .05, .8))   # the shadow in the cut; on dark stone the cut shows lighter
    if k == 'painted': return 'e9e4d6' if light < .3 else '2a2723'
    return dict(bronze='6a5233' if light > .16 else 'a8875a', steel='c9ccd0' if light < .45 else '5d6268', gilt='c9a24a', neon='ff5a3c', roof='e8e6e0', bulbs='ffd9a0')[k]


def main(a):
    from lettering_rows import ROWS
    if a[0] == '--list':
        for r in ROWS: print(f"{r['text']!r:50} {r['style']:8} {r['src']}: {r['says'][:110]}")
        return
    import fronts_south
    all_, _ = fronts_south.read(os.path.join(a[0], 'icons.json')); styles = fronts_south.STYLES; centres = np.array([[b.x, b.y] for b in all_]); out = []; lost = 0
    for r in ROWS:
        got, note = put(r, all_, styles, centres)
        if os.environ.get('SAY'): print(f"{r['text'][:34]:36}", note)
        if got is None: lost += 1; print('not placed:', r['text'], '-', note); continue
        x, y, z, turn, wide, wall, holes = got; out.append([x, y, z, turn, wide, r['tall'], STYLE[r['style']], r.get('face', -1), ink(r, wall), int(bool(r.get('night'))), r['text']])
        if r.get('panel', holes and r['style'] in PANEL): out[-1].append(r['panel'] if isinstance(r.get('panel'), str) else hexed(np.asarray(wall, float) * PANEL[r['style']]))
        legs = r['up'] + .3 if r.get('roof') else 0   # a steel frame under letters that stand free: so many metres down from their feet
        if legs: out[-1] += [''] * (12 - len(out[-1])) + [round(legs, 1)]
    json.dump({'about': 'Words on buildings, see tools/signs/lettering.py: x, y, height of the middle, the way the wall looks (degrees from east), width, height of the letters, kind, typeface, colour, lit at night, words, where there is one the colour of a panel behind the words (else nothing or an empty text), and for letters that stand free the height of the steel frame under them', 'list': out},
              open(os.path.join(a[0], 'lettering.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(out)} inscriptions on buildings, {lost} not placed')


if __name__ == '__main__': main(sys.argv[1:])
