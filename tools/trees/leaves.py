"""Makes site/data/leaves.webp, the sprays of leaves and the bark that trees.js wraps around near trees.
leaves.py SOURCES OUT.webp     SOURCES holds the unpacked 1K-JPG folders of LeafSet010, 014, 019, 024, 030 and Bark004, 009 from ambientcg.com (CC0).
The picture is four squares wide and two high: honeylocust, maple and plane, oval leaves, oak / needles, oval leaves seen from the tip of the branch, rough bark, plane bark. All leaves have one middle colour; the map gives each tree its own green."""
import sys, numpy as np, cv2
from PIL import Image
SRC, OUT = sys.argv[1:3]; N = 1024; S = 512   # drawn large, then made smaller
rng = np.random.default_rng(7)
lin = lambda c: np.power(np.clip(c, 0, 1), 2.2); srgb = lambda c: np.power(np.clip(c, 0, 1), 1 / 2.2)

def cut(name, turn=0, green=None, keep=0):
    """The single leaves of a scan, stalk down, each as colour and cover."""
    f = f'{SRC}/{name}/{name}_1K-JPG_'; c = lin(cv2.imread(f + 'Color.jpg')[:, :, ::-1] / 255.); a = cv2.imread(f + 'Opacity.jpg', 0)
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > 100).astype(np.uint8)); out = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if area < 2500: continue
        m = np.where(lab[y:y + h, x:x + w] == i, a[y:y + h, x:x + w] / 255., 0); q = c[y:y + h, x:x + w].copy()
        if green: l = q @ [.3, .59, .11]; q = q * keep + np.clip(l / l[m > .5].mean(), .5, 1.6)[:, :, None] * green * (1 - keep)   # a brown leaf made green, with its veins
        out.append((np.rot90(q, turn).copy(), np.rot90(m, turn).copy()))
    return out

class Spray:
    def __init__(self): self.c = np.zeros((N, N, 3)); self.a = np.zeros((N, N))
    def lay(self, rgb, a, M):
        """Put a picture on top. It darkens what lies under and beside it, which is what makes a flat picture look deep."""
        q = cv2.warpAffine(rgb, M, (N, N), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE); m = cv2.warpAffine(a, M, (N, N), flags=cv2.INTER_AREA)
        ys, xs = np.nonzero(m > .02)
        if not len(ys): return
        if m[:14].any() or m[:, :14].any() or m[:, -14:].any(): return   # it would be cut off at the edge
        y0, y1, x0, x1 = max(ys.min() - 24, 0), ys.max() + 25, max(xs.min() - 24, 0), xs.max() + 25; s = np.s_[y0:y1, x0:x1]; m = m[s]
        dark = cv2.GaussianBlur(np.roll(m, 6, 0), (0, 0), 5.5); self.c[s] *= (1 - .62 * dark)[:, :, None]; self.c[s] = self.c[s] * (1 - m[:, :, None]) + q[s] * m[:, :, None]; self.a[s] = np.maximum(self.a[s], m)
    def leaf(self, leaf, x, y, turn, long, wide=1., light=1.):
        rgb, a = leaf; h, w = a.shape; k = long / h; c, s = np.cos(turn), np.sin(turn); A = np.array([[c * k * wide, -s * k], [s * k * wide, c * k]]); t = np.array([x, y]) - A @ [w / 2, h]
        self.lay(rgb * light, a, np.c_[A, t])
    def twig(self, pts, thick):
        pts = np.array(pts); m = np.zeros((N, N), np.uint8)
        for i in range(len(pts) - 1): cv2.line(m, tuple(np.int32(pts[i] * 16)), tuple(np.int32(pts[i + 1] * 16)), 255, max(1, int(round(thick * (1 - .6 * i / len(pts))))), cv2.LINE_AA, 4)
        a = m / 255.; self.c = self.c * (1 - a[:, :, None]) + np.array([.16, .11, .07]) * a[:, :, None]; self.a = np.maximum(self.a, a)

def bough(x, y, turn, long, bend, n=14):
    p = [(x, y)]
    for i in range(n): turn += bend / n + rng.normal(0, .05); x += np.sin(turn) * long / n; y -= np.cos(turn) * long / n; p.append((x, y))
    return p, turn
def at(p, u): i = min(int(u * (len(p) - 1)), len(p) - 2); f = u * (len(p) - 1) - i; a, b = np.array(p[i]), np.array(p[i + 1]); d = b - a; return a + d * f, np.arctan2(d[0], -d[1])

def branches(sides=11, spread=(.55, 1.15), reach=(330, 470)):
    """A stem from the bottom to the top with side twigs, longest in the middle."""
    stem, _ = bough(N / 2, N - 4, rng.normal(0, .04), N * .72, rng.normal(0, .25)); out = [(stem, 11, 0)]
    for i in range(sides):
        u = .1 + .88 * i / (sides - 1); p, d = at(stem, u); side = 1 if i % 2 else -1; long = rng.uniform(*reach) * (1 - .62 * abs(u - .42) ** 1.3 * 1.6)
        t, _ = bough(*p, d + side * rng.uniform(*spread) * (1.1 - .55 * u), long, -side * rng.uniform(.0, .5)); out.append((t, 6, 1))
        for v in rng.uniform(.3, .85, 2): q, e = at(t, v); w, _ = bough(*q, e + rng.choice([-1, 1]) * rng.uniform(.5, .9), long * .42, rng.normal(0, .3), 8); out.append((w, 4, 2))
    return out

def leafy(leaves, long, per, wide=(.5, 1.), fan=.95, bare=.0, **k):
    """Leaves along every twig, the ones behind first and darker."""
    s = Spray(); B = branches(**k); spots = []
    for t, thick, kind in B:
        s.twig(t, thick); size = {0: .74 * N, 1: 330, 2: 150}[kind]; n = int(per * size / 330)
        for u in np.linspace(bare if kind else .3, 1, n): p, d = at(t, u); spots.append((*p, d + rng.choice([-1, 1]) * rng.uniform(.15, fan) * (1 - .75 * (u > .97)), rng.random()))
    spots.sort(key=lambda v: v[3])
    for x, y, d, z in spots: s.leaf(leaves[rng.integers(len(leaves))], x + rng.normal(0, 7), y + rng.normal(0, 7), d, long * rng.uniform(.72, 1.2), rng.uniform(*wide), (.5 + .65 * z) * rng.uniform(.85, 1.15))
    return s

def puff(leaves, long, count):
    """A spray seen from its tip: leaves around the end of a branch, small and sunlit in the middle."""
    s = Spray(); spots = []
    for i in range(count): r = rng.uniform(.0, 1) ** .55; a = rng.uniform(0, 2 * np.pi); r *= 1 - .16 * np.sin(3 * a + 1) - .12 * np.sin(5 * a); spots.append((N / 2 + np.sin(a) * r * 330, N / 2 - np.cos(a) * r * 330, a + rng.normal(0, .7), r + rng.normal(0, .16)))
    for q in range(9): a = q * .7 + rng.normal(0, .1); s.twig(bough(N / 2, N / 2, a, 360, rng.normal(0, .5))[0], 5)
    for x, y, d, z in sorted(spots, key=lambda v: -v[3]): s.leaf(leaves[rng.integers(len(leaves))], x, y, d, long * rng.uniform(.75, 1.2), rng.uniform(.45, 1), (1.12 - .5 * max(z, 0)) * rng.uniform(.85, 1.15))
    return s

def feather():
    """One leaf of a honeylocust: a stalk with a dozen pairs of small leaflets."""
    s = np.zeros((420, 150)); c = np.zeros((420, 150, 3)); cv2.line(s, (75, 419), (75, 20), 1., 3)
    for i in range(13):
        y = 385 - i * 28
        for side in (-1, 1): a = side * rng.uniform(50, 68); long = rng.uniform(24, 30) * (1 - .3 * abs(i - 5) / 8); x = 75 + side * long * .92; cv2.ellipse(s, (int(x), int(y - long * .4)), (int(long), 10), a - 90 if side > 0 else a + 90, 0, 360, 1., -1); cv2.ellipse(c, (int(x), int(y - long * .4)), (int(long), 10), a - 90 if side > 0 else a + 90, 0, 360, [rng.uniform(.75, 1.25)] * 3, -1)
    c[c.sum(2) == 0] = .8; g = np.linspace(.85, 1.1, 150)[None, :, None]; return c * g * np.array([.2, .32, .07]), s

MID = np.array([.13, .23, .055])   # the middle colour of all leaves; trees.js divides by it
def even(s, of=MID):
    """Bring the leaves to one middle brightness and spread their colour under the see-through parts, so that no dark rim shows when the picture shrinks."""
    c = cv2.resize(s.c, (S, S), interpolation=cv2.INTER_AREA); a = cv2.resize(s.a, (S, S), interpolation=cv2.INTER_AREA); full = cv2.resize(s.c * s.a[:, :, None], (S, S), interpolation=cv2.INTER_AREA); c = np.where(a[:, :, None] > .02, full / np.maximum(a, .02)[:, :, None], 0)
    k = a > .5; leaf = k & (c[:, :, 1] > c[:, :, 0] * 1.05); c = c * (of / np.maximum(c[leaf].mean(0), 1e-4)); w = np.clip(a, 0, 1)[:, :, None]; sc, sw = c * w, w.copy(); fill = np.zeros_like(c); have = np.zeros_like(w)
    for r in (2, 5, 12, 30, 80): bc, bw = cv2.GaussianBlur(sc, (0, 0), r), cv2.GaussianBlur(w[:, :, 0], (0, 0), r)[:, :, None]; use = (have == 0) & (bw > .02); fill = np.where(use, bc / np.maximum(bw, 1e-4), fill); have = np.where(use, 1, have)
    fill = np.where(have > 0, fill, of); c = c * w + fill * (1 - w); e = 6; a = a.copy(); a[:e] = a[:, :e] = a[:, -e:] = 0; a[-2:] = 0
    print('cover', round(float((a > .5).mean()), 3)); return np.dstack([srgb(c), a])

def bark(name, light, tone=1.):
    c = lin(cv2.imread(f'{SRC}/{name}/{name}_1K-JPG_Color.jpg')[:, :, ::-1] / 255.); o = cv2.imread(f'{SRC}/{name}/{name}_1K-JPG_AmbientOcclusion.jpg', 0)[:, :, None] / 255.; c = cv2.resize(c * (.3 + .7 * o), (S, S), interpolation=cv2.INTER_AREA)
    g = c @ np.array([.3, .59, .11]); c = g[:, :, None] * (1 - tone) + c * tone; return np.dstack([srgb(c * light / c.mean()), np.ones((S, S))])

if __name__ == '__main__':
    maple = cut('LeafSet010', 0, (.10, .19, .04), .25); oak = cut('LeafSet030', -1, (.10, .19, .04)); oval = cut('LeafSet024')[:6] + cut('LeafSet014'); fir = cut('LeafSet019', -1)
    print(len(maple), len(oak), len(oval), len(fir)); fine = [feather() for _ in range(5)]
    needles = Spray(); stem, _ = bough(N / 2, N - 4, 0, N * .8, .1); needles.twig(stem, 12)
    for i in range(15): u = .06 + .92 * i / 14; p, d = at(stem, u); side = 1 if i % 2 else -1; needles.leaf(fir[rng.integers(len(fir))], *p, d + side * (1.05 - .6 * u) * rng.uniform(.8, 1.1), 430 * (1.05 - .5 * u), rng.uniform(.8, 1.1), rng.uniform(.7, 1.15))
    tiles = [even(leafy(fine, 170, 11, (.6, 1.), 1.2)), even(leafy(maple, 150, 10, (.55, 1.), 1.2)), even(leafy(oval, 96, 17, (.45, .95), 1.25)), even(leafy(oak, 150, 11, (.6, 1.1), 1.15)), even(needles), even(puff(oval, 96, 300)), bark('Bark004', .13, .75), bark('Bark009', .34, .85)]
    im = np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:])]); Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(OUT, quality=62, alpha_quality=70, method=6, exact=True)
    import os; print(OUT, im.shape, os.path.getsize(OUT) // 1000, 'KB')
    # how much stronger the cover must be made in each smaller copy to keep the same share of leaf
    for i in range(6):
        a = tiles[i][:, :, 3]; goal = (a > .5).mean(); row = []
        for l in range(1, 7): a = cv2.resize(a, (S >> l, S >> l), interpolation=cv2.INTER_AREA); v = np.sort(a.ravel())[::-1]; row.append(round(float(.5 / max(v[min(int(goal * v.size), v.size - 1)], .01)), 2))
        print('gain', i, row)
