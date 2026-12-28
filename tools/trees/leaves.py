"""Makes site/data/leaves.webp, the sprays of leaves, bare twigs and bark that trees-near.js puts together to trees, and the fallen leaves that litter.js lays on the ground.
leaves.py SOURCES OUT.webp     writes OUT.webp and, at half its size for phones, OUT-small.webp. SOURCES holds the unpacked 1K-JPG folders of LeafSet010, 014, 017, 019, 024, 030 and Bark001, 002, 009 from ambientcg.com (CC0).
The picture is four squares wide and three high: honeylocust, maple and plane, oval leaves, oak / needles, ginkgo, ivy, fallen leaves / rough bark, plane bark, smooth bark, bare twigs.
Bark is in its own colours. All else holds no colours but, written as brightness, blue and red of a picture: how light a leaf is (.5 on average), a number of its own from 0 to 1, and whether it is wood. The map colours it by kind of tree and season with that."""
import sys, os, numpy as np, cv2
from PIL import Image
SRC, OUT = sys.argv[1:3]; N = 1024; S = 512   # drawn large, then made smaller
rng = np.random.default_rng(7)
lin = lambda c: np.power(np.clip(c, 0, 1), 2.2); srgb = lambda c: np.power(np.clip(c, 0, 1), 1 / 2.2)

def cut(name, turn=0, soft=1.):
    """The single leaves of a scan, stalk down, each as brightness (1 on average) and cover."""
    f = f'{SRC}/{name}/{name}_1K-JPG_'; c = lin(cv2.imread(f + 'Color.jpg')[:, :, ::-1] / 255.) @ [.3, .59, .11]; a = cv2.imread(f + 'Opacity.jpg', 0)
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > 100).astype(np.uint8)); out = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if area < 2500: continue
        m = np.where(lab[y:y + h, x:x + w] == i, a[y:y + h, x:x + w] / 255., 0); q = c[y:y + h, x:x + w]; q = np.clip(q / q[m > .5].mean(), .35, 1.8) ** soft
        k = 220 / max(q.shape); q, m = (cv2.resize(np.rot90(v, turn).copy(), None, fx=k, fy=k, interpolation=cv2.INTER_AREA) for v in (q, m)); out.append((q.astype(np.float32), m.astype(np.float32)))
    return out

class Spray:
    """Brightness, number, wood and cover. With `wrap` it goes on over its edges."""
    def __init__(self, wrap=False): self.c = np.zeros((N, N, 3), np.float32); self.a = np.zeros((N, N), np.float32); self.wrap = wrap
    def lay(self, leaf, M, light, own, deep=.55):
        """Put a leaf on top. It darkens what lies under and beside it, which is what makes a flat picture look deep."""
        q, m = leaf; h, w = m.shape; p = M @ np.array([[0, w, w, 0], [0, 0, h, h], [1, 1, 1, 1.]]); x0, y0 = np.floor(p.min(1)).astype(int) - 12; x1, y1 = np.ceil(p.max(1)).astype(int) + 12
        if not self.wrap and (x0 < -4 or y0 < -4 or x1 > N + 4 or y1 > N + 12): return   # it would be cut off at the edge
        T = M.copy(); T[:, 2] -= x0, y0; at = (x1 - x0, y1 - y0); q = cv2.warpAffine(q, T, at, flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE) * light; m = cv2.warpAffine(m, T, at, flags=cv2.INTER_AREA)
        dark = cv2.GaussianBlur(np.roll(m, 4, 0), (0, 0), 3.5); ys, xs = np.arange(y0, y1), np.arange(x0, x1)
        if self.wrap: s = np.ix_(ys % N, xs % N)
        else: ky, kx = (ys >= 0) & (ys < N), (xs >= 0) & (xs < N); q, m, dark = (v[np.ix_(ky, kx)] for v in (q, m, dark)); s = np.ix_(ys[ky], xs[kx])
        c = self.c[s]; c[:, :, 0] *= 1 - deep * dark; m = m[:, :, None]; self.c[s] = c * (1 - m) + np.dstack([q, np.full_like(q, own), np.zeros_like(q)]) * m; self.a[s] = np.maximum(self.a[s], m[:, :, 0])
    def leaf(self, leaf, x, y, turn, long, wide=1., light=1., own=None, deep=.55):
        h, w = leaf[1].shape; k = long / h; c, s = np.cos(turn), np.sin(turn); A = np.array([[c * k * wide, -s * k], [s * k * wide, c * k]]); self.lay(leaf, np.c_[A, np.array([x, y]) - A @ [w / 2, h]], light, rng.random() if own is None else own, deep)
    def twig(self, pts, thick, light=1.):
        pts = np.array(pts); m = np.zeros((N, N), np.uint8)
        for i in range(len(pts) - 1): cv2.line(m, tuple(int(v) for v in pts[i] * 16), tuple(int(v) for v in pts[i + 1] * 16), 255, max(1, int(round(thick * (1 - .65 * i / len(pts))))), cv2.LINE_AA, 4)
        a = (m / 255.).astype(np.float32); w = a[:, :, None]; self.c = self.c * (1 - w) + np.array([light, .5, 1], np.float32) * w; self.a = np.maximum(self.a, a)

def bough(x, y, turn, long, bend, n=14, wild=.05):
    p = [(x, y)]
    for i in range(n): turn += bend / n + rng.normal(0, wild); x += np.sin(turn) * long / n; y -= np.cos(turn) * long / n; p.append((x, y))
    return p, turn
def at(p, u): i = min(int(u * (len(p) - 1)), len(p) - 2); f = u * (len(p) - 1) - i; a, b = np.array(p[i]), np.array(p[i + 1]); d = b - a; return a + d * f, np.arctan2(d[0], -d[1])

def branches(sides=11, spread=(.6, 1.2), reach=(330, 470), third=4, wild=.05):
    """A stem from the bottom to the top with side twigs, longest in the middle, and twigs on those."""
    stem, _ = bough(N / 2, N - 4, rng.normal(0, .04), N * .76, rng.normal(0, .25), wild=wild); out = [(stem, 9, 0)]
    for i in range(sides):
        u = .12 + .84 * i / (sides - 1); p, d = at(stem, u); side = 1 if i % 2 else -1; long = rng.uniform(*reach) * (1 - .6 * abs(u - .42) ** 1.3 * 1.6)
        t, _ = bough(*p, d + side * rng.uniform(*spread) * (1.1 - .55 * u), long, -side * rng.uniform(.0, .5), wild=wild); out.append((t, 5, 1))
        for v in np.linspace(.3, .85, third) + rng.uniform(-.08, .08, third): q, e = at(t, v); w, _ = bough(*q, e + rng.choice([-1, 1]) * rng.uniform(.5, .95), long * rng.uniform(.3, .5), rng.normal(0, .3), 8, wild); out.append((w, 3, 2))
    return out

def leafy(leaves, long, per, wide=(.5, 1.), fan=.95, bare=.5, small=.75, **k):
    """Leaves in bunches at the ends of the twigs, with air between them; the ones behind first and darker."""
    s = Spray(); B = branches(**{'reach': (330, 440), **k}); spots = []
    for t, thick, kind in B:
        s.twig(t, thick, .8); size = {0: .74 * N, 1: 330, 2: 150}[kind]; n = max(int(per * size / 330), 1)
        for u in np.linspace(bare if kind else .7, 1, n): p, d = at(t, u); spots.append((*p, d + rng.choice([-1, 1]) * rng.uniform(.15, fan) * (1 - .75 * (u > .97)), rng.random()))
    spots.sort(key=lambda v: v[3])
    for x, y, d, z in spots: s.leaf(leaves[rng.integers(len(leaves))], x + rng.normal(0, 7), y + rng.normal(0, 7), d, long * rng.uniform(small, 1.2), rng.uniform(*wide), (.55 + .6 * z) * rng.uniform(.85, 1.15))
    return s

def bare():
    s = Spray(); B = branches(11, (.4, .95), (380, 520), 5, .075)
    for t, thick, kind in B: s.twig(t, [10, 6, 4][kind], rng.uniform(.8, 1.1))
    for t, _, kind in B:
        for v in (rng.uniform(.3, .95, 3) if kind == 2 else []): p, d = at(t, v); s.twig(bough(*p, d + rng.choice([-1, 1]) * rng.uniform(.4, .9), 65, 0, 4)[0], 3)
    return s

def feather():
    """One leaf of a honeylocust: a stalk with a dozen pairs of small leaflets."""
    s = np.zeros((420, 150)); c = np.zeros((420, 150)); cv2.line(s, (75, 419), (75, 20), 1., 3)
    for i in range(12):
        y = 385 - i * 30
        for side in (-1, 1):
            long = rng.uniform(25, 31) * (1 - .3 * abs(i - 5) / 8); x = 75 + side * long * .92; a = side * rng.uniform(50, 68)
            for v, k in ((s, 1.), (c, rng.uniform(.75, 1.25))): cv2.ellipse(v, (int(x), int(y - long * .4)), (int(long), 9), a - 90 if side > 0 else a + 90, 0, 360, k, -1)
    c[c == 0] = .8; return (c * np.linspace(.85, 1.1, 150)[None, :]).astype(np.float32), s.astype(np.float32)

def fan():
    """One leaf of a ginkgo: a notched fan on a long stalk, with veins that spread from the stalk."""
    s = np.zeros((300, 300)); y, x = np.mgrid[0:300, 0:300]; dx, dy = x - 150, 190 - y; a = np.arctan2(dx, dy); r = np.hypot(dx, dy); open_ = rng.uniform(1.0, 1.25); rim = 175 * (1 - .10 * np.abs(a / open_) ** 3 - rng.uniform(.25, .5) * np.exp(-(a / .06) ** 2) + .025 * np.sin(a * 17 + rng.uniform(0, 6)))
    s[(np.abs(a) < open_ * np.clip(r / 45, .2, 1)) & (r < rim)] = 1; cv2.line(s, (150, 299), (150, 185), 1., 5); return (1.05 + .16 * np.sin(a * 70) * (r > 25) - .25 * (r < 40)).astype(np.float32), cv2.GaussianBlur(s, (0, 0), .8).astype(np.float32)

def ivy(leaves):
    """A mat of ivy with a ragged edge."""
    s = Spray(); spots = []
    while len(spots) < 330:
        x, y = rng.uniform(40, N - 40, 2); d = np.hypot(x - N / 2, y - N / 2) / (N / 2)
        if d + rng.normal(0, .1) < .86: spots.append((x, y, rng.random()))
    for i in range(12): s.twig(bough(N / 2 + rng.normal(0, 120), N / 2 + rng.normal(0, 120), rng.uniform(0, 7), 330, rng.normal(0, .8))[0], 5, .7)
    for x, y, z in sorted(spots, key=lambda v: v[2]): s.leaf(leaves[rng.integers(len(leaves))], x, y, np.pi + rng.normal(0, .8), rng.uniform(65, 115), rng.uniform(.7, 1.05), (.45 + .75 * z) * rng.uniform(.85, 1.15))
    return s

def fallen(kinds, count=460):
    """Leaves on the ground, as a tile that repeats. The ones on top have the lowest numbers, so that showing only numbers below a limit thins them out."""
    s = Spray(True)
    for i in range(count): leaves, long = kinds[rng.choice(len(kinds), p=[.4, .27, .2, .13])]; s.leaf(leaves[rng.integers(len(leaves))], *rng.uniform(0, N, 2), rng.uniform(0, 7), long * rng.uniform(.7, 1.15), rng.uniform(.45, 1), rng.uniform(.65, 1.3), 1 - (i + .5) / count, .4)
    return s

def small(s, wrap=False):
    """Bring the leaves to one middle brightness and spread their values under the see-through parts, so that no dark rim shows when the picture shrinks."""
    shrink = lambda v: cv2.resize(v, (S, S), interpolation=cv2.INTER_AREA); a = shrink(s.a); full = shrink(s.c * s.a[:, :, None]); c = np.where(a[:, :, None] > .02, full / np.maximum(a, .02)[:, :, None], 0)
    leaf = (a > .5) & (c[:, :, 2] < .5); c[:, :, 0] *= 1 / (c[:, :, 0][leaf].mean() if leaf.mean() > .02 else 1)
    w = np.clip(a, 0, 1)[:, :, None]; fill = np.zeros_like(c); have = np.zeros_like(w)
    for r in (2, 5, 12, 30, 80): bc, bw = cv2.GaussianBlur(c * w, (0, 0), r), cv2.GaussianBlur(w[:, :, 0], (0, 0), r)[:, :, None]; use = (have == 0) & (bw > .02); fill = np.where(use, bc / np.maximum(bw, 1e-4), fill); have = np.where(use, 1, have)
    c = c * w + np.where(have > 0, fill, .5) * (1 - w)
    if not wrap: a[:6] = a[:, :6] = a[:, -6:] = 0; a[-2:] = 0
    print('cover', round(float((a > .5).mean()), 3)); Y = srgb(np.clip(c[:, :, 0], .1, 2.6) * .214); cb = (np.clip(c[:, :, 1], 0, 1) - .5) * .40; cr = (np.clip(c[:, :, 2], 0, 1) - .5) * .30
    Y = np.clip(Y, .24, .63)
    rim = np.zeros((S, S), bool); rim[:12] = rim[-12:] = rim[:, :12] = rim[:, -12:] = True; rim &= a < .02; cb[rim] = 0; cr[rim] = .02   # plain grey next to the other pictures, or bark would get a green edge from them
    return np.dstack([Y + 1.402 * cr, Y - .344 * cb - .714 * cr, Y + 1.772 * cb, a])

def bark(name, light, tone=1., deep=.7, tile=1):
    f = f'{SRC}/{name}/{name}_1K-JPG_'; c = lin(cv2.imread(f + 'Color.jpg')[:, :, ::-1] / 255.); o = cv2.imread(f + 'Displacement.jpg', 0)[:, :, None] / 255.; o = np.clip((o - o.min()) / (np.percentile(o, 98) - o.min()), 0, 1)
    c = cv2.resize(c * (1 - deep + deep * o), (S // tile, S // tile), interpolation=cv2.INTER_AREA); c = np.tile(c, (tile, tile, 1)); g = c @ np.array([.3, .59, .11]); c = g[:, :, None] * (1 - tone) + c * tone; return np.dstack([srgb(c * light / c.mean()), np.ones((S, S))])

def plane():
    """The bark of a London plane: plates of olive and grey-brown that have come off and show the cream underneath."""
    b = bark('Bark009', .36, .8, .2); c = lin(b[:, :, :3])
    def patches(size, seed):
        r = np.random.default_rng(seed); v = r.normal(size=(S, S)).astype(np.float32); v = np.real(np.fft.ifft2(np.fft.fft2(v) * np.exp(-2 * np.pi ** 2 * ((np.fft.fftfreq(S)[:, None] * size * 1.35) ** 2 + (np.fft.fftfreq(S)[None] * size) ** 2)))); return v / v.std()
    x, y = np.meshgrid(np.arange(S), np.arange(S)); wob = lambda k: np.round(patches(5, k) * 5).astype(int)
    for (size, seed, limit, col) in ((19, 3, .25, (.235, .220, .140)), (13, 5, .85, (.175, .150, .110)), (11, 8, 1.15, (.32, .29, .19))):
        v = patches(size, seed)[(y + wob(seed + 20)) % S, (x + wob(seed + 30)) % S]; m = np.clip((v - limit) / .10 + .5, 0, 1)[:, :, None]; rim = np.clip(1 - np.abs(v - limit) / .12, 0, 1)[:, :, None]; tex = c.mean(2, keepdims=True) / c.mean(); c = c * (1 - m) + np.array(col) * (.55 + .45 * tex) * m; c *= 1 - .30 * rim
    return np.dstack([srgb(c), np.ones((S, S))])

if __name__ == '__main__':
    maple = cut('LeafSet010') ; oak = cut('LeafSet030', -1, .6); oval = cut('LeafSet024')[:6] + cut('LeafSet014'); fir = cut('LeafSet019', -1); vine = cut('LeafSet017')
    print(len(maple), len(oak), len(oval), len(fir), len(vine)); fine = [feather() for _ in range(5)]; fans = [fan() for _ in range(5)]
    needles = Spray(); stem, _ = bough(N / 2, N - 4, 0, N * .8, .1); needles.twig(stem, 10)
    for i in range(17): u = .06 + .92 * i / 16; p, d = at(stem, u); side = 1 if i % 2 else -1; needles.leaf(fir[rng.integers(len(fir))], *p, d + side * (1.05 - .6 * u) * rng.uniform(.8, 1.1), 400 * (1.05 - .5 * u), rng.uniform(.8, 1.1), rng.uniform(.7, 1.15))
    tiles = [small(leafy(fine, 118, 5.5, (.6, 1.), 1.2)), small(leafy(maple, 92, 4.6, (.45, 1.), 1.3)), small(leafy(oval, 64, 7.5, (.4, .95), 1.25)), small(leafy(oak, 92, 5.6, (.6, 1.1), 1.15)),
             small(needles), small(leafy(fans, 64, 7.5, (.5, 1.05), 1.4)), bark('Bark001', .15, .7, .5), plane(), bark('Bark002', .15, .45, .5), small(ivy(vine)), small(fallen([(maple, 118), (oval, 72), (oak, 98), (fans, 66)]), True), small(bare())]
    tiles = [tiles[i] for i in (0, 1, 2, 3, 4, 5, 9, 10, 6, 7, 8, 11)]   # bark away from the green of fallen leaves, which would bleed into it
    half = [t.reshape(256, 2, 256, 2, 4).mean((1, 3)) for t in tiles]   # tile by tile, so that none bleeds into the next
    for path, all, quality in ((OUT, tiles, 66), (OUT.replace('.webp', '-small.webp'), half, 78)):
        im = np.vstack([np.hstack(all[i:i + 4]) for i in (0, 4, 8)]); Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(path, quality=quality, alpha_quality=70, method=6, exact=True)
        print(path, im.shape, os.path.getsize(path) // 1000, 'KB')
