"""Finds the names of shops and which wall each belongs on.

usage: python3 tools/signs/names.py      after fetch.sh's downloads and tools/walls/streets.py

Restaurants, salons, food shops, bars and licensed trades come from the current lists of the city and the state, which drop a place when it closes. Overture Maps has other shops, but also many that
are gone, so only its surest are used, and for food and hair only how a name is written: the lists have capitals throughout.
Licence lists often hold the owner's name where the shop's should be. Private people stay off the map: see private(), which leaves a sign out when in doubt.
Writes $PHOTO_WORK/signs/names.pkl, a row per sign, and shapes/shops.npy: which buildings have shops at all, by these names, the city's storefront register and its lot records.
"""
import difflib
import io
import os
import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import shapely

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d) for d in ('walls', 'metro')]
from naip import KX, KY, RAW
from scene import SHAPES, walls
W = RAW + '/signs'; BOX = (-74.27, 40.48, -73.68, 40.93)

EAT = {'restaurant', 'casual_eatery', 'bar', 'coffee_shop', 'fast_food_restaurant', 'smoothie_juice_bar', 'lounge', 'cafe', 'bakery'}; FOOD = {'food_and_beverage_store', 'convenience_store', 'grocery_store', 'supermarket'}
SHOP = EAT | FOOD | set('''personal_or_beauty_service fashion_and_apparel_store hardware_home_and_garden_store electronics_store laundry_service shopping pharmacy_and_drug_store bank_or_credit_union gym flowers_and_gifts_store
    personal_care_and_beauty_store specialty_store animal_or_pet_service vision_or_eye_care_clinic hotel gas_station second_hand_store books_music_and_video_store arts_crafts_and_hobby_store fitness_studio music_venue sporting_goods_store
    discount_store vehicle_parts_store theatre_venue museum library animal_and_pet_store department_store movie_theater fueling_station office_supply_store warehouse_club_store shopping_mall dance_club toys_and_games_store
    musical_instrument_and_pro_audio_store auto_dealer art_gallery furniture_store jewelry_store shoe_store post_office hospital stadium_arena performing_arts_venue college_university high_school elementary_school middle_school
    fire_station police_station'''.split())
BIG = set('hotel department_store museum stadium_arena theatre_venue movie_theater hospital shopping_mall performing_arts_venue college_university high_school middle_school elementary_school library'.split())
GONE = re.compile(r"\b(?:barneys|lord & taylor|kmart|rite aid|forever 21|party city|joann|bed bath|toys r us|babies r us|payless|radioshack|radio shack|blockbuster|modell'?s|loehmann|bendel|dean & deluca|gymboree|pier 1|circuit city|borders books|virgin megastore|tower records|"
                  r"a&p|pathmark|waldbaum|daffy|filene|syms|duane reade express|sears|big lots|topshop|topman|papyrus|sprint store|american apparel|aerosoles|esprit|crumbs|jamba juice)\b", re.I)   # chains that closed, which Overture still lists
TRADE = {'Tobacco Retail Dealer': 'store', 'Electronics Store': 'electronics', 'Electronics': 'electronics', 'Garage & Parking Lot': 'parking', 'Garage': 'parking', 'Parking Lot': 'parking', 'Garage and Parking Lot': 'parking', 'Hotel': 'hotel', 'Electronic Cigarette Dealer': 'smoke', 'Laundries': 'laundry',
         'Retail Laundry': 'laundry', 'Laundry': 'laundry', 'Pawnbroker': 'pawn', 'Dealer In Products For The Disabled': 'pharmacy', 'Dealer in Products for the Disabled': 'pharmacy', 'Amusement Arcade': 'fun', 'Gaming Cafe': 'fun', 'Cabaret': 'bar', 'Catering Establishment': 'venue', 'Pool or Billiard Room': 'fun',
         'Secondhand Dealer - Auto': 'auto', 'Stoop Line Stand': 'food'}
OVERTURE, STATE, CITY, INSPECTED = 0, 1, 2, 3


def overture():
    """Shops of Overture Maps in the box, read straight from its files."""
    f = W + '/places.pkl'
    if os.path.exists(f): return pd.read_pickle(f)
    import fetch_buildings as f0
    import inspect
    exec(inspect.getsource(f0.groups).replace('theme=buildings', 'theme=places'), f0.__dict__)   # the same way in as for buildings
    def one(g): d = f0.read(g, None).to_pandas(); b = pd.DataFrame(list(d.bbox)); d['x'], d['y'] = (b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2; return d[d.x.between(BOX[0], BOX[2]) & d.y.between(BOX[1], BOX[3])].drop(columns=['bbox', 'geometry'])
    with ThreadPoolExecutor(6) as pool: d = pd.concat(list(pool.map(one, f0.groups('place', BOX))), ignore_index=True)
    d.to_pickle(f); return d


def gather():
    read = lambda n: pd.read_csv(f'{W}/{n}.csv', dtype=str); split = lambda a: a.fillna('').str.extract(r'^\s*([\d][\d\-]*)\s*[A-Za-z]?\s+(.*)$'); point = lambda q: q.georeference.str.extract(r'POINT \(([-\d.]+) ([-\d.]+)\)')
    make = lambda name, lat, lon, bin, street, kind, source, sure=1., holder=None: pd.DataFrame(dict(name=name, lat=lat, lon=lon, bin=bin, street=street, kind=kind, source=source, sure=sure, holder=holder))
    r = read('restaurants'); r = make(r.dba, r.latitude, r.longitude, r.bin, r.street, 'restaurant', INSPECTED); d = read('licences'); d['kind'] = d.business_category.map(TRADE); d = d[d.kind.notna()]; d = make(d.dba_trade_name, d.latitude, d.longitude, d.bin, d.address_street_name, d.kind, CITY, holder=d.business_name)
    f = read('food'); p = point(f); f = make(f.dba_name, p[1], p[0], None, f.street_name, 'food', STATE, holder=f.entity_name); h = read('salons'); p = point(h)
    h = make(h.business_name, p[1], p[0], None, split(h.business_address_1)[1], 'salon', CITY, holder=h.license_holder_name); l = read('liquor'); p = point(l)
    kind = l.description.map(lambda v: next((k for w, k in (('Grocery|Drug', 'food'), ('Liquor Store|Wine Store', 'liquor'), ('Bar|Tavern|Club|Cabaret', 'bar'), ('Hotel', 'hotel')) if re.search(w, v or '')), None)); l = make(l.dba, p[1], p[0], None, split(l.actualaddressofpremises)[1], kind, CITY, holder=l.legalname); l = l[l.kind.notna()]
    o = overture(); o['name'] = o.names.map(lambda v: v['primary']); brand = o.brand.map(lambda b: isinstance(b, dict) and bool((b.get('names') or {}).get('primary'))); ok = o.basic_category.isin(SHOP) & (o.confidence >= .9) & (o.operating_status != 'permanently_closed') & ~o.name.str.contains(GONE); o, brand = o[ok], brand[ok]
    label = o.brand.map(lambda b: (b.get('names') or {}).get('primary') if isinstance(b, dict) else None); street = split(o.addresses.map(lambda v: (v[0].get('freeform') or '') if v is not None and len(v) else ''))[1]; k = o.basic_category; spelling = k.isin(EAT | FOOD | {'personal_or_beauty_service'}) | (o.confidence < np.where(brand, .9, .985)); site = [any(key(n) in key(v.split('//')[-1].split('/')[0]) for v in w) if w is not None and key(n) else False for n, w in zip(o.name, o.websites)]
    o = make(o.name, o.y, o.x, None, street, k, OVERTURE, o.confidence); o['brand'], o['site'] = [isinstance(b, str) and key(b) != '' and (key(b) == key(n) or ' ' in b.strip() and key(b) in key(n)) for n, b in zip(o.name, label)], site
    A = pd.concat([r, d, f, h, l], ignore_index=True); A['spelling'] = False; o['spelling'] = spelling; A = pd.concat([A, o], ignore_index=True); A = A[A.name.notna() & A.lat.notna()]; A['lat'], A['lon'] = A.lat.astype(float), A.lon.astype(float); A = A[A.lat.between(BOX[1], BOX[3]) & A.lon.between(BOX[0], BOX[2])]; A['x'], A['y'] = (A.lon + 73.95) * KX, (A.lat - 40.73) * KY; A['text'] = [tidy(s) for s in A.name]; A = A[A.text != ''].reset_index(drop=True)
    out, A['shy'] = private(A); print('left out as private people, or numbers:', {n: int((out & (A.source == k)).sum()) for n, k in (('Overture', OVERTURE), ('state food', STATE), ('city and state licences', CITY), ('restaurants', INSPECTED))}); return A[~out]


NUMBER = dict(FIRST='1', SECOND='2', THIRD='3', FOURTH='4', FIFTH='5', SIXTH='6', SEVENTH='7', EIGHTH='8', NINTH='9', TENTH='10', ELEVENTH='11', TWELFTH='12')
SHORT = dict(STREET='ST', AVENUE='AVE', AV='AVE', AVENUES='AVE', BOULEVARD='BLVD', ROAD='RD', PLACE='PL', DRIVE='DR', PARKWAY='PKWY', LANE='LN', COURT='CT', TERRACE='TER', SQUARE='SQ', EAST='E', WEST='W', NORTH='N', SOUTH='S', SAINT='ST', STR='ST', TURNPIKE='TPKE', HIGHWAY='HWY', EXPRESSWAY='EXPY', PLAZA='PLZ')
ALSO = {'6 AVE': 'AVE OF THE AMERICAS', 'AVE OF THE AMERICAS': '6 AVE', '7 AVE S': '7 AVE', 'ADAM CLAYTON POWELL JR BLVD': '7 AVE', 'FREDERICK DOUGLASS BLVD': '8 AVE', 'MALCOLM X BLVD': 'LENOX AVE', 'LENOX AVE': 'MALCOLM X BLVD', 'PARK AVE S': 'PARK AVE', 'FASHION AVE': '7 AVE'}
def street(s):
    s = re.sub(r'\b(SUITE|STE|FL|FLOOR|APT|UNIT|RM|#).*$', '', re.sub('[^A-Z0-9 ]', ' ', str(s).upper())); return ' '.join(SHORT.get(w, w) for w in (re.sub(r'^(\d+)(ST|ND|RD|TH)$', r'\1', NUMBER.get(w, w)) for w in s.split()))


MINOR = set('and of the de la el y los las del at in on for by di da le du des a n'.split()); KEEP = {'NYC', 'NY', 'USA', 'BBQ', 'IHOP', 'AT&T', 'UPS', 'CVS', 'KFC', 'TJ', 'II', 'III', 'BK', 'DJ', 'DDS'}
def tidy(s):
    """A name as it would stand on a sign: no company forms, addresses or capitals throughout, at most 30 letters. Empty if it isn't one, or is a counter inside another shop ("A @ B")."""
    s = unicodedata.normalize('NFC', str(s)).strip()
    if '@' in s or re.search(r'https?:|www\.|\.com\b', s, re.I) and len(s) > 24: return ''
    s = next((v for v in s.split(';') if re.sub(r'\W', '', v).upper() not in ('', 'LLC', 'INC')), '')
    s = re.sub(r'^.*\bd/?b/?a\b[:.\s]+(?=\S{3})', '', s, flags=re.I)   # "doing business as"
    s = re.sub(r'(?<=\w)\s+(\d{5,}[A-Z]?|(\d{3}\W+)?\d{3}-\d{4})\b', '', s)   # a store's file number or telephone
    s = re.sub(r'\s*#\s*\w+\b.*$', '', re.sub(r'\([^)]*\)', '', s.replace('’', "'").replace('`', "'"))); s = re.sub(r'[,.]?\s*(?<!& )(?<!and )(?<!AND )\b(LLC|L\.L\.C\.?|INC|INCORPORATED|CORP|CORPORATION|LTD|LIMITED|L\.?P\.?|CO)\b\.?\s*$', '', s, flags=re.I)
    if re.search(r'STORE\s*#?\d*$', s) and len(s.split()) > 2: s = re.sub(r'\bSTORE\s*$', '', s, flags=re.I)
    for sep in (' - ', ' | ', ' – ', ' — ', ' / ', '/', ': ', ' at '):
        if len(s) > 18 and sep in s and len(s.split(sep)[0]) >= 4: s = s.split(sep)[0]
    s = re.sub(r'\s+', ' ', s).strip(' -,.;:/&|'); s = re.sub(r'(?<=\w)[ ,.]+(LLC|INC|CORP|LTD|DBA)\b.*$', '', s, flags=re.I).strip(' ,'); letters = [c for c in s if c.isalpha()]
    if len(letters) > 3 and sum(c.isupper() for c in letters) / len(letters) > .85:
        out = []
        for k, w in enumerate(s.split(' ')):
            l = w.lower()
            if k and l in MINOR: out.append(l)
            elif re.fullmatch('[A-Z]{1,4}', w) and not re.search('[AEIOUY]', w) or w in KEEP: out.append(w)
            else: out.append(re.sub(r"(^|[-&/(.]|\b[OoDdLl]')([a-zà-ÿ])", lambda m: m.group(1) + m.group(2).upper(), l) if l[:1].isalpha() or "'" in l or '-' in l else l.title())
        s = re.sub(r"'S\b", "'s", re.sub(r"\b([OD])'(\w)", lambda m: m.group(1) + "'" + m.group(2).upper(), ' '.join(out)))
    s = re.sub(r'\b(\d+)(St|Nd|Rd|Th)\b', lambda m: m.group(1) + m.group(2).lower(), s); s = re.sub(r'\bMc([a-z])', lambda m: 'Mc' + m.group(1).upper(), s); s = re.sub(r'\b(Nyc|Bbq|Ny|Llc|Usa)\b', lambda m: m.group(1).upper(), s)
    if len(s) > 26:
        w = s.split(' ')
        while len(' '.join(w)) > 26 and len(w) > 1: w.pop()
        while w and w[-1].lower() in MINOR | {'&', '-', '+'}: w.pop()
        s = ' '.join(w)
    return s if 2 <= len(s) <= 30 else ''


key = lambda s: re.sub('[^a-z0-9]', '', unicodedata.normalize('NFD', s.lower()))
COMMON = re.compile(r'\b(nyc|ny|new york|restaurant|deli|grocery|cafe|bar|grill|pizza|pizzeria|pharmacy|store|shop|market|corp|the|and|kitchen|food|foods|house|inc|llc|manhattan|brooklyn|queens|bronx|coffee|bakery|parking|supermarket|gourmet|salon|spa|nails|beauty|hair|east|west|village)\b')
def same(a, b):
    """Do two lists mean the same shop?"""
    for x, y in ((key(a), key(b)), (key(COMMON.sub('', a.lower())), key(COMMON.sub('', b.lower())))):
        if x and x == y or len(x) > 3 and len(y) > 3 and (x in y or y in x): return True
    return difflib.SequenceMatcher(None, key(a), key(b)).ratio() > .78


def fronts():
    """Every wall on a street, all over the city."""
    name = np.array([street(n) for n in np.load(f'{SHAPES}/fronts/names.npy')], object); out = []
    for f in sorted(os.listdir(f'{SHAPES}/cells')):
        i, j = (int(v) for v in f[:-4].split('_')); E, s = walls(i, j), np.load(f'{SHAPES}/fronts/{i}_{j}.npy'); k = np.flatnonzero(s >= 0); out.append((E['a'][k], E['b'][k], E['N'][k], E['building'][k], E['top'][k], name[s[k]], E['roof'][k], np.full(len(k), i * 1000 + j), k))
    return dict(zip(('a', 'b', 'N', 'building', 'top', 'street', 'roof', 'cell', 'corner'), (np.concatenate(v) for v in zip(*out))))


TITLE = re.compile(r"^dr\.? |[ ,]+(?:m\.?d|d\.?o|o\.?d|d\.?d\.?s|d\.?m\.?d|d\.?p\.?m|d\.?v\.?m|ph\.?d|r\.?n|l\.?m\.?t|l\.?ac|esq|cpa|physician)\.?$", re.I)
def private(A):
    """Which rows may be a private person rather than a shop, or say nothing but a number; and which are only sure if the building has a shop.

    Left out are names that repeat the name of a licence holder who is a person, or have a first and last name in a licence list; and names that could be a person's (two to four words, none of them a word that shops use, or a first name beside a word like King or Hill)
    unless something says it is a shop: a brand of that name in Overture, or a website in a building with shops, or for an inspected restaurant the same name there as a place to eat."""
    often = [pd.concat([pd.read_csv(f'{W}/{f}.txt', sep=r'\s+', header=None, usecols=[0, 1], index_col=0, keep_default_na=False)[1] for f in v]).groupby(level=0).max() for v in (('male', 'female'), ('last',))]; first, last = (set(v.index) for v in often); known = first | last; split = lambda s: re.findall(r"[^\W\d_]+", unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().upper())
    count = pd.Series([w for t in A.text.unique() for w in set(split(t))]).value_counts(); lines = [v.upper() for v in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'words.txt')) if v[0] != '#']
    listed = {w for v in lines for w in v.strip('!').split()}; company = re.compile(r'\b(LLC|L\.L\.C|INC|CORP|CORPORATION|LTD|LP|LLP|CO|COMPANY|ASSOCIATES|GROUP|ENTERPRISES?)\b')
    known |= {w for h in A.holder.dropna().unique() if not company.search(h.upper()) for v in [split(h)] if 2 <= len(v) <= 5 and not listed & set(v) for w in v if len(w) > 2}   # owners' names in the lists themselves
    small = set('DON DE LA DEL LAS LOS DA DI DU DOS LE EL AL AN VAN VON DER DEN SAN Y E'.split())   # Juan de la Cruz
    firm = ({w for v in lines if v[0] == '!' for w in v[1:].split()} | {w for w in count.index[count >= 5] if len(w) > 2 and w not in known}) - small; shop = (firm | {w for v in lines if v[0] != '!' for w in v.split()}) - small; soft = {w for w in shop - firm if often[0].get(w, 0) >= .004 or often[1].get(w, 0) >= .003}   # King, Hill, Crystal: beside a first name these are surnames
    family = known - shop
    def shaped(t):
        for part in re.split(r'\s*[&+]\s*', t):
            w = [v for v in split(re.sub(r"'s\b", '', part)) if v not in ('JR', 'SR', 'II', 'III')]; full = [v for v in w if len(v) > 1 and v not in small]
            if len(full) == 1 and len(full[0]) > 2 and full[0] in family and 1 < len(w) == 1 + sum(len(v) == 1 for v in w) and not re.search("['&+]", t): return True   # J. Smith
            if "'s" in part or not 2 <= len(full) <= 4 or w[0] in ('EL', 'LAS', 'LOS') or w[0] == 'LA' and w[1] not in first: continue
            if not shop & set(full) or not (shop - soft) & set(full) and any(often[0].get(v, 0) >= .004 for v in (full[0], full[-1])): return True
        return False
    def named(t): return any(often[0].get(a, 0) >= .004 and a not in shop and a != b and len(b) > 2 and b in family for part in re.split('[&+]', t) for w in [[v for v in split(part) if len(v) > 1 and v not in small]] for a, b in zip(w, w[1:]))   # a first and last name, also beside a shop's word
    held = np.zeros(len(A), bool)
    for k in np.flatnonzero(A.holder.notna()):
        h, t = set(split(A.holder.iat[k])), set(split(A.text.iat[k])); held[k] = bool(t) and not company.search(A.holder.iat[k].upper()) and not (shop - soft) & h and ({w for w in t if len(w) > 1} <= h or len([w for w in t & h if len(w) > 1]) > 1)
    held |= np.array([o in (CITY, STATE) and named(t) for t, o in zip(A.text, A.source)]) & ~A.text.map(key).isin(set(A.text[A.brand.fillna(False).astype(bool)].map(key))).values; number = ~A.text.str.contains(r'[^\W\d_]').values; title = A.text.str.contains(TITLE).values; O = A.source == OVERTURE; brand, site = (A[k].fillna(False).astype(bool).values for k in ('brand', 'site')); care = A.kind.isin(['personal_or_beauty_service', 'hospital', 'vision_or_eye_care_clinic', 'salon']).values
    doubt = np.array([shaped(t) for t in A.text]) & ~A.kind.isin(BIG - {'hospital'}).values | number | title; name = A.text.map(key); chain = name[brand & (name.duplicated(keep=False).values | (A.sure >= .985).values)].value_counts(); branded = np.where(care | title, name.isin(chain.index[chain > 2]), name.isin(chain.index)) & ~number; sure = branded | O.values & site & (A.sure >= .95).values & ~care & ~number & ~title
    near = {}   # what Overture has under each name
    for n, x, y, eat, s in zip(name[O], A.x[O], A.y[O], A.kind[O].isin(EAT), site[O]): near.setdefault(n, []).append((x, y, eat, s))
    for k in np.flatnonzero(doubt & ~sure & ~O.values & ~title): sure[k] = any(np.hypot(x - A.x.iat[k], y - A.y.iat[k]) < 80 and (eat and A.source.iat[k] == INSPECTED or s and not care[k] and not number[k]) for x, y, eat, s in near.get(name.iat[k], []))
    return held | doubt & ~sure, doubt & sure & ~branded & (A.source != INSPECTED).values


def match(A, E, bins, homes, stores):
    """The wall each shop belongs on: near, on the street of its address, in the building of its record. Houses for one or two families only get what the city inspects as a restaurant."""
    l = np.hypot(*(E['b'] - E['a']).T); use = np.flatnonzero((l > 2.2) & (E['top'] > 3.2)); at = shapely.points(A.x, A.y); q, e = shapely.STRtree(shapely.linestrings(np.stack([E['a'][use], E['b'][use]], 1))).query(at, predicate='dwithin', distance=38); e = use[e]
    d = shapely.distance(at[q], shapely.linestrings(np.stack([E['a'][e], E['b'][e]], 1))); want, have = A.street.map(street).values[q], E['street'][e]; hit = (want == have) | np.array([ALSO.get(w) == h for w, h in zip(want, have)]); unknown = np.isin(want, ['', 'NAN', 'NONE']); b = A.bin.astype(str).values[q]; none = np.isin(b, ['None', 'nan'])
    cost = d + np.where(hit, 0, np.where(unknown, 4, 16)) + np.where(b == bins[E['building'][e]], 0, np.where(none, 2, 14)) - np.minimum(l[e], 8) * .3; o = np.lexsort((cost, q)); first, k = np.unique(q[o], return_index=True); k = o[k]; good = cost[k] < 26; first, k = first[good], k[good]
    print(len(first), 'of', len(A), 'shops placed;', round(hit[k].mean() * 100, 1), '% on the street of their address'); A = A.iloc[first].copy(); A['wall'], A['cost'] = e[k], cost[k]; h = E['building'][A.wall.values]; home = homes[h] & (A.source != INSPECTED).values | A.shy.values & ~stores[h]; print(home.sum(), 'left out at homes or away from shops'); return A[~home]


def arrange(A, E):
    """One sign for each shop, side by side along its wall."""
    a, b, N = E['a'], E['b'], E['N']; o = np.lexsort((E['corner'], E['cell'])); i, j = o[:-1], o[1:]; ok = (E['cell'][i] == E['cell'][j]) & (E['roof'][i] == E['roof'][j]) & (E['corner'][j] == E['corner'][i] + 1) & ((N[i] * N[j]).sum(1) > .985) & (np.abs(b[i] - a[j]).max(1) < .05)
    after = np.full(len(a), -1); after[i[ok]] = j[ok]; head = np.ones(len(a), bool); head[j[ok]] = False; first = np.flatnonzero(head); run = np.full(len(a), -1); last, now, who = first.copy(), first.copy(), np.arange(len(first)); run[now] = who   # walls in one line are one front
    while len(now): more = after[now] >= 0; now, who = after[now][more], who[more]; run[now] = who; last[who] = now
    P, Q = a[first], b[last]; L = np.hypot(*(Q - P).T); D = (Q - P) / np.maximum(L, .01)[:, None]; home = E['building'][first]; top = np.full(len(first), np.inf); np.minimum.at(top, run, E['top'])
    A['run'] = run[A.wall.values]; A['t'] = ((np.c_[A.x, A.y] - P[A.run]) * D[A.run]).sum(1); A['rank'] = np.where(A.spelling, 9, np.where(A.source > 0, 0, 1)); kept = []
    for r, g in A.sort_values(['run', 'rank', 'cost'], kind='stable').groupby('run', sort=False):
        own = []
        for q in g.itertuples():
            m = next((k for k in own if same(k['text'], q.text)), None)
            if m is None:
                if not q.spelling: own.append(dict(text=q.text, kind=q.kind, t=q.t, rank=q.rank, cost=q.cost, cased=q.source == OVERTURE, run=r))
                continue
            if q.source == OVERTURE and not m['cased'] and any(c.islower() for c in q.name) and abs(len(q.text) - len(m['text'])) < 9 and key(q.text)[:3] == key(m['text'])[:3]: m['text'], m['cased'] = q.text, True
            if q.kind in BIG and not q.spelling: m['kind'] = q.kind
        kept += own[:max(1, int(L[r] / 3.4))]
    S = pd.DataFrame(kept); S['building'] = home[S.run]; drop = set()
    for _, g in S.groupby('building'):   # once on a building is enough
        q = list(g.sort_values(['rank', 'cost'], kind='stable').itertuples()); drop |= {v.Index for i, v in enumerate(q) if any(u.Index not in drop and same(v.text, u.text) for u in q[:i])}
    S = S.drop(index=list(drop)); S['big'] = S.kind.isin(BIG) & (top[S.run] > 9) & (L[S.run] > 9); rows = []
    for (r, big), h in S.groupby(['run', 'big']):
        h = h.sort_values('t'); l = L[r]; size = 1.7 if big else .95; want = np.array([np.clip(len(x) * .6 * size + .9, 2.6, 16 if big else 10) for x in h.text]); room = l - .3
        if big: h, w = h.iloc[:1], np.minimum(want[:1], room)
        else: w = want * min(1, (room - .25 * (len(h) - 1)) / want.sum())
        c = np.clip(h.t.values, w / 2 + .15, l - w / 2 - .15).astype(float)
        for _ in range(3):   # push apart
            for k in range(1, len(c)): c[k] = max(c[k], c[k - 1] + (w[k] + w[k - 1]) / 2 + .25)
            c[-1] = min(c[-1], l - w[-1] / 2 - .1)
            for k in range(len(c) - 2, -1, -1): c[k] = min(c[k], c[k + 1] - (w[k] + w[k + 1]) / 2 - .25)
            c[0] = max(c[0], w[0] / 2 + .1)
        n = np.array([D[r][1], -D[r][0]]); n = n if n @ N[first[r]] > 0 else -n
        rows += [(*(P[r] + D[r] * ck), *n, wk, big, x.text, x.kind, home[r], top[r]) for x, ck, wk in zip(h.itertuples(), c, w) if wk >= 1.6]
    return pd.DataFrame(rows, columns='x y nx ny w big text kind building top'.split())


among = lambda v, those: pd.Series(v).isin(set(those)).to_numpy(copy=True)   # numpy's isin takes hours on text


if __name__ == '__main__':
    foot, corner, high = (np.load(f'{SHAPES}/tidy_{k}.npy') for k in ('foot', 'roof_at', 'top')); F = pd.read_pickle(f'{RAW}/foot.pkl'); of = lambda v: np.where(foot >= 0, v.astype(str).str.split('.').str[0].values[np.maximum(foot, 0)], ''); bins, lots = of(F.bin), of(F.base_bbl); E = fronts()
    q = pd.read_csv(W + '/retail.csv', dtype=str); lot = q.bbl.str.split('.').str[0]; lot, some = lot[q.retailarea.astype(float) >= 200], lot; shops = among(bins, pd.read_csv(W + '/storefronts.csv', dtype=str).bin.dropna().str.split('.').str[0].unique())
    q = pd.read_csv(f'{RAW}/raw/pluto.csv', dtype=str, usecols=['bbl', 'bldgclass']); homes = among(lots, q.bbl.str.split('.').str[0][q.bldgclass.str[:1].isin(['A', 'B'])]) & ~among(lots, some) & ~shops; Z = arrange(match(gather(), E, bins, homes, shops | among(lots, lot)), E); Z.to_pickle(W + '/names.pkl')
    shops |= among(lots, lot) & (np.maximum.reduceat(high, corner[:-1]) > 4); shops[Z.building[~Z.big].unique()] = True; np.save(f'{SHAPES}/shops.npy', shops); print(len(Z), 'signs;', shops.sum(), 'buildings with shops')
