"""The grand apartment houses of Central Park West."""
from kit import modelled, plain, style


def twin(name, bin_, wall, trim, slope, top, glass='30363b', base=9.):
    """Stone below, brick above, a bright or dark crown from `top` metres up."""
    stone, brick, crown, roof = style(name + ' base', trim, glass, bay=3., floor=4.2, x=(.3, .7), y=(.2, .78), gloss=.5, deep=.3), style(name, wall, glass, bay=2.9, floor=3.35, x=(.31, .69), y=(.24, .78), gloss=.5, vary=.6, deep=.25), style(name + ' crown', trim, glass, bay=2.4, floor=5.5, x=(.32, .68), y=(.15, .8), gloss=.3, deep=.4, night=.2), style(name + ' roof', slope, kind='solid', night=.12)
    return modelled(name, bin_, plain((base, stone), (top, brick), (999, crown), slope=roof), cuts=[base, top])


def dakota():
    c = 'b8ab95'; wall = style('dakota', c, '2b2d2e', bay=3.4, floor=4.6, x=(.3, .7), y=(.16, .78), gloss=.5, deep=.35); roof = style('dakota roof', '55595a', kind='solid', night=.1); return modelled('The Dakota', 1028637, plain(wall, slope=roof))


def buildings():
    return [twin('The San Remo', 1028714, 'c9b48e', 'd9ccb2', '6f8f7c', 88), twin('The Beresford', 1031141, 'bfa887', 'd3c4a6', '9a6f55', 72), twin('The Eldorado', 1031607, 'c4a87c', 'd6c6a4', '8a8474', 92), twin('The Century', 1076225, 'cdb891', 'c9b99a', '8d8677', 92, base=12), twin('The Majestic', 1028618, 'c8a97f', 'cdb58f', '8d8677', 92, base=12), dakota()]
