"""What a new version lost against an older one, found by program before anyone looks at pictures.

usage: python3 tools/look/lost.py walls OLD NEW              drawn buildings whose walls lost windows, got darker or bluer, or have hardly a window now; OLD and NEW are two copies of the repository
       python3 tools/look/lost.py pictures OLD NEW OUT [60]  two folders with pictures of the same views under the same names (tools/look/go.py): the places that got flatter, darker or bluer, worst first, as sheets OUT-0.jpg ... of pairs
What is listed is a place to look at, not a fault: most are meant. For the streets: node tools/look/lost.mjs OLD NEW. (numpy, scipy, Pillow)
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'icons'))


def walls(root):
    """{(name, x, y): (height, area of the walls, share without a window, share of glass, colour)} of the drawn buildings; roofs, ground floors and slivers left out."""
    from fold import unfolded
    j = json.load(open(os.path.join(root, 'site/data/icons.json'))); v = unfolded(j).astype(int); S = np.array([(s + [0] * 24)[:24] for s in j['styles']], float); at = 0; out = {}
    for name, x, y, h, n in j['list']:
        t = np.zeros(6)
        for _ in range(n):
            s, m = v[at] & 0xffff, v[at + 1]; p = v[at + 2:at + 2 + 3 * m].reshape(-1, 3) / 20.; at += 2 + 3 * m; normal = np.cross(p, np.roll(p, -1, 0)).sum(0) / 2; a = float(np.linalg.norm(normal))
            if a < 6 or abs(normal[2]) > .35 * a or p[:, 2].max() < 8 or np.ptp(p[:, 2]) < 5: continue
            q = S[s]; wide = np.ptp(p[:, :2] @ [-normal[1], normal[0]]) / np.hypot(*normal[:2]); bare = q[2] == 3 or wide < .45 * q[0]; share = 0 if bare else (q[5] - q[4]) * (q[7] - q[6]); t += np.r_[a, a * bare, a * share, a * q[8:11]]
        out[name, round(x), round(y)] = (h, t[0], *(t[1:3] / max(t[0], 1)), t[3:] / max(t[0], 1))
    return out


def compare(old, new):
    a, b = walls(old), walls(new); light = lambda c: float(c @ [.21, .72, .07]); print(len(a), 'and', len(b), 'buildings; gone:', [k[0] for k in a if k not in b][:20]); rows = []
    for k in b:
        if k not in a or b[k][1] < 400: continue
        (_, _, e0, w0, c0), (h, area, e1, w1, c1) = a[k], b[k]; words = [w for w, on in ((f'bare {e0:.2f} > {e1:.2f}', e1 > e0 + .1), (f'windows {w0:.2f} > {w1:.2f}', w1 < .62 * w0 and w0 - w1 > .08), (f'darker {light(c0):.2f} > {light(c1):.2f}', light(c1) < .6 * light(c0)), ('bluer', c1[2] - c1[0] > c0[2] - c0[0] + .08)) if on]
        if words: rows.append((area, k[0], round(h), ', '.join(words)))
    for r in sorted(rows, reverse=True): print(*r[1:], sep=' | ')
    print('over 40 m with more than a quarter bare or next to no windows:', *[f'{k[0]} ({v[0]:.0f} m, bare {v[2]:.2f}, windows {v[3]:.2f})' for k, v in sorted(b.items(), key=lambda q: -q[1][0]) if v[0] > 40 and v[1] and (v[2] > .25 or v[3] < .08)], sep='\n  ')


def lab(path):
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 255; g = np.where(a > .04045, ((a + .055) / 1.055) ** 2.4, a / 12.92)
    m = g @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]], np.float32) / np.array([.9505, 1, 1.089]); f = np.where(m > .008856, np.cbrt(m), 7.787 * m + 16 / 116); return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def pictures(old, new, out, most=60, T=30):
    from PIL import Image, ImageDraw
    from scipy import ndimage as nd
    tile = lambda x: x[:x.shape[0] // T * T, :x.shape[1] // T * T].reshape(x.shape[0] // T, T, x.shape[1] // T, T).mean((1, 3)); fine = lambda q: np.sqrt(tile((q[..., 0] - nd.uniform_filter(q[..., 0], 9)) ** 2)); found = []
    for f in sorted(set(os.listdir(old)) & set(os.listdir(new))):
        if not f.endswith('.jpg'): continue
        A, B = lab(f'{old}/{f}'), lab(f'{new}/{f}'); ha, hb = fine(A), fine(B); flat = np.clip((ha - hb) / 3 - .6, 0, 4) * (hb < .65 * ha); dark = np.clip((tile(A[..., 0]) - tile(B[..., 0])) / 9 - .8, 0, 4); blue = np.clip((tile(A[..., 2]) - tile(B[..., 2])) / 8 - .8, 0, 4); s = flat * 1.5 + dark + blue
        parts, n = nd.label(nd.binary_closing(s > .35, np.ones((2, 2))), np.ones((3, 3)))
        for k in range(1, n + 1):
            w = parts == k; y, x = np.where(w)
            if s[w].sum() > 1.2: found.append((float(s[w].sum()), f, x.min() * T, y.min() * T, (x.max() + 1) * T, (y.max() + 1) * T, *(round(float(q[w].sum()), 1) for q in (flat, dark, blue))))
    found.sort(reverse=True); print(len(found), 'places')
    for s in range(0, min(most, len(found)), 12):
        S = Image.new('RGB', (1500, 1500), (40, 40, 40))
        for i, (score, f, x0, y0, x1, y1, *why) in enumerate(found[s:s + 12]):
            for j, d in enumerate((old, new)):
                im = Image.open(f'{d}/{f}'); w = min(max(240, (x1 - x0) * 1.3, (y1 - y0) * 1.95), im.width, im.height * 1.5); X, Y = min(max((x0 + x1 - w) / 2, 0), im.width - w), min(max((y0 + y1 - w / 1.5) / 2, 0), im.height - w / 1.5); S.paste(im.crop((int(X), int(Y), int(X + w), int(Y + w / 1.5))).resize((370, 246)), (i % 2 * 752 + j * 373, i // 2 * 250))
            ImageDraw.Draw(S).text((i % 2 * 752 + 3, i // 2 * 250 + 2), f'{s + i} {f[:-4]} {score:.0f}: flatter {why[0]}, darker {why[1]}, bluer {why[2]}', fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        S.save(f'{out}-{s // 12}.jpg', quality=88)


if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    if sys.argv[1] == 'walls': compare(*sys.argv[2:4])
    else: pictures(*sys.argv[2:5], *map(int, sys.argv[5:6]))
