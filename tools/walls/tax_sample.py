"""Picks a fair sample of city buildings whose 1980s tax photo is to be read, and fetches those photos slowly.

usage: python3 tools/walls/tax_sample.py WORK pick [N]      writes WORK/tax/sample.csv from WORK/facts.pkl (tools/windows/facts.py)
       python3 tools/walls/tax_sample.py WORK fetch [N]     fetches the next N photos of the list into WORK/tax/photos/, one every 3 seconds; safe to stop and start again
       python3 tools/walls/tax_sample.py WORK rows [N]      writes WORK/tax/rows.csv: the N largest rows of alike houses (same block, use, year and height), up to four houses of each to try
       python3 tools/walls/tax_sample.py WORK fetch_rows [N]   fetches two photos for each of those rows

The photos are the Department of Finance's tax photographs of 1983 to 1988, property of the New York City Municipal Archives (terms: https://www.nyc.gov/site/records/historical-records/terms-and-conditions.page,
free for non-commercial use), as low video stills on 80s.nyc (Brandon Liu, Jeremy Lechtzin). They are for reading two or three numbers each (tax_read.py): delete WORK/tax/photos afterwards, and never put a photo into the repository or onto the map.
The sample: one building for a lot, built before 1983, no condominiums (they have no photo). One in five has a wall colour on record (to test the reading), the others are spread over boroughs, kinds of house, ages and squares of 2 km,
the rarer kinds more than their share. The list is in a random order, so wherever the fetching stops, what is there is a fair sample.
"""
import os, re, sys, time, urllib.request

import numpy as np
import pandas as pd

HOST = 'https://80snyc.bdon.org/photos/{}/{}/{}.jpg'; PAUSE = 3.0
FAMILY = dict(brown='brownstone|red sandstone|sandstone', white='glazed white|white brick|white glazed', grey='gray|concrete|cinder|cement block', stone='limestone|marble|cast stone|ashlar', granite='schist|fieldstone|granite|bluestone|rubble|westchester|rock-faced stone',
              tan='buff|tan |beige|yellow|blonde|ochre|amber|light brick|roman|iron-spot', red='red |orange|philadelphia|flemish|english|burned|common bond|american bond', dark='brown brick|dark brick|black brick|tapestry')   # as in colours.py


def family(m):
    """The colour family a landmark record names, or ''."""
    if not isinstance(m, str) or re.search('cornice|frame|terra cotta block|wood|siding|shingle', m, re.I): return ''
    return next((f for f, w in FAMILY.items() for k in w.split('|') if k in m.lower()), '')


def draw(w, n, seed): return np.argsort(-np.random.default_rng(seed).random(len(w)) ** (1 / (w.values / w.values.max())))[:n]   # n of them without putting back, each as likely as its weight


def pick(work, n=14000):
    F = pd.read_pickle(f'{work}/facts.pkl'); F['i'] = np.arange(len(F)); F['fam'] = [family(m) for m in F.l_mat_prim]
    D = F[(F.bbl.str.len() == 10) & (F.year > 1700) & (F.year < 1983) & (pd.to_numeric(F.bbl.str[6:], errors='coerce') < 7500) & (F.high > 4)].sort_values('area', ascending=False).drop_duplicates('bbl')
    g = np.random.default_rng(1980); known = D[D.fam != '']; rest = D[D.fam == '']
    w = 1 / known.groupby('fam').fam.transform('size') ** .6; a = known.iloc[draw(w, min(len(known), n // 5), 1)]
    strat = rest.bbl.str[:1] + rest.bldgclass.str[:1] + (rest.year // 25).astype(str) + (rest.high > 20).astype(str) + (rest.x // 20000).astype(str) + '_' + (rest.y // 20000).astype(str)
    w = 1 / strat.groupby(strat).transform('size') ** .55; b = rest.iloc[draw(w, n - len(a), 2)]
    out = pd.concat([a, b]); out = out.iloc[g.permutation(len(out))][['i', 'bbl', 'bin', 'x', 'y', 'high', 'area', 'year', 'bldgclass', 'fam']]; os.makedirs(f'{work}/tax', exist_ok=True); out.to_csv(f'{work}/tax/sample.csv', index=False)
    print(len(out), 'buildings,', len(a), 'with a colour on record;', out.bbl.str[:1].value_counts().sort_index().to_dict())


def rowkey(F): return (F.bbl.str[:6] + F.bldgclass + F.year.astype(str) + (F.high // 1.5).astype(int).astype(str)).values   # the same for houses of a row, as in again.py


def pick_rows(work, n=9000):
    """The largest rows of alike houses, four houses of each to try in turn. Two photos are wanted of each row: one reading is wrong for one photo in four, and houses of a row are not all alike."""
    F = pd.read_pickle(f'{work}/facts.pkl'); F['i'] = np.arange(len(F)); F['row'] = rowkey(F); F['fam'] = [family(m) for m in F.l_mat_prim]
    D = F[(F.bbl.str.len() == 10) & (F.year > 1700) & (F.year < 1983) & (pd.to_numeric(F.bbl.str[6:], errors='coerce') < 7500) & (F.high > 4) & (F.area > 35) & (F.fam == '')]; size = D.groupby('row').row.transform('size'); D = D[size >= 6].assign(size=size[size >= 6])
    g = np.random.default_rng(1983); D = D.iloc[g.permutation(len(D))].drop_duplicates('bbl'); D['turn'] = D.groupby('row').cumcount(); D = D[D.turn < 4]; top = D.drop_duplicates('row').nlargest(n, 'size').row; D = D[D.row.isin(top)]
    D['need'] = 2; D = D.sort_values(['size', 'row', 'turn'], ascending=[False, True, True]); D[['row', 'size', 'need', 'turn', 'i', 'bbl']].to_csv(f'{work}/tax/rows.csv', index=False)
    print(len(top), 'rows with', D.drop_duplicates('row')['size'].sum(), 'buildings; the smallest has', D['size'].min())


def fetch(work, n=100000, rows=0):
    d = f'{work}/tax/photos'; os.makedirs(d, exist_ok=True); none = f'{work}/tax/none.txt'; gone = set(open(none).read().split()) if os.path.exists(none) else set(); done = 0
    if rows:   # of each row as many photos as needed, trying its houses in turn
        S = pd.read_csv(f'{work}/tax/rows.csv', dtype=str); have = {}; todo = []
        for r, b, need in zip(S.row, S.bbl, S.need.astype(int)):
            if os.path.exists(f'{d}/{b}.jpg'): have[r] = have.get(r, 0) + 1
            elif b not in gone: todo.append((r, b, need))
    else: S = pd.read_csv(f'{work}/tax/sample.csv', dtype=str); have = {}; todo = [(b, b, 1) for b in S.bbl if b not in gone and not os.path.exists(f'{d}/{b}.jpg')]
    for r, b, need in todo:
        f = f'{d}/{b}.jpg'
        if have.get(r, 0) >= need: continue
        if done >= n: break
        t = time.time(); done += 1
        try:
            with urllib.request.urlopen(urllib.request.Request(HOST.format(b[0], b[1:6], b[6:]), headers={'User-Agent': 'wall-colour-sample/1.0 (one photo every 3 seconds)'}), timeout=30) as got: body = got.read()
            if body[:2] != b'\xff\xd8': raise ValueError('no picture')
            open(f + '.part', 'wb').write(body); os.replace(f + '.part', f); have[r] = have.get(r, 0) + 1
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 503): print('asked to slow down:', e.code, flush=True); time.sleep(600); continue   # never push against a refusal
            open(none, 'a').write(b + '\n')
        except Exception as e: print(b, e, flush=True)
        if done % 200 == 0: print(done, flush=True)
        time.sleep(max(0, PAUSE - (time.time() - t)))


if __name__ == '__main__': dict(pick=pick, fetch=fetch, rows=pick_rows, fetch_rows=lambda w, n=100000: fetch(w, n, 1))[sys.argv[2]](sys.argv[1], *map(int, sys.argv[3:]))
