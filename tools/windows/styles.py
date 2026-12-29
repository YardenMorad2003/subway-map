"""Gives every building a style from site/js/wall-styles.js, by what is on record about it, and finds the houses that were built together.

usage: python3 tools/windows/styles.py WORK TABLE       after facts.py; writes TABLE, which put.mjs adds to site/data/d/

Real: the style, year and architect in the city's list of historic districts, and elsewhere the year, use and size of a building. Chosen here: which of our styles comes closest, and where the records leave several open, one of them by chance.
A row: neighbours with the same year, use, width and height (and architect, where one is on record). They get the same number for everything that differs within a style. Many years in the city's records are guesses (1900, 1920, 1931): there the houses must be of the very same size.
TABLE is a .npz: x and y of each building's first corner in 0.1 m, its style, and the number of its row, 0 for none.
"""
import json, os, subprocess, sys, zlib

import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, '..', '..', 'site')
NAMES = json.loads(subprocess.run(['node', '-e', f"import('{SITE}/js/wall-styles.js').then(m => console.log(JSON.stringify(m.STYLES.map(s => [s.kind, s.name]))))"], capture_output=True, check=True).stdout); ID = {n: i for i, (_, n) in enumerate(NAMES)}
BRICK, ROW, STONE, GLASS, SLAB, HOUSE, WORKS, IRON, PANEL = range(9)
VAGUE = (1910, 1915, 1920, 1925, 1930, 1931)   # years the city writes where it does not know better (1899 to 1901 too, which the rules below take as old anyway)

# The city's names for styles, most telling first, and ours for a row house and for anything larger.
HISTORIC = [
    ('gothic', None, 'neo-Gothic'), ('medieval|tudor|storybook|english cottage|jacobean', 'Tudor row house', 'Tudor apartment house'), ('art deco|moderne|streamline', 'Tudor row house', 'Art Deco apartment house'), ('romanesque|rundbogen', 'Romanesque house', 'tenement with arches'), ('queen anne|eastlake|stick|shingle|aesthetic', 'Queen Anne house', 'tenement with arches'),
    ('neo-grec', 'neo-Grec house', 'old tenement'), ('greek revival', 'Greek Revival house', 'plain brick'), ('neo-federal|neo-georgian|neo-colonial|colonial revival|georgian', 'Federal house', 'Georgian apartment house'), ('federal', 'Federal house', 'plain brick'), ('italianate|second empire', 'Italianate house', 'old tenement'),
    ('beaux-arts|beaux arts|french renaissance|baroque', 'limestone house', 'grand apartment house'), ('renaissance|neoclassical|classical|chateau', 'limestone house', 'new law tenement'), ('garden home', 'two-family house, 1910s', 'garden apartments'), ('arts & crafts|craftsman|prairie|spanish|mediterranean', 'two-family house, 1910s', 'six storeys, 1920s'),
    ('modern|international|contemporary|brutalis', 'recent row house', 'recent brick house'), ('utilitarian|vernacular|commercial', 'plain row house', 'brick loft')]


def pick(r, a):
    """The style of one building, r, as a name; `a` is a number of its own, 0 to 1, for what the records leave open."""
    k, h, w, y, use, one = r.kind, r.high, r.front or (r.area ** .5), r.year, r.bldgclass, r.bldgclass[:1]; of = lambda *l: l[min(len(l) - 1, int(a * len(l)))]; s = (r.l_style_prim if r.l_style_prim not in ('', 'Not determined') else r.l_style_sec if r.l_style_sec != 'Not determined' else '').lower(); tall, office = h > 23, one in 'OKJLP' or use[:2] in ('RB', 'RK')
    if k == IRON:
        if 'italianate' in s or 'empire' in s or 1 < y < 1872: return 'cast iron with arches' if a < .7 else 'cast iron'
        if 'grec' in s or 'renaissance' in s and y < 1896 or y < 1889: return of('cast iron', 'cast iron', 'cast iron', 'cast iron with arches', 'store and loft')
        return 'store and loft' if h > 20 or a < .6 else 'cast iron'
    if k == GLASS:
        if not y: y = 2015
        if y < 1975: return 'glass, 1950s' if a < .7 else 'bronze and glass'
        if one in 'RDCH' or r.unitsres > 20: return 'glass apartments' if a < .72 else 'tall panes'
        return of('bands of glass', 'bronze and glass', 'bands of glass') if y < 1998 else of('tall panes', 'tall panes', 'bands of glass', 'glass, 1950s', 'glass apartments')
    if k == PANEL: return 'panels, apartments' if one in 'RDCHSB' or r.unitsres > 4 or not one else 'panels and ribbons' if y < 1990 and a < .6 or a < .25 else 'panels with a grid'
    if k == WORKS:
        if h < 5.5 or use[:1] == 'G' and h < 8: return 'garage' if y < 1950 or a < .35 else 'warehouse'
        if y and y < 1906: return 'brick mill'
        return of('daylight factory', 'daylight factory', 'brick mill') if y < 1946 and h > 7 else of('warehouse', 'garage', 'daylight factory') if h > 7 else of('garage', 'garage', 'warehouse', 'brick mill')
    if k == HOUSE:
        if s:
            for words, name in (('tudor|storybook|english|medieval', 'Tudor house'), ('colonial|georgian|federal|greek|dutch', 'Colonial house'), ('craft|bungalow|prairie|spanish|mediterranean', 'bungalow'), ('queen|italianate|empire|shingle|victorian|gothic|vernacular|romanesque', 'Victorian frame house'), ('modern|contemporary', 'recent house')):
                if any(q in s for q in words.split('|')): return name
        two = one in 'BC' or r.unitsres > 1
        if use == 'A3' or r.area > 330 and h > 8 and y > 1985: return 'recent house' if y > 1980 else of('Colonial house', 'Tudor house')
        if not y: return of('bungalow', 'Colonial house', 'ranch house', 'two-family house, 1950s')
        if y < 1916: return 'Victorian frame house' if a < .78 else 'bungalow' if h < 8 else 'Colonial house'
        if y < 1933: return of('bungalow', 'bungalow', 'Victorian frame house', 'Colonial house') if two or h > 9 else of('bungalow', 'bungalow', 'Colonial house', 'Tudor house', 'Tudor house')
        if y < 1946: return of('Tudor house', 'Colonial house', 'bungalow', 'Colonial house')
        if y < 1985: return of('two-family house, 1950s', 'two-family house, 1950s', 'two-family house, 1950s', 'ranch house') if two else of('ranch house', 'ranch house', 'Colonial house', 'two-family house, 1950s')
        return 'two-family house, 1950s' if two and a < .4 else 'recent house'
    if k == ROW:
        if s:
            for words, name, _ in HISTORIC:
                if name and any(q in s for q in words.split('|')): return 'neo-Grec house' if name == 'Italianate house' and y > 1876 else 'Queen Anne house' if name == 'limestone house' and y < 1890 else name
        if not y: return of('plain row house', 'recent row house')
        if y < 1836: return 'Federal house'
        if y < 1853: return of('Greek Revival house', 'Greek Revival house', 'Italianate house') if h > 7.5 else 'Federal house'
        if y < 1874: return 'Italianate house' if h > 9 and a < .85 else 'plain row house'
        if y < 1888: return of('neo-Grec house', 'neo-Grec house', 'neo-Grec house', 'Queen Anne house') if h > 9 else 'plain row house'
        if y < 1898: return of('Romanesque house', 'Queen Anne house', 'neo-Grec house', 'limestone house') if h > 9 else 'plain row house'
        if y in (1899, 1900, 1901): return of('plain row house', 'plain row house', 'neo-Grec house', 'limestone house', 'two-family house, 1910s') if h > 8.5 else of('plain row house', 'plain row house', 'two-family house, 1910s')   # the city writes these years where it doesn't know better
        if y < 1916: return of('limestone house', 'two-family house, 1910s', 'two-family house, 1910s', 'plain row house')
        if y < 1937: return of('two-family house, 1910s', 'two-family house, 1910s', 'two-family house, 1910s', 'Tudor row house', 'plain row house')
        if y < 1946: return of('Tudor row house', 'two-family house, 1910s', 'attached house, 1950s')
        return 'attached house, 1950s' if y < 1986 else 'recent row house'
    if one == 'W' and y < 1970 and y or one == 'Y' and h > 9 and y < 1960 and y or one == 'I' and h > 14 and 1890 < y < 1945: return 'school' if k != STONE else 'Beaux-Arts house' if y < 1935 else 'modern stone'
    if s:   # in a historic district
        for words, _, name in HISTORIC:
            if any(q in s for q in words.split('|')):
                if k == STONE: return {'grand apartment house': 'Beaux-Arts house' if h < 32 else 'palazzo of offices', 'new law tenement': 'bank or temple' if h < 14 and w > 15 else 'palazzo of offices' if office or h > 30 else 'plain stone', 'Art Deco apartment house': 'stepped tower', 'neo-Gothic': 'neo-Gothic', 'Georgian apartment house': 'limestone apartment house', 'recent brick house': 'modern stone', 'brick loft': 'Chicago windows' if h > 20 else 'plain stone'}.get(name, 'plain stone')
                if name == 'neo-Gothic': name = 'Tudor apartment house' if tall else 'tenement with arches'
                if 'loft' in r.l_build_type.lower() or 'store' in r.l_build_type.lower() and w > 9: return 'brick loft'
                if name == 'new law tenement' and (tall and w > 14): return 'grand apartment house'
                return 'new law tenement' if name == 'old tenement' and y > 1901 else 'recent brick house' if name == 'brick loft' and y > 1980 else name
    if k == STONE:
        if y > 1957: return 'modern stone' if a < .7 else 'panels with a grid'
        if one == 'K' and h < 14 and y > 1900 or one in 'MPYU' and h < 22: return 'bank or temple' if w > 9 else 'plain stone'
        if h < 21: return 'plain stone' if w < 9 or a < .5 else of('Beaux-Arts house', 'Chicago windows', 'plain stone')
        if office or one in 'EF' or h > 75: return ('stepped tower' if a < .72 else 'neo-Gothic') if y > 1925 else of('palazzo of offices', 'palazzo of offices', 'Chicago windows', 'neo-Gothic', 'Beaux-Arts house')
        return of('limestone apartment house', 'limestone apartment house', 'Beaux-Arts house') if y < 1930 else of('limestone apartment house', 'stepped tower')
    # brick, or concrete
    home = one in 'CDRS' or r.unitsres > 2
    if not y: y = 2016 if h > 14 else 1925
    if y > 1984: return ('recent apartments' if h > 26 or a < .45 else 'recent brick house') if home or one in 'HB' else of('recent brick house', 'ribbon windows', 'modern stone')
    if y > 1945:
        if home or one in 'HN': return ('towers in a park' if r.numbldgs > 2 or r.estate else 'white brick' if y < 1972 and a < .55 else 'slab with balconies' if a < .85 else 'concrete grid') if h > 25 else 'towers in a park' if r.estate and h > 14 else 'six storeys, 1950s' if h > 11 else 'garden apartments' if y < 1965 else 'recent brick house'
        return of('ribbon windows', 'ribbon windows', 'concrete grid', 'plain brick') if h > 7 else of('plain brick', 'ribbon windows')
    if office or one in 'LEF' and h > 9:
        if one == 'K' and h < 9: return of('plain brick', 'plain brick', 'brick loft')
        return 'brick loft' if y < 1927 or one in 'LEF' else of('Art Deco apartment house', 'brick loft')
    if one in 'MNPQTUZG' and h < 18: return of('school', 'plain brick', 'tenement with arches')
    if home and y in VAGUE and 10 < h <= 23 and r.bbl[:1] in ('1', '2', '3'):   # (Queens and Staten Island were not looked at) walk-ups with a year that only means "about then" are tenements nearly always, with tall narrow windows: jobs 182 and 205, 59 tax photos of twelve Manhattan streets and 45 of houses drawn by lot in Brooklyn and the Bronx
        manhattan = r.bbl[:1] == '1'
        if w <= 9: return of('old tenement', 'old tenement', 'old tenement', 'tenement with arches') if manhattan or h > 12.5 else of('plain brick', 'old tenement')   # a lot of 25 feet; outside Manhattan the low ones are plain houses of three floors
        if y < 1925: return of('new law tenement', 'new law tenement', 'new law tenement', 'tenement with arches', 'six storeys, 1920s')
        if not manhattan: return of('new law tenement', 'new law tenement', 'six storeys, 1920s')   # none of the twelve wide ones there had the windows of an Art Deco or Tudor house
    if y < 1902: return of('old tenement', 'old tenement', 'tenement with arches') if h > 10 else of('plain brick', 'old tenement')
    if y < 1917: return ('grand apartment house' if tall else 'new law tenement') if h > 12 else of('new law tenement', 'plain brick', 'tenement with arches')
    if h < 11: return of('plain brick', 'garden apartments', 'six storeys, 1920s') if y > 1922 else of('new law tenement', 'plain brick')
    if y < 1929: return (of('Georgian apartment house', 'Georgian apartment house', 'grand apartment house', 'Tudor apartment house') if tall else of('six storeys, 1920s', 'six storeys, 1920s', 'Georgian apartment house', 'Tudor apartment house', 'new law tenement'))
    return of('Art Deco apartment house', 'Art Deco apartment house', 'Georgian apartment house') if tall else of('six storeys, 1920s', 'Art Deco apartment house', 'Art Deco apartment house', 'Tudor apartment house', 'garden apartments')


def rows(D):
    """Numbers houses that were built together, from 1; 0 for the others."""
    ok = np.flatnonzero((D.front.values > 3) & (D.front.values < 16) & (D.high.values > 4.5) & (D.high.values < 22) & (D.year.values > 1780)); E = D.iloc[ok]; P = np.c_[E.mx, E.my]; code = pd.factorize(E.year.astype(str) + E.bldgclass.str[:1] + E.l_arch_build.where(E.l_arch_build != 'Not determined', '') + E.l_style_prim + '_' + E.kind.astype(str))[0]
    pairs = cKDTree(P).query_pairs(17, output_type='ndarray'); a, b = pairs.T; f, h, s = E.front.values, E.high.values, E.area.values; gap = np.hypot(*(P[a] - P[b]).T); same = (code[a] == code[b]) & (np.abs(f[a] - f[b]) < .45) & (np.abs(h[a] - h[b]) < .8) & (np.abs(s[a] - s[b]) < .12 * s[a]) & (gap < (f[a] + f[b]) * .5 + 3.2)
    vague = E.year.isin((1899, 1900, 1901, 1910, 1920, 1925, 1930, 1931)).values & (E.l_arch_build.isin(('', 'Not determined'))).values; same &= ~vague[a] | (np.abs(f[a] - f[b]) < .12) & (np.abs(h[a] - h[b]) < .3) & (np.abs(s[a] - s[b]) < .03 * s[a])   # years that stand for "about then": only houses of the very same size count
    n, who = connected_components(coo_matrix((np.ones(same.sum()), (a[same], b[same])), (len(E), len(E))), directed=False); many = np.bincount(who); out = np.zeros(len(D), int); out[ok] = np.where(many[who] > 1, who + 1, 0); return out


if __name__ == '__main__':
    W, table = sys.argv[1:3]; D = pd.read_pickle(f'{W}/facts.pkl'); palette = json.load(open(f'{SITE}/data/looks.json'))['palette']; D['kind'] = np.array([p[3] for p in palette])[D.face.values]
    lot, many = np.unique(D.bbl.where(D.bbl != '', '-'), return_inverse=True)[1], None; big = (D.high.values > 14) & (D.bbl != '').values; many = np.bincount(lot, big); D['numbldgs'] = many[lot]; D['estate'] = D.numbldgs > 3
    D['row'] = rows(D); lead = D.row.where(D.row > 0, -1 - np.arange(len(D))); first = D.groupby(lead).agg(x=('x', 'min'), y=('y', 'min')).reindex(lead.values); luck = np.array([zlib.crc32(b'%d %d' % v) / 2 ** 32 for v in zip(first.x.values.astype(int), first.y.values.astype(int))])
    style = np.array([ID[pick(r, a)] for r, a in zip(D.itertuples(index=False), luck)], np.uint8); D['style'] = style; np.savez_compressed(table, x=D.x.values.astype(np.int32), y=D.y.values.astype(np.int32), style=style, row=D.row.values.astype(np.int32)); D.to_pickle(f'{W}/styled.pkl')
    big = (D.area > 45) | (D.high > 5); print(int((D.row > 0).sum()), 'houses in', int(D.row[D.row > 0].nunique()), 'rows;', os.path.getsize(table) >> 10, 'KB'); print(pd.Series([f'{NAMES[s][0]} {NAMES[s][1]}' for s in style[big]]).value_counts().to_string())
    moved = np.array([k for k, _ in NAMES])[style]; print(pd.crosstab(D.kind[big], moved[big]))
