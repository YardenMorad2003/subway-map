"""Finds what stands and grows on the roofs, by comparing the photos of five or six years with the city's laser scan.

usage: python3 tools/roofs/find.py site/data [PROCESSES]      after photos.py and tools/shapes/scan.py; writes $PHOTO_WORK/roofs/out/{x}_{y}.pkl, one for each 500 m; about 25 minutes with 3 processes

  plants     green in at least two years (colours.npz knows how much more often a colour is a plant than a roof, see colours.py). Even and low ones are lawns, the others circles with the height the scan saw in 2017
  decks      warmer than other roofs of the same brightness in most years, right-angled or compact
  pools      blue-green water in two years
  skylights  small right-angled spots that are darker (or lighter: hatches) than the roof around them in nearly every year
  boxes that tools/shapes/on_roofs.py took from the scan and that are green here, or stand in a garden and have the size of a parasol or a pergola, are listed as `gone`
Roofs that look altogether different in 2022 and 2024 than in 2016 and 2018 belong to new houses: nothing is looked for there.
Heights are above the roof as the map draws it, so d/ must be as tools/shapes/on_roofs.py left it, not yet changed by settle.py.
"""

import json, os, pickle, sys, time
from common import CELL, HERE, slopes
import numpy as np, cv2, on_roofs as O
from multiprocessing import Pool
from shapely.geometry import Point, Polygon
from photos import CORE, KX, KY, LA, LO, N, PAD, RES, T, WORK, load

SITE = sys.argv[1] if len(sys.argv) > 1 else "site/data"
FILES = {}


def cellraw(i, j):
    f = f"{SITE}/d/{i//3}_{j//3}.json"
    if f not in FILES:
        FILES[f] = json.load(open(f)) if os.path.exists(f) else {}
    return FILES[f].get(f"{i}_{j}")


_sq = {}


def around(tx, ty):
    """rings of the squares that touch a tile: (p, top, flat, building id)"""
    out = []
    x0, y0 = tx * T - PAD, ty * T - PAD
    x1, y1 = x0 + T + 2 * PAD, y0 + T + 2 * PAD
    for i in range(x0 // CELL, x1 // CELL + 1):
        for j in range(y0 // CELL, y1 // CELL + 1):
            if len(_sq) > 16 and (i, j) not in _sq:
                _sq.pop(next(iter(_sq)))
            if (i, j) not in _sq:
                v = cellraw(i, j)
                L = []
                if v:
                    raw = O.unzip(v)
                    D = O.unpack(raw)
                    lean = slopes(D, raw)
                    at = np.r_[D["first"], len(D["p"])]
                    P = D["p"] / 10 + np.array([i, j]) * CELL
                    th = [[] for _ in range(D["B"])]
                    first = np.r_[0, np.cumsum(D["many"])].astype(int)
                    t = D["T"]
                    for r in range(D["R"]):
                        p = P[at[r] : at[r + 1]]
                        L.append((p, D["top"][r], (D["kind"][r] & 7) == 0 or lean[r] is not None, (i, j, int(D["of"][r])), *p.min(0), *p.max(0)))
                    things = []
                    for b in range(D["B"]):
                        sx, sy = D["start"][b]
                        for q in range(first[b], first[b + 1]):
                            things.append((i * CELL + (sx + t[1][q]) / 10, j * CELL + (sy + t[2][q]) / 10, t[3][q] / 5, (t[4][q] or t[3][q]) / 5, t[5][q] / 256 * np.pi, t[6][q] / 10, t[4][q] == 0, t[0][q] == 255))
                    tp = TOPS.get(f"{i}_{j}")
                    if tp:
                        b = O.unzip(tp)
                        n = int(np.frombuffer(b[:4], "<u4")[0])
                        u = np.frombuffer(b, np.uint8, offset=4)
                        w2 = lambda k: u[k * n : (k + 1) * n].astype(int) | u[(k + 1) * n : (k + 2) * n].astype(int) << 8
                        X, Y = w2(2) / 10 + i * CELL, w2(4) / 10 + j * CELL
                        hw, hd, an, hh = (u[k * n : (k + 1) * n].astype(int) for k in (6, 7, 8, 9))
                        things += [(X[q], Y[q], hw[q] / 5, (hd[q] or hw[q]) / 5, an[q] / 256 * np.pi, hh[q] / 10, hd[q] == 0, False) for q in range(n)]
                    _sq[i, j] = (L, things)
                else:
                    _sq[i, j] = ([], [])
            L, th = _sq[i, j]
            out += [r[:4] for r in L if r[4] < x1 and r[6] > x0 and r[5] < y1 and r[7] > y0]
            TH.extend(t for t in th if x0 < t[0] < x1 and y0 < t[1] < y1)
    for p, z, flat, b, a0, b0, a1, b1 in ICON:
        if a0 < x1 and a1 > x0 and b0 < y1 and b1 > y0:
            out.append((p, z, flat, b))
    return out


TH = []
TOPS = {}
ICON = []


def setup():
    cv2.setNumThreads(1)
    TOPS.update(json.load(open(SITE + "/tops.json")))
    faces, _ = O.drawn(SITE + "/icons.json")
    ICON.extend((p[:, :2], z, bool(f), ("icon", b), *p[:, :2].min(0), *p[:, :2].max(0)) for p, z, f, b in faces)


def roofs(tx, ty):
    """raster of a tile, row 0 is north: roof number + 1; and per roof (height, flat, building, angle)"""
    TH.clear()
    L = around(tx, ty)
    x0, y1 = tx * T - PAD, (ty + 1) * T + PAD
    own = np.zeros((N, N), np.int32)
    top = np.array([r[1] for r in L]) if L else np.zeros(0)
    for k in np.argsort(top, kind="stable"):
        p = L[k][0]
        q = np.stack([(p[:, 0] - x0) / RES, (y1 - p[:, 1]) / RES], 1)
        cv2.fillPoly(own, [np.round(q * 16 - 8).astype(np.int32)], int(k) + 1, shift=4)
    ang = {}
    for p, z, flat, b in L:
        e = np.roll(p, -1, 0) - p
        l = np.hypot(*e.T)
        k = l.argmax()
        if b not in ang or l[k] > ang[b][0]:
            ang[b] = (l[k], np.arctan2(e[k, 1], e[k, 0]) % (np.pi / 2))
    return L, own, ang, list(TH)


B = 32


def idx(im):
    f = cv2.GaussianBlur(im, (0, 0), 0.8)
    f = f.astype(np.int32) >> 3
    return (f[..., 0] << 10) | (f[..., 1] << 5) | f[..., 2]


ONE = np.ones((3, 3), np.uint8)


def lines(im):
    """how strongly light and dark change from place to place: edges of roofs and of what stands on them, whatever the light"""
    g = np.log(cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1) + 20)
    return cv2.GaussianBlur(np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)), (0, 0), 1.5)


def alike(own, n, a, b):
    """for each roof, how well two pictures of it fit each other: about 0 for two different buildings, .5 to .9 for one"""
    l = own.ravel()
    c = np.maximum(np.bincount(l, minlength=n), 1)
    mean = lambda v: np.bincount(l, v.ravel(), minlength=n) / c
    A, B_ = mean(a), mean(b)
    return (mean(a * b) - A * B_) / np.sqrt(np.maximum((mean(a * a) - A**2) * (mean(b * b) - B_**2), 1e-9))


def disk(r):
    k = int(np.ceil(r / RES))
    y, x = np.ogrid[-k : k + 1, -k : k + 1]
    return ((x * x + y * y) <= (r / RES) ** 2 + 0.3).astype(np.uint8)


SHIFT = np.array([-0.122, 0.918])


def lidar(tx, ty):
    """height picture of a tile, metres, 0 where unknown; laid over the photo"""
    S = np.zeros((3000, 3000), np.uint16)
    for a in range(3):
        for b in range(3):
            f = f"{WORK}/shapes/scan/{tx+a-1}_{ty+b-1}.npy"
            if os.path.exists(f):
                S[b * 1000 : (b + 1) * 1000, a * 1000 : (a + 1) * 1000] = np.load(f)  # row 0 is south
    # pixel centre of the wanted raster in map metres -> scan pixel
    xs = ((tx * T - PAD + (np.arange(N) + 0.5) * RES) - SHIFT[0] - (tx - 1) * T) * 2 - 0.5
    ys = (((ty + 1) * T + PAD - (np.arange(N) + 0.5) * RES) - SHIFT[1] - (ty - 1) * T) * 2 - 0.5
    for _ in range(2):
        hole = S == 0
        d = cv2.dilate(S, ONE)
        S = np.where(hole, d, S)
    Z = S[np.clip(np.round(ys).astype(int), 0, 2999)[:, None], np.clip(np.round(xs).astype(int), 0, 2999)[None]]
    return np.where(Z > 0, Z / 100.0 - 10, np.nan).astype(np.float32)


class Tile:
    def __init__(s, tx, ty, lut):
        s.tx, s.ty = tx, ty
        s.x0, s.y1 = tx * T - PAD, (ty + 1) * T + PAD
        s.L, s.own, s.ang, s.th = roofs(tx, ty)
        s.years, s.tab = lut
        s.im = {y: load(y, tx, ty) for y in s.years}
        s.im = {y: i for y, i in s.im.items() if i is not None}
        s.top = np.r_[0, [r[1] for r in s.L]].astype(np.float32)[s.own]
        s.flat = np.r_[False, [r[2] for r in s.L]].astype(bool)[s.own]
        s.f = {}
        for y, i in s.im.items():
            f = cv2.GaussianBlur(i, (0, 0), 0.7).astype(np.float32)
            b, g, r = f[..., 0], f[..., 1], f[..., 2]
            S = b + g + r + 1
            V = S / 3
            ex = (2 * g - r - b) / S
            wm = (r - b) / S
            rg = (r - g) / S
            # the cast of the picture: the usual colour of roofs of this brightness
            k = np.minimum(V / 16, 15).astype(int)
            on = s.own > 0
            ce, cw, cr = np.zeros(16), np.zeros(16), np.zeros(16)
            kk = k[on][::7]
            e1, w1, r1 = ex[on][::7], wm[on][::7], rg[on][::7]
            for q in range(16):
                m = kk == q
                if m.sum() > 200:
                    ce[q], cw[q], cr[q] = np.median(e1[m]), np.median(w1[m]), np.median(r1[m])
                elif q:
                    ce[q], cw[q], cr[q] = ce[q - 1], cw[q - 1], cr[q - 1]
            s.f[y] = (V, ex - ce[k], wm - cw[k], rg - cr[k])
        # what was built since: the older photos show the ground or another house
        if all(y in s.im for y in ("16", "18", "22", "24")) and len(s.L):
            v = {y: lines(s.im[y]) for y in ("16", "18", "22", "24")}
            new = np.maximum(alike(s.own, len(s.L) + 1, v["18"], v["22"]), alike(s.own, len(s.L) + 1, v["16"], v["24"])) < 0.15
            new[0] = False
            s.top[new[s.own]] = 0
        z = lidar(tx, ty)
        s.over = np.full((N, N), np.nan, np.float32)
        lab = s.own
        ok = ~np.isnan(z) & (lab > 0)
        order = np.argsort(lab[ok], kind="stable")
        v = z[ok][order]
        l = lab[ok][order]
        at = np.searchsorted(l, np.arange(len(s.L) + 2))
        base = np.full(len(s.L) + 1, np.nan)
        for q in range(1, len(s.L) + 1):
            if at[q + 1] - at[q] > 30:
                base[q] = O.level(v[at[q] : at[q + 1]])
        s.over = z - base[s.own].astype(np.float32)
        # what the map already draws there
        s.things = np.zeros((N, N), np.uint8)
        for x, y, w, d, a, h, rnd, st in s.th:
            c, q = np.cos(a), np.sin(a)
            p = np.array([(x + u * w * c - v * d * q, y + u * w * q + v * d * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            s.poly(s.things, p, 1)

    def px(s, p):
        return np.stack([(p[:, 0] - s.x0) / RES, (s.y1 - p[:, 1]) / RES], 1)

    def poly(s, m, p, v):
        cv2.fillPoly(m, [np.round(s.px(p) * 16 - 8).astype(np.int32)], v, shift=4)

    def xy(s, r, c):
        return s.x0 + (c + 0.5) * RES, s.y1 - (r + 0.5) * RES

    def plants(s):
        tot = np.zeros((N, N), np.float32)
        many = np.zeros((N, N), np.uint8)
        late = np.zeros((N, N), bool)
        for t, y in zip(s.tab, s.years):
            if y not in s.im:
                continue
            V, ex, wm, rg = s.f[y]
            l = t[idx(s.im[y])]
            lit = np.clip((V - 38) / 25, 0, 1)
            sure = np.clip((ex - 0.012) / 0.03, 0, 1)
            l = np.where(l > 0, l * lit * sure, l * np.clip((V - 60) / 40, 0, 0.6))
            tot += l
            g = l > 0.8
            many += g
            late |= g & (y in ("16", "18", "20", "22"))
        m = ((tot > 1.6) & (many >= 2) & late).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, ONE)
        m = cv2.medianBlur(m, 3)
        s.tot = tot
        return m


def warm(s):
    n = np.zeros((N, N), np.float32)
    seen = np.zeros((N, N), np.float32)
    red = np.zeros((N, N), np.float32)
    for y in ("16", "18", "20", "22", "24"):
        if y not in s.im:
            continue
        V, ex, wm, rg = s.f[y]
        vis = V > 58
        w = vis & (wm > 0.035) & (V < 225) & (ex < 0.03)
        n += w
        red += np.where(w, rg, 0)
        seen += vis
    return n, seen, red / np.maximum(n, 1)


Tile.warm = warm


def rect(s, ys, xs, a):
    """box around pixels in directions a (map angle): middle x, y, half sizes, share filled"""
    X = s.x0 + (xs + 0.5) * RES
    Y = s.y1 - (ys + 0.5) * RES
    c, q = np.cos(a), np.sin(a)
    u, v = X * c + Y * q, Y * c - X * q
    u0, u1, v0, v1 = u.min() - RES / 2, u.max() + RES / 2, v.min() - RES / 2, v.max() + RES / 2
    mu, mv = (u0 + u1) / 2, (v0 + v1) / 2
    return mu * c - mv * q, mu * q + mv * c, (u1 - u0) / 2, (v1 - v0) / 2, len(xs) * RES * RES / ((u1 - u0) * (v1 - v0))


Tile.rect = rect


def comps(m, conn=4):
    return cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=conn)


def each(lab, st, k):
    x, y, w, h, _ = st[k]
    a, b = np.nonzero(lab[y : y + h, x : x + w] == k)
    return a + y, b + x


def shapes(s, m, least, eps):
    """outlines of a mask, with their holes: [[ring, hole, ...], ...] in map metres"""
    cs, hi = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = []
    if hi is None:
        return out

    def ring(c):
        p = cv2.approxPolyDP(c, eps / RES, True)[:, 0].astype(float)
        return np.stack([s.x0 + (p[:, 0] + 0.5) * RES, s.y1 - (p[:, 1] + 0.5) * RES], 1)

    for k, c in enumerate(cs):
        if hi[0][k][3] >= 0 or cv2.contourArea(c) * RES * RES < least:
            continue
        r = ring(c)
        if len(r) < 3:
            continue
        hs = []
        h = hi[0][k][2]
        while h >= 0:
            if cv2.contourArea(cs[h]) * RES * RES > 2.5:
                q = ring(cs[h])
                hs += [q] if len(q) > 2 else []
            h = hi[0][h][0]
        out.append([r] + hs)
    return out


Tile.shapes = shapes


def inside(s, r, c):  # objects belong to the tile their middle is in
    x, y = s.xy(r, c)
    return s.tx * T <= x < (s.tx + 1) * T and s.ty * T <= y < (s.ty + 1) * T


def tone(s, ys, xs, years=("18", "16")):
    v = [s.im[y][ys, xs].mean(0) for y in years if y in s.im]
    b, g, r = np.mean(v, 0)
    return b, g, r


def solve(s):
    """everything found on the roofs of a tile"""
    G = s.plants()
    on = s.own > 0
    out = dict(shrub=[], lawn=[], deck=[], pool=[], sky=[], gone=[], sun=[], perg=[])
    over = np.nan_to_num(s.over, nan=0)
    over[(over < -3) | (over > 14)] = 0
    # greenery that comes from the ground beside a low house, or hangs over it
    n, lab, st, _ = comps(cv2.morphologyEx(G, cv2.MORPH_OPEN, ONE))
    area = st[:, 4].astype(float)
    off = np.bincount(lab[~on], minlength=n) / np.maximum(area, 1)
    high = np.zeros(n)
    np.maximum.at(high, lab[on], s.top[on])
    bad = (off > 0.22) & (high < 24) | (off > 0.6)
    G = ((lab > 0) & ~bad[lab] & on & (s.top > 5.5) & (s.top < 330) & ~((s.top < 10) & (over > 3.2))).astype(np.uint8)
    # low and even: lawn, sedum, meadow
    low = (over < 0.5).astype(np.uint8) & G
    low = cv2.morphologyEx(cv2.morphologyEx(low, cv2.MORPH_CLOSE, disk(0.5)), cv2.MORPH_OPEN, disk(0.75)) & on.astype(np.uint8) & (cv2.blur((over < 0.6).astype(np.float32), (5, 5)) > 0.6)
    n, lab, st, _ = comps(low)
    keep = np.zeros(n, bool)
    for k in range(1, n):
        if st[k][4] * RES * RES >= 7:
            keep[k] = True
    lawn = (keep[lab]).astype(np.uint8)
    s.lawn = lawn
    # each stays on one roof
    n, lab, st, _ = comps(lawn)
    for k in range(1, n):
        ys, xs = each(lab, st, k)
        ids, c = np.unique(s.own[ys, xs], return_counts=True)
        for q, cnt in zip(ids, c):
            if q == 0 or cnt * RES * RES < 5:
                continue
            m = np.zeros((N, N), np.uint8)
            i = s.own[ys, xs] == q
            m[ys[i], xs[i]] = 1
            for sh in s.shapes(m, 5, 0.3):
                cx, cy = sh[0].mean(0)
                if s.tx * T <= cx < (s.tx + 1) * T and s.ty * T <= cy < (s.ty + 1) * T:
                    out["lawn"].append((sh, float(s.L[q - 1][1]), tone(s, ys[i], xs[i])))
    # shrubs and small trees: circles that fill the rest
    rest = G & (1 - lawn)
    D = cv2.distanceTransform(cv2.copyMakeBorder(rest, 1, 1, 1, 1, cv2.BORDER_CONSTANT), cv2.DIST_L2, 3)[1:-1, 1:-1]
    n, lab, st, _ = comps(rest)
    for k in range(1, n):
        if st[k][4] < 8:
            continue
        x, y, w, h, _ = st[k]
        d = np.where(lab[y : y + h, x : x + w] == k, D[y : y + h, x : x + w], 0).copy()
        for _ in range(400):
            q = int(d.argmax())
            a, b = divmod(q, w)
            r = d[a, b]
            if r < 1.35:
                break
            R_ = min(r + 0.4, 9.0)
            yy, xx = np.ogrid[-a : h - a, -b : w - b]
            f = yy * yy + xx * xx
            circ = f <= R_ * R_
            o = over[y : y + h, x : x + w][circ]
            H = float(np.percentile(o, 85)) if len(o) else 0
            d[f <= (R_ * 0.95) ** 2] = 0
            d = np.minimum(d, np.sqrt(np.maximum(f, 0)) - R_ * 0.55) if r > 3 else d
            d = np.maximum(d, 0)
            i, j = a + y, b + x
            if not s.inside(i, j):
                continue
            q = s.own[i, j]
            out["shrub"].append((*s.xy(i, j), float(s.L[q - 1][1]), R_ * RES, H, s.tone(np.array([i]), np.array([j]))))
    s.green = G
    # warm floors: wood, terracotta
    cnt, seen, red = s.warm()
    W = ((cnt >= 3) | (cnt >= 2) & (cnt >= seen * 0.6)).astype(np.uint8) & on.astype(np.uint8) & s.flat.astype(np.uint8) & (s.top > 5.5) & (1 - G)
    W = cv2.morphologyEx(W, cv2.MORPH_CLOSE, disk(0.5))
    W = cv2.morphologyEx(W, cv2.MORPH_OPEN, disk(0.75)) & on
    size = np.bincount(s.own.ravel(), minlength=len(s.L) + 1) * RES * RES
    W = W.astype(np.uint8)
    n, lab, st, _ = comps(W)
    s.deck = np.zeros((N, N), np.uint8)
    for k in range(1, n):
        if st[k][4] * RES * RES < 6:
            continue
        ys, xs = each(lab, st, k)
        ids, c = np.unique(s.own[ys, xs], return_counts=True)
        for q, cn in zip(ids, c):
            A = cn * RES * RES
            if q == 0 or A < 6 or A > 900 or A > 0.8 * size[q] and A > 60:
                continue
            i = s.own[ys, xs] == q
            y, x = ys[i], xs[i]
            rr = float(np.median(red[y, x]))
            o = over[y, x]
            if np.median(o) > 1.2 or (o > 3).mean() > 0.4:
                continue
            ang = s.ang[s.L[q - 1][3]][1]
            m = np.zeros((N, N), np.uint8)
            m[y, x] = 1
            b = s.rect(y, x, ang)
            if min(b[2], b[3]) < 0.8 or rr < 0.014 or rr < 0.022 and b[4] < 0.8:
                continue
            if b[4] > 0.72:
                c0, q0 = np.cos(ang), np.sin(ang)
                sh = [[np.array([(b[0] + u * b[2] * c0 - v * b[3] * q0, b[1] + u * b[2] * q0 + v * b[3] * c0) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])]]
            else:
                sh = [h for h in s.shapes(m, 5, 0.5) if cv2.contourArea(h[0].astype(np.float32)) > (0.55 if rr > 0.05 else 0.7) * cv2.contourArea(cv2.convexHull(h[0].astype(np.float32))) or A > 60]
            s.deck[y, x] = 1
            for h in sh:
                cx, cy = h[0].mean(0)
                if s.tx * T <= cx < (s.tx + 1) * T and s.ty * T <= cy < (s.ty + 1) * T:
                    out["deck"].append((h, float(s.L[q - 1][1]), s.tone(y, x, ("20", "22", "18")), rr, ang))
    # water: blue-green, bright, in summer or late spring
    P = np.zeros((N, N), np.uint8)
    for y in ("14", "16", "18", "20", "22"):
        if y in s.im:
            f = cv2.GaussianBlur(s.im[y], (0, 0), 0.8).astype(np.float32)
            b, g, r = f[..., 0], f[..., 1], f[..., 2]
            P += ((np.minimum(b, g) - r > 38) & (g > 90) & (b > g - 8) & (b - g < 60)).astype(np.uint8)
    P = cv2.morphologyEx(((P >= 2) & on & s.flat).astype(np.uint8), cv2.MORPH_OPEN, disk(0.8))
    n, lab, st, _ = comps(P)
    for k in range(1, n):
        A = st[k][4] * RES * RES
        if not 12 < A < 500:
            continue
        ys, xs = each(lab, st, k)
        q = np.bincount(s.own[ys, xs]).argmax()
        i, j = int(ys.mean()), int(xs.mean())
        if q == 0 or not s.inside(i, j) or np.median(over[ys, xs]) > 1.3 or s.top[ys, xs].mean() < 5.5:
            continue
        b = s.rect(ys, xs, s.ang[s.L[q - 1][3]][1])
        if b[4] < 0.68 or min(b[2], b[3]) < 1.2:
            continue
        out["pool"].append((*b[:4], s.ang[s.L[q - 1][3]][1], float(s.L[q - 1][1]), s.tone(ys, xs)))
    # skylights and hatches: small, right-angled, there in every year
    sign = np.zeros((N, N), np.int8)
    used = 0
    high_ = np.zeros((N, N), np.int8)
    for y in ("16", "18", "20", "22", "24"):
        if y not in s.im:
            continue
        v = cv2.cvtColor(s.im[y], cv2.COLOR_BGR2GRAY)
        d = v.astype(np.int16) - cv2.medianBlur(v, 19)
        v_ = (d > 20).astype(np.int8) - (d < -20).astype(np.int8)
        sign += v_
        used += 1
        high_ += v_ if y in ("16", "18") else 0
    free = on & s.flat & (s.top > 5.5) & (cv2.dilate(s.things, ONE) == 0) & (cv2.dilate(G, ONE) == 0) & (over < 1.1) & (cv2.erode(on.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    e = cv2.morphologyEx(s.own.astype(np.float32), cv2.MORPH_GRADIENT, ONE) > 0
    free &= ~e
    g18 = cv2.cvtColor(s.im.get("18", next(iter(s.im.values()))), cv2.COLOR_BGR2GRAY)
    for way in (-1, 1):
        n, lab, st, _ = comps((sign * way >= used - (2 if way < 0 else 1)) & (high_ * way >= (2 if way < 0 else 1)) & free)
        for k in range(1, n):
            A = st[k][4] * RES * RES
            if not 0.7 <= A <= 14:
                continue
            ys, xs = each(lab, st, k)
            i, j = int(ys.mean()), int(xs.mean())
            if not s.inside(i, j):
                continue
            y0, y1, x0_, x1 = max(ys.min() - 5, 0), ys.max() + 6, max(xs.min() - 5, 0), xs.max() + 6
            ring = lab[y0:y1, x0_:x1] != k
            v = g18[y0:y1, x0_:x1]
            o = s.own[y0:y1, x0_:x1] == s.own[ys[0], xs[0]]
            near_ = v[ring & o]
            if len(near_) < 20 or near_.std() > (20 if way > 0 else 30) or abs(float(np.median(near_)) - g18[ys, xs].mean()) < (34 if way > 0 else 26):
                continue
            q = s.own[ys[0], xs[0]]
            ang = s.ang[s.L[q - 1][3]][1]
            b = s.rect(ys, xs, ang)
            if b[4] < 0.66 or min(b[2], b[3]) < 0.35 or max(b[2], b[3]) / min(b[2], b[3]) > 3.4:
                continue
            out["sky"].append((*b[:4], ang, float(s.L[q - 1][1]), way, float(g18[ys, xs].mean())))
    # what the laser scan's boxes really are
    garden = cv2.dilate((G | s.deck), disk(2.0))
    for x, y, w, d, a, h, rnd, stk in s.th:
        c, r = int((x - s.x0) / RES), int((s.y1 - y) / RES)
        if stk or not (0 <= r < N and 0 <= c < N) or not s.inside(r, c):
            continue
        r1, c0, c1 = r + int(max(w, d) / RES) + 3, max(c - int(max(w, d) / RES) - 2, 0), c + int(max(w, d) / RES) + 3
        yy, xx = np.mgrid[max(r - int(max(w, d) / RES) - 2, 0) : min(r1, N), c0 : min(c1, N)]
        X, Y = s.x0 + (xx + 0.5) * RES - x, s.y1 - (yy + 0.5) * RES - y
        co, si = np.cos(a), np.sin(a)
        i = (np.abs(X * co + Y * si) <= w) & (np.abs(Y * co - X * si) <= d)
        yy, xx = yy[i], xx[i]
        if len(yy) < 2:
            continue
        g = G[yy, xx].mean()
        area_ = 4 * w * d
        q = s.own[r, c]
        if q == 0:
            continue
        if g > 0.4 and h < 6.5:
            out["gone"].append((x, y))
            continue
        if garden[r, c] and not rnd and h < 3.4:
            b_, g_, r_ = s.tone(yy, xx)
            if 1.8 <= h <= 3.2 and 3.2 <= area_ <= 16 and max(w, d) / min(w, d) < 1.45:
                out["gone"].append((x, y))
                out["sun"].append((x, y, float(s.L[q - 1][1]), (w + d) / 2, h, (b_, g_, r_)))
            elif 2.1 <= h <= 3.2 and 9 <= area_ <= 70 and min(w, d) > 1.2 and max(b_, g_, r_) < 175:
                out["gone"].append((x, y))
                out["perg"].append((x, y, w, d, a, float(s.L[q - 1][1]), h, (b_, g_, r_)))
    return out


for f in (inside, tone, solve):
    setattr(Tile, f.__name__, f)
MAN = Polygon(
    [
        (-74.03, 40.698),
        (-73.995, 40.7005),
        (-73.974, 40.711),
        (-73.968, 40.728),
        (-73.970, 40.7395),
        (-73.9615, 40.7505),
        (-73.9430, 40.7680),
        (-73.9370, 40.7800),
        (-73.9270, 40.7950),
        (-73.9290, 40.8090),
        (-73.9335, 40.8200),
        (-73.9345, 40.8360),
        (-73.9080, 40.8730),
        (-73.9300, 40.8800),
        (-74.03, 40.76),
    ]
)


def man(tx, ty):
    return MAN.contains(Point((tx + 0.5) * T / KX + LO, (ty + 0.5) * T / KY + LA))


def one(q):
    tx, ty = q
    f = f"{WORK}/roofs/out/{tx}_{ty}.pkl"
    try:
        lut = LUT["M" if man(tx, ty) and os.path.exists(f"{WORK}/roofs/ph/14/{tx}_{ty}.jpg") else "O"]
        t = Tile(tx, ty, lut)
        if len(t.L) == 0:
            o = {}
        else:
            o = t.solve()
        pickle.dump(o, open(f + ".part", "wb"))
        os.replace(f + ".part", f)
        return sum(map(len, o.values()))
    except Exception as e:
        import traceback

        print("failed", q, traceback.format_exc()[-400:], flush=True)
        return 0


def begin():
    global LUT
    setup()
    t = np.load(HERE + "/colours.npz")
    LUT = {k: (list(t["years_" + k]), [v.astype(np.float32) / 20 for v in t[k]]) for k in "MO"}


if __name__ == "__main__":
    os.makedirs(WORK + "/roofs/out", exist_ok=True)
    todo = [(i * 4 + a, j * 4 + b) for i, j in CORE for a in range(4) for b in range(4)]
    todo = [q for q in todo if not os.path.exists(f"{WORK}/roofs/out/{q[0]}_{q[1]}.pkl")]
    t = time.time()
    with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 3, begin) as p:
        for n, _ in enumerate(p.imap_unordered(one, todo)):
            if n % 50 == 49:
                print(n + 1, len(todo), round(time.time() - t), "s", flush=True)
