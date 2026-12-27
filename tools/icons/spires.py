"""The great spires: Chrysler, Empire State, Woolworth and the pointed towers downtown."""
import numpy as np

from kit import modelled, plain, style


def empire_state():
    c = 'cfc5b1'; wall = style('empire', c, '2b2f33', '8f9190', bay=2.95, floor=3.72, x=(.24, .76), y=(.3, .92), gloss=.6, vary=.6, deep=.3); steel = style('empire mast', 'b9bdbd', '39444c', 'a9adad', bay=2.2, floor=6, x=(.28, .72), y=(0, 1), shine=.3, gloss=.7, night=.8); spire = style('empire spire', '9aa0a3', kind='solid', shine=.3, night=.3); top = style('empire top', c, '2b2f33', '8f9190', bay=2.95, floor=3.72, x=(.24, .76), y=(.3, .92), gloss=.6, deep=.3, night=.55)
    return modelled('Empire State Building', 1015862, plain((262, wall), (322, top), (374, steel), (999, spire), steep=.75), cuts=[262, 322, 374])


def chrysler():
    c = 'd2cec4'; wall = style('chrysler', c, '2a2e32', '8b8c8a', bay=2.55, floor=3.6, x=(.26, .74), y=(.27, .86), gloss=.6, vary=.6, deep=.25); steel = style('chrysler steel', 'c3c9cd', 'aab1b6', 'aab1b6', bay=.9, floor=50, x=(.4, .6), y=(0, 1), shine=.6, gloss=.5, vary=.1, night=.12); spire = style('chrysler spire', 'c9ced1', kind='solid', shine=.6, night=.3); lit = style('chrysler lights', '39444d', kind='solid', shine=.5, night=1.2)
    b = modelled('Chrysler Building', 1036156, lambda z, n, c, lo, hi, a: (None if z < 214 else spire) if abs(n[2]) > .8 else wall if z < 213 else steel if z < 283 else spire, cuts=[213, 283]); tiers = {}
    for k, p in b.faces:   # the arches of the crown stand one behind the other on each side; each gets its fan of triangular windows
        p = np.c_[p[:, :2] @ b.R.T, p[:, 2]]; n = np.cross(p[1] - p[0], p[2] - p[0]); n = n / max(np.linalg.norm(n), 1e-9); side = int(np.argmax(np.abs(n[:2])))
        if p[:, 2].min() < 230 or p[:, 2].max() > 288 or abs(n[side]) < .99: continue
        tiers.setdefault((side, round(float(p[:, side].mean()) * 2) / 2), []).append(p)
    middle = {s: np.mean([k[1] for k in tiers if k[0] == s and abs(k[1]) > 7]) for s in (0, 1)}
    best = {}
    for (side, at), l in tiers.items():
        q = np.concatenate(l); key = (side, at > middle[side], round(float(q[:, 2].max()) / 3)); at = float(q[:, side].min() if at < middle[side] else q[:, side].max()); best[key] = max(best.get(key, (0, at, l)), (abs(at - middle[side]), at, l), key=lambda v: v[0])   # an arch is a slab with two faces
    for (side, _, _), (_, at, l) in best.items():
        q = np.concatenate(l); along = q[:, 1 - side]; a0, a1 = along.min(), along.max(); half = (a1 - a0) / 2; mid = (a0 + a1) / 2; crest = q[:, 2].max(); near = [p for p in l if p[:, 1 - side].min() <= mid <= p[:, 1 - side].max()]
        if half < 1.5 or not near: continue
        foot = min(p[:, 2].min() for p in near); rise = crest - foot; r = max(8.9, half * 1.08); out = at + .12 * np.sign(at - middle[side]); count = max(1, 2 * int((half - 1.3) / 2.05) + 1)
        for u in (np.arange(count) - count // 2) * 2.05:
            g = np.arcsin(np.clip(u / r, -1, 1)) * .45; lean = np.array([np.sin(g), np.cos(g)]); base = np.array([mid + u, foot + np.sqrt(r * r - u * u) - r + 1.]); w = np.array([lean[1], -lean[0]]) * .8; b.face([(out, t[0], t[1]) if side == 0 else (t[0], out, t[1]) for t in (base - w, base + w, base + lean * min(rise * .58, 4.4))], lit)
    return b


def woolworth():
    c = 'ddd3bd'; wall = style('woolworth', c, '2c3033', 'a69b86', bay=2.35, floor=3.75, x=(.3, .7), y=(.25, .85), deep=.45); green = style('woolworth roof', '6f9a86', 'c7b06a', '6f9a86', bay=2.6, floor=7, x=(.38, .62), y=(.2, .6), gloss=.2, night=.4); top = style('woolworth top', c, '2c3033', 'a69b86', bay=2.35, floor=5, x=(.32, .68), y=(.1, .85), deep=.6, night=.45)
    return modelled('Woolworth Building', 1087167, plain((175, wall), (205, top), (999, green), slope=green), cuts=[175, 205])


def wall40():
    wall = style('wall40', 'c4b699', '2b2e30', bay=2.4, floor=3.6, x=(.28, .72), y=(.25, .8), deep=.35); copper = style('wall40 roof', '7fa594', '3b4a44', bay=3, floor=9, x=(.4, .6), y=(.2, .4), night=.15); return modelled('40 Wall Street', 1001018, plain((222, wall), (999, copper), slope=copper))


def pine70():
    c = 'b59c7e'; wall = style('pine', c, '2b2e30', '9c866b', bay=2.3, floor=3.6, x=(.3, .7), y=(.25, .85), deep=.35); top = style('pine top', 'dccfb6', '2b2e30', 'b9ab90', bay=2.3, floor=3.8, x=(.3, .7), y=(.2, .85), deep=.35, night=.35); lamp = style('pine lamp', 'd9dcd8', '7f9296', bay=1.6, floor=4, x=(.12, .88), y=(.08, .92), shine=.3, night=.9)
    return modelled('70 Pine Street', 1001007, plain((205, wall), (238, top), (999, lamp), slope=lamp), cuts=[205, 238])


def exchange20(): return modelled('20 Exchange Place', 1000830, plain(style('exchange', 'c9bea8', '2b2e30', 'a99f8a', bay=2.5, floor=3.7, x=(.3, .7), y=(.25, .85), deep=.35)))


def municipal():
    wall = style('municipal', 'd8cfbc', '2b2e30', 'b9b09c', bay=2.7, floor=3.9, x=(.28, .72), y=(.22, .84), deep=.45); top = style('municipal top', 'd8cfbc', '2b2e30', bay=2.6, floor=9, x=(.25, .75), y=(.08, .85), deep=.9, night=.4); gold = style('municipal gold', 'd2ab4a', kind='solid', shine=.3, night=.6)
    return modelled('Manhattan Municipal Building', 1001394, plain((112, wall), (166, top), (999, gold)), cuts=[112, 166])


def williamsburgh():
    c = 'c2a884'; wall = style('williamsburgh', c, '2b2e30', 'a38c6c', bay=2.5, floor=3.7, x=(.3, .7), y=(.25, .82), deep=.35); dome = style('williamsburgh dome', '6f9a86', kind='solid', night=.4); return modelled('Williamsburgh Savings Bank Tower', 3059183, plain((138, wall), (999, dome), slope=dome))


def buildings(): return [empire_state(), chrysler(), woolworth(), wall40(), pine70(), exchange20(), municipal(), williamsburgh()]
