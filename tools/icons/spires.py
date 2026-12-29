"""The great spires: Chrysler, Empire State, Woolworth and the pointed towers downtown."""
import numpy as np

from kit import modelled, plain, style
from rhythm import ruled


def empire_state():
    """The windows as the landmark report counts them (LP-2000): upright strips behind nickel-chrome steel, two side by side almost everywhere; on 33rd and 34th Street above the 30th floor three sections of three bays, on the sides two, three and two strips, in the middle twice two; on Fifth Avenue
    and at the back seven pairs up to the 72nd floor, six bays up to the 81st, five above. The width of strips and piers is by eye."""
    c = 'a9a294'; g = dict(bay=1.5, floor=3.65, x=(.06, .94), y=(.3, .94), gloss=.7, vary=.6, deep=.12, shine=.25); pane = style('empire', '8f9291', '2b2f33', '6b6e6f', **g); lit = style('empire top', '8f9291', '2b2f33', '6b6e6f', night=.55, **g); stone, crown = style('empire stone', c, kind='solid'), style('empire stone top', c, kind='solid', night=.55)
    steel = style('empire mast', '979a9a', '31393f', '8b8e8e', bay=2.2, floor=6, x=(.28, .72), y=(0, 1), shine=.3, gloss=.7, night=.8); spire = style('empire spire', '808587', kind='solid', shine=.3, night=.3)
    foot = style('empire foot', c, '2b2f33', '787a79', bay=1.9, floor=3.8, x=(.06, .94), y=(.2, .96), gloss=.6, vary=.5, deep=.5, every=3, thick=.3)
    b = modelled('Empire State Building', 1015862, plain((322, stone), (374, steel), (999, spire), steep=.75), cuts=[322, 374])

    def bays(win, wall):
        """How many windows stand side by side in each bay of a wall as wide as this. In the hollow middle the city's model has every strip and every pier by itself."""
        rows = [(2.9, []), (3.6, [2]), (8, [1]), (10, [2]), (13, [2, 2]), (17, [1, 2, 1]), (18.5, [2] * 3), (20.8, [2, 3, 2]), (23, [1, 1, 2, 1, 1]), (26, [2] * 4), (31, [2] * 5), (38, [1, 2, 2, 2, 2, 1]), (45, [2] * 7)]
        def columns(w):
            n = next((v for top, v in rows if w <= top), [2] * round(w / 5.7))
            if not n: return [(w, wall)]
            if w < 3.6: return [(w, win)]
            pier = (w - 1.5 * sum(n) - .1) / (len(n) + .2); out = [(pier * .6, wall)]
            for k, v in enumerate(n): out += [(1.5 * v, win), (pier * (1 if k < len(n) - 1 else .6), wall)]
            return out
        return columns
    return ruled(b, 'empire stone', [(25.2, foot), *[(z, bays(pane, stone)) for z in (80.7, 95.3, 114.7, 266.4)], *[(z, bays(lit, crown)) for z in (299.1, 315.3)], (999, crown)])


def chrysler():
    """The walls as the landmark report describes them (LP-0992): white and grey brick with a regular grid of windows up to the 16th floor, upright strips with aluminium between them up to the 24th, bands above; on the shaft three strips in the middle of each side, each parted by a marble
    pier, and corners banded with black brick. Widths and the depth of the grey are by eye."""
    c = 'b5b2aa'; stone = style('chrysler stone', c, kind='solid'); g = dict(floor=3.6, gloss=.7, vary=.6, deep=.08); wall = style('chrysler', c, '2a2e32', 'a19f99', bay=2.7, kind='bands', x=(.24, .76), y=(.27, .80), **g); upright = style('chrysler strips', c, '2a2e32', '747676', bay=2.7, x=(.22, .78), y=(.27, .84), **g)
    middle = style('chrysler middle', 'c4c1b9', '2a2e32', '6f6e6b', bay=1.55, x=(.08, .92), y=(.3, .92), **g); corner = style('chrysler corner', c, '2a2e32', '535150', bay=2.3, kind='bands', x=(.2, .8), y=(.3, .80), **g); steel = style('chrysler steel', 'a1a5a8', '575b5d', '8c9195', bay=.9, floor=50, x=(.4, .6), y=(0, 1), shine=.6, gloss=.5, vary=.1, night=.12); spire = style('chrysler spire', 'a8abad', kind='solid', shine=.6, night=.3); lit = style('chrysler lights', '313940', kind='solid', shine=.5, night=1.2)
    b = modelled('Chrysler Building', 1036156, lambda z, n, c, lo, hi, a: (None if z < 214 else spire) if abs(n[2]) > .8 else wall if z < 213 else steel if z < 283 else spire, cuts=[213, 283])
    shaft = lambda w: [(w, corner)] if w < 10 else [(1.45, stone), (3.1, middle), (1.45, stone), (3.1, middle), (1.45, stone), (3.1, middle), (1.45, stone)] if w < 20 else [((w - 14.4) / 2, corner), (.95, stone), (3.1, middle), (1.6, stone), (3.1, middle), (1.6, stone), (3.1, middle), (.95, stone), ((w - 14.4) / 2, corner)]
    b = ruled(b, 'chrysler', [(66.6, wall), (89.9, upright), (113.3, corner), (999, shaft)]); tiers = {}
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
    c = 'afa898'; wall = style('woolworth', c, '2c3033', '898172', bay=2.35, floor=3.75, x=(.3, .7), y=(.25, .85), deep=.45); green = style('woolworth roof', '648072', '655a3b', '648072', bay=2.6, floor=7, x=(.38, .62), y=(.2, .6), gloss=.2, night=.4); top = style('woolworth top', c, '2c3033', '898172', bay=2.35, floor=5, x=(.32, .68), y=(.1, .85), deep=.6, night=.45)
    return modelled('Woolworth Building', 1087167, plain((175, wall), (205, top), (999, green), slope=green), cuts=[175, 205])


def wall40():
    wall = style('wall40', '9f9582', '2b2e30', bay=2.4, floor=3.6, x=(.28, .72), y=(.25, .8), deep=.35); copper = style('wall40 roof', '6e887c', '313c37', bay=3, floor=9, x=(.4, .6), y=(.2, .4), night=.15); return modelled('40 Wall Street', 1001018, plain((222, wall), (999, copper), slope=copper))


def pine70():
    c = '928271'; wall = style('pine', c, '2b2e30', '817362', bay=2.3, floor=3.6, x=(.3, .7), y=(.25, .85), deep=.35); top = style('pine top', 'b7ad9c', '2b2e30', '978d7b', bay=2.3, floor=3.8, x=(.3, .7), y=(.2, .85), deep=.35, night=.35); lamp = style('pine lamp', 'b9bcb9', '465052', bay=1.6, floor=4, x=(.12, .88), y=(.08, .92), shine=.3, night=.9)
    return modelled('70 Pine Street', 1001007, plain((205, wall), (238, top), (999, lamp), slope=lamp), cuts=[205, 238])


def exchange20(): return modelled('20 Exchange Place', 1000830, plain(style('exchange', 'a39b8c', '2b2e30', '8b8474', bay=2.5, floor=3.7, x=(.3, .7), y=(.25, .85), deep=.35)))


def municipal():
    wall = style('municipal', 'b4ada0', '2b2e30', '979182', bay=2.7, floor=3.9, x=(.28, .72), y=(.22, .84), deep=.45); top = style('municipal top', 'b4ada0', '2b2e30', bay=2.6, floor=9, x=(.25, .75), y=(.08, .85), deep=.9, night=.4); gold = style('municipal gold', 'c39f45', kind='solid', shine=.3, night=.6)
    return modelled('Manhattan Municipal Building', 1001394, plain((112, wall), (166, top), (999, gold)), cuts=[112, 166])


def williamsburgh():
    c = '9a8b78'; wall = style('williamsburgh', c, '2b2e30', '857765', bay=2.5, floor=3.7, x=(.3, .7), y=(.25, .82), deep=.35); dome = style('williamsburgh dome', '648072', kind='solid', night=.4); return modelled('Williamsburgh Savings Bank Tower', 3059183, plain((138, wall), (999, dome), slope=dome))


def buildings(): return [empire_state(), chrysler(), woolworth(), wall40(), pine70(), exchange20(), municipal(), williamsburgh()]
