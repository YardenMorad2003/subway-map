"""Packs home prices for the Home prices layer: site/data/homes.json (areas) and site/data/h/ (one file per square of lots).

Usage: python3 tools/homes/export.py <data/homes> <data/census> <data/metro/census> site/data
"""
import glob, json, sys
from concurrent.futures import ProcessPoolExecutor

from address import tidy
from pack import join, squares, write

HOMES, CITY, METRO, OUT = sys.argv[1:5]
load = lambda path: json.load(open(path))
BOROUGHS = 'manhattan', 'bronx', 'brooklyn', 'queens', 'staten_island'
AROUND = {n[len(HOMES) + 6:-5] for n in glob.glob(f'{HOMES}/lots_*.json')} - {*BOROUGHS}       # counties, as their files are named
MEASURES = [('price', 'Prices', 'Typical home price', 'price', 'typical_price'), ('house', 'Prices', 'Typical house, one to three families', 'price', 'typical_house'), ('condo', 'Prices', 'Typical condo', 'price', 'typical_condo'),
            ('coop', 'Prices', 'Typical co-op', 'price', 'typical_coop'), ('foot', 'Prices', 'Price per square foot', 'usd', 'price_per_sqft'), ('year', 'Change', 'Price change in a year', 'change', 'change_1_year_pct'),
            ('five', 'Change', 'Price change in five years', 'change', 'change_5_years_pct'), ('homerent', 'Rent', 'Typical rent paid', 'usd', 'typical_rent')]
SOURCES = {   # what the card says under an area's figures
    'nyc_sales': 'Prices are the middle of recorded sales from December 2025 to November 2026: houses for one to three families, condos and co-ops.',
    'nj_sales': 'The price is New Jersey’s official average for 2026. An average is usually higher than the middle price, because a few expensive homes pull it up.',
    'ct_sales': 'The price is the middle of ordinary home sales from October 2024 to September 2025.',
    'our_estimates': 'The price is the middle of our own estimates for the homes here, not of sale prices.'}
FAMILY = ['one-, two- and three-family houses'] * 3 + ['rental buildings, whole', 'condo apartments', 'co-op apartments', 'rental buildings, whole']
WIDEST = 3.5     # with a likely range wider than this many times the estimate, or down to 1/this, no estimate is shown
LEAST, MOST = 40000, 150_000_000     # below: sheds, garages and mistakes; above: mistakes, for a house
def lots(name):
    d = load(f'{HOMES}/lots_{name}.json'); rough = {r[0]: r[1:] for r in load(f'{HOMES}/rough_city.json')['rows']} if name in BOROUGHS else {}; out, count = [], [0, 0, 0]
    for r in d['rows']:
        r = dict(zip(d['fields'], r)); p, sale, low, high = r['estimate'], r['last_sale_price'], r['low'], r['high']
        if r.get('bbl') in rough: (p, low, high), r['method'] = rough[r['bbl']], 2; r['price_per_sqft'] = 0
        if p and (r.get('method') != 2 and (high > p * WIDEST or low < p / WIDEST) or p < LEAST or p > MOST and r['type'] < 3): p = None
        # Very low prices are mostly between relatives, or a parking or storage unit; very high ones cover several homes.
        sold = (sale, r['last_sale_yyyymm'] // 100, r['last_sale_yyyymm'] % 100, r['sales_since_2024']) if sale and p and p * .3 < sale < p * 4 else None
        out.append({'x': (r['lon'] + 73.95) * 84478, 'y': (r['lat'] - 40.73) * 111049, 'homes': r['homes'], 'kind': r['type'], 'method': r.get('method') or 0, 'built': r['year_built'], 'price': p, 'low': low, 'high': high,
                    'foot': r['price_per_sqft'] if p else 0, 'sold': sold, 'address': tidy(r['address'])})
        count[0] += 1; count[1] += bool(p); count[2] += bool(sold)
    print(f'{name}: {count[0]} lots, {count[1]} with a price, {count[2]} with a sale', flush=True)
    return squares(out)


def areas():
    rows = {r['id']: r for r in load(f'{HOMES}/areas.json')['rows']}; towns = load(f'{METRO}/nta_areas.json')['rows']; around = load(f'{OUT}/people_metro.json')
    county = {r['name']: r['id'] for r in rows.values() if r['level'] == 'county'}; beyond = []     # added by tools/metro/beyond.py
    county |= {f'{c} County': f'CT-{c}-County' for c in ('Fairfield', 'New Haven')}; same = {i.replace(' ', '').lower(): i for i in rows}
    for h in around['hoods']:
        if h[2] == 'beyond': state = 'ct-' if around['places'][h[1] - 6][0] in ('Fairfield County', 'New Haven County') else 'ny-'; beyond.append(same.get(state + {'Kiryas Joel': 'Palm Tree'}.get(h[0], h[0]).replace(' ', '').lower()))
    assert None not in beyond
    order = [r[0] for r in load(f'{CITY}/nta_areas.json')['rows']] + [r[0] for r in towns] + beyond
    for r in rows.values():     # what owners told the census runs behind sale prices, so our own figure stands in for it
        if r.get('source') == 'survey' and r.get('our_typical_price'): r.update(typical_price=r['our_typical_price'], source='our_estimates')
    figure = lambda r: [None if r.get(f) is None else round(r[f], 1) if u == 'change' else round(r[f]) for _, _, _, u, f in MEASURES]
    hoods = [figure(rows[i]) if i in rows else None for i in order]; names = list(SOURCES); source = [names.index(rows[i]['source']) if i in rows and rows[i].get('source') in SOURCES else None for i in order]
    places = []
    for folder, ids in ((CITY, ['nyc', '1', '2', '3', '4', '5']), (METRO, None)):
        d = load(f'{folder}/city.json'); at = d['fields'].index('median_rent'); key = d['fields'].index('boro')
        for i, r in enumerate(d['rows']): places.append(figure({**rows[ids[i] if ids else str(r[key]) if r[key] else 'metro'], 'typical_rent': round(r[at], -1) if r[at] else None}))
    places += [figure(rows.get(county.get(p[0]), {})) for p in around['places'][len(places) - 6:]]
    return hoods, source, places


def main():
    test = load(f'{HOMES}/accuracy.json'); hoods, source, places = areas(); counties = load(f'{OUT}/people_metro.json')['places']
    with ProcessPoolExecutor(4) as pool: files = write(join(pool.map(lots, [*BOROUGHS, *sorted(AROUND)])), f'{OUT}/h')
    # How far off the estimates were, by kind of home: for the city, then for each county by its place in the list. None where nothing was tested.
    error = {0: [round(test['tests'][f]['median_error'] * 100) for f in FAMILY] + [None]}
    for name in AROUND:
        name = name.replace('_', ' ').title(); c = test['outside_the_city']['counties'].get(name, {})
        near = lambda f: next((round(t['median_error'] * 100) for k, t in c.get('by_type', {}).items() if k.startswith(f) and t.get('sales_tested', 0) >= 30), None)
        error[6 + [p[0] for p in counties].index(f'{name} County')] = [near('houses')] * 3 + [near('rental'), near('condos'), None, near('rental'), None]
    json.dump({'measures': [{'key': k, 'group': g, 'title': t, 'unit': u} for k, g, t, u, _ in MEASURES], 'hoods': hoods, 'source': source, 'sources': list(SOURCES.values()), 'places': places, 'files': files, 'error': error}, open(f'{OUT}/homes.json', 'w'), separators=(',', ':'), ensure_ascii=False)
    print(len(files), 'squares', error)


if __name__ == '__main__': main()
