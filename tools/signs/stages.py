"""Theatres, concert halls and cinemas that everybody knows by name, for the names over their doors (tools/signs/public.py, kind `stage`).

usage: python3 tools/signs/stages.py      asks the city's address search for each address and writes tools/signs/stage_list.json (needs the network; about a minute)

The table is by hand: names and street addresses as they are publicly known, written down from memory, not from a register. Each address is then given to the city's own address search
(geosearch.planninglabs.nyc, Department of City Planning) for its place, and compared with the city's lot register (PLUTO, NYC Open Data set 64uk-42ks): an entry is kept only if a lot
that the register classes as a theatre or another place of assembly (building classes J, P, and Q, or a landmark hall) lies within 60 m. So a wrong address from memory falls out rather than naming the wrong house.
Houses named for a person are named so in public (Ethel Barrymore, Richard Rodgers): those names stay. `text` is what the map writes, in capitals, short as on a marquee."""
import json
import math
import os
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); LIST = HERE + '/stage_list.json'
M, BK, BX, Q, SI = 'Manhattan', 'Brooklyn', 'Bronx', 'Queens', 'Staten Island'
T = [   # what the map writes, the address, the borough
    ('AL HIRSCHFELD', '302 West 45th Street', M), ('AMBASSADOR', '219 West 49th Street', M), ('AUGUST WILSON', '245 West 52nd Street', M), ('BELASCO', '111 West 44th Street', M), ('BERNARD B. JACOBS', '242 West 45th Street', M),
    ('BOOTH', '222 West 45th Street', M), ('BROADHURST', '235 West 44th Street', M), ('BROADWAY THEATRE', '1681 Broadway', M), ('ETHEL BARRYMORE', '243 West 47th Street', M), ("EUGENE O'NEILL", '230 West 49th Street', M),
    ('GERALD SCHOENFELD', '236 West 45th Street', M), ('GERSHWIN', '222 West 51st Street', M), ('HAYES', '240 West 44th Street', M), ('HUDSON THEATRE', '141 West 44th Street', M), ('IMPERIAL', '249 West 45th Street', M),
    ('JAMES EARL JONES', '138 West 48th Street', M), ('JOHN GOLDEN', '252 West 45th Street', M), ('LENA HORNE', '256 West 47th Street', M), ('LONGACRE', '220 West 48th Street', M), ('LUNT-FONTANNE', '205 West 46th Street', M),
    ('LYCEUM', '149 West 45th Street', M), ('LYRIC', '214 West 43rd Street', M), ('MAJESTIC', '245 West 44th Street', M), ('MUSIC BOX', '239 West 45th Street', M), ('NEDERLANDER', '208 West 41st Street', M),
    ('NEIL SIMON', '250 West 52nd Street', M), ('NEW AMSTERDAM', '214 West 42nd Street', M), ('RICHARD RODGERS', '226 West 46th Street', M), ('ST. JAMES', '246 West 44th Street', M), ('SAMUEL J. FRIEDMAN', '261 West 47th Street', M),
    ('SHUBERT', '225 West 44th Street', M), ('STEPHEN SONDHEIM', '124 West 43rd Street', M), ('STUDIO 54', '254 West 54th Street', M), ('WALTER KERR', '219 West 48th Street', M), ('WINTER GARDEN', '1634 Broadway', M),
    ('NEW VICTORY', '209 West 42nd Street', M), ('TODD HAIMES', '227 West 42nd Street', M), ('THE TOWN HALL', '123 West 43rd Street', M), ('NEW YORK CITY CENTER', '131 West 55th Street', M), ('PALACE', '1564 Broadway', M),
    ('BEACON THEATRE', '2124 Broadway', M), ('SYMPHONY SPACE', '2537 Broadway', M), ('UNITED PALACE', '4140 Broadway', M), ('THE PUBLIC THEATER', '425 Lafayette Street', M), ('CHERRY LANE THEATRE', '38 Commerce Street', M),
    ('LUCILLE LORTEL THEATRE', '121 Christopher Street', M), ('ORPHEUM', '126 Second Avenue', M), ('ASTOR PLACE THEATRE', '434 Lafayette Street', M), ('VILLAGE EAST', '181 Second Avenue', M), ('FILM FORUM', '209 West Houston Street', M),
    ('THE JOYCE THEATER', '175 Eighth Avenue', M), ('MINETTA LANE THEATRE', '18 Minetta Lane', M), ('WEBSTER HALL', '125 East 11th Street', M), ('IRVING PLAZA', '17 Irving Place', M), ('BOWERY BALLROOM', '6 Delancey Street', M),
    ('HAMMERSTEIN BALLROOM', '311 West 34th Street', M), ('NEW WORLD STAGES', '340 West 50th Street', M), ('PLAYWRIGHTS HORIZONS', '416 West 42nd Street', M), ('SIGNATURE THEATRE', '480 West 42nd Street', M), ('IFC CENTER', '323 Sixth Avenue', M),
    ('METROGRAPH', '7 Ludlow Street', M), ('PARIS THEATER', '4 West 58th Street', M), ('ALICE TULLY HALL', '1941 Broadway', M), ('CARNEGIE HALL', '881 Seventh Avenue', M), ('RADIO CITY MUSIC HALL', '1260 Sixth Avenue', M),
    ('VILLAGE VANGUARD', '178 Seventh Avenue South', M), ('BLUE NOTE', '131 West 3rd Street', M), ('LA MAMA', '74A East 4th Street', M), ('NEW YORK THEATRE WORKSHOP', '79 East 4th Street', M), ('ANGELIKA FILM CENTER', '18 West Houston Street', M),
    ('BROOKLYN ACADEMY OF MUSIC', '30 Lafayette Avenue', BK), ('BAM HARVEY THEATER', '651 Fulton Street', BK), ('KINGS THEATRE', '1027 Flatbush Avenue', BK), ('BROOKLYN PARAMOUNT', '385 Flatbush Avenue Extension', BK), ('NITEHAWK CINEMA', '136 Metropolitan Avenue', BK),
    ('MUSIC HALL OF WILLIAMSBURG', '66 North 6th Street', BK), ('ST. ANN\'S WAREHOUSE', '45 Water Street', BK), ('COBBLE HILL CINEMAS', '265 Court Street', BK), ('THE BELL HOUSE', '149 7th Street', BK),
    ('ST. GEORGE THEATRE', '35 Hyatt Street', SI), ("LOEW'S PARADISE", '2403 Grand Concourse', BX), ('FLUSHING TOWN HALL', '137-35 Northern Boulevard', Q), ('KAUFMAN ASTORIA STUDIOS', '34-12 36th Street', Q), ('FOREST HILLS STADIUM', '1 Tennis Place', Q),
]


def ask(url, **q): return json.load(urllib.request.urlopen(urllib.request.Request(url + '?' + urllib.parse.urlencode(q), headers={'User-Agent': 'map-builder'}), timeout=60))


def faces(address, boro):
    """Where the front looks, in degrees from east, where Manhattan's numbering tells: odd numbers of a numbered cross street stand on its north side and look downtown, even ones uptown;
    on Broadway in Midtown odd numbers stand on the west side. -1: not known, the longest street wall is taken."""
    import re
    m = re.match(r'(\d+) (West|East) \d+(st|nd|rd|th) Street$', address)
    if boro == M and m: return 241 if int(m[1]) % 2 else 61
    m = re.match(r'(\d+) Broadway$', address)
    if boro == M and m and 1400 < int(m[1]) < 1900: return 331 if int(m[1]) % 2 else 151
    return -1


def main():
    halls = []
    for boro in ('MN', 'BK', 'BX', 'QN', 'SI'):   # lots that the register calls a theatre (J), a place of assembly (P), a studio or outdoor hall (Q4 to Q9) or a loft turned theatre it lists under K and O is not taken
        for r in ask('https://data.cityofnewyork.us/resource/64uk-42ks.json', **{'$select': 'latitude,longitude', '$where': f"borough='{boro}' and (bldgclass like 'J%' or bldgclass like 'P%' or bldgclass like 'Q%') and latitude is not null", '$limit': 20000}): halls.append((float(r['latitude']), float(r['longitude'])))
    out = []; lost = []
    for text, address, boro in T:
        try: f = ask('https://geosearch.planninglabs.nyc/v2/search', text=f'{address}, {boro}', size=1)['features']
        except Exception: f = []
        if not f: lost.append((text, 'no such address')); continue
        lon, lat = f[0]['geometry']['coordinates']; gap = min(math.hypot((lat - a) * 111049, (lon - b) * 84478) for a, b in halls)
        if gap > 60: lost.append((text, f'no theatre lot within 60 m ({gap:.0f} m)')); continue
        out.append([text, 9, round(lat, 5), round(lon, 5), boro, 0, faces(address, boro)])
    json.dump(dict(source='Names and addresses: written down by hand from what is publicly known (tools/signs/stages.py). Places: the city\'s address search (geosearch.planninglabs.nyc). Kept only where the city\'s lot register (PLUTO, set 64uk-42ks) has a theatre or place of assembly within 60 m. Made up: the marquee, its lights, doors and lettering. [what the map writes, kind 9 (stage), latitude, longitude, borough, 0, where the front looks in degrees from east or -1]', list=out), open(LIST, 'w'), separators=(',', ':'), ensure_ascii=False)
    print(len(out), 'stages kept;', len(lost), 'left out:'); [print('  ', *l) for l in lost]


if __name__ == '__main__': main()
