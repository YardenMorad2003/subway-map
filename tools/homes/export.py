"""Packs home prices for the Home prices layer: site/data/homes.json (areas) and site/data/h/ (one file per square of lots).

Usage: python3 tools/homes/export.py <data/homes> <data/census> <data/metro/census> site/data
"""
import json, re, statistics, sys
from pack import pack

HOMES, CITY, METRO, OUT = sys.argv[1:5]
load = lambda path: json.load(open(path))
BOROUGHS = 'manhattan', 'bronx', 'brooklyn', 'queens', 'staten_island'
MEASURES = [('price', 'Prices', 'Typical home price', 'price', 'typical_price'), ('house', 'Prices', 'Typical house, one to three families', 'price', 'typical_house'), ('condo', 'Prices', 'Typical condo', 'price', 'typical_condo'),
            ('coop', 'Prices', 'Typical co-op', 'price', 'typical_coop'), ('foot', 'Prices', 'Price per square foot', 'usd', 'price_per_sqft'), ('year', 'Change', 'Price change in a year', 'change', 'change_1_year_pct'),
            ('five', 'Change', 'Price change in five years', 'change', 'change_5_years_pct'), ('homerent', 'Rent', 'Typical rent paid', 'usd', 'typical_rent')]
SOURCES = {   # what the card says under an area's figures
    'nyc_sales': 'Prices are the middle of recorded sales from December 2025 to November 2026: houses for one to three families, condos and co-ops.',
    'nj_sales': 'The price is New Jersey’s official average for 2026. An average is usually higher than the middle price, because a few expensive homes pull it up.',
    'ct_sales': 'The price is the middle of ordinary home sales from October 2024 to September 2025.',
    'survey': 'The price is our estimate. It starts from what owners told the Census Bureau their homes are worth (2020 to 2024), moved up to match recent sale prices in the county.',
    'ny_county_median_2025': 'The price is the middle of sales in 2025 across the whole county, leaving out condos and co-ops.'}
FAMILY = ['one-, two- and three-family houses'] * 3 + ['rental buildings, whole', 'condo apartments', 'co-op apartments', 'rental buildings, whole']
WIDEST = 3.5     # with a likely range wider than this many times the estimate, or down to 1/this, no estimate is shown
SMALL = {'AVE': 'Avenue', 'ST': 'Street', 'ST.': 'Street', 'PL': 'Place', 'RD': 'Road', 'BL': 'Boulevard', 'OF': 'of', 'THE': 'the', 'NE': 'NE', 'NW': 'NW', 'SE': 'SE', 'SW': 'SW'}
ORDINAL = lambda n: f"{n}{'th' if 10 < n % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def street(text):
    """WEST 150 STREET becomes West 150th Street."""
    words = text.split()
    return ' '.join(ORDINAL(int(w)) if w.isdigit() else w.lower() if re.fullmatch(r'\d+(ST|ND|RD|TH)', w) else 'St' if w in ('ST', 'ST.') and i == 0 else SMALL[w] if w in SMALL and i else 'Mc' + w[2:].title() if w.startswith('MC') and len(w) > 4 else re.sub(r"[A-Z]+(?:'S\b)?", lambda m: m[0].capitalize(), w) for i, w in enumerate(words))


def lots():
    out, dropped = [], 0
    for b in BOROUGHS:
        d = load(f'{HOMES}/lots_{b}.json')
        for r in d['rows']:
            r = dict(zip(d['fields'], r)); p, sale = r['estimate'], r['last_sale_price']
            if p and (r['high'] > p * WIDEST or r['low'] < p / WIDEST): p = None; dropped += 1
            # Very low prices are mostly between relatives, or a parking or storage unit; very high ones cover several homes.
            sold = (sale, r['last_sale_yyyymm'] // 100, r['last_sale_yyyymm'] % 100, r['sales_since_2024']) if sale and p and p * .3 < sale < p * 4 else None
            m = re.fullmatch(r'(\d+(?:-\d+)?) (.+)', r['address'] or '')
            out.append({'x': (r['lon'] + 73.95) * 84478, 'y': (r['lat'] - 40.73) * 111049, 'homes': r['homes'], 'kind': r['type'], 'built': r['year_built'], 'price': p, 'low': r['low'], 'high': r['high'],
                        'foot': r['price_per_sqft'] if p else 0, 'sold': sold, 'address': (m[1], street(m[2])) if m else None})
    print(f'{len(out)} lots, {sum(bool(l["price"]) for l in out)} with a price, {dropped} dropped for a very wide range, {sum(bool(l["sold"]) for l in out)} with a sale')
    return out


def areas():
    rows = {r['id']: r for r in load(f'{HOMES}/areas.json')['rows']}; towns = load(f'{METRO}/nta_areas.json')['rows']; around = load(f'{OUT}/people_metro.json')
    county = {r['name']: r['id'] for r in rows.values() if r['level'] == 'county'}; beyond = [county.get(h[0], 'CT-' + h[0]) for h in around['hoods'] if h[2] == 'beyond']     # added by tools/metro/beyond.py
    order = [r[0] for r in load(f'{CITY}/nta_areas.json')['rows']] + [r[0] for r in towns] + beyond
    people = {r[0]: r[load(f'{METRO}/ntas.json')['fields'].index('pop')] for r in load(f'{METRO}/ntas.json')['rows']}
    # Owners' own values run behind sale prices, by a different amount in each county: compare them where a county's towns have both, or for the county as a whole.
    for code in {r[2] for r in towns}:
        here = [rows[t[0]] for t in towns if t[2] == code and t[0] in rows and rows[t[0]].get('source') == 'survey']; whole = rows[str(code)]
        said = sorted((rows[t[0]]['survey_home_value'], people.get(t[0], 0)) for t in towns if t[2] == code and t[0] in rows and rows[t[0]].get('survey_home_value')); half = sum(p for _, p in said) / 2; middle = None
        for v, p in said:
            half -= p
            if half <= 0: middle = v; break
        both = [r['typical_price'] / r['survey_home_value'] for t in towns if t[2] == code and (r := rows.get(t[0])) and r.get('source') == 'nj_sales' and r.get('survey_home_value')]
        lift = statistics.median(both) if len(both) >= 5 else min(1.4, whole['typical_price'] / middle)   # New York's county figures leave out condos and co-ops, so they can run high
        if here: print(f"{whole['name']}: owners' values moved by {lift:.2f} in {len(here)} towns"); assert .9 < lift < 1.6, whole
        for r in here: r['typical_price'] = float(f"{r['typical_price'] * lift:.3g}")
    figure = lambda r: [None if r.get(f) is None else round(r[f], 1) if u == 'change' else round(r[f]) for _, _, _, u, f in MEASURES]
    hoods = [figure(rows[i]) if i in rows else None for i in order]; names = list(SOURCES); source = [names.index(rows[i]['source']) if i in rows and rows[i].get('source') else None for i in order]
    places = []
    for folder, ids in ((CITY, ['nyc', '1', '2', '3', '4', '5']), (METRO, None)):
        d = load(f'{folder}/city.json'); at = d['fields'].index('median_rent'); key = d['fields'].index('boro')
        for i, r in enumerate(d['rows']): places.append(figure({**rows[ids[i] if ids else str(r[key]) if r[key] else 'metro'], 'typical_rent': round(r[at], -1) if r[at] else None}))
    places += [figure(rows.get(county.get(p[0]), {})) for p in around['places'][len(places) - 6:]]
    return hoods, source, places


def main():
    test = load(f'{HOMES}/accuracy.json')['tests']; hoods, source, places = areas(); files = pack(lots(), f'{OUT}/h')
    error = [[round(test[f]['median_error'] * 100), round(test[f]['within_20pct'] * 100)] for f in FAMILY] + [None]
    json.dump({'measures': [{'key': k, 'group': g, 'title': t, 'unit': u} for k, g, t, u, _ in MEASURES], 'hoods': hoods, 'source': source, 'sources': list(SOURCES.values()), 'places': places, 'files': files, 'error': error}, open(f'{OUT}/homes.json', 'w'), separators=(',', ':'), ensure_ascii=False)
    print(len(files), 'squares', error)


if __name__ == '__main__': main()
